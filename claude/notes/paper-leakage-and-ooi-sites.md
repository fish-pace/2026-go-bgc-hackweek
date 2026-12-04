# For the paper: leakage, split design, and why OOI fails at new sites

Material Eli wants in the paper but **not on the poster** (decided 2026-11-24).
The poster shows only the space-time grouped split, as the way leakage was
handled; no random-split numbers and no out-of-region results.

All numbers: fish-pace-datasets release `2026_11_23`, BRT one model per 10 m
bin (run.py), R² of log10 Chl *a* on held-out data, mean of 5 repeats unless
noted. Runs on `~/shared-public/chla-z/split-design/runs/` (`full/`,
`ooi-windows/`, `window-weights/`); scripts in `poster/analysis/split_design/`.

## 1. Leakage: random rows vs grouped splits (runs/full)

| Data | Split | 0–10 m | 50–60 m | 100–110 m |
|---|---|---:|---:|---:|
| Argo | Random rows (80/20) | 0.76 | 0.58 | 0.39 |
| | Space-time (1° × 30 d) | 0.75 | 0.58 | 0.38 |
| | Instrument (float) | 0.75 | 0.57 | 0.37 |
| | New region (10° box) | 0.74 | 0.56 | 0.35 |
| OOI | Random rows | 0.89 | 0.79 | 0.82 |
| | Space-time | 0.54 | −0.01 | −0.09 |
| | Instrument | 0.44 | −0.10 | −0.22 |
| | Site | 0.43 | −0.08 | −0.20 |
| | New region | 0.10 | −0.24 | −0.74 |
| Argo + OOI | Random rows | 0.85 | 0.69 | 0.46 |
| | Space-time | 0.77 | 0.46 | 0.32 |
| | New region | 0.70 | 0.39 | 0.23 |

Integrated Chl *a* (profile_metrics.py, ≥ 5 contiguous bins): Argo 0.33 / 0.32 /
0.26 and OOI 0.80 / 0.18 / −0.36 for random / space-time / new region.

Reading: for Argo the split makes no difference (each float profile is ~10
days apart and moves). For OOI almost all of the random split's skill is
leakage: up to eight 3 h windows per instrument-day share one daily PACE pixel,
so near-copies land on both sides. Pooling Argo and OOI hides it in one number.

**Gliders (added 2026-12-03, Eli's question; `glider_leakage.py`, 1 repeat).**
Glider-only models, release 2026_11_26, final glider processing (dark, DL
half, Spray without the Sauzède ratio, Spray/ECO type input), R² of log10:

| Split | 0–10 m | 20–30 m | 50–60 m | 100–110 m |
|---|---:|---:|---:|---:|
| Random rows (80/20) | 0.84 | 0.73 | 0.46 | 0.53 |
| Space-time (1° × 30 d) | 0.77 | 0.60 | 0.24 | 0.32 |
| Instrument (deployment) | 0.76 | 0.59 | 0.23 | 0.32 |
| New region (10° box) | 0.70 | 0.52 | 0.09 | 0.14 |

Gliders leak, between Argo (none) and OOI (most of the skill): the random
split inflates R² by 0.07 at the surface and ~0.2 below 50 m (several windows
a day along a slow track share a PACE pixel). The space-time split removes it:
it matches holding out whole deployments. A new region costs a further
0.07–0.18.

## 2. One window per day (runs/ooi-windows, run_windows.py, 3 repeats)

Keeping one fixed 3 h window per OOI instrument-day (night 00–03 or midday
12–15 solar) gives the same space-time skill as all windows with 1/8 the rows:
surface R² 0.55 (night), 0.55 (midday), 0.54 (all). The random-split R² falls
from 0.89 to 0.58–0.65. Caveat: each variant was scored on its own rows. The
fair comparison (same held-out rows; all / weighted 1/n per day / one random
window per day) is `run_window_weights.py` → `runs/window-weights`.

Result (2026-11-24, QC'd data, 5 repeats, space-time split, R² of log10):
the weighting barely matters. Argo scored inside the Argo + OOI model gains
+0.003 to +0.007 with weighted or one-window training (less OOI dominance);
OOI loses about 0.03 at the surface (0.63 all, 0.60 weighted/one window) and
about 0.01-0.02 at 20-30 m; pooled R² changes by < 0.01. So the extra windows
are not only leakage: under a grouped split they add a little OOI skill and
cost Argo almost nothing. Decision: keep all windows, unweighted.

## 3. Why OOI fails at a new site: per-instrument offsets (surface)

OOI surface Chl *a* tracks PACE `pace_chlor_a` (same pixel and day) about as
well as Argo does, but each site sits at its own offset (median
log10 in situ − log10 PACE chlor_a, 0–10 m bin):

| | n | r | offset |
|---|---:|---:|---:|
| Argo open ocean | 8,983 | 0.80 | −0.18 |
| Argo slope | 180 | 0.85 | −0.34 |
| Argo shelf | 168 | 0.61 | −0.66 |
| OOI Cabled | 1,262 | 0.74 | +0.03 |
| OOI Endurance | 2,064 | 0.71 | +0.10 |
| OOI Pioneer | 6,525 | 0.57 | −0.19 |
| OOI Irminger | 548 | 0.63 | −0.32 |

Per instrument the offset runs from −0.49 (CE01 shelf) to +0.13 (CE04), a
factor of about 4. Papa has no 0–10 m data.

The held-out-region bias matches the sign of each site's offset (Irminger reads
low vs PACE and is over-predicted by +0.36 when held out; Endurance reads high
and is under-predicted by −0.43; Pioneer −0.19 → +0.18).

Diagnostic: subtracting one constant per instrument from the predictions
(computed from the test data itself, so an oracle, not a usable correction):

| OOI | as is | one offset per instrument removed |
|---|---:|---:|
| 0–10 m, space-time | 0.54 | 0.59 |
| 0–10 m, new region | 0.10 | 0.46 |
| 50–60 m, space-time | −0.01 | 0.02 |
| 50–60 m, new region | −0.24 | −0.15 |

So at the surface the new-site failure is mostly a site-level offset between
in situ fluorescence Chl *a* and satellite Rrs. Irminger is open ocean and has
the largest offset, so this is not a coastal effect. Candidate causes, not yet
separated: OOI factory calibration × the regional fluorescence:Chl ratio
(`chla_ratio`, median 1.26) vs Argo's adjusted CHLA; or real local bio-optics.
Practical meaning: a new site needs either consistent calibration or a short
local record to learn its offset.

Per-location surface R² (OOI-only model): space-time / site / new region —
Cabled 0.58 / 0.50 / −0.01; Endurance 0.50 / 0.27 / −0.33; Pioneer
0.31 / 0.22 / −0.21; Irminger 0.19 / −0.27 / −0.27.

## 4. Depth: a coastal effect seen on both platforms

Removing site offsets does not fix 50–60 m, so the loss of skill at depth is a
separate problem. Argo, which has independent instruments and calibration,
shows it too near coasts (Argo-only model, space-time / new region):

| Argo | 0–10 m | 50–60 m |
|---|---:|---:|
| Open ocean (8,998 surface rows) | 0.75 / 0.74 | 0.59 / 0.58 |
| Slope (181) | 0.74 / 0.70 | 0.16 / 0.06 |
| Shelf (171, mostly Baltic) | 0.15 / −0.68 | −0.77 / −3.92 |

Small samples on slope and shelf. Depth class: ETOPO 2022 at the profile
position (`~/shared-public/chla-z/bathymetry/water_depth_2026_11_23.parquet`).

Open (2026-11-24): whether low R² at depth near coasts is low skill or low
variance (R² is small when Chl *a* barely varies). Check RMSE/MAE and the SD
of observed log10 Chl *a* by depth and class, Argo and OOI separately.

## 5. Thin depth bins dropped from the skill-by-depth figure (bloom caveat)

Decided 2026-11-24. `explore_skill_baseline.py` (and the poster Figure 3 built
from it) draws a depth bin only if it has at least 100 rows and at least 10% of
the largest bin's row count in the same line (platform × water-depth class).
On the shelf this drops 10–20 m (332 rows) and 80–110 m (≤ 330), where the
site mix jumps: most shelf bins have ~4,000 rows, mostly Pioneer, but 10–20 m
has no Pioneer data, only the four Endurance shelf profilers off Oregon (161
rows, mostly summer upwelling, up to 32 mg m⁻³) plus Argo shelf floats.

**Caveat (Eli): this may in effect remove outliers.** The dropped 10–20 m shelf
bin holds real summer blooms, and not being able to predict blooms would be a
serious limitation. Model errors there were large (shelf MAE about 1.2 mg m⁻³
at 15 m vs 0.26 at 5 m). Bloom prediction gets its own dedicated test later;
the paper should report it, not hide it behind the bin rule.

Rules tried and rejected: "no single site > 75% of rows" (Pioneer dominates
nearly every shelf bin, so it removed the shelf and kept the 10–20 m spike);
"10% of the median bin" (the many near-empty deep shelf bins pull the median
down to ~330, so the thin bins passed).

## 6. Error reduction from Rrs vs an average profile (paper figure)

Eli, 2026-11-24: for the poster this is summarized in text; the figure goes in
the paper. `figs/error_reduction_vs_average_profile.png` (from
`explore_skill_baseline.py --design all` on `runs/window-weights`: QC'd data,
all OOI windows, Argo + OOI model, space-time split, 5 repeats, thin-bin rule
of section 5). Left: MAE (mg m⁻³) with Rrs vs mean observed Chl *a*. Right:
error reduction = 100 × (1 − MAE with Rrs / MAE of the average profile), where
the average profile is the geometric-mean Chl *a* per depth bin of each fold's
training rows: what is known from past in situ data with no satellite.

Why this metric (Eli): R² compares with local variability, so near-coast
depths look like total failure even where Chl *a* is tiny and the model is
close; 0.002 vs 0.004 mg m⁻³ is a meaningless miss, 0.02 vs 0.2 is not. And a
large % reduction alone could be "improved on horrible, still horrible", hence
the MAE-vs-mean panel.

Error reduction (%), pooled Argo + OOI:

| Depth (m) | Open ocean | Slope | Shelf |
|---:|---:|---:|---:|
| 5 | 47 | 44 | 32 |
| 25 | 49 | 42 | 21 |
| 55 | 31 | 7 | 4 |
| 105 | 24 | 11 | – |
| 155 | 25 | 0 | – |

Pooled vs separate platforms: the pooled line follows Argo in the open ocean
and OOI on the slope and shelf (row counts). At 75–175 m Argo does better than
OOI (open ocean 20–30% vs 0–10%; slope 20–30% vs ~5%); see
`runs/window-weights/figs/skill_baseline_all.png`.

## 7. Is the model just predicting each site's average? (OOI, 2026-11-24)

Model vs two baselines built from the training folds only: each site's
all-year average and each site's calendar-month average (OOI site = array
code; runs/window-weights, Argo + OOI model, all windows). R² of log10:

| OOI | Model | Site average | Site × month |
|---|---:|---:|---:|
| Shelf 0–10 m | 0.54 | 0.09 | 0.38 |
| Shelf 20–30 m | 0.02 | 0.00 | 0.03 |
| Shelf 50–60 m | −0.09 | −0.01 | −0.14 |
| Slope 0–10 m | 0.50 | −0.02 | 0.07 |
| Open ocean 20–30 m | 0.44 | −0.03 | −0.07 |

At the surface Rrs beats even the seasonal climatology (real day-to-day
information). Below ~20 m near the coast the model is no better than the site
average, and the seasonal cycle does not help either. The apparent shelf skill
against a global average profile (section 6) is the model learning the site's
level. Linear-scale view (explore_coastal_depth.py --scale linear): at depth
both errors and Chl *a* are small, so "R² ≈ 0" costs little in mg m⁻³.

## 8. Platform as an input (run_platform.py, runs/platform, 5 repeats)

| R² (log10) | 0–10 m | 20–30 m | 50–60 m | 100–110 m |
|---|---:|---:|---:|---:|
| Argo, with platform input | 0.75 | 0.77 | 0.58 | 0.38 |
| Argo, no platform input | 0.75 | 0.77 | 0.57 | 0.36 |
| Argo, as Argo + OOI offset | 0.75 | 0.77 | 0.58 | 0.38 |
| OOI, with platform input | 0.63 | 0.23 | 0.03 | −0.08 |
| OOI, no platform input | 0.62 | 0.20 | −0.03 | −0.26 |
| OOI, as Argo + OOI offset | 0.61 | 0.17 | −0.08 | −0.46 |

Decision (Eli): the poster uses "as Argo + per-depth OOI offset" (design
`argo_bias`), how a map would be made. For Argo it is identical to the model
with the platform input. For OOI a single offset per depth cannot replace the
flag below the surface because offsets differ by site (section 3).

## 9. SOCA2024 metrics by water depth (poster Table 2)

SOCA2024 validates with all depths pooled: r² and slope of a regression of
predicted on observed log10 Chl *a*, MAPD, RMSD (QUID 015-010 section IV.2;
random 20% of BGC-Argo profiles, 11,340; open ocean only). Ours, `argo_bias`,
space-time split, 5 repeats (scripts/fig_profiles_by_class.py):

| | r² | Slope | MAPD | RMSD | rows (floats/sites) |
|---|---:|---:|---:|---:|---|
| SOCA2024 | 0.83 | 0.82 | 30% | 0.19 | |
| Open ocean | 0.69 | 0.69 | 43% | 0.22 | 13,544 (819) |
| Slope | 0.69 | 0.71 | 45% | 0.60 | 5,331 (43) |
| Shelf | 0.28 | 0.40 | 46% | 0.77 | 11,621 (11) |

Integrated Chl *a* R² (profiles with ≥ 10 observed bins): open 0.40, slope
0.67, shelf −1.20 (92 Argo profiles, 7 floats, mostly Baltic; no OOI shelf
profiler reaches 10 bins). Pooled-depth r² rewards getting the general profile
shape; our per-depth R² is a harder test. The gap to SOCA is mostly inputs and
data (physics, 8-day Rrs median, ~6x more profiles), not the split: for Argo
random and space-time splits give the same skill (section 1).

Peak depth (talk figure, tried for the poster and dropped): open ocean errors
centre on 0 for peaks above 100 m and run ~30 m shallow for deeper peaks; on
the slope and shelf nearly all peaks are at the surface, so the boxes collapse.

## 10. Data notes found while making the poster

- 24 Argo profiles sit at the sensor floor (0.000–0.02 mg m⁻³ at every depth;
  10 from float 2902882). Bad data, but removing them moves open-ocean
  integrated R² only 0.41 → 0.42. Not excluded; a blanket "max < 0.05" rule
  would also drop deep single-depth OOI sensors that are legitimately low.
- The open-ocean integrated scatter shows a second Argo cloud under-predicted
  at high integrals. Not investigated.
- Hyperspectral (block 1) on the QC'd data: unchanged at 2 decimals; PACE-172
  beats OLCI-11 by 0.004–0.035 in every repeat.
- Physics pilot (OOI only, pre-QC, 2 repeats) is not trustworthy on its own.
  The Argo GLORYS12 fetch (physics_pilot/extract_glorys_argo.py →
  ~/shared-public/chla-z/glorys12/argo_profiles) was started 2026-11-24 for a
  rerun on Argo, OOI and both with the QC exclusion and `argo_bias`.

## 11. Gliders as a third platform (poster v2, #22 / PR #25, 2026-11-24)

Release `2026_11_24` (fish-pace-datasets#14; Argo and OOI tables identical to
`2026_11_23`): 2,289 glider training rows, 20 deployments (Rutgers 10 Slocum,
Scripps 5 and WHOI 5 Spray). Run: `runs/platform-glider` (`argo_bias`, one
offset per non-Argo platform). Glider QC scan: 0 of 60 deployment-months
flagged. Glider Chl *a* is Sauzède only, dark offset not subtracted
(fish-pace-datasets `claude/notes/chla-z-glider.md`, "Dark offset").

- **Table 2 barely moves** (v1 → v2 r²: open 0.69 → 0.68, slope 0.69 → 0.67,
  shelf 0.28 → 0.30); the gain is coverage: units shelf 11 → 25, slope 43 → 54.
- **Shelf integrated R² −1.20 → 0.28 is pooling**, not skill: within platform
  Argo −1.30 (92), glider 0.02 (65); the two clusters sit at different levels.
  Slope integrated R² by platform: OOI 0.68, Argo 0.41, glider 0.26. Idea for
  a fairer shelf measure: #24.
- **Offsets are stable** (glider 0–10 m −0.057 ± 0.008 log10 over folds and
  repeats; OOI +0.004). Per-instrument median residual after the offset
  (0–30 m) has SD 0.20 for Argo floats, 0.16 for glider deployments, 0.16 for
  OOI instruments: gliders are not worse calibrated than floats as a group.
  Month-to-month glider changes are mostly which deployments are active.
- **Calibration vs region, a hint:** California Current deployments differ
  from −0.21 to +0.13 within one region, while the three ru34 deployments
  (southern New England) agree (−0.10 to +0.02). With more deployments,
  repeat the new-region test (section 3) with gliders, or hold out one
  deployment at a time.
- **Shelf surface compression** (0–10 m, median predicted/observed): OOI 1.27
  below 0.5 mg m⁻³, 0.44 at 2–5, 0.27 at 5–10, 0.11 above 10; the 62 OOI
  windows above 5 are ~1% of shelf surface rows. Blooms: Next Steps.
- **Example profiles** (new Figure 1): random within the 25th–75th percentile
  of per-profile RMSE in each class; slope and shelf median RMSE (log10) 0.26
  and 0.27. A random shelf draw without that rule landed on bloom profiles
  (76th–95th percentile), which look much worse than typical.

## 12. Glider release 2026_11_26: 280 deployments (#27, 2026-11-26)

Full numbers and figures: #27; code `compare_glider_release.py`, run
`runs/platform-glider-2026_11_26` (set `CHLAZ_DATA_RELEASE=2026_11_26`; the
default stays `2026_11_24`, the printed poster). 21,609 glider windows, 258
deployments, after dropping `deep_offset_flag` rows (12,555) and 7 flagged
deployment-months (not yet reviewed by eye).

- **Pooled class metrics move because gliders are now 42–61% of rows**, not
  because the model changed: r² on Argo + OOI rows alone is unchanged
  (0.69 / 0.70 / 0.30). Gliders score r² ≈ 0.52 pointwise in every class.
  Pooled r² open 0.64, slope 0.61, shelf 0.46; integrated R² 0.32 / 0.54 / 0.29.
- **Shelf is now skill-limited, not data-limited**: 188 glider deployments,
  1,293 whole profiles, glider integrated R² 0.02 → 0.26; predictions still
  compressed (~30–60 mg m⁻² vs 10–500 observed).
- **Glider surface offset** −0.056 → −0.006 log10: with many deployments,
  glider and Argo calibration agree at the surface.
- **Open-question cluster**: open-ocean glider profiles observed at 3–10
  mg m⁻² integrated, predicted ~40 (glider open-ocean integrated R² 0.33 →
  0.14). Check against the release's `scan_check` notes before the paper.

### 12a. Glider dark offset and deep bins (2026-11-26; #27 comments 1–5)

- **The open-ocean drop is the glider bins at 100–200 m** (r² 0.02–0.06;
  Argo 0.33–0.46 there). Gliders read ~4× Argo at 150–200 m. Re-scoring
  with glider bins above 100 m only recovers Argo-level skill. The release's
  `scan_check` notes do not explain it.
- **Argo's method** (QC manual v3.1, July 2026, doi:10.13155/35385):
  - `CHLA_ADJUSTED = (FLUO − DARK') × SCALE`, then NPQ (Xing 2012), then
    ÷ PHYSIO_RATIO (the Sauzède 2025 LUT, replacing factor 2).
  - DARK' = median of the profile minima (running median, > 5 dbar) of the
    first 5 profiles deeper than 950 dbar. It is subtracted at all depths.
  - The release uses Argo QC {1, 2, 5, 8}. Gliders and OOI get Sauzède only.
  - The Argo method on gliders gives the same answer as the release's
    below-300 m dark (night PACE/glider 1.72 vs 1.72).
- **Additive, not a gain bias** (California Current, night):
  - Dark-subtracted PACE/glider grows from 1.6 to 24 as PACE chlor_a falls
    from 0.4–0.8 to < 0.1. Uncorrected it is flat at ~1.
  - Argo in the same box: 0.90 (n 149).
  - In clear water the surface reads about the same as below 300 m
    (0.164 vs 0.159), while there is a clear DCM at ~80 m.
- **Not temperature:** within-profile deep fluorescence rises only ~+0.006
  from 300 to ~950 m in the California Current, ~1/6 of what a
  temperature-dependent dark would need (`glider_dark_depth.py`, 73
  deployments). Temperature was not added to the release.
- **Mostly Spray gliders:**
  - Of 142 deployments with a value (138 never reach 300 m; offset unknown),
    53 have a median > 0.1.
  - Spray: 47 of 65 above 0.1 (median 0.159). Slocum: 5 of 66 (0.033).
    Seaglider: 1 of 10.
  - Slocums in the same Pacific water read ~0.05, so this looks like the
    sensor or setup, not deep organic matter (an idea from comment 4,
    withdrawn in comment 5).
  - Fluorometer model not checked. Region and platform are confounded.
- **Deployment rules don't fix it:** refits dropping offset > 0.1 or all
  Sprays gain only 0.01–0.03 pooled. Glider 100–200 m bins stay at r² ~0.05
  either way, because even small offsets (0.03–0.05) exceed real Chl *a* at
  depth (~0.02). The lever is a **depth rule** for glider bins.
- **OOI deep bins are also unpredictable** (r² ~0.00 at 100–200 m; OOI is
  not dark-corrected). Not yet looked at.

### 12b. Glider bins < 100 m: value of glider data, shelf skill (#27 comment 6)

Run `runs/glider-value-2026_11_26` (`run_glider_value.py`, 3 repeats): glider
bins ≥ 100 m removed on all classes, plus an Argo + OOI-only model on the same
folds and held-out rows. Analysis: `analyze_glider_value.py`.

- **Pooled r²:** open 0.69, slope 0.70, shelf 0.43 (Argo + OOI rows only:
  0.69 / 0.70 / 0.29). Deep glider bins did no harm in training: dropping
  them only from scoring gives the same numbers.
- **Glider data helps where the gliders are** (held-out glider rows, bins
  < 100 m, with vs without gliders):
  - shelf RMSE 0.363 → 0.327, r² 0.43 → 0.51;
  - slope RMSE 0.353 → 0.321, r² 0.49 → 0.54;
  - open ocean, small gain.
  - Not just the platform offset (bias-removed RMSE without gliders: shelf
    0.361, slope 0.345).
  - Little effect on OOI shelf rows (0.24 → 0.26); none on Argo.
  - Caveat: the 1° × 30 d split keeps the same region at other times in
    training. This is "regional coverage" value, not transfer to unsampled
    shelves.
- **The shelf is not harder at equal surface Chl *a*:** per-profile RMSE
  (log10, bins < 100 m) by PACE chlor_a is 0.30–0.34 on the shelf, slope and
  open ocean below 2 mg m⁻³. The model beats a mixed column at the true
  surface value in every class.
  - Above 2 mg m⁻³ error rises everywhere (shelf and slope 0.43, open
    0.36); the shelf has more such water (738 profiles vs 106).
  - Clear shelf water is barely sampled (6 profiles < 0.1, 256 at 0.1–0.2).
- **The low pooled shelf r² is mostly the OOI shelf rows** (31k rows,
  r² 0.26; 50–100 m r² 0.02; inshore fixed instruments and profilers,
  suspect Pioneer data). Next candidate to look at.

### 12c. Platform skill by depth band (candidate key result; 2026-12-02)

Held-out skill per water-depth class × depth band × platform, from
`runs/platform-glider-2026_11_26` (`argo_bias`, 5 repeats, gliders and OOI
uncorrected for dark). Script `skill_by_depth_platform.py <run>`, which writes
`runs/<run>/skill_by_depth_platform.csv`. r² of log10 Chl *a*; median observed
Chl *a* (mg m⁻³) in brackets.

| Class | Depth band | Argo | Glider | OOI |
|---|---|---|---|---|
| Open ocean | 0–50 m | 0.75 | 0.54 | 0.46 |
| Open ocean | 50–100 m | 0.44 | 0.20 | 0.41 |
| Open ocean | 150–200 m | 0.34 (0.016) | 0.02 (0.064) | 0.00 |
| Slope | 0–50 m | 0.68 | 0.57 | 0.40 |
| Slope | 50–100 m | 0.33 | 0.18 | 0.29 |
| Slope | 100–200 m | 0.15–0.31 (0.01–0.04) | 0.04 (0.08–0.09) | 0.00–0.03 |
| Shelf | 0–50 m | 0.42 | 0.49 | 0.34 |
| Shelf | 50–100 m | 0.12 | 0.12 | 0.03 |
| Shelf | 100–200 m | 0.02–0.16 (small n) | 0.02–0.05 | none |

- Glider skill falls off gradually with depth (half of Argo's at 50–100 m),
  not at 100 m; below 150 m gliders read 4–6× Argo, mostly offset.
- Data at stake below 100 m (valid bins): slope Argo ~1,700, glider ~45,000,
  OOI ~36,000; shelf Argo ~160, glider ~4,800, OOI 0. Shelf 0–100 m: glider
  ~47,000, OOI ~31,000, Argo ~1,500.
- Eli: a good focus for a poster redo, "how do the platforms compare in
  helping estimate CHLA-Z?" (see notes/poster.md). Rerun on the dark-corrected
  refit (12d) before using it.

### 12d. Glider dark offset: estimate and correction (2026-12-02)

Eli asked to correct the offset instead of cutting glider bins below 100 m,
close to Argo's method, using the whole glider track. Scripts:
`glider_dark_profiles.py` (one row per DAC profile, i.e. per dive or climb,
from every QC-passing raw sample: 0–200 m `raw/` and below 300 m
`raw_deep/` of fish-pace-datasets, read only; 200–300 m was never fetched)
and `glider_dark_methods.py`. Outputs in
`~/shared-public/chla-z/split-design/glider_dark/`. All darks in
fluorometer units, applied as `(CHLA_FLUOR − dark) / chla_ratio` (Argo order:
dark before the Sauzède step).

**Estimates.** Profile minimum = minimum of a 5-sample running median
(sorted by depth), deeper than 5 m (Argo's DARK' ingredient).
- `argo5`: Argo literally, median minimum of the first 5 profiles ≥ 950 m.
- `argo_all`: median minimum over every profile ≥ 300 m (whole track).
- `argo_7d`: the whole-track minima as a centred 7-day running median
  (min 3 profiles), assigned to a window from the nearest deep profile
  within 3 days. Follows drift.
- `min200_all`: median minimum within 0–200 m, every profile (the only
  option for a glider that never reaches 300 m).
- `envelope`: 5th percentile of the whole-track minima.
- `release`: the release's `dark_offset` (3-day running median of samples
  below 300 m).

**Values** (deployments reaching 300 m, median):

| | n | argo5 | argo_all | envelope | release |
|---|---|---|---|---|---|
| Spray | 65 | 0.084 | 0.150 | 0.120 | 0.159 |
| Slocum | 67 | 0.025 | 0.025 | 0.017 | 0.036 |
| Seaglider | 10 | 0.024 | 0.031 | 0.020 | 0.048 |

- `argo5` exists for 72 deployments only, and is low for Sprays because the
  offset drifts after the first dives. `argo_all`/`argo_7d`: 143 deployments.
- `min200_all` − `argo_all` on deep gliders: median +0.006 (IQR 0–0.014), so
  the 0–200 m minimum is close where it can be checked; not checkable on the
  shelf.
- Minimum (not median) matters: the release's median below 300 m
  over-subtracts (30% of corrected bins < 0; median 150–200 m slightly
  negative). `argo_7d`: 5% < 0, 0.6% < −0.02; `argo_all` 10%, `argo5` 11%.

**Deep check** (median Chl *a* 150–200 m on deep-diving rows, mg m⁻³;
uncorrected → `argo_7d`/`argo_all` vs Argo in the same region):
California Current 0.111 → 0.002 (Argo 0.016); Mid-Atlantic Bight 0.022 →
0.012 (0.015); Antarctic Peninsula 0.037 → 0.006 (0.009). The correction
brings gliders to Argo's deep level.

**Surface check exposes a gain** (night, median PACE chlor_a / in situ 0–10
m, deep-diving rows; Argo in the glider regions):

| PACE chlor_a | Glider uncorrected | Glider `argo_7d` | Argo |
|---|---|---|---|
| < 0.1 | 0.92 | 2.70 | 1.45 |
| 0.1–0.2 | 1.22 | 3.77 | 0.85 |
| 0.2–0.5 | 1.03 | 1.77 | 0.76 |

Per deployment, night `CHLA_FLUOR_0_10` = a + b × (PACE chlor_a ×
chla_ratio), Theil–Sen, PACE < 1.5, ≥ 20 rows (`surface_intercepts.csv`):

| | n | a (surface) | dark `argo_all` | b |
|---|---|---|---|---|
| dark > 0.1 (mostly Sprays) | 41 | 0.135 | 0.183 | 0.66 |
| dark ≤ 0.1 | 51 | 0.049 | 0.029 | 0.65 |
| Argo floats pooled, same fit | 3,801 rows | −0.05 | — | 1.08 |

- So observed ≈ offset + gain × real per deployment: the offset is present
  at the surface (about the deep value), and the gain is ~0.65 of Argo's
  relative to PACE. Uncorrected gliders looked right at the surface because
  the two cancel in clear water. This explains the release's finding that
  subtracting the dark moved gliders away from PACE (night 1.19 → 1.99).
- PACE is not truth (its algorithms are fit to in situ data); here it is
  only a common yardstick for gliders vs Argo. Their waters differ (coastal
  vs open), so b is rough; regression dilution from PACE noise also lowers
  slopes, but Argo fit the same way gives ~1.
- Shelf (shallow) gliders: uncorrected ratio already 1.3–1.9; `min200_all`
  makes it 2.6–3.9. Not interpretable with PACE in coastal water.

**Decision (Eli, 2026-12-02).**
- Subtract `argo_7d` from glider bins; leave the gain alone. Train on log10
  Chl *a* as before: in log space a constant gain is a constant shift, which
  the per-platform depth offset (`argo_bias`) absorbs; an additive offset
  cannot be absorbed and is what made deep glider bins unpredictable.
  Deployment-to-deployment gain spread stays as noise.
- Shelf: do not subtract (no deep dark; `min200_all` unverified there).
- Do not use PACE to set a gain: it would put PACE into the training target
  while PACE Rrs are the inputs.
- Training on linear Chl *a* was considered and rejected: squared error in
  linear space is dominated by high values, so the deep offset would stop
  mattering only because low values stop counting; neither scale handles a
  deployment-varying offset and gain at once. log(Chl + c) is a possible
  sensitivity test.
- Possible later check, not done: put gliders on the Argo scale without PACE
  by training on Argo only and fitting observed = a + b × predicted per
  deployment over whole profiles (a should match `argo_7d`).

**Methods wording (draft).** "Glider fluorescence was dark-corrected
following the Argo procedure (Argo Chl a QC manual v3.1, doi:10.13155/35385): for each
profile, the minimum of a running median below 5 m; the dark value is the
centred 7-day running median of these minima over the whole deployment
(profiles reaching ≥ 300 m), subtracted before the Sauzède correction.
Gliders that never reach 300 m (shelf deployments) were not dark-corrected."

### 12e. Refits with the dark subtracted; detection-limit rule (2026-12-02/03)

All runs: `run_platform.py --platforms argo ooi glider`, release 2026_11_26,
design `argo_bias`, space-time folds (1° × 30 d), seeds 1000+rep, runs in
`~/shared-public/chla-z/split-design/runs/`, tables from
`skill_by_depth_platform.py <run>` (r² of log10 Chl *a* by water-depth
class × 50 m band × platform).

**Dark only** (`--glider-dark`, `platform-glider-2026_11_26-dark`, 5
repeats). `argo_7d` subtracted on 49,418 of 80,962 glider rows (shelf
gliders untouched). Glider deep bins stayed unpredictable (open 150–200 m r²
0.02 → 0.00) and Argo's deep skill fell (slope 150–200 m 0.15 → 0.04; open
0.34 → 0.29). Cause: after subtraction many glider deep bins are near or
below zero, and log10 of a tiny residual is noise (or undefined), which
pulls the shared per-bin model.

**Detection limit.** Per deployment σ = 1.4826 × MAD of deep (> 300 m)
samples around each profile's median, floored by the quantization step
(`deployment_noise.csv`, 141 deployments, median σ 0.0073 fluorometer units);
DL = 3σ (the usual 3σ blank rule). A dark-corrected bin < DL is either
dropped (`--glider-below-dl drop`) or set to DL/2 (`half`, the common
substitution for left-censored data). 326,308 of 908,354 glider bins are
below DL. 2 repeats each:

| r² glider | uncorrected (5 rep) | dark only (5 rep) | DL drop | DL half |
|---|---|---|---|---|
| open 0–50 | 0.54 | 0.51 | 0.57 | 0.62 |
| open 50–100 | 0.20 | 0.23 | 0.25 | 0.30 |
| open 100–150 | 0.06 | 0.04 | 0.06 | 0.15 |
| slope 50–100 | 0.18 | 0.11 | 0.18 | 0.26 |
| slope 150–200 | 0.04 | 0.00 | 0.09 | 0.16 |
| shelf 50–100 | 0.12 | 0.08 | 0.11 | 0.14 |
| Argo open 150–200 | 0.34 | 0.29 | 0.33 | 0.33 |
| Argo slope 150–200 | 0.15 | 0.04 | 0.11 | 0.10 |

- Both DL rules undo the damage to Argo's deep bins.
- **On identical rows "half" = "drop"** (half scored only on the rows drop
  keeps: open 0–50 0.57 vs 0.57, slope 150–200 0.12 vs 0.09). Half's higher
  r² comes from the extra below-DL rows: the model partly predicts *that* a
  bin is near zero from Rrs. That is real information (where Chl is
  negligible), not a better calibration; report it that way.
- Chosen as the base for the tests below: dark + DL half (keeps rows; same
  Argo skill).

Relation to references: the DL rule is the "signal-to-dark mask" suggested
in PR #30 §9.4 and supported by D4.10 (dark error dominates at low Chl);
Xing et al. 2017 (doi:10.1002/lom3.10144) set values below the profile
minimum to 0, which is the same idea with DL = 0. Argo itself flags rather
than masks.

### 12f. PR #30 review and the four correction tests (2026-12-03)

PR #30 (`claude/notes/glider-chl-deep-offset.md` on main) concluded that the
Spray floor is an unremoved electronic zero (Seapoint, acetone-calibrated in
DCFE, no in-water zero; Davis et al. 2008), that subtracting it is right in
principle, and that the over-correction at the surface most likely means
the gain (nominal Seapoint gain × ECO-derived Sauzède ratio) is wrong
(its explanation A), so offset and gain should be fitted together against a
reference. Evaluation: agree, and our §12d intercept fit against PACE
already showed offset ≈ dark and gain ≈ 0.65. Missing from the PR: in log
space a per-sensor gain is a shift, so the model can absorb it if it knows
the sensor; that motivates tests 1 and 3.

Tests, all on the base dark + DL half, 2 repeats, chain
`glider_dark/tests_chain.sh` (sequential, one fit at a time):

| # | Test | What changes | Reference it follows |
|---|---|---|---|
| 1 | Spray own offset (`--spray-split`) | Spray rows get their own type code and their own per-bin offset (`bias_group` glider_spray) | PR #30 §9.1 "per sensor type"; Cetinić et al. 2009 (mounting/sensor changes gain up to 3×); Seapoint vs ECO (Davis 2008) |
| 2 | Argo-model calibration (`glider_argo_calib.py`, `--glider-dark-table`) | dark and gain per deployment, fitted against an Argo-only model | Mayot et al. 2017 (free-intercept fit, glider vs HPLC/satellite, night profiles); D4.10 (satellite as DMQC reference); PR #30 §9.1 with Argo in place of bottles |
| 4 | Night gliders only (`--night-gliders`) | daytime glider bins set missing in training and scoring | Mayot 2017 (night 22–02 h only, to avoid NPQ); Argo corrects NPQ, gliders do not |
| 3 | Deployment offset (`--deploy-offset`, design `argo_bias_dep`) | per-deployment mean as-Argo residual (≥ 10 rows) removed from glider training targets, model refit; test rows get their deployment's offset | Mitchell et al. 2024 (mission-specific vs profile-specific calibration); Cetinić 2009 (unit-to-unit gain); in log space a per-deployment gain = per-deployment shift |

Caveat on test 3: a test row's offset comes from the same deployment's
training rows in other space-time blocks. That is a calibration a user of a
glider dataset could make, but it is deployment-level information the other
designs do not get; it measures the ceiling from per-unit calibration, not
skill at an unseen platform.

### 12g. Test 2 calibration: free intercept vs the deep dark (2026-12-03)

`glider_argo_calib.py`: Argo-only BRT per bin (Rrs + solar hour, 9,542 Argo
rows), predicted on 21,480 glider rows; per deep-diving deployment, night
windows only (≥ 30), all bins, Huber fit of `CHLA_FLUOR = a + b ×
(Argo-model Chl × chla_ratio)`. 76 deployments fitted, 74 with b in
[0.2, 5] (`glider_dark/argo_calib_deployments.csv`):

| | n | a | `argo_all` dark | a − dark | b |
|---|---|---|---|---|---|
| Spray | 36 | 0.130 | 0.128 | −0.001 | 0.59 |
| Slocum | 32 | 0.017 | 0.027 | −0.003 | 1.03 |
| Seaglider | 6 | 0.022 | 0.025 | −0.007 | 1.16 |

IQR of a − dark: −0.014 to 0.012; IQR of b 0.58–1.14.

- **The free intercept equals the whole-track dark** for every sensor type.
  This is Mayot et al. 2017's result (free intercept ≈ 0 after removing the
  deep value), with an Argo model in place of HPLC: the deep floor is the
  in-water zero, supporting PR #30 explanation A over B/D.
- **Gain: Sprays read ~0.6 of Argo**, ECO gliders ~1. Consistent with §12d
  (b ≈ 0.65 vs PACE) and with the Seapoint DCFE scale (Davis 2008) plus the
  ECO-derived Sauzède ratio not fitting Seapoint sensors. A Spray needs
  ×1.7 to be on the Argo scale.
- Caveat: a is anchored mostly by deep bins, where the Argo model predicts
  ~0.01–0.02, so a ≈ the 0–200 m floor partly by construction; the gain is
  the informative number. The reference is a model, weakest in coastal water.
- Calibration table `glider_calib_argo_model.parquet`: dark = `argo_7d` +
  (a − deployment median `argo_7d`) and gain = b on 39,086 windows; other
  deployments keep `argo_7d` (21,948 + 939 `argo_all`); 31,544 shelf windows
  uncorrected.

### 12h. Correction tests 1–4: results (2026-12-03)

Chain `glider_tests_chain.sh` (08:09–09:35 UTC, 15 GB / 4-core hub, one fit
at a time, ~8.5 min per repeat without `no_type`). All on dark + DL half, 2
repeats, same folds. Summary: `glider_dark/glider_tests_summary.{csv,txt}`
(`compare_glider_tests.py`). **Glider r² is reported within sensor type
(Spray vs ECO = Slocum + Seaglider)**, because pooled glider r² rises
whenever a test removes the Spray/ECO level difference while within-type
skill is unchanged. Argo + OOI r² is unchanged (±0.01) in every test.

Within-type r² (bias = mean(ŷ − y), log10), open ocean:

| | base | 1 Spray offset | 2 Argo-model calib | 4 night (night rows) | 3 deployment offset |
|---|---|---|---|---|---|
| Spray 0–50 | 0.67 (+0.29) | 0.67 (+0.04) | 0.68 (+0.11) | 0.62 vs 0.62 | 0.79 (+0.03) |
| Spray 50–100 | 0.39 (+0.23) | 0.39 (−0.02) | 0.40 (+0.06) | 0.39 vs 0.39 | 0.57 (−0.01) |
| Spray 150–200 | 0.06 (+0.32) | 0.06 (+0.03) | 0.04 (+0.14) | 0.06 vs 0.06 | 0.33 (+0.05) |
| ECO 0–50 | 0.51 (−0.17) | 0.51 (−0.04) | 0.54 (−0.04) | 0.46 vs 0.46 | 0.65 (−0.01) |
| ECO 50–100 | 0.37 (−0.20) | 0.36 (−0.01) | 0.38 (−0.04) | 0.37 vs 0.36 | 0.50 (−0.04) |
| ECO 150–200 | 0.03 (−0.22) | 0.03 (+0.06) | 0.01 (−0.02) | 0.03 vs 0.03 | 0.38 (−0.01) |
| pooled glider (open / slope / shelf) | 0.68 / 0.64 / 0.56 | 0.78 / 0.75 / 0.59 | 0.74 / 0.70 / 0.56 | 0.68 / 0.64 / 0.53 | 0.84 / 0.82 / 0.67 |

Slope and shelf follow the same pattern (summary csv).

**1. Spray own offset** (Cetinić 2009; PR #30 §9.1 per sensor type). Removes
the systematic Spray/ECO bias: with one shared glider offset, Sprays were
over-predicted by +0.2–0.35 log10 and ECO gliders under-predicted by
−0.15–0.35 (the shared offset sits between them). +0.3 log10 ≈ ×2, close to
the Spray gain 0.6 (×1.7) from test 2, two independent routes to the same
calibration gap. Within-type r² unchanged: it fixes level, not shape. Cheap,
no reference data; **recommended as the default** whenever gliders of both
sensor types are pooled. It also means earlier pooled glider r² (§12c table)
mixed two differently calibrated sensors.

**2. Argo-model calibration** (Mayot 2017 free intercept; D4.10). Per
deployment dark + gain from §12g. Removes most of the Spray/ECO bias
(Spray +0.29 → +0.11; the rest is Sprays without a fit, e.g. shallow or
failed) and leaves within-type r² within ±0.05. Same effect as test 1 with
more machinery, but its value is physical: it shows the gap is a gain and
gives a calibration that could be applied to the data themselves.

**4. Night gliders only** (Mayot 2017 night profiles; OOI guide §5.5.5
night-only for fixed sensors). Scored on the same night glider rows, training
without daytime glider data changes nothing (all cells ±0.03). Daytime NPQ
does not hurt the model, presumably because solar hour is an input
(rebuilt-data note: NPQ bias vs solar hour). No reason to drop daytime
gliders; an explicit NPQ correction (Thomalla 2018, Xing 2018) is low
priority.

**3. Deployment offset** (Mitchell 2024 mission-specific calibration;
Argo delayed-mode per-float adjustment). Largest gain by far: within-type
deep r² 0.03 → 0.38 (ECO open 150–200 m), 0.06 → 0.33 (Spray); bias ≈ 0
everywhere off the shelf. **But it is an upper bound, not a calibration
result:**
- the offset is per deployment *and per 10 m bin*, so it carries each
  deployment's mean profile (its region's real Chl, its dark residual, its
  gain) not just one sensor constant;
- it is estimated from the same deployment's rows in other 1° × 30 d blocks,
  which can be adjacent in space and time to the test rows;
- so it is close to "the model knows each glider's mean profile", the same
  question as §7 for OOI sites. It cannot be applied to a new deployment or
  a place without glider data.
- What it does show: most remaining deep glider error is
  between-deployment level, not within-deployment variation the Rrs could
  explain.

A cleaner version, not run: one offset per deployment across all bins (a
single log gain), or offsets estimated only from blocks far (> 1 deployment
segment) from the test rows. Test 2 is close to the first (one gain + one
dark per deployment) and gave little within-type gain, which suggests the
test-3 gain comes from per-depth deployment levels (regional deep Chl and
dark residuals), not from the gain.

**Bottom line for the methods.** Dark-correct (argo_7d, §12d), handle
below-DL bins (half), give each sensor type its own offset (test 1). That
removes the calibration bias between Spray and ECO gliders at no cost to
Argo/OOI. Per-deployment calibration against an Argo model (test 2)
confirms the mechanism (Spray gain ≈ 0.6, intercept = deep dark) but adds
no skill beyond test 1. Night-only training is unnecessary. Deep glider bins
(> 100 m) remain hard within a sensor type (r² ≤ 0.4 even with test 3's
upper bound).

### 12i. Test 5: Spray without the Sauzède ratio (2026-12-03)

Motivated by CUGN's own calibration (Castelão & Rudnick slides: raw,
offset-removed Spray ≈ 1.1–1.2 × MODIS) and §12g (raw dark-corrected Spray
≈ 0.87 × Argo model); notes in `chl-calibration-references.md`.
`glider_spray_noratio.py` writes a table with gain = 1 / chla_ratio on Spray
rows (median ratio removed 1.47), so Spray = FLUOR − `argo_7d`; ECO gliders
keep the ratio. Run `glider-test-spray-noratio`, dark + DL half, 2 repeats.

| open ocean | base | 1 Spray offset | 5 no ratio |
|---|---|---|---|
| Spray bias 0–50 / 100–150 | +0.29 / +0.35 | +0.04 / +0.02 | +0.15 / +0.24 |
| ECO bias 0–50 / 100–150 | −0.17 / −0.20 | −0.04 / +0.09 | −0.10 / −0.11 |
| Spray r² 50–100 / 100–150 | 0.39 / 0.42 | 0.39 / 0.42 | 0.41 / 0.47 |
| pooled glider r² open / slope / shelf | 0.68 / 0.64 / 0.56 | 0.78 / 0.75 / 0.59 | 0.73 / 0.68 / 0.56 |

- Dropping the ratio halves the Spray–ECO level gap (0.46 → 0.25 log10)
  but does not close it; within-type r² is the same or slightly better.
  So the ECO-derived ratio is part of the Spray gain problem (PR #30 §9.2),
  not all of it; the rest may be the Seapoint gain or the Sprays' region
  (all California Current), which cannot be separated here.
- Test 1 (own offset per sensor type) closes the gap fully and is simpler.
  The two could be combined (no ratio for Seapoint, plus a sensor-type
  offset); not run, as the offset absorbs the level either way.

## 13. 4DMED-Sea (Sammartino et al. 2025) vs CHLA-Z (#28, 2026-12-01)

The paper is Sammartino, Della Cioppa, Colella & Buongiorno Nardelli (2025), *Env. Modelling & Software* 194, 106660, https://doi.org/10.1016/j.envsoft.2025.106660. The PDF is in `references/`. Eli saw it presented at ESA's EarthCODE Hackathon (2026-12-01). It is the second 4D Chl *a* product to compare against, after SOCA (§9).

The reading below is from the paper. Section numbers are the paper's own.

**Model.**
- **One network predicts the whole profile.** It runs along depth and outputs T, S, Chl *a* and density together.
  - The 11 surface predictors are repeated at each of 148 depth levels (input 148 × 11).
  - Layers: Conv1D (30 filters, kernel 1) → LSTM (35 units) → dropout 0.01 → LSTM (35) → dropout → Conv1D (30, kernel 3) → TimeDistributed dense layer with 4 outputs.
  - Training: tanh activations, Adam, early stopping (patience 40), 30% of the training set held for validation, batch size 68.
- **Loss.** Depth-weighted MSE: weight 2 in the top 10 m, 1 over the whole profile, 0.5 on the bottom 10 levels. Two physics terms are added:
  - density must match TEOS-10 σ₀ computed from the predicted T and S;
  - a ReLU penalty on density inversions.
- **The physics terms barely change Chl *a*.** Their main effect is fewer test profiles with a density inversion (93% → 83%; Table 3, Fig. 7).
- **Architecture matters little for Chl *a*.** They compared FFNN, LSTM, Bi-LSTM and Conv1D-LSTM. Chl *a* NRMSE was 0.025–0.028 for all four (Table 1), and the Conv1D-LSTM was chosen for its overall scores.
- **CHLA-Z differs:**
  - a separate model per 10 m bin (BRT; MLP and XGBoost also tried);
  - Chl *a* only, with nothing linking bins in the vertical;
  - a per-depth platform offset;
  - no physics terms.

**In situ training data and depth handling.**
- **Mediterranean only, from two sources:**
  - 26 CNR cruises, 1997–2017. CTD fluorometer, calibrated against HPLC or spectrofluorometer bottle samples.
  - BGC-Argo, 2012–2022. Delayed-mode `CHLA_ADJUSTED` only. Real-time T/S allowed when no delayed-mode file exists. Flags 1, 2, 5, 8 (the same flags we use for Argo).
- **QC (§2.2):**
  - first sample no deeper than 4 m;
  - profile must reach at least 150 m;
  - profiles with too many missing points are dropped, isolated gaps are linearly interpolated;
  - profiles with constant Chl *a* in the top 15 m are dropped, as artefacts of the NPQ correction.
- **Depth is interpolated, not binned.** Each profile is linearly interpolated onto a 1 m grid from 3 to 150 m (148 levels).
  - CHLA-Z averages into 10 m bins from 0 to 200 m and keeps partial profiles.
  - Because a profile must reach 150 m, shelf water is in effect excluded. The talk slide said "bottom depth > 150 m".
- **8,624 profiles after QC.** A talk slide also showed ~14,000 casts, presumably before QC.
- **Transforms.** Chl *a* and the surface Chl input are log10-transformed. Everything is min–max scaled to 0–1.
- **Split.** Profiles were split at random, 80% train and 20% test, with no grouping in space or time. By our §1 result their test skill is likely optimistic; floats sample the same eddy over consecutive cycles.

**Input variables (Fig. 2, §2.1–2.2).**
- **Eleven inputs:**
  - day of year (sin, cos);
  - latitude, longitude;
  - SST, SSS, SSD (surface density), CHL;
  - ADT, U_gos, V_gos.
- **In training, most "satellite" inputs are in situ values.**
  - SST, SSS and SSD are the profile's own surface values T(0), S(0), D(0), because the UHR SST and SSS/SSD products start only in 2008 and 2016.
  - CHL is the Optical Weighted Pigment (OWP), computed from the in situ Chl profile (Morel & Berthon 1989, modified with a Mediterranean euphotic depth). It stands in for satellite Chl.
  - Only ADT, U_gos and V_gos are satellite matchups (CMEMS DUACS L4, 0.125°).
- **At production, satellite L4 fields replace them:**
  - UHR SST 0.01°;
  - CMEMS Med L4 gap-free CHL, 1 km, DINEOF-interpolated;
  - MIOST ADT and velocities, 1/24°;
  - 4DMED OI SSS/SSD, 1/24°.
- **So the model never learns the gap between satellite and in situ values.** CHLA-Z trains on the input it is applied to: same-day L3 R~rs~ at the nearest cell.
- **No spectral information.** Satellite colour enters only as one band-ratio Chl value. CHLA-Z uses R~rs~ (11 or 172 bands) and solar hour.
- **No hour input.** 4DMED has no hour input because it relies on NPQ-corrected `CHLA_ADJUSTED` plus the 15 m constant-Chl filter. CHLA-Z uses solar hour instead.
- **Physics.** CHLA-Z has no T/S/SSH inputs (physics inputs are #23).

**Validation and product.**
- **RMSE** is in linear Chl *a* on the random test set. It is about 0.07 mg m⁻³ near the surface, peaks around 0.3 at 30–40 m (the DCM), and falls to about 0.08 at 150 m (Fig. 6). There is no R² or SOCA-style metric, so it is not directly comparable to our numbers.
- **Surface error is low partly by construction.** Before computing RMSE, and in the product, the predicted surface value is replaced with the observed surface input (the in situ T(0)/S(0)/OWP in validation). The bottom level is replaced with the one above it (§3.1).
- **The product:**
  - daily, 1/24°, 3–150 m at 1 m;
  - 2016-01-01 to 2022-08-01, 6°W–36°E;
  - gap-free because every input is L4. CHLA-Z on L3 has gaps under cloud.
  - DOI: https://doi.org/10.25423/CMCC/4DMEDSEA_BIOPHYS_REP_3D

**Possible comparison.** No overlap with PACE (the product ends in July 2022). Options:
- compare against held-out Med BGC-Argo, 2016–2022, using CHLA-Z driven by OLCI;
- or take their design choices (random split, in situ surface inputs) as reasons their reported skill is not comparable to ours.
