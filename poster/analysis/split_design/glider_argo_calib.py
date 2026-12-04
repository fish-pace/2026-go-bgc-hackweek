"""Offset and gain of each glider deployment against an Argo-only model (#27 option 2).

Eli, 2026-12-03 (overnight list, after PR #30's research note
claude/notes/glider-chl-deep-offset.md): fit offset and gain together, with a
free intercept, against a reference that is not PACE. The note's reference
choices are bottles (CalCOFI) or Argo; this uses Argo through a model, so
every deployment can be calibrated, not only those near bottle stations.

1. Train one BRT per 10 m bin on Argo rows only (Rrs + solar hour, log10
   Chl a; same hyperparameters as run.py). Glider rows are never in its
   training, so their targets do not leak.
2. Predict every glider row as Argo would read it.
3. Per deep-diving deployment (one with an argo_all dark), night rows only
   (solar hour outside 6-18; Argo is quenching-corrected, gliders are not),
   every bin: robust (Huber) fit of
       CHLA_FLUOR = a + b x (Argo-model Chl a x chla_ratio)
   so a is the in-water zero in fluorometer units and b the gain relative to
   Argo, after Sauzède. This is the Mayot et al. (2017) intercept test with
   the Argo model in place of HPLC: if a ~ the deep dark, the deep floor is
   the true zero (PR #30 explanation A); if a < dark, the deep floor
   overstates it (explanations B/D).
4. Calibration table for run.load(glider_dark_table=...): dark = argo_7d +
   (a - the deployment's median argo_7d), i.e. the fitted level with the
   drift of argo_7d kept; gain = b. Deployments without a fit keep argo_7d
   and gain 1; shelf gliders (no deep dark) are left uncorrected, as Eli
   decided on 2026-12-02.

Caveats: the Argo model is weakest in coastal water, so b absorbs some model
bias there; using model predictions as the reference ties glider calibration
to Argo plus Rrs. Two parameters per deployment over hundreds of profiles.

Writes glider_dark/argo_calib_deployments.csv and
glider_dark/glider_calib_argo_model.parquet.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import HuberRegressor

import run

OUT = run.DEFAULT_OUT / "glider_dark"
MIN_ROWS = 30   # night windows per deployment
B_RANGE = (0.2, 5.0)  # gains outside this are treated as failed fits


def main():
    d, feats, chl = run.load(run.DEFAULT_CACHE, run.PLATFORMS_V2)
    feats = [f for f in feats if f != "type"]
    g = d[d.platform == "glider"].copy()
    rel = pd.read_parquet(run.DEFAULT_CACHE / run.TABLES["glider"],
                          columns=["profile_id", "dataset_id", "chla_ratio", "platform_type"]
                          + [c.replace("CHLA_", "CHLA_FLUOR_") for c in chl])
    g = g[["profile_id"] + feats + (["solar_hour"] if "solar_hour" not in feats else [])].merge(rel, on="profile_id")
    a = d[d.platform == "argo"]

    pred = {}
    for b in chl:
        y = a[b].to_numpy(float)
        ok = np.isfinite(y) & (y > 0)
        m = HistGradientBoostingRegressor(random_state=0, **run.BRT_KW).fit(a.loc[ok, feats], np.log10(y[ok]))
        pred[b] = 10 ** m.predict(g[feats])
    print(f"Argo-only models fitted on {len(a)} Argo rows; predicting {len(g)} glider rows")

    dd = pd.read_csv(OUT / "deployment_darks.csv", index_col=0)
    dk = pd.read_parquet(OUT / "glider_dark_argo_7d.parquet").set_index("profile_id")
    g["argo_7d"] = g.profile_id.map(dk["glider_dark"])
    night = (g.solar_hour < 6) | (g.solar_hour >= 18)
    rows = []
    for dep, q in g[night].groupby("dataset_id"):
        if dep not in dd.index or not np.isfinite(dd.loc[dep, "argo_all"]) or len(q) < MIN_ROWS:
            continue
        x = np.concatenate([pred[b][g.index.get_indexer(q.index)] * q.chla_ratio.to_numpy() for b in chl])
        yv = np.concatenate([q[b.replace("CHLA_", "CHLA_FLUOR_")].to_numpy(float) for b in chl])
        ok = np.isfinite(x) & np.isfinite(yv)
        if ok.sum() < 100:
            continue
        h = HuberRegressor(max_iter=500).fit(x[ok, None], yv[ok])
        rows.append({"dataset_id": dep, "n_windows": len(q), "n_bins": int(ok.sum()),
                     "a": h.intercept_, "b": h.coef_[0], "argo_all": dd.loc[dep, "argo_all"],
                     "argo_7d_med": q.argo_7d.median(), "platform_type": q.platform_type.iloc[0]})
    t = pd.DataFrame(rows).set_index("dataset_id")
    t["fit_ok"] = t.b.between(*B_RANGE) & np.isfinite(t.a)
    t.to_csv(OUT / "argo_calib_deployments.csv")

    pd.set_option("display.width", 200)
    print(f"\n{len(t)} deep-diving deployments fitted, {int(t.fit_ok.sum())} within b {B_RANGE}")
    s = t[t.fit_ok].assign(a_minus_dark=lambda x: x.a - x.argo_all)
    print(s.groupby("platform_type")[["a", "argo_all", "a_minus_dark", "b"]].median().round(3)
          .assign(n=s.groupby("platform_type").size()))
    print("\nIQR of a - argo_all:", s.a_minus_dark.quantile([.25, .75]).round(3).tolist(),
          "| IQR of b:", s.b.quantile([.25, .75]).round(2).tolist())

    # Calibration table over every glider window with a dark.
    full = pd.read_parquet(OUT / "glider_dark_argo_7d.parquet")
    full = full.merge(rel[["profile_id", "dataset_id"]], on="profile_id", how="left")
    ok_t = t[t.fit_ok]
    shift = full.dataset_id.map(ok_t.a - ok_t.argo_7d_med)
    full["glider_gain"] = full.dataset_id.map(ok_t.b)
    full["glider_dark"] = np.where(shift.notna(), full.glider_dark + shift, full.glider_dark)
    full["calib_source"] = np.where(shift.notna(), "argo_model", full.dark_source)
    full[["profile_id", "glider_dark", "glider_gain", "calib_source"]].to_parquet(OUT / "glider_calib_argo_model.parquet")
    print(full.calib_source.value_counts().to_string())


if __name__ == "__main__":
    sys.exit(main())
