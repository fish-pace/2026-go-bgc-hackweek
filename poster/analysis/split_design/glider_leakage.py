"""Is leakage an issue for gliders, as for OOI? (Eli, 2026-12-03, #27)

Paper note section 1 measured leakage for Argo (none) and OOI (most of the
random-split skill) but never for gliders. Gliders give several 3 h windows a
day along a slow track, often inside one PACE 4 km pixel, so near-copies could
land on both sides of a random split, as for OOI. Glider-only models with the
final glider processing (dark, DL half, Spray without the Sauzede ratio; the
platform input separates Spray and ECO), r2 of log10 Chl a on held-out rows:

  row        random 80/20 rows (what leaks)
  spacetime  1 deg x 30 d blocks, 5 folds (the poster's split)
  instrument whole deployments held out, 5 folds
  region     10 deg boxes held out, all time (a new region)

    CHLAZ_DATA_RELEASE=2026_11_26 python glider_leakage.py
"""

import numpy as np
import pandas as pd

import run

BINS = ["CHLA_0_10", "CHLA_20_30", "CHLA_50_60", "CHLA_100_110"]
DESIGNS = [("row", "1deg_30d"), ("spacetime", "1deg_30d"), ("instrument", "1deg_30d"), ("region", "10deg")]
REPEATS = 1  # Argo/OOI repeat-to-repeat SD was <= 0.01; one is enough to see leakage


def main():
    d, feats, chl = run.load(run.DEFAULT_CACHE, run.PLATFORMS_V2, glider_dark=True, glider_below_dl="half",
                             glider_dark_table=run.DEFAULT_OUT / "glider_dark" / "glider_dark_spray_noratio.parquet",
                             spray_split=True)
    g = d[d.platform == "glider"].reset_index(drop=True)
    X = g[feats].to_numpy(float)
    rows = []
    for design, variant in DESIGNS:
        for rep in range(REPEATS):
            seed = 1000 + rep
            folds = run.folds_for(g, design, variant, seed)
            for b in BINS:
                y = g[b].to_numpy(float)
                ys, ps = [], []
                for f in ([0] if design == "row" else range(run.N_FOLDS)):
                    r = run.fit_predict(X, y, folds != f, folds == f, seed)
                    if r is not None:
                        ys.append(r[1]); ps.append(r[2])
                yy, pp = np.concatenate(ys), np.concatenate(ps)
                rows.append({"split": design, "rep": rep, "bin": b,
                             "r2": 1 - ((pp - yy) ** 2).sum() / ((yy - yy.mean()) ** 2).sum()})
            print(design, rep, flush=True)
    t = pd.DataFrame(rows).groupby(["split", "bin"]).r2.mean().unstack("bin")[BINS]
    t.to_csv(run.DEFAULT_OUT / "glider_dark" / "glider_leakage.csv")
    print(t.round(2).to_string())


if __name__ == "__main__":
    main()
