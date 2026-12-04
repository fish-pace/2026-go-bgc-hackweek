"""Platform as a model input: drop it, or predict as Argo and correct (Eli, 2026-11-24).

Until now every model had a `type` input (1 = OOI, 0 = Argo). A map has no
platform, and the OOI flag can stand in for "this is greener coastal water"
(OOI sites are greener), so skill that comes from it would not carry into a
product. Three variants, Argo + OOI data, same folds, same held-out rows:

  with_type   Rrs + solar hour + type (what the poster has used so far)
  no_type     Rrs + solar hour; the model never knows the platform
  argo_bias   trained like with_type, but every row is predicted as Argo
              (type = 0); OOI predictions then get a per-bin offset, the mean
              OOI residual (log10) of those as-Argo predictions on the fold's
              own training rows. This is how a product would be made (as Argo)
              and compared with OOI.

All OOI windows, unweighted (the window test showed weighting barely
matters). QC exclusion applied by run.load.

Poster v2 (#22) adds gliders: `type` is the platform code (run.PLATFORM_CODE)
and argo_bias gets one offset per non-Argo platform, each the mean as-Argo
residual of that platform's training rows in the fold. Column
`platform_bias` is the offset applied to the row (0 for Argo); in v1 it was
`ooi_bias`. With only Argo and OOI rows the results are v1's. Same BRT, space-time split
(1° x 30 d) and seeds as run.py, which it imports unchanged. Output: one
parquet per (variant, repeat), variant name in `design`, so metrics.py and
explore_skill_baseline.py work on it. Reruns skip finished units.
"""

import argparse
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.ensemble import HistGradientBoostingRegressor

import run

VARIANT = "1deg_30d"
MODELS = ["with_type", "no_type", "argo_bias"]


# Options for the #27 correction tests (2026-12-03), set by main():
#   skip_no_type  do not fit the no_type model (not used in the glider tests;
#                 halves the time). with_type and argo_bias are unchanged.
#   deploy_offset also write design "argo_bias_dep" (see below).
OPTS = {"skip_no_type": False, "deploy_offset": False}
DEP_MIN_ROWS = 10  # training rows of a deployment in a bin to give it its own offset


def models():
    m = ["with_type", "argo_bias"] if OPTS["skip_no_type"] else list(MODELS)
    return m + (["argo_bias_dep"] if OPTS["deploy_offset"] else [])


def run_unit(d, feats, bins, rep, out_dir: Path, n_jobs):
    seed = 1000 + rep
    folds = run.folds_for(d, "spacetime", VARIANT, seed)
    plat = d["platform"].to_numpy()
    # Offsets are per bias_group (= platform, unless run.load split Spray off).
    grp = d["bias_group"].to_numpy() if "bias_group" in d else plat
    others = [k for k in pd.unique(grp) if k != "argo"]
    inst = d["instrument"].to_numpy()
    X = d[feats].to_numpy(dtype=float)
    ti = feats.index("type")
    X_argo = X.copy()
    X_argo[:, ti] = 0
    X_no = np.delete(X, ti, axis=1)

    skip_no_type, deploy_offset = OPTS["skip_no_type"], OPTS["deploy_offset"]

    def group_bias(model, ly, tr, idx):
        bias = np.zeros(len(idx))
        for k in others:
            trk = tr & (grp == k)
            if trk.any():
                bias[grp[idx] == k] = (ly[trk] - model.predict(X_argo[trk])).mean()
        return bias

    def one(f, b):
        y = d[b].to_numpy(dtype=float)
        ok = np.isfinite(y) & (y > 0)
        tr, te = (folds != f) & ok, (folds == f) & ok
        if tr.sum() < 50 or te.sum() == 0:
            return None
        ly = np.log10(np.where(ok, y, np.nan))
        idx = np.flatnonzero(te)
        m = HistGradientBoostingRegressor(random_state=seed, **run.BRT_KW).fit(X[tr], ly[tr])
        p_with = m.predict(X[idx])
        p_argo = m.predict(X_argo[idx])
        bias = group_bias(m, ly, tr, idx)
        out = [("with_type", p_with, bias), ("argo_bias", p_argo + bias, bias)]
        if not skip_no_type:
            m0 = HistGradientBoostingRegressor(random_state=seed, **run.BRT_KW).fit(X_no[tr], ly[tr])
            out.append(("no_type", m0.predict(X_no[idx]), bias))
        if deploy_offset:
            # Per-deployment calibration in training (#27 option 3, 2026-12-03):
            # each glider deployment's mean as-Argo residual on its own training
            # rows in this bin is taken as its (log) gain, removed from its
            # training targets, and the model refit. Test rows of a deployment
            # with >= DEP_MIN_ROWS training rows get that deployment's offset
            # (recomputed from the refit); others get the platform offset. Like
            # Argo delayed-mode calibration of each float; the 1 deg x 30 d split
            # keeps most deployments in training at other times. In-sample
            # residuals shrink the offsets somewhat.
            gl = tr & (plat == "glider")
            res = pd.Series(ly[gl] - m.predict(X_argo[gl])).groupby(inst[gl])
            dep = res.mean()[res.size() >= DEP_MIN_ROWS]
            adj = np.zeros(len(ly))
            hit = gl & pd.Series(inst).isin(dep.index).to_numpy()
            adj[hit] = pd.Series(inst[hit]).map(dep).to_numpy()
            m2 = HistGradientBoostingRegressor(random_state=seed, **run.BRT_KW).fit(X[tr], (ly - adj)[tr])
            bias2 = group_bias(m2, ly - adj, tr, idx)
            r2 = pd.Series(ly[hit] - m2.predict(X_argo[hit])).groupby(inst[hit]).mean()
            ti_dep = pd.Series(inst[idx]).map(r2).to_numpy()
            use = np.isfinite(ti_dep) & (plat[idx] == "glider")
            bias2 = np.where(use, ti_dep, bias2)
            out.append(("argo_bias_dep", m2.predict(X_argo[idx]) + bias2, bias2))
        parts = []
        for name, yp, bs in out:
            parts.append(pd.DataFrame({"row": idx, "bin": b, "fold": f, "design": name,
                                       "y": ly[idx].astype("float32"), "yhat": yp.astype("float32"),
                                       "platform_bias": bs.astype("float32")}))
        return pd.concat(parts)

    tasks = [(f, b) for f in range(run.N_FOLDS) for b in bins]
    res = Parallel(n_jobs=n_jobs)(delayed(one)(f, b) for f, b in tasks)
    p = pd.concat([x for x in res if x is not None], ignore_index=True)
    meta = d[["profile_id", "platform", "instrument", "pixel"]].iloc[p["row"]].reset_index(drop=True)
    p = pd.concat([p, meta], axis=1).assign(dataset="both", variant=VARIANT, repeat=rep)
    p["group"] = run.groups_for(d, "spacetime", VARIANT)[p["row"]]
    for m, g in p.groupby("design"):
        f = out_dir / f"both__{m}__{VARIANT}__r{rep}.parquet"
        g.to_parquet(f.with_suffix(".part"))
        f.with_suffix(".part").rename(f)


# Glider QC rules tested on #27 (Eli, 2026-11-26). The deep offset
# (`dark_offset`, fluorometer reading below 300 m) is large mostly on Spray
# gliders; deployments that never reach 300 m have no value and are kept.
LARGE_OFFSET = 0.1  # deployment median dark_offset, fluorometer units


def drop_gliders(d, rule):
    g = run.fetch(run.DEFAULT_CACHE, ["glider"])["glider"]
    dep = g.groupby("dataset_id").agg(dark=("dark_offset", "median"), ptype=("platform_type", "first"))
    if rule == "large-offset":
        bad = dep.index[dep["dark"] > LARGE_OFFSET]
    elif rule == "no-spray":
        bad = dep.index[dep["ptype"].str.contains("Spray", na=False)]
    else:
        raise ValueError(rule)
    out = d["instrument"].isin("glider-" + bad.astype(str))
    print(f"glider rule {rule}: {len(bad)} deployments, {out.sum()} rows dropped; "
          f"{(~out & (d.platform == 'glider')).sum()} glider rows left")
    return d.loc[~out].reset_index(drop=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--platforms", nargs="+", default=list(run.PLATFORMS_V2),
                    help="v1 (poster v1, runs/platform): argo ooi")
    ap.add_argument("--out", type=Path, default=run.DEFAULT_OUT / "runs" / "platform-glider")
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--n-jobs", type=int, default=os.cpu_count())
    ap.add_argument("--glider-rule", choices=["large-offset", "no-spray"], default=None,
                    help="drop glider deployments (#27): median deep offset > LARGE_OFFSET, or Spray gliders")
    ap.add_argument("--glider-dark", action="store_true",
                    help="subtract the argo_7d glider dark (run.subtract_glider_dark; #27, 2026-12-02)")
    ap.add_argument("--glider-below-dl", choices=["drop", "half"], default=None,
                    help="with --glider-dark: glider bins below 3x deep noise dropped, or set to DL/2")
    ap.add_argument("--add-chl", action="store_true",
                    help="add log10 PACE chlor_a as an input next to the Rrs bands (Eli, 2026-12-02)")
    ap.add_argument("--glider-dark-table", type=Path, default=None,
                    help="with --glider-dark: dark (and gain) table instead of argo_7d")
    ap.add_argument("--keep-deep-offset", action="store_true",
                    help="with --glider-dark: keep deep_offset_flag deployments that have a dark (#27, 2026-12-03)")
    ap.add_argument("--spray-split", action="store_true", help="Spray gliders get their own type code and offset")
    ap.add_argument("--night-gliders", action="store_true",
                    help="keep only night glider rows (solar hour outside 6-18), train and test")
    ap.add_argument("--deploy-offset", action="store_true", help="add design argo_bias_dep (per-deployment offset)")
    ap.add_argument("--skip-no-type", action="store_true", help="do not fit the no_type model")
    ap.add_argument("--bins", type=int, default=None, help="first N bins only (testing)")
    args = ap.parse_args()
    d, feats, chl = run.load(run.DEFAULT_CACHE, args.platforms, glider_dark=args.glider_dark,
                            glider_below_dl=args.glider_below_dl,
                            glider_dark_table=args.glider_dark_table, spray_split=args.spray_split,
                            keep_deep_offset=args.keep_deep_offset)
    OPTS["skip_no_type"], OPTS["deploy_offset"] = args.skip_no_type, args.deploy_offset
    if args.night_gliders:
        # Published glider calibrations use night profiles only (Mayot et al.
        # 2017: 22-02 h), because daytime quenching lowers surface fluorescence;
        # Argo CHLA_ADJUSTED is quenching-corrected (Xing 2012), gliders are not.
        # Daytime glider bins are set missing rather than dropping the rows, so
        # the space-time folds (built from all rows) match the other runs.
        day = (d["platform"] == "glider") & (d["solar_hour"] >= 6) & (d["solar_hour"] < 18)
        d.loc[day, chl] = np.nan
        print(f"night gliders: {int(day.sum())} daytime glider rows of {int((d.platform == 'glider').sum())} set missing")
    if args.add_chl:
        # Surface Chl a was the classic predictor of the profile (Morel & Berthon
        # 1989, Uitz 2006, SOCA2016). It is a band-ratio function of Rrs, but
        # trees approximate ratios poorly, so it may add skill. Rows keep NaN
        # where chlor_a is flagged; HistGradientBoosting handles that.
        d["log_chlor_a"] = np.log10(d["pace_chlor_a"].where(d["pace_chlor_a"] > 0))
        feats = feats + ["log_chlor_a"]
        print(f"log_chlor_a added; missing on {d['log_chlor_a'].isna().sum()} of {len(d)} rows")
    if args.glider_rule:
        d = drop_gliders(d, args.glider_rule)
    bins = chl[: args.bins] if args.bins else chl
    out = args.out / "preds"
    out.mkdir(parents=True, exist_ok=True)
    for r in range(args.repeats):
        if all((out / f"both__{m}__{VARIANT}__r{r}.parquet").exists() for m in models()):
            continue
        t = time.time()
        run_unit(d, feats, bins, r, out, args.n_jobs)
        print(f"both r{r}: {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    main()
