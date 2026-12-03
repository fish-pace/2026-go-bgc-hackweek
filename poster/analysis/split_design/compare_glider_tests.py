"""Compare the glider correction tests of #27 (2026-12-02/03) on held-out skill.

Every test is a run_platform.py run on release 2026_11_26 with the same
space-time folds and seeds (repeats 0-1), so the same rows are held out.
Per test: r^2 of log10 Chl a pooled over all depths per water-depth class
(all rows; Argo + OOI rows; glider rows; glider rows < 100 m) and r^2 by
depth band x platform. Glider rows can be restricted to night windows
(profile_id window T18/T21/T00/T03, local solar time) so the night-only
test is compared on the same glider rows.

    python compare_glider_tests.py            # every test in TESTS that exists
Writes glider_dark/glider_tests_summary.csv and prints markdown-ready tables.
"""

from pathlib import Path

import numpy as np
import pandas as pd

import run

SHARED = Path.home() / "shared-public/chla-z"
RUNS = SHARED / "split-design/runs"
DEPTH = SHARED / "bathymetry/water_depth_2026_11_26.parquet"
OUT = SHARED / "split-design/glider_dark"
REPEATS = (0, 1)
BANDS = [-1, 49, 99, 149, 200]
LABELS = ["0-50", "50-100", "100-150", "150-200"]
ORDER = ["open ocean", "slope", "shelf"]
NIGHT_WIN = ("T18", "T21", "T00", "T03")

# name: (run, design)
TESTS = {
    "uncorrected": ("platform-glider-2026_11_26", "argo_bias"),
    "dark only (argo_7d)": ("platform-glider-2026_11_26-dark", "argo_bias"),
    "dark + DL drop": ("platform-glider-2026_11_26-dark-dl-drop", "argo_bias"),
    "dark + DL half": ("platform-glider-2026_11_26-dark-dl-half", "argo_bias"),
    "1 Spray own offset": ("glider-test-spray-split", "argo_bias"),
    "2 Argo-model calib": ("glider-test-argo-calib", "argo_bias"),
    "4 night gliders": ("glider-test-night", "argo_bias"),
    "3 base (same run)": ("glider-test-deploy-offset", "argo_bias"),
    "3 deployment offset": ("glider-test-deploy-offset", "argo_bias_dep"),
    "5 Spray no Sauzede ratio": ("glider-test-spray-noratio", "argo_bias"),
}


# Spray (Seapoint) vs ECO (Slocum, Seaglider). Test 1 showed that pooled glider
# r^2 rises when the model separates the two types' levels while r^2 within
# each type is unchanged, so every test is also scored within type (r^2, bias
# = mean(yhat - y), RMSE).
_pt = pd.read_parquet(run.DEFAULT_CACHE / run.TABLES["glider"], columns=["profile_id", "platform_type"])
SENSOR = pd.Series(np.where(_pt.platform_type.str.startswith("Spray"), "Spray", "ECO"), index=_pt.profile_id)


def rmse(q):
    return float(np.sqrt(np.mean((q.yhat - q.y) ** 2))) if len(q) else np.nan


def r2(q):
    return np.corrcoef(q.y, q.yhat)[0, 1] ** 2 if len(q) > 2 else np.nan


def load(run_name, design):
    fs = [RUNS / run_name / "preds" / f"both__{design}__1deg_30d__r{r}.parquet" for r in REPEATS]
    if not all(f.exists() for f in fs):
        return None
    p = pd.concat(pd.read_parquet(f, columns=["profile_id", "platform", "bin", "y", "yhat"]) for f in fs)
    p = p.merge(pd.read_parquet(DEPTH, columns=["profile_id", "depth_class"]), on="profile_id")
    p["top"] = p["bin"].str.split("_").str[1].astype(int)
    p["band"] = pd.cut(p["top"], BANDS, labels=LABELS)
    p["night"] = p["profile_id"].str[-3:].isin(NIGHT_WIN)
    p["sensor"] = p.profile_id.map(SENSOR).fillna("")
    return p


def summarize(p, night_only_gliders=False):
    if night_only_gliders:
        p = p[(p.platform != "glider") | p.night]
    rows = {}
    for dc in ORDER:
        q = p[p.depth_class == dc]
        gq = q[q.platform == "glider"]
        rows[(dc, "all")] = r2(q)
        rows[(dc, "argo+ooi")] = r2(q[q.platform != "glider"])
        rows[(dc, "glider")] = r2(gq)
        rows[(dc, "glider <100m")] = r2(gq[gq.top < 100])
        for pl in ["argo", "glider", "ooi"]:
            for band in LABELS:
                rows[(dc, f"{pl} {band}")] = r2(q[(q.platform == pl) & (q.band == band)])
        rows[(dc, "n glider bins")] = len(gq)
        for sn in ["Spray", "ECO"]:
            for band in LABELS:
                sq = gq[(gq.sensor == sn) & (gq.band == band)]
                rows[(dc, f"{sn} {band} r2")] = r2(sq)
                rows[(dc, f"{sn} {band} bias")] = (sq.yhat - sq.y).mean()
                rows[(dc, f"{sn} {band} rmse")] = rmse(sq)
    return pd.Series(rows)


def main():
    pd.set_option("display.width", 250)
    out = {}
    for name, (run_name, design) in TESTS.items():
        p = load(run_name, design)
        if p is None:
            print(f"skip {name}: {run_name}/{design} not finished")
            continue
        out[name] = summarize(p)
        out[name + " [night gliders]"] = summarize(p, night_only_gliders=True)
        del p
    t = pd.DataFrame(out)
    t.to_csv(OUT / "glider_tests_summary.csv")
    main_cols = [c for c in t.columns if not c.endswith("[night gliders]")]
    print("== pooled r2 (repeats 0-1) ==")
    print(t.loc[(slice(None), ["all", "argo+ooi", "glider", "glider <100m", "n glider bins"]), main_cols].round(3).to_string())
    print("\n== r2 by depth band and platform ==")
    keep = [k for k in t.index if any(k[1].startswith(x) for x in ("argo 1", "argo 5", "glider 0", "glider 5", "glider 1", "argo 0"))]
    print(t.loc[keep, main_cols].round(2).to_string())
    print("\n== glider by sensor type (r2, bias, rmse) ==")
    keep = [k for k in t.index if k[1].startswith(("Spray", "ECO"))]
    print(t.loc[keep, main_cols].round(2).to_string())
    print("\n== night glider rows only (compare test 4 here) ==")
    nc = [c for c in t.columns if c.endswith("[night gliders]")]
    print(t.loc[(slice(None), ["glider", "glider <100m", "argo+ooi"]), nc].round(3).to_string())


if __name__ == "__main__":
    main()
