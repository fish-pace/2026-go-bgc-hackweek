"""Score run_hyperspectral_all.py by water depth (open ocean, slope, shelf).

Per class and model, mean over repeats:
  r2 at 0-10, 50-60, 100-110 m   1 - SSE/SST on log10, as block 1 (metrics.py)
  r2 all bins pooled              same, every bin together
  integrated R2                   profiles with >= 10 observed bins, sum of Chl a x 10 m
                                  over them, R2 on log10, as block 2
                                  (fig_profiles_by_class.py)
and, for PACE-172 minus OLCI-11 (each training set), the mean gain and in how
many repeats PACE-172 was ahead. All rows are the same held-out rows with
both sensors, so the models are compared on identical data.

Usage: python score_hyperspectral_all.py [run folder] [--design ab|type]
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import run

DEPTH = run.DEFAULT_OUT.parent / "bathymetry" / "water_depth_2026_11_26.parquet"
CLASSES = ["open ocean", "slope", "shelf"]
SHOW = {"CHLA_0_10": "0-10 m", "CHLA_50_60": "50-60 m", "CHLA_100_110": "100-110 m"}
ROWS = [("olci11", "OLCI-11", "Both"), ("pace11", "PACE-11", "Both"), ("pace172", "PACE-172", "Both"),
        ("olci11_all", "OLCI-11", "All OLCI"), ("pace172_all", "PACE-172", "All PACE")]


def r2(y, p):
    sst = ((y - y.mean()) ** 2).sum()
    return 1 - ((p - y) ** 2).sum() / sst if sst > 0 and len(y) > 2 else np.nan


def integrated(p):
    """Integrated Chl a per (design, repeat, profile): >= 10 observed bins."""
    k = ["design", "repeat", "depth_class", "profile_id"]
    p = p.assign(o=10 ** p["y"].astype(float), q=10 ** p["yhat"].astype(float))
    g = p.groupby(k).agg(n=("o", "size"), io=("o", "sum"), ip=("q", "sum")).reset_index()
    return g[g["n"] >= 10]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run", type=Path, nargs="?", default=run.DEFAULT_OUT / "runs" / "hyperspectral-all-2026_11_26")
    ap.add_argument("--design", choices=["ab", "type"], default="ab",
                    help="ab: predicted as Argo + platform offset (block 2); type: with own platform code (block 1)")
    args = ap.parse_args()
    suf = "_ab" if args.design == "ab" else ""
    files = sorted(f for m, *_ in ROWS for f in (args.run / "preds").glob(f"all__{m}{suf}__*.parquet"))
    p = pd.concat(pd.read_parquet(f, columns=["design", "repeat", "bin", "y", "yhat", "profile_id", "platform"])
                  for f in files)
    p["design"] = p["design"].str.removesuffix(suf) if suf else p["design"]
    wd = pd.read_parquet(DEPTH, columns=["profile_id", "depth_class"])
    p = p.merge(wd, on="profile_id", how="left")
    print(f"repeats: {sorted(p['repeat'].unique())}; rows without a depth class: {int(p.depth_class.isna().sum())}")

    k = ["depth_class", "design", "repeat"]

    def score(df, yc, pc):
        # A Series even when df is empty (a bin missing from a test run).
        return pd.Series({key: r2(g[yc].to_numpy(float), g[pc].to_numpy(float)) for key, g in df.groupby(k)},
                         dtype=float)

    per = {lab: score(p[p["bin"] == b], "y", "yhat") for b, lab in SHOW.items()}
    per["all bins"] = score(p, "y", "yhat")
    it = integrated(p)
    per["integrated"] = score(it.assign(ly=np.log10(it.io), lp=np.log10(it.ip)), "ly", "lp")
    rep = pd.DataFrame(per)  # index (class, design, repeat)
    rep.index.names = k
    mean = rep.groupby(level=[0, 1]).mean()

    r0 = p[p["repeat"] == p["repeat"].min()]
    for dc in CLASSES:
        s = r0[(r0.depth_class == dc) & (r0.design == "pace172")]
        n_int = it[(it.depth_class == dc) & (it.design == "pace172") & (it.repeat == it.repeat.min())]
        plats = s.drop_duplicates("profile_id").platform.value_counts().to_dict()
        print(f"\n## {dc}: {s.profile_id.nunique()} held-out profiles {plats}; "
              f"{len(n_int)} with >= 10 bins (integrated); {len(s[s.bin == 'CHLA_100_110'])} at 100-110 m")
        print("| Input | Trained on | " + " | ".join(mean.columns) + " |")
        print("|---|---|" + "---:|" * len(mean.columns))
        for m, name, tr in ROWS:
            v = mean.loc[(dc, m)]
            print(f"| {name} | {tr} | " + " | ".join(f"{x:.2f}" for x in v) + " |")
        for a, b, lab in [("pace172", "olci11", "both"), ("pace172_all", "olci11_all", "all")]:
            d = rep.loc[(dc, a)] - rep.loc[(dc, b)]
            print(f"PACE-172 minus OLCI-11 ({lab}): mean " + ", ".join(f"{c} {d[c].mean():+.3f}" for c in d.columns)
                  + "; repeats PACE ahead: " + ", ".join(f"{(d[c] > 0).sum()}/{d[c].notna().sum()}" for c in d.columns))


if __name__ == "__main__":
    main()
