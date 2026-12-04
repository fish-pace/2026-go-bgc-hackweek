"""Skill by water-depth class x depth band x platform, held-out rows (#27).

Eli, 2026-12-02: a candidate key result and table for a poster redo - how do
the platforms compare in helping estimate CHLA-Z? Per cell: r^2 of log10
Chl a (pooled over repeats), mean bias (log10, predicted - observed), the
median observed Chl a (mg m-3) and the number of held-out bin values.

    python skill_by_depth_platform.py platform-glider-2026_11_26 [design]

Gliders are split by fluorometer (Eli, 2026-12-03): "glider Spray" (Seapoint)
and "glider ECO" (Slocum, Seaglider), since the two read at different levels
(#27). A compact poster table (r^2 by water depth and band, platforms as rows, cells n >= 500)
is printed and written to skill_by_depth_platform_poster.csv.

Reads runs/<run>/preds/both__<design>__1deg_30d__r*.parquet (default design
argo_bias) and the water-depth classes of the 2026_11_26 rows; writes
runs/<run>/skill_by_depth_platform.csv.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

import run

SHARED = Path.home() / "shared-public/chla-z"
DEPTH = SHARED / "bathymetry/water_depth_2026_11_26.parquet"
BANDS = [-1, 49, 99, 149, 200]
LABELS = ["0-50", "50-100", "100-150", "150-200"]


def cell(q: pd.DataFrame) -> pd.Series:
    return pd.Series({"n": len(q),
                      "r2": np.corrcoef(q.y, q.yhat)[0, 1] ** 2 if len(q) > 2 else np.nan,
                      "bias": (q.yhat - q.y).mean(),
                      "median_obs": 10 ** q.y.median()})


def main(run_name: str, design: str = "argo_bias") -> pd.DataFrame:
    run_dir = SHARED / "split-design/runs" / run_name
    fs = sorted((run_dir / "preds").glob(f"both__{design}__1deg_30d__r*.parquet"))
    if not fs:
        raise SystemExit(f"no predictions for {design} in {run_dir}")
    p = pd.concat(pd.read_parquet(f, columns=["profile_id", "platform", "bin", "y", "yhat"]) for f in fs)
    p = p.merge(pd.read_parquet(DEPTH, columns=["profile_id", "depth_class"]), on="profile_id")
    pt = pd.read_parquet(run.DEFAULT_CACHE / run.TABLES["glider"], columns=["profile_id", "platform_type"]).drop_duplicates("profile_id")
    spray = p.profile_id.map(pt.set_index("profile_id").platform_type).fillna("").str.startswith("Spray")
    p.loc[p.platform == "glider", "platform"] = np.where(spray[p.platform == "glider"], "glider Spray", "glider ECO")
    p["band"] = pd.cut(p["bin"].str.split("_").str[1].astype(int), BANDS, labels=LABELS)
    t = p.groupby(["depth_class", "band", "platform"], observed=True).apply(cell)
    t.to_csv(run_dir / "skill_by_depth_platform.csv")
    pd.set_option("display.width", 200)
    print(f"{run_name} ({design}, {len(fs)} repeats)")
    print(t.round(3).to_string())
    # Poster table: r^2, platforms as rows, water-depth class x band as
    # columns. Bands are not pooled further: pooling 100-150 with 150-200
    # inflates r^2 (two Chl levels; Argo open 0.53 vs 0.42 / 0.29 per band).
    w = t.copy()
    w = w[w.n >= 500]
    wide = w["r2"].unstack(["depth_class", "band"]).reindex(columns=pd.MultiIndex.from_product(
        [["open ocean", "slope", "shelf"], LABELS])).dropna(axis=1, how="all")
    wide = wide.reindex(["argo", "ooi", "glider ECO", "glider Spray"])
    wide.to_csv(run_dir / "skill_by_depth_platform_poster.csv")
    print("\nPoster table, r2 (cells with n >= 500):")
    print(wide.round(2).to_string())
    return t


if __name__ == "__main__":
    main(*sys.argv[1:])
