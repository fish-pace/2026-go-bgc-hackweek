"""Fit the CHLA-Z boosted regression trees under several train/test split designs.

Issue #20 (data leakage and split design). The same model is fit to the same
data (fish-pace-datasets release DATA_RELEASE), and only the way rows are put
into train and test changes. Every prediction is saved, so the metrics and
figures can be redone without refitting (see metrics.py).

One "unit" is (dataset, design, variant, repeat). Each unit writes its own
parquet file and is skipped if that file exists, so a run can be stopped and
restarted, and units can be spread over machines with --shard i/n.

Designs, from most to least leakage expected:

  row       naive 80/20 random row split, one split per repeat (what you get
            by running a BRT with train_test_split). Predictions on the 20%.
  period    new period: groups are calendar months, all places.
  instrument new instrument: Argo float (PLATFORM_NUMBER), OOI instrument.
            OOI instruments at one site share a PACE pixel, so this still
            leaks across co-located instruments; `site` fixes that.
  site      Argo float, OOI PACE pixel (co-located instruments together).
  spacetime cell x time block: every row in one lat/lon cell during one time
            block is held out together; the same cell at other times can be in
            training. Variant "<deg>deg_<days>d".
  region    new region, all time: lat/lon boxes. Variant "<deg>deg".

All designs except `row` use grouped 5-fold cross-validation, so every row
gets one out-of-fold prediction per repeat. Groups are shuffled per repeat and
assigned to folds greedily by row count, which keeps folds near 20% even when
groups differ a lot in size (OOI sites do).

Platforms (poster v2, #22): Argo, OOI and IOOS gliders. The model input
`type` is a platform code, 0 Argo, 1 OOI, 2 glider; it was a 0/1 OOI flag in
v1, and the code keeps Argo and OOI rows exactly as they were. A tree can
isolate any of the three codes in two splits, so the order does not matter.
Glider instrument = deployment (dataset id), which is also its `pixel` unit,
as a float is for Argo (a glider moves, so it has no fixed PACE pixel).

Model settings and the biofouling filter are those of
contributor_folders/nama/chla_z_uq.ipynb.
"""

import argparse
import os
import time
from pathlib import Path

# One thread per fit; parallelism comes from running fits side by side, which
# is faster than letting each HistGradientBoosting fit use every core.
os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.ensemble import HistGradientBoostingRegressor

# 2026_11_24 adds the glider tables (fish-pace-datasets#14); its Argo and OOI
# tables are identical to 2026_11_23, the release poster v1 was made with.
# 2026_11_26 rebuilds the glider tables from the whole Glider DAC (20 -> 280
# deployments; Argo and OOI unchanged). The printed poster v2 used 2026_11_24,
# so that stays the default; set CHLAZ_DATA_RELEASE=2026_11_26 to rerun on the
# new release (issue: effect of more glider data). Every output path that
# depends on the rows (cache, water-depth table, run folders) carries the tag.
DATA_RELEASE = os.environ.get("CHLAZ_DATA_RELEASE", "2026_11_24")
DATA_URL = (
    "https://raw.githubusercontent.com/fish-pace/fish-pace-datasets/"
    f"{DATA_RELEASE}/datasets/chla_z/data"
)
TABLES = {
    "argo": "CHLA_argo_profiles_plus_PACE.parquet",
    "ooi": "CHLA_ooi_profiles_plus_PACE.parquet",
    "glider": "CHLA_glider_profiles_plus_PACE.parquet",
}
PLATFORM_CODE = {"argo": 0, "ooi": 1, "glider": 2}
# load() defaults to the v1 platforms so that the analyses that stay as they
# were (block 1 hyperspectral, window tests, physics pilot) do not pick up
# gliders; the v2 scripts (run_platform.py, water_depth.py) ask for these:
PLATFORMS_V1 = ("argo", "ooi")
PLATFORMS_V2 = ("argo", "ooi", "glider")
DEFAULT_CACHE = Path.home() / "shared-public" / "chla-z" / "fish-pace-datasets" / DATA_RELEASE
# Names outputs that depend on which rows are in the data (water depth table).
# Until the release, v2 ran on a pre-release glider copy (tag
# "2026_11_23_glider-prerelease", runs/platform-glider-prerelease).
DATA_TAG_V2 = DATA_RELEASE
DEFAULT_OUT = Path.home() / "shared-public" / "chla-z" / "split-design"

BRT_KW = dict(
    max_depth=6,
    learning_rate=0.05,
    max_iter=400,
    validation_fraction=0.1,
    early_stopping=True,
)
N_FOLDS = 5


# --------------------------------------------------------------------- data


def fetch(cache: Path, platforms=PLATFORMS_V2) -> dict:
    cache.mkdir(parents=True, exist_ok=True)
    out = {}
    for key in platforms:
        name = TABLES[key]
        p = cache / name
        if not p.exists():
            tmp = p.with_suffix(".part")
            pd.read_parquet(f"{DATA_URL}/{name}").to_parquet(tmp)
            tmp.rename(p)
        out[key] = pd.read_parquet(p)
    return out


def solar_hour(t: pd.Series, lon: pd.Series) -> np.ndarray:
    """Local mean solar hour = UTC hour + lon/15 (as in chla_z_uq)."""
    t = pd.to_datetime(t, utc=True)
    h = t.dt.hour + t.dt.minute / 60.0 + t.dt.second / 3600.0
    lon = ((lon.astype(float) + 180) % 360) - 180
    return ((h + lon / 15.0) % 24.0).to_numpy()


def flag_deep_biofouling(df, deep_bins, min_valid=5, min_chl=1.0, max_spread=2):
    """Uniformly high CHLA from 100 to 200 m: likely biofouling (chla_z_uq)."""
    v = df[deep_bins].to_numpy(dtype=float)
    n = np.isfinite(v).sum(axis=1)
    lo = np.nanmin(np.where(np.isfinite(v), v, np.inf), axis=1)
    hi = np.nanmax(np.where(np.isfinite(v), v, -np.inf), axis=1)
    return (n >= min_valid) & (lo > min_chl) & ((hi - lo) < max_spread)


def qc_exclude_file(platform: str) -> Path:
    """Reviewed exclusion list for a platform. OOI is the same in every release;
    the glider list is per release from 2026_11_26 on, so rescanning the new
    gliders cannot change what the 2026_11_24 (printed poster) run excludes."""
    if platform == "glider" and DATA_RELEASE != "2026_11_24":
        return Path(__file__).with_name(f"glider_qc_exclude_{DATA_RELEASE}.csv")
    return Path(__file__).with_name(f"{platform}_qc_exclude.csv")


QC_EXCLUDE = [qc_exclude_file(p) for p in ("ooi", "glider")]


def qc_exclude(df: pd.DataFrame, id_col: str = "profile_id") -> pd.Series:
    """True for windows in an instrument-month flagged by ooi_qc_scan.py.

    Added 2026-11-24: the release's only biofouling test (below) misses
    shallow profilers and fixed single-depth instruments. The lists (one per
    platform: OOI instruments, glider deployments) are reviewed by eye; see
    ooi_qc_scan.py. Absent file = nothing excluded for that platform.
    """
    ex = [pd.read_csv(f, dtype=str) for f in QC_EXCLUDE if f.exists()]
    if not ex:
        return pd.Series(False, index=df.index)
    ex = pd.concat(ex)
    key = df[id_col].astype(str).str.replace(r"(\d{6})\d{2}(T\d{2})?$", r"\1", regex=True)
    return key.isin(ex["inst"] + "_" + ex["month"])


GLIDER_DARK_TABLE = DEFAULT_OUT / "glider_dark" / "glider_dark_argo_7d.parquet"


GLIDER_NOISE_TABLE = DEFAULT_OUT / "glider_dark" / "deployment_noise.csv"
DL_K = 3.0


def subtract_glider_dark(g: pd.DataFrame, chl: list, below_dl: str | None = None,
                         table: Path | None = None) -> pd.DataFrame:
    """Dark-correct glider bins (Eli, 2026-12-02, #27): CHLA = (CHLA_FLUOR -
    dark) / chla_ratio, dark = argo_7d from glider_dark_methods.py (Argo's
    DARK' over the whole track). Rows with no dark (gliders that never reach
    300 m: shelf) keep the released Sauzède-only values. Bins that end up
    <= 0 are dropped by the log10 step, as Argo's are. Gain is not touched.
    Notes: claude/notes/paper-leakage-and-ooi-sites.md 12d."""
    # `table` swaps in another dark (and optionally a gain): the Argo-model
    # calibration of glider_argo_calib.py (#27, 2026-12-03) writes glider_dark
    # and glider_gain; corrected = (FLUOR - dark) / (gain x chla_ratio).
    tab = pd.read_parquet(table or GLIDER_DARK_TABLE).set_index("profile_id")
    dark = g["profile_id"].map(tab["glider_dark"])
    gain = g["profile_id"].map(tab["glider_gain"]).fillna(1.0) if "glider_gain" in tab else pd.Series(1.0, index=g.index)
    has = dark.notna().to_numpy()
    fl = g[[c.replace("CHLA_", "CHLA_FLUOR_") for c in chl]].to_numpy(float)
    net = fl - dark.to_numpy(float)[:, None]
    if below_dl:
        # Detection limit (Eli, 2026-12-02): after the dark is subtracted, deep
        # glider bins are sensor noise near 0, which log10 blows up into large
        # swings. DL = DL_K x the deployment's deep-sample noise (robust SD
        # around each profile's median below 300 m; floored by the sensor's
        # step where the MAD is 0), from glider_dark_methods.write_noise_table.
        nz = pd.read_csv(GLIDER_NOISE_TABLE, index_col="dataset_id")["sigma_used"]
        dl = (DL_K * g["dataset_id"].map(nz)).to_numpy(float)[:, None]
        low = has[:, None] & np.isfinite(net) & np.isfinite(dl) & (net < dl)
        net = np.where(low, np.nan if below_dl == "drop" else dl / 2, net)
        print(f"glider bins below detection ({below_dl}): {int(low.sum())} of {int(np.isfinite(fl[has]).sum())}")
    corr = net / (g["chla_ratio"].to_numpy(float) * gain.to_numpy(float))[:, None]
    g = g.copy()
    g.loc[has, chl] = corr[has]
    # Rows with no dark still take the table's gain, so a no-ratio Spray table
    # (gain = 1/chla_ratio, glider_spray_noratio.py) undoes the ratio on shelf
    # Sprays too: released CHLA = FLUOR / chla_ratio exactly (checked 2026-12-03).
    nodark = ~has & (gain.to_numpy(float) != 1.0)
    g.loc[nodark, chl] = g.loc[nodark, chl].to_numpy(float) / gain.to_numpy(float)[nodark, None]
    print(f"glider dark subtracted on {has.sum()} of {len(g)} rows")
    return g


def load(cache: Path, platforms=PLATFORMS_V1, glider_dark: bool = False, glider_below_dl: str | None = None,
         glider_dark_table: Path | None = None, spray_split: bool = False,
         keep_deep_offset: bool = False) -> tuple[pd.DataFrame, list, list]:
    t = fetch(cache, platforms)
    a = t["argo"].rename(columns={"LATITUDE": "lat", "LONGITUDE": "lon", "TIME": "time"})
    o = t["ooi"]
    rrs = [c for c in o.columns if c.startswith("pace_Rrs_") and c[-1].isdigit()]
    chl = sorted(
        [c for c in o.columns if c.startswith("CHLA_") and c[-1].isdigit()],
        key=lambda c: int(c.split("_")[1]),
    )
    # pace_chlor_a is carried for run_platform.py --add-chl (not a default input).
    keep = ["profile_id", "time", "lat", "lon", "pace_Rrs_lat", "pace_Rrs_lon", "pace_chlor_a"] + rrs + chl

    a = a.assign(platform="argo", instrument="argo-" + a["PLATFORM_NUMBER"].astype(str))
    o = o.assign(
        platform="ooi",
        # profile_id is <instrument>_<YYYYMMDD>T<HH> for the 3 h windows.
        instrument=o["profile_id"].astype(str).str.replace(r"_\d{8}(T\d{2})?$", "", regex=True),
    )
    # Glider profile_id is <dataset id>_<YYYYMMDD>T<HH>; dataset id = deployment.
    parts = [a, o]
    if "glider" in platforms:
        g = t["glider"]
        if "deep_offset_flag" in g:
            # 2026_11_26+: fluorometer reads > 0.2 below 300 m (mostly California
            # Current Sprays); the release notes say to drop these rows.
            # keep_deep_offset (Eli, 2026-12-03, #27): the flag is "deep reading >
            # 0.2", i.e. a large dark, which the dark subtraction removes. All
            # 12,555 flagged rows in 2026_11_26 are Spray (21 deployments), all
            # have an argo_7d dark, and once corrected their profiles and deep
            # noise match the other Sprays. Rows without a dark are still dropped.
            flag = g["deep_offset_flag"].astype(bool)
            if keep_deep_offset and glider_dark:
                tab = pd.read_parquet(glider_dark_table or GLIDER_DARK_TABLE, columns=["profile_id", "glider_dark"])
                flag &= ~g["profile_id"].isin(tab.loc[tab.glider_dark.notna(), "profile_id"])
            print(f"glider deep_offset_flag dropped: {int(flag.sum())} of {len(g)}")
            g = g[~flag]
        if glider_dark:
            g = subtract_glider_dark(g, chl, glider_below_dl, glider_dark_table)
        parts.append(g.assign(platform="glider", instrument="glider-" + g["dataset_id"].astype(str),
                              ptype=g["platform_type"].astype(str)))
    a["ptype"], o["ptype"] = "argo", "ooi"
    d = pd.concat([x[keep + ["platform", "instrument", "ptype"]] for x in parts], ignore_index=True)
    d = d.dropna(subset=rrs, how="all")
    d["solar_hour"] = solar_hour(d["time"], d["lon"])
    d["type"] = d["platform"].map(PLATFORM_CODE).astype(int)
    # bias_group: which platform offset a row gets in run_platform's argo_bias.
    # spray_split (#27, 2026-12-03): Spray gliders carry Seapoint fluorometers
    # (acetone-calibrated, no in-water zero), the others WET Labs ECO sensors
    # (claude/notes/glider-chl-deep-offset.md 3-4), so they get their own type
    # code and offset; "platform" stays "glider" for every analysis.
    d["bias_group"] = d["platform"]
    if spray_split:
        sp = (d["platform"] == "glider") & d["ptype"].str.contains("Spray", na=False)
        d.loc[sp, "bias_group"] = "glider_spray"
        d.loc[sp, "type"] = max(PLATFORM_CODE.values()) + 1
        print(f"spray_split: {int(sp.sum())} Spray rows get their own type and offset")

    deep = [c for c in chl if 100 <= 0.5 * sum(map(int, c.split("_")[1:])) <= 200]
    bad = flag_deep_biofouling(d, deep)
    print(f"biofouling flagged: {bad.sum()} of {len(d)}")
    d = d.loc[~bad].reset_index(drop=True)
    qc = qc_exclude(d)
    print(f"QC excluded: {qc.sum()} windows ({', '.join(f.name for f in QC_EXCLUDE if f.exists())})")
    d = d.loc[~qc].reset_index(drop=True)

    # Grouping keys used by the designs.
    d["month"] = pd.to_datetime(d["time"], utc=True).dt.strftime("%Y-%m")
    d["pixel"] = np.where(
        d["platform"] == "ooi",
        "ooi-px-" + d["pace_Rrs_lat"].round(4).astype(str) + "_" + d["pace_Rrs_lon"].round(4).astype(str),
        d["instrument"],
    )
    d["days"] = (pd.to_datetime(d["time"], utc=True) - pd.Timestamp("2024-01-01", tz="UTC")).dt.total_seconds() / 86400
    d["lon180"] = ((d["lon"].astype(float) + 180) % 360) - 180
    return d, rrs + ["solar_hour", "type"], chl


# ------------------------------------------------------------------ designs


def groups_for(d: pd.DataFrame, design: str, variant: str) -> np.ndarray:
    if design == "period":
        return d["month"].to_numpy()
    if design == "instrument":
        return d["instrument"].to_numpy()
    if design == "site":
        return d["pixel"].to_numpy()
    if design == "spacetime":
        deg, days = variant.split("deg_")
        deg, days = float(deg), float(days.rstrip("d"))
        return (
            np.floor(d["lat"] / deg).astype(int).astype(str)
            + "_" + np.floor(d["lon180"] / deg).astype(int).astype(str)
            + "_" + np.floor(d["days"] / days).astype(int).astype(str)
        ).to_numpy()
    if design == "region":
        deg = float(variant.rstrip("deg"))
        return (
            np.floor(d["lat"] / deg).astype(int).astype(str)
            + "_" + np.floor(d["lon180"] / deg).astype(int).astype(str)
        ).to_numpy()
    raise ValueError(design)


def group_folds(groups: np.ndarray, seed: int, k: int = N_FOLDS) -> np.ndarray:
    """Shuffled groups, each given to the fold with fewest rows so far."""
    rng = np.random.default_rng(seed)
    uniq, inv, counts = np.unique(groups, return_inverse=True, return_counts=True)
    order = rng.permutation(len(uniq))
    fold_of_group = np.empty(len(uniq), dtype=int)
    load_ = np.zeros(k)
    for g in order:
        f = int(np.argmin(load_))
        fold_of_group[g] = f
        load_[f] += counts[g]
    return fold_of_group[inv]


def folds_for(d: pd.DataFrame, design: str, variant: str, seed: int) -> np.ndarray:
    """Fold id per row; -1 means train-only (used by the 80/20 row split)."""
    if design == "row":
        rng = np.random.default_rng(seed)
        f = np.full(len(d), -1)
        f[rng.permutation(len(d))[: int(round(0.2 * len(d)))]] = 0
        return f
    return group_folds(groups_for(d, design, variant), seed)


# ---------------------------------------------------------------- fitting


def fit_predict(X, y, train, test, seed):
    ok_tr = train & np.isfinite(y) & (y > 0)
    ok_te = test & np.isfinite(y) & (y > 0)
    if ok_tr.sum() < 50 or ok_te.sum() == 0:
        return None
    m = HistGradientBoostingRegressor(random_state=seed, **BRT_KW)
    m.fit(X[ok_tr], np.log10(y[ok_tr]))
    idx = np.flatnonzero(ok_te)
    return idx, np.log10(y[idx]), m.predict(X[idx])


def run_unit(d, feats, bins, dataset, design, variant, rep, out: Path, n_jobs):
    sub = d if dataset == "both" else d[d["platform"] == dataset]  # "both" = all platforms
    sub = sub.reset_index(drop=True)
    seed = 1000 + rep
    folds = folds_for(sub, design, variant, seed)
    X = sub[feats].to_numpy(dtype=float)
    fold_ids = [0] if design == "row" else list(range(N_FOLDS))
    tasks = [(f, b) for f in fold_ids for b in bins]

    def one(f, b):
        y = sub[b].to_numpy(dtype=float)
        r = fit_predict(X, y, folds != f, folds == f, seed)
        if r is None:
            return None
        idx, yt, yp = r
        return pd.DataFrame(
            {"row": idx, "bin": b, "fold": f, "y": yt.astype("float32"), "yhat": yp.astype("float32")}
        )

    parts = Parallel(n_jobs=n_jobs)(delayed(one)(f, b) for f, b in tasks)
    p = pd.concat([x for x in parts if x is not None], ignore_index=True)
    meta = sub[["profile_id", "platform", "instrument", "pixel"]].iloc[p["row"]].reset_index(drop=True)
    p = pd.concat([p, meta], axis=1)
    p["group"] = (
        groups_for(sub, design, variant)[p["row"]] if design != "row" else p["profile_id"].to_numpy()
    )
    p = p.assign(dataset=dataset, design=design, variant=variant, repeat=rep)
    tmp = out.with_suffix(".part")
    p.to_parquet(tmp)
    tmp.rename(out)


# -------------------------------------------------------------------- main


def units(args):
    for ds in args.datasets:
        for design in args.designs:
            if design == "site" and ds == "argo":
                continue  # identical to `instrument` for Argo
            if design == "row":
                variants, reps = ["80-20"], args.row_repeats
            elif design == "spacetime":
                variants = [f"{c:g}deg_{b:g}d" for c in args.cell_deg for b in args.block_days]
                reps = args.repeats
            elif design == "region":
                variants, reps = [f"{r:g}deg" for r in args.region_deg], args.repeats
            else:
                variants, reps = ["-"], args.repeats
            for v in variants:
                for r in range(reps):
                    yield ds, design, v, r


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT / "runs" / "full")
    ap.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    ap.add_argument("--platforms", nargs="+", default=list(PLATFORMS_V1), help="rows to load")
    ap.add_argument("--datasets", nargs="+", default=["argo", "ooi", "both"])
    ap.add_argument(
        "--designs", nargs="+", default=["row", "period", "instrument", "site", "spacetime", "region"]
    )
    ap.add_argument("--bins", choices=["all", "every-other"], default="all")
    ap.add_argument("--repeats", type=int, default=5, help="repeats of grouped 5-fold CV")
    ap.add_argument("--row-repeats", type=int, default=5, help="repeats of the 80/20 row split")
    ap.add_argument("--cell-deg", type=float, nargs="+", default=[1.0])
    ap.add_argument("--block-days", type=float, nargs="+", default=[30.0])
    ap.add_argument("--region-deg", type=float, nargs="+", default=[10.0])
    ap.add_argument("--n-jobs", type=int, default=os.cpu_count())
    ap.add_argument("--shard", default="0/1", help="i/n: run every n-th unit starting at i")
    args = ap.parse_args()

    d, feats, chl = load(args.cache, args.platforms)
    bins = chl if args.bins == "all" else chl[::2]
    (args.out / "preds").mkdir(parents=True, exist_ok=True)
    print(f"rows {len(d)}: {d.platform.value_counts().to_dict()}; bins {len(bins)}")

    i, n = map(int, args.shard.split("/"))
    todo = list(units(args))[i::n]
    for k, (ds, design, v, r) in enumerate(todo, 1):
        f = args.out / "preds" / f"{ds}__{design}__{v}__r{r}.parquet"
        if f.exists():
            continue
        t0 = time.time()
        run_unit(d, feats, bins, ds, design, v, r, f, args.n_jobs)
        print(f"[{k}/{len(todo)}] {f.name}  {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
