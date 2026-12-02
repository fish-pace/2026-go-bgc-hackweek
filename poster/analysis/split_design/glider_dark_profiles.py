"""Per-profile summaries of each glider's whole track, for dark-offset tests (#27).

Eli, 2026-12-02: try correcting the glider dark offset instead of cutting
deep bins, close to Argo's method, and use the whole glider track rather than
one dive or climb. This stage reads every QC-passing raw sample of a
deployment once (0-200 m from raw/, below 300 m from raw_deep/; 200-300 m was
never fetched) and keeps one row per DAC profile, so that the dark methods in
glider_dark_methods.py can be compared without rereading 1.7 GB of CSV.

Per profile (one DAC profile = one dive or one climb):
  min_rm    Argo's DARK' ingredient: minimum of a 5-point running median
            (samples sorted by depth), depth > 5 m, over all samples
  min_rm_200  the same over 0-200 m only (what a shallow glider can give)
  z_min_rm  depth of that minimum
  deep_med  median of samples below 300 m (the release's dark input)
  surf_med  median 0-10 m
  max_depth, n, n_deep, t (mean sample time), lat, lon
Values are fluorometer units (the published CHLA, before Sauzède), as in
the release's CHLA_FLUOR columns and dark_offset.

Reads fish-pace-datasets' raw pulls read-only, using its own readers so the
QC and the profile key match the release. One parquet per deployment under
OUT; rerun to resume.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path.home() / "fish-pace-datasets" / "src"))
import chla_z_glider as cg  # noqa: E402

OUT = Path.home() / "shared-public/chla-z/split-design/glider_dark/profiles"
RM_N = 5          # running-median width (samples)
MIN_DEPTH = 5.0   # Argo: profile minimum below 5 dbar


def read(d: Path, dataset_id: str, qc: str | None) -> pd.DataFrame:
    parts = []
    for f in sorted(d.glob("*.csv.gz")):
        x = cg._standard(pd.read_csv(f), dataset_id)
        ok = x.chlorophyll_a.between(*cg.CHL_RANGE, inclusive="neither") & x.depth.notna()
        if qc and qc in x:
            ok &= x[qc].isin(cg.QC_KEEP)
        keep = [c for c in ["profile_id", "time", "precise_time", "latitude", "longitude",
                            "depth", "chlorophyll_a"] if c in x]
        parts.append(x.loc[ok, keep])
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def summarize(s: pd.DataFrame) -> pd.DataFrame:
    s = s.sort_values(["_pkey", "depth"])
    s["rm"] = (s.groupby("_pkey").chlorophyll_a
               .transform(lambda v: v.rolling(RM_N, center=True, min_periods=3).median()))
    below = s[s.depth > MIN_DEPTH]
    i = below.groupby("_pkey").rm.idxmin().dropna()
    shallow = below[below.depth <= 200]
    agg = s.groupby("_pkey").agg(t=("t", "mean"), max_depth=("depth", "max"), n=("depth", "size"))
    if "latitude" in s:
        agg = agg.join(s.groupby("_pkey")[["latitude", "longitude"]].mean())
    agg["min_rm"] = below.groupby("_pkey").rm.min()
    agg["z_min_rm"] = pd.Series(below.loc[i.to_numpy(), "depth"].to_numpy(), index=i.index)
    agg["min_rm_200"] = shallow.groupby("_pkey").rm.min()
    deep = s[s.depth >= 300]
    agg["deep_med"] = deep.groupby("_pkey").chlorophyll_a.median()
    agg["n_deep"] = deep.groupby("_pkey").size()
    agg["surf_med"] = s[s.depth <= 10].groupby("_pkey").chlorophyll_a.median()
    return agg.reset_index()


def unit(dataset_id: str) -> str:
    out = OUT / f"{dataset_id}.parquet"
    if out.exists():
        return "skip"
    qc = cg.meta().loc[dataset_id, "qc_var"]
    qc = qc if isinstance(qc, str) and qc else None
    parts = [read(cg.RAW_DIR / dataset_id, dataset_id, qc), read(cg.DEEP_DIR / dataset_id, dataset_id, qc)]
    s = pd.concat([p for p in parts if len(p)], ignore_index=True) if any(len(p) for p in parts) else None
    if s is None:
        res = pd.DataFrame()
    else:
        pt = pd.to_datetime(s["time"], utc=True)
        s["t"] = pd.to_datetime(s["precise_time"], utc=True).fillna(pt) if "precise_time" in s else pt
        # Deep pulls have no lat/lon columns; positions come from the 0-200 m rows.
        s["_pkey"] = cg._pkey(s)
        res = summarize(s)
    res["dataset_id"] = dataset_id
    tmp = out.with_suffix(".part")
    res.to_parquet(tmp)
    tmp.rename(out)
    return f"{len(res)} profiles"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ids = sorted(p.name for p in cg.RAW_DIR.iterdir() if p.is_dir())
    for k, i in enumerate(ids):
        try:
            print(f"{k + 1}/{len(ids)} {i}: {unit(i)}", flush=True)
        except Exception as e:  # one bad deployment should not stop the rest
            print(f"{k + 1}/{len(ids)} {i}: FAILED {e!r}", flush=True)


if __name__ == "__main__":
    main()
