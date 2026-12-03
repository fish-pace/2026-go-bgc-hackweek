"""Compare ways to estimate and subtract the glider dark offset (#27).

Eli, 2026-12-02: correct the offset rather than cut glider bins below
100 m; stay close to Argo's method (easiest to explain); use the whole
glider track, not one dive or climb; try a few estimates.

Argo (QC manual v3.1, doi:10.13155/35385): DARK' = median of the profile
minima (running median, > 5 dbar) of the first 5 profiles deeper than 950
dbar, subtracted at all depths before the scale and Sauzède steps. Here
every estimate is in fluorometer units and is applied as the release says
it should be: CHLA = (CHLA_FLUOR - dark) / chla_ratio.

Estimates (per glider profile summaries from glider_dark_profiles.py):
  release     the release's dark_offset: 3-day running median of samples
              below 300 m (not subtracted in the release)
  argo5       Argo literally: median profile minimum of the first 5
              profiles reaching >= 950 m; one value per deployment
  argo_all    the same minimum, median over every profile reaching >= 300 m
              over the whole track; one value per deployment
  argo_7d     the whole-track minima as a centred 7-day running median,
              so drift within a deployment is followed
  min200_all  median profile minimum within 0-200 m, every profile: the
              only Argo-like value a shallow (shelf) glider can give. It
              includes any real Chl a at the minimum, so it is an upper
              bound on the dark; deep gliders show how much
  envelope    5th percentile of the whole-track minima: the darkest the
              sensor reads anywhere, the smallest correction

Checks, all against Argo (which is dark-corrected by its own QC):
  deep    median CHLA at 150-200 m by region, glider vs Argo
  surface night (solar hour outside 6-18) median of PACE chlor_a / in situ
          0-10 m, by region and by PACE chlor_a class; an additive error
          shows as a ratio that grows as the water gets clearer
  neg     share of corrected bins below 0 and below -0.02
"""

from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path.home() / "fish-pace-datasets" / "src"))
import chla_z_glider as cg  # noqa: E402
import run  # noqa: E402

SHARED = Path.home() / "shared-public/chla-z"
PROF = SHARED / "split-design/glider_dark/profiles"
OUT = SHARED / "split-design/glider_dark"
REL = SHARED / "fish-pace-datasets/2026_11_26"
METHODS = ["none", "release", "argo5", "argo_all", "argo_7d", "min200_all", "envelope"]
NIGHT = lambda h: (h < 6) | (h >= 18)  # noqa: E731
CHL_BINS = [0, 0.1, 0.2, 0.5, 1, 2, 100]


def profiles() -> pd.DataFrame:
    p = pd.concat([pd.read_parquet(f) for f in sorted(PROF.glob("*.parquet"))], ignore_index=True)
    p["t"] = pd.to_datetime(p["t"], utc=True)
    return p


def deployment_darks(p: pd.DataFrame) -> pd.DataFrame:
    deep = p[p.max_depth >= 300]
    first5 = (p[p.max_depth >= 950].sort_values("t").groupby("dataset_id").head(5)
              .groupby("dataset_id").min_rm.median())
    return pd.DataFrame({
        "argo5": first5,
        "argo_all": deep.groupby("dataset_id").min_rm.median(),
        "min200_all": p.groupby("dataset_id").min_rm_200.median(),
        "envelope": deep.groupby("dataset_id").min_rm.quantile(0.05),
        "deep_med": deep.groupby("dataset_id").deep_med.median(),
        "z_min": deep.groupby("dataset_id").z_min_rm.median(),
        "n_deep_prof": deep.groupby("dataset_id").size(),
    })


def rolling_dark(p: pd.DataFrame) -> pd.DataFrame:
    """argo_7d at every deep profile (centred 7-day median of the minima)."""
    out = []
    for i, g in p[p.max_depth >= 300].sort_values("t").groupby("dataset_id"):
        r = g.rolling("7D", on="t", center=True, min_periods=3).min_rm.median()
        out.append(pd.DataFrame({"dataset_id": i, "t": g.t.to_numpy(), "argo_7d": r.to_numpy()}))
    return pd.concat(out, ignore_index=True).dropna()


def window_table(p: pd.DataFrame) -> pd.DataFrame:
    g = pd.read_parquet(REL / run.TABLES["glider"])
    # deep_offset_flag rows are kept: the flag marks a large offset, which is
    # what a correction is supposed to fix.
    g["time"] = pd.to_datetime(g["time"], utc=True)
    dd = deployment_darks(p)
    for m in ["argo5", "argo_all", "min200_all", "envelope"]:
        g[m] = g.dataset_id.map(dd[m])
    g["release"] = g["dark_offset"]
    r = rolling_dark(p).sort_values("t")
    r["t"] = r["t"].astype("datetime64[ns, UTC]")
    g["time"] = g["time"].astype("datetime64[ns, UTC]")
    g = g.sort_values("time")
    g = pd.merge_asof(g, r, left_on="time", right_on="t", by="dataset_id",
                      direction="nearest", tolerance=pd.Timedelta(days=3)).drop(columns="t")
    g["none"] = 0.0
    return g.reset_index(drop=True), dd


def corrected(g: pd.DataFrame, m: str, cols: list[str]) -> pd.DataFrame:
    fl = g[[c.replace("CHLA_", "CHLA_FLUOR_") for c in cols]].to_numpy(float)
    v = (fl - g[m].to_numpy(float)[:, None]) / g["chla_ratio"].to_numpy(float)[:, None]
    return pd.DataFrame(v, columns=cols, index=g.index)


def main():
    pd.set_option("display.width", 220)
    p = profiles()
    g, dd = window_table(p)
    dd = dd.join(g.groupby("dataset_id")[["platform_type", "region"]].first())
    dd.to_csv(OUT / "deployment_darks.csv")

    print("== Deployment dark estimates (fluorometer units), deployments reaching 300 m ==")
    print(dd.dropna(subset=["argo_all"]).groupby("platform_type")[
        ["argo5", "argo_all", "envelope", "min200_all", "deep_med", "z_min"]].median().round(3)
        .assign(n=dd.dropna(subset=["argo_all"]).groupby("platform_type").size()))
    deep_d = dd.dropna(subset=["argo_all"])
    print(f"\nmin200_all - argo_all (real Chl at the 0-200 m minimum), deep gliders: "
          f"median {(deep_d.min200_all - deep_d.argo_all).median():.3f}, "
          f"IQR {(deep_d.min200_all - deep_d.argo_all).quantile([.25, .75]).round(3).tolist()}")
    print(f"deployments with any value: argo5 {dd.argo5.notna().sum()}, argo_all {dd.argo_all.notna().sum()}, "
          f"min200_all {dd.min200_all.notna().sum()} of {len(dd)}")

    # Argo comparison rows, labelled with the glider regions.
    a = pd.read_parquet(REL / run.TABLES["argo"])
    a["region"] = [cg.region_of(la, lo) for la, lo in zip(a.LATITUDE, a.LONGITUDE)]
    a["solar_hour"] = run.solar_hour(a.TIME, a.LONGITUDE)
    regions = g.region.value_counts()
    regions = regions[regions > 500].index

    deep_cols = [f"CHLA_{z}_{z + 10}" for z in range(150, 200, 10)]
    mid_cols = [f"CHLA_{z}_{z + 10}" for z in range(100, 150, 10)]
    rows, surf, neg = [], [], []
    has_all = g[["release", "argo_all"]].notna().all(axis=1)  # deep-diving rows only
    night = NIGHT(g.solar_hour) & g.pace_chlor_a.notna()
    chl_cls = pd.cut(g.pace_chlor_a, CHL_BINS).astype(str)
    deep_m = ["none", "release", "argo_all", "argo_7d", "min200_all", "envelope"]
    row_sets = {
        "deep-diving": g[deep_m].notna().all(axis=1),
        "argo5 rows": g[deep_m + ["argo5"]].notna().all(axis=1),
        "shallow": g["argo_all"].isna(),
    }
    set_methods = {"deep-diving": deep_m, "argo5 rows": deep_m + ["argo5"],
                   "shallow": ["none", "min200_all"]}
    for m in METHODS:
        c = corrected(g, m, [f"CHLA_{z}_{z + 10}" for z in range(0, 200, 10)])
        ok = g[m].notna()
        # Deep: per region, deep-diving rows (same rows for every method).
        for rg in regions:
            q = ok & has_all & (g.region == rg)
            if q.sum() < 50:
                continue
            rows.append({"method": m, "region": rg, "n": int(q.sum()),
                         "g_100_150": np.nanmedian(c.loc[q, mid_cols]),
                         "g_150_200": np.nanmedian(c.loc[q, deep_cols])})
        s0 = c["CHLA_0_10"]
        ratio = g.pace_chlor_a / s0.where(s0 > 0)
        # Same rows for every method within a set: a ratio is a median over
        # rows, so methods on different deployments are not comparable.
        for label, rowset in row_sets.items():
            q = rowset & night & (ok if m in set_methods[label] else False)
            for cls, r in ratio[q].groupby(chl_cls[q], observed=False):
                surf.append({"method": m, "set": label, "pace_chl": str(cls),
                             "n": int(r.notna().sum()), "ratio": r.median()})
        v = c.loc[ok].to_numpy().ravel()
        v = v[np.isfinite(v)]
        neg.append({"method": m, "rows": int(ok.sum()), "bins": len(v),
                    "neg": (v < 0).mean(), "below_-0.02": (v < -0.02).mean(),
                    "neg_or_nonpos_surface": (s0[ok] <= 0).mean()})

    # Argo references.
    argo_deep = {rg: (np.nanmedian(a.loc[a.region == rg, mid_cols]), np.nanmedian(a.loc[a.region == rg, deep_cols]),
                      int((a.region == rg).sum())) for rg in regions}
    an = a[NIGHT(a.solar_hour) & a.pace_chlor_a.notna() & (a.CHLA_0_10 > 0)]
    an_cls = pd.cut(an.pace_chlor_a, CHL_BINS).astype(str)
    ar = an.pace_chlor_a / an.CHLA_0_10
    a_ratio = ar.groupby(an_cls).agg(["median", "size"])
    inreg = an.region.isin(regions)
    a_ratio_reg = ar[inreg].groupby(an_cls[inreg]).agg(["median", "size"])

    d = pd.DataFrame(rows)
    print("\n== Deep: median CHLA (mg m-3) on deep-diving glider rows, vs Argo in the same region ==")
    t = d.pivot(index="region", columns="method", values="g_150_200")[METHODS]
    t["ARGO"] = [argo_deep[r][1] for r in t.index]
    t["n_argo"] = [argo_deep[r][2] for r in t.index]
    t["n_glider"] = d.groupby("region").n.first()
    print("150-200 m"); print(t.round(3))
    t2 = d.pivot(index="region", columns="method", values="g_100_150")[METHODS]
    t2["ARGO"] = [argo_deep[r][0] for r in t2.index]
    print("100-150 m"); print(t2.round(3))

    s = pd.DataFrame(surf)
    print("\n== Surface, night: median PACE chlor_a / in situ 0-10 m by PACE chlor_a ==")
    for label in row_sets:
        q = s[s.set == label].pivot(index="pace_chl", columns="method", values="ratio")[set_methods[label]]
        q["n"] = s[(s.set == label) & (s.method == "none")].set_index("pace_chl").n
        q["ARGO_all"] = a_ratio["median"]
        q["ARGO_glider_regions"] = a_ratio_reg["median"]
        q["n_argo_reg"] = a_ratio_reg["size"]
        print(label); print(q.round(2))

    print("\n== Negative values after correction ==")
    print(pd.DataFrame(neg).set_index("method").round(3))

    d.to_csv(OUT / "deep_by_region.csv", index=False)
    s.to_csv(OUT / "surface_night_ratio.csv", index=False)



DARK_TABLE = OUT / "glider_dark_argo_7d.parquet"


def write_dark_table() -> Path:
    """The dark Eli chose (2026-12-02) for every glider window: argo_7d, else
    the deployment's argo_all (deep-diving deployment, no deep profile within
    3 days), else NaN = not corrected (gliders that never reach 300 m: shelf).
    Read by run.load(glider_dark=True)."""
    g, _ = window_table(profiles())
    dark = g["argo_7d"].fillna(g["argo_all"])
    src = np.where(g["argo_7d"].notna(), "argo_7d", np.where(g["argo_all"].notna(), "argo_all", "none"))
    t = pd.DataFrame({"profile_id": g["profile_id"], "glider_dark": dark, "dark_source": src})
    t.to_parquet(DARK_TABLE)
    print(t.dark_source.value_counts().to_string())
    return DARK_TABLE


NOISE_TABLE = OUT / "deployment_noise.csv"


def write_noise_table() -> Path:
    """Deep-sample noise per deployment, for the detection limit in
    run.subtract_glider_dark (Eli, 2026-12-02). From the raw samples below
    300 m: sigma = 1.4826 x MAD of (sample - its profile's median). Coarsely
    quantised sensors give MAD 0 (23 deployments), so sigma_used = sigma, else
    the smallest step between distinct readings, else the plain SD."""
    rows = []
    for d in sorted(cg.DEEP_DIR.iterdir()):
        fs = sorted(d.glob("*.csv.gz"))
        if not fs:
            continue
        qc = cg.meta().loc[d.name, "qc_var"]
        qc = qc if isinstance(qc, str) and qc else None
        x = cg._standard(pd.concat([pd.read_csv(f) for f in fs]), d.name)
        ok = x.chlorophyll_a.between(*cg.CHL_RANGE, inclusive="neither")
        if qc and qc in x:
            ok &= x[qc].isin(cg.QC_KEEP)
        x = x[ok]
        if len(x) < 50:
            continue
        r = x.chlorophyll_a - x.groupby(cg._pkey(x)).chlorophyll_a.transform("median")
        dif = np.diff(np.unique(np.round(x.chlorophyll_a, 6)))
        step = dif[dif > 0].min() if (dif > 0).any() else np.nan
        rows.append({"dataset_id": d.name, "n": len(x), "sigma": 1.4826 * np.median(np.abs(r)),
                     "sd": r.std(), "step": step})
    t = pd.DataFrame(rows).set_index("dataset_id")
    t["sigma_used"] = t.sigma.where(t.sigma > 0, t.step.where(t.step > 0, t.sd))
    t.to_csv(NOISE_TABLE)
    print(t.sigma_used.describe().round(4).to_string())
    return NOISE_TABLE


if __name__ == "__main__":
    if "--write" in sys.argv:
        write_dark_table()
    elif "--noise" in sys.argv:
        write_noise_table()
    else:
        main()
