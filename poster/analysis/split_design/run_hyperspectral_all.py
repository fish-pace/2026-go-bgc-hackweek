"""Does hyperspectral help on the slope and shelf? Block 1's test on all data.

Block 1 (run_hyperspectral.py, release 2026_11_23) compared PACE-172,
PACE-11 and OLCI-11 on BGC-Argo only. This reruns it on every platform of
release 2026_11_26 (Argo, OOI, IOOS gliders) with the poster v2 final glider
processing, so it can be scored by water depth (open ocean, slope, shelf;
Eli, 2026-12-03). Score with score_hyperspectral_all.py.

Same models as block 1, each trained on the same space-time folds (1 deg x
30 d) over the union of PACE and OLCI matchups, and all scored on the same
held-out rows (those with both sensors):
    pace172, pace11, olci11   trained on rows with both sensors
    pace172_all, olci11_all   trained on every row of that sensor

Platform handling follows block 2 (run_platform.py): one fit with the
platform code `type` as an input, written twice:
    <model>      predicted with its own type        (block 1's way)
    <model>_ab   predicted as Argo + a per-depth platform offset
                 (argo_bias, block 2's way: how a map would be made)

Glider processing = run_glider_value.py --final: argo_7d dark, DL half, Spray
without the Sauzede ratio and with its own type/offset, deep_offset_flag rows
dropped. Rows only in the OLCI table get the same steps, except that glider
rows missing from the dark table (OLCI-only matchups, about 5% of glider
OLCI rows) are left out: the dark varies within a deployment, so it cannot be
carried over from other profiles.
"""

import argparse
import os
import time
from pathlib import Path

os.environ.setdefault("CHLAZ_DATA_RELEASE", "2026_11_26")

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.ensemble import HistGradientBoostingRegressor

import run

OLCI_BANDS = [400, 412, 443, 490, 510, 560, 620, 665, 674, 681, 709]
BANDS = [f"olci_Rrs_{b}" for b in OLCI_BANDS]
VARIANT = "1deg_30d"
MODELS = ["pace172", "pace11", "olci11", "pace172_all", "olci11_all"]
DARK_TABLE = run.DEFAULT_OUT / "glider_dark" / "glider_dark_spray_noratio.parquet"
SPRAY_CODE = max(run.PLATFORM_CODE.values()) + 1  # as run.load(spray_split=True)


def load_olci(cache: Path, chl: list) -> pd.DataFrame:
    """OLCI tables processed as run.load processes the PACE tables (final config)."""
    t = {}
    for p in ("argo", "ooi", "glider"):
        f = cache / f"CHLA_{p}_profiles_plus_OLCI.parquet"
        if not f.exists():
            tmp = f.with_suffix(".part")
            pd.read_parquet(f"{run.DATA_URL}/{f.name}").to_parquet(tmp)
            tmp.rename(f)
        t[p] = pd.read_parquet(f)
    a = t["argo"].rename(columns={"LATITUDE": "lat", "LONGITUDE": "lon", "TIME": "time"})
    a = a.assign(platform="argo", instrument="argo-" + a["PLATFORM_NUMBER"].astype(str), ptype="argo")
    o = t["ooi"].assign(platform="ooi", ptype="ooi",
                        instrument=t["ooi"]["profile_id"].astype(str).str.replace(r"_\d{8}(T\d{2})?$", "", regex=True))
    g = t["glider"]
    g = g[~g["deep_offset_flag"].astype(bool)]
    known = pd.read_parquet(DARK_TABLE, columns=["profile_id"])["profile_id"]
    print(f"OLCI glider rows not in the dark table, left out: {int((~g.profile_id.isin(known)).sum())} of {len(g)}")
    g = g[g["profile_id"].isin(known)]
    g = run.subtract_glider_dark(g, chl, "half", DARK_TABLE)
    g = g.assign(platform="glider", instrument="glider-" + g["dataset_id"].astype(str), ptype=g["platform_type"].astype(str))
    keep = ["profile_id", "time", "lat", "lon", "platform", "instrument", "ptype"] + chl + BANDS
    o = pd.concat([x[keep] for x in (a, o, g)], ignore_index=True)
    o = o[o[BANDS].notna().all(axis=1)]
    o["type"] = o["platform"].map(run.PLATFORM_CODE).astype(int)
    o["bias_group"] = o["platform"]
    sp = (o["platform"] == "glider") & o["ptype"].str.contains("Spray", na=False)
    o.loc[sp, "type"] = SPRAY_CODE
    o.loc[sp, "bias_group"] = "glider_spray"
    deep = [c for c in chl if 100 <= 0.5 * sum(map(int, c.split("_")[1:])) <= 200]
    o = o[~run.flag_deep_biofouling(o, deep) & ~run.qc_exclude(o)]
    return o.reset_index(drop=True)


def build(cache: Path):
    d, feats, chl = run.load(cache, run.PLATFORMS_V2, glider_dark=True, glider_below_dl="half",
                             glider_dark_table=DARK_TABLE, spray_split=True)
    o = load_olci(cache, chl)
    rrs = [c for c in feats if c.startswith("pace_Rrs_")]
    keep = ["profile_id", "platform", "instrument", "bias_group", "type", "time", "lat", "lon"] + chl
    u = pd.concat([d[keep + ["pixel"]], o.loc[~o["profile_id"].isin(d["profile_id"]), keep]], ignore_index=True)
    u = u.merge(o[["profile_id"] + BANDS], on="profile_id", how="left")
    u = u.merge(d[["profile_id"] + rrs], on="profile_id", how="left")
    u["has_pace"] = u["profile_id"].isin(d["profile_id"])
    u["has_olci"] = u[BANDS].notna().all(axis=1)
    # OLCI-only rows have no PACE pixel; a rounded position stands in (metadata only).
    u["pixel"] = u["pixel"].fillna("site-" + u["lat"].round(2).astype(str) + "_" + u["lon"].round(2).astype(str))
    u["solar_hour"] = run.solar_hour(u["time"], u["lon"])
    u["days"] = (pd.to_datetime(u["time"], utc=True) - pd.Timestamp("2024-01-01", tz="UTC")).dt.total_seconds() / 86400
    u["lon180"] = ((u["lon"].astype(float) + 180) % 360) - 180

    wl = np.array([int(c.rsplit("_", 1)[1]) for c in rrs])
    pace11 = [rrs[int(np.argmin(np.abs(wl - b)))] for b in OLCI_BANDS]
    extra = ["solar_hour", "type"]
    sets = {
        "pace172": (rrs + extra, "both"), "pace11": (pace11 + extra, "both"), "olci11": (BANDS + extra, "both"),
        "pace172_all": (rrs + extra, "pace"), "olci11_all": (BANDS + extra, "olci"),
    }
    return u.reset_index(drop=True), sets, chl, pace11


def run_unit(u, sets, bins, rep, out_dir: Path, n_jobs):
    seed = 1000 + rep
    folds = run.folds_for(u, "spacetime", VARIANT, seed)
    overlap = (u["has_pace"] & u["has_olci"]).to_numpy()
    train_ok = {"both": overlap, "pace": u["has_pace"].to_numpy(), "olci": u["has_olci"].to_numpy()}
    grp = u["bias_group"].to_numpy()
    others = [k for k in pd.unique(grp) if k != "argo"]
    Xs = {m: u[f].to_numpy(dtype=float) for m, (f, _) in sets.items()}

    def one(m, f, b):
        X = Xs[m]
        X_argo = X.copy()
        X_argo[:, sets[m][0].index("type")] = 0
        y = u[b].to_numpy(dtype=float)
        ok = np.isfinite(y) & (y > 0)
        tr, te = (folds != f) & ok & train_ok[sets[m][1]], (folds == f) & ok & overlap
        if tr.sum() < 50 or te.sum() == 0:
            return None
        ly = np.log10(np.where(ok, y, np.nan))
        idx = np.flatnonzero(te)
        mod = HistGradientBoostingRegressor(random_state=seed, **run.BRT_KW).fit(X[tr], ly[tr])
        # argo_bias offset per platform group, as run_platform.group_bias.
        bias = np.zeros(len(idx))
        for k in others:
            trk = tr & (grp == k)
            if trk.any():
                bias[grp[idx] == k] = (ly[trk] - mod.predict(X_argo[trk])).mean()
        base = {"row": idx, "bin": b, "fold": f, "y": ly[idx].astype("float32")}
        return pd.concat([
            pd.DataFrame({**base, "design": m, "yhat": mod.predict(X[idx]).astype("float32")}),
            pd.DataFrame({**base, "design": m + "_ab", "yhat": (mod.predict(X_argo[idx]) + bias).astype("float32")}),
        ])

    tasks = [(m, f, b) for m in sets for f in range(run.N_FOLDS) for b in bins]
    parts = Parallel(n_jobs=n_jobs)(delayed(one)(*t) for t in tasks)
    p = pd.concat([x for x in parts if x is not None], ignore_index=True)
    meta = u[["profile_id", "platform", "instrument", "pixel"]].iloc[p["row"]].reset_index(drop=True)
    p = pd.concat([p, meta], axis=1).assign(dataset="all", variant=VARIANT, repeat=rep)
    for m, g in p.groupby("design"):
        f = out_dir / f"all__{m}__{VARIANT}__r{rep}.parquet"
        g.to_parquet(f.with_suffix(".part"))
        f.with_suffix(".part").rename(f)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=run.DEFAULT_OUT / "runs" / f"hyperspectral-all-{run.DATA_RELEASE}")
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--bins", type=int, default=None, help="first N bins only (testing)")
    ap.add_argument("--n-jobs", type=int, default=os.cpu_count())
    args = ap.parse_args()

    u, sets, chl, pace11 = build(run.DEFAULT_CACHE)
    print("PACE bands used for PACE-11:", pace11, flush=True)
    print(u.groupby("platform")[["has_pace", "has_olci"]].sum().assign(
        both=u.assign(b=u.has_pace & u.has_olci).groupby("platform")["b"].sum()).to_string(), flush=True)
    bins = chl if args.bins is None else chl[: args.bins]
    out = args.out / "preds"
    out.mkdir(parents=True, exist_ok=True)
    for r in range(args.repeats):
        if all((out / f"all__{m}{s}__{VARIANT}__r{r}.parquet").exists() for m in MODELS for s in ("", "_ab")):
            continue
        t0 = time.time()
        run_unit(u, sets, bins, r, out, args.n_jobs)
        print(f"r{r}: {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
