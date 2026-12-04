"""Test 5 (#27, Eli 2026-12-03): Spray dark-corrected without the Sauzede ratio.

Castelao & Rudnick (CUGN slides) calibrate raw, offset-removed Spray
fluorescence against MODIS with gains ~0.85-0.91, and test 2 found raw
dark-corrected Spray ~0.87 x Argo, so the low Spray gain comes from dividing a
Seapoint signal by the ECO-derived Sauzede ratio (notes:
claude/notes/chl-calibration-references.md). This writes a dark table for
run.load(glider_dark_table=...) with the argo_7d dark and glider_gain =
1 / chla_ratio on Spray rows, so run.subtract_glider_dark's
(FLUOR - dark) / (chla_ratio x gain) becomes FLUOR - dark for Sprays; other
gliders keep the ratio (gain 1). Sprays without a deep dark (shelf) keep the
released, ratio-divided values.

Writes glider_dark/glider_dark_spray_noratio.parquet.
"""

import pandas as pd

import run

OUT = run.DEFAULT_OUT / "glider_dark"


def main():
    t = pd.read_parquet(OUT / "glider_dark_argo_7d.parquet")
    rel = pd.read_parquet(run.DEFAULT_CACHE / run.TABLES["glider"],
                          columns=["profile_id", "platform_type", "chla_ratio"])
    t = t.merge(rel, on="profile_id", how="left")
    spray = t.platform_type.str.startswith("Spray").fillna(False)
    t["glider_gain"] = 1.0
    t.loc[spray, "glider_gain"] = 1.0 / t.loc[spray, "chla_ratio"]
    t[["profile_id", "glider_dark", "glider_gain", "dark_source"]].to_parquet(OUT / "glider_dark_spray_noratio.parquet")
    print(f"Spray windows with gain = 1/ratio: {int((spray & t.glider_dark.notna()).sum())}; "
          f"median ratio removed {t.loc[spray, 'chla_ratio'].median():.2f}")


if __name__ == "__main__":
    main()
