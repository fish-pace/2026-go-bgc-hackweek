"""Poster v2 candidate figure: skill of each platform by depth and water depth (#27).

Eli, 2026-12-03: the platform skill table (analysis/split_design/
skill_by_depth_platform.py) as a figure, to save poster space. One panel per
water-depth class (ETOPO 2022 depth at the profile: open ocean > 1000 m, slope
200-1000 m, shelf < 200 m); r² of log10 Chl a (squared correlation, held-out
rows pooled over repeats) in each 10 m bin, one line per platform. Gliders are
split by fluorometer: Spray (Seapoint) and ECO (Slocum, Seaglider) read at
different levels (#27). A bin is drawn only with >= MIN_ROWS held-out values
from >= MIN_UNITS instruments (floats, OOI instruments, glider deployments).

    python fig_platform_skill.py [run_name]   # default RUN below
"""

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from poster_style import COLUMN_WIDTH_IN, DPI, apply_style

SHARED = Path.home() / "shared-public" / "chla-z"
RUN = "platform-glider-2026_11_26-final"
DEPTH = SHARED / "bathymetry" / "water_depth_2026_11_26.parquet"
OUT = Path(__file__).resolve().parents[1] / "figures" / "fig_platform_skill.png"
CLASSES = [("open ocean", "Open ocean"), ("slope", "Slope"), ("shelf", "Shelf")]
# Platform colours as in fig_profiles_by_class.py; the two glider types share
# the glider green and differ by line style, so identity is not colour alone.
STYLE = {"argo": ("Argo", "#2a78d6", "-"), "ooi": ("OOI", "#eb6834", "-"),
         "glider ECO": ("Glider, ECO", "#1baf7a", "-"),
         "glider Spray": ("Glider, Spray", "#1baf7a", "--")}
MIN_ROWS, MIN_UNITS = 300, 3


def glider_table() -> Path:
    # The release cache layout (run.DEFAULT_CACHE); kept local so this script
    # does not import the analysis package.
    base = SHARED / "fish-pace-datasets" / "2026_11_26"
    return next(base.rglob("CHLA_glider_profiles_plus_PACE.parquet"))


def skill(run_name: str) -> pd.DataFrame:
    fs = sorted((SHARED / "split-design" / "runs" / run_name / "preds").glob("both__argo_bias__1deg_30d__r*.parquet"))
    if not fs:
        sys.exit(f"no argo_bias predictions in {run_name}")
    p = pd.concat(pd.read_parquet(f, columns=["profile_id", "platform", "instrument", "bin", "y", "yhat"]) for f in fs)
    p = p.merge(pd.read_parquet(DEPTH, columns=["profile_id", "depth_class"]), on="profile_id")
    pt = pd.read_parquet(glider_table(), columns=["profile_id", "platform_type"]).drop_duplicates("profile_id")
    spray = p.profile_id.map(pt.set_index("profile_id").platform_type).fillna("").str.startswith("Spray")
    g = p.platform == "glider"
    p.loc[g, "platform"] = np.where(spray[g], "glider Spray", "glider ECO")
    p["z"] = p["bin"].str.split("_").str[1].astype(int) + 5
    s = p.groupby(["depth_class", "platform", "z"]).apply(
        lambda q: pd.Series({"r2": np.corrcoef(q.y, q.yhat)[0, 1] ** 2, "n": len(q),
                             "units": q.instrument.nunique()}), include_groups=False).reset_index()
    print(f"{run_name}: {len(fs)} repeats")
    return s[(s.n >= MIN_ROWS) & (s.units >= MIN_UNITS)]


def main(run_name: str = RUN):
    apply_style()
    s = skill(run_name)
    fig, ax = plt.subplots(1, 3, figsize=(COLUMN_WIDTH_IN, 4.6), sharex=True, sharey=True)
    for a, (cls, title) in zip(ax, CLASSES):
        for key, (label, color, ls) in STYLE.items():
            q = s[(s.depth_class == cls) & (s.platform == key)].set_index("z")
            # Reindex to every bin so a skipped bin breaks the line instead of
            # being bridged.
            q = q.reindex(range(5, 200, 10)).reset_index()
            if q.r2.notna().any():
                a.plot(q.r2, q.z, ls, color=color, lw=3, marker="o", ms=5, label=label)
        a.set_title(title)
        a.set_xlim(0, 1)
        a.set_xticks([0, 0.5, 1], ["0", "0.5", "1"])
        a.set_xlabel("r²")
        a.grid(axis="x", color="0.85", lw=1)
    ax[0].set_ylim(200, 0)
    ax[0].set_ylabel("Depth (m)")
    ax[-1].legend(loc="lower right", fontsize=16, frameon=False)
    fig.savefig(OUT, dpi=DPI)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main(*sys.argv[1:])
