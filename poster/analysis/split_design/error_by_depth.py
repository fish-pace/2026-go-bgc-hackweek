"""Error metrics at depth for block 2 (Eli, 2026-12-03: r2 alone does not show
how large the errors are). Held-out predictions of the poster v2 final run.

Per water-depth class x depth band (and per 10 m bin in the CSV), pooled over
repeats; o = observed, p = predicted Chl a (mg m-3), logs base 10 unless noted:

  r2          squared correlation of log10 values (as block 2's table)
  MAE, RMSE   linear, mg m-3 (dominated by the high-Chl rows)
  MAE_log, RMSE_log, bias_log   on log10
  factor      10^MAE_log: typical multiplicative error ("off by a factor of")
  MdSA        median symmetric accuracy, % = 100 (exp(median|ln(p/o)|) - 1)
              (Morley et al. 2018; used for ocean-colour validation, Seegers et al. 2018)
  SSPB        symmetric signed percentage bias, % = 100 sign(m)(exp(|m|) - 1),
              m = median ln(p/o); + means over-prediction
  MAPD        median |p - o| / o, % (as block 2's table)
  within2     share of values within a factor of 2 of the observation
  median_obs  median observed Chl a, for scale of the linear errors

Usage: python error_by_depth.py [run name] [design]
Writes runs/<run>/error_by_depth.csv (bands) and error_by_depth_bins.csv (10 m bins).
"""

import sys

import numpy as np
import pandas as pd

import run

DEPTH = run.DEFAULT_OUT.parent / "bathymetry" / "water_depth_2026_11_26.parquet"
BANDS = [-1, 49, 99, 200]
LABELS = ["0-50", "50-100", "100-200"]
CLASSES = ["open ocean", "slope", "shelf"]


def metrics(q: pd.DataFrame) -> pd.Series:
    y, x = q["y"].to_numpy(float), q["yhat"].to_numpy(float)
    o, p = 10 ** y, 10 ** x
    e, le = p - o, x - y
    ln = le * np.log(10)
    m = np.median(ln)
    return pd.Series({
        "n": len(q),
        "r2": np.corrcoef(x, y)[0, 1] ** 2 if len(q) > 2 else np.nan,
        "MAE": np.abs(e).mean(), "RMSE": np.sqrt((e ** 2).mean()),
        "MAE_log": np.abs(le).mean(), "RMSE_log": np.sqrt((le ** 2).mean()), "bias_log": le.mean(),
        "factor": 10 ** np.abs(le).mean(),
        "MdSA": 100 * (np.exp(np.median(np.abs(ln))) - 1),
        "SSPB": 100 * np.sign(m) * (np.exp(abs(m)) - 1),
        "MAPD": 100 * np.median(np.abs(e) / o),
        "within2": (np.abs(le) <= np.log10(2)).mean(),
        "median_obs": np.median(o),
    })


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "platform-glider-2026_11_26-final"
    design = sys.argv[2] if len(sys.argv) > 2 else "argo_bias"
    rdir = run.DEFAULT_OUT / "runs" / name
    cols = ["repeat", "bin", "y", "yhat", "profile_id", "platform"]
    p = pd.concat(pd.read_parquet(f, columns=cols) for f in sorted((rdir / "preds").glob(f"both__{design}__*.parquet")))
    p = p.merge(pd.read_parquet(DEPTH, columns=["profile_id", "depth_class"]), on="profile_id")
    p["top"] = p["bin"].str.split("_").str[1].astype(int)
    p["band"] = pd.cut(p["top"], BANDS, labels=LABELS)

    t = p.groupby(["depth_class", "band"], observed=True).apply(metrics, include_groups=False)
    t = t.reindex(CLASSES, level=0)
    t.to_csv(rdir / "error_by_depth.csv")
    b = p.groupby(["depth_class", "top"]).apply(metrics, include_groups=False)
    b.to_csv(rdir / "error_by_depth_bins.csv")

    pd.set_option("display.width", 200)
    fmt = {"n": "{:.0f}", "r2": "{:.2f}", "MAE": "{:.2f}", "RMSE": "{:.2f}", "MAE_log": "{:.2f}",
           "RMSE_log": "{:.2f}", "bias_log": "{:+.2f}", "factor": "{:.2f}", "MdSA": "{:.0f}",
           "SSPB": "{:+.0f}", "MAPD": "{:.0f}", "within2": "{:.0%}", "median_obs": "{:.2f}"}
    print(f"{name}, design {design}, repeats {sorted(p['repeat'].unique())}; pooled over repeats\n")
    print(t.apply(lambda c: c.map(fmt[c.name].format)).to_string())


if __name__ == "__main__":
    main()
