# Chl *a* fluorometer calibration: OOI, Spray, quenching (2026-12-03)

Research for #27 while the glider correction tests ran (paper note
[paper-leakage-and-ooi-sites.md](paper-leakage-and-ooi-sites.md) §12e–h).
Companion to the glider note from PR #30 (`claude/notes/glider-chl-deep-offset.md`
on main). Papers Eli uploaded to `references/` on main on 2026-12-03; [read] =
the relevant sections were read in full, [abstract] = abstract only.

## OOI

Source: Palevsky, Clayton et al. 2023, *OOI Biogeochemical Sensor Data: Best
Practices & User Guide* v1.1.1, ch. 5 (bio-optical) [read §5.1–5.5]; the
Frontiers perspective on how the guide was written (Palevsky et al. 2024,
doi:10.3389/fmars.2024.1358591) is about process only [abstract].

What OOI does to the Chl *a* we use (L1 `CHLAFLO`, doc 1341-00530):
- All our OOI instruments are Sea-Bird/WET Labs **ECO** (FLORT triplets on
  shallow, surface-piercing and wire-following profilers; FLORD/FLNTU duplets
  on Global and deep profilers) — the same sensor family as BGC-Argo and our
  Slocum/Seaglider gliders, unlike Spray (Seapoint).
- L1 = **factory scale × (counts − factory dark)**. OOI applies no in-situ
  dark, no NPQ correction, no Roesler/Sauzède factor and no bottle
  calibration; all are left to the user (§5.2.1, 5.3). Post-recovery
  calibrations are **not applied back** to the deployment just ended; OOI
  supplies them on request (§5.2.2).
- Our release applies the Sauzède ratio to OOI (fish-pace-datasets
  `chla-z-rebuild-2026-11.md`), so OOI rows = the Argo chain minus the dark
  and minus NPQ.

Points that bear on our results:
1. **"In situ dark measurements are often different from factory
   calibration. [They] show up as offsets in the time series, such as when
   instrument packages are exchanged"** (§5.4.1). This is a direct
   explanation for the per-instrument OOI offsets in paper note §3 (why OOI
   fails at a new site): each deployment has its own unremoved dark.
2. The guide's dark recipe for **profiling** sensors (gliders included) is
   the BGC-Argo one: profile minimum, profiles > 950 m preferred, shallower
   profiles allowed if well below the mixed layer; median of the first five
   darks, held for the deployment; drift in the dark is a QC flag
   (biofouling) (§5.5.4). The same Argo procedure we adopted for gliders
   (§12d), so applying it to OOI would be consistent.
   **Fixed-depth sensors cannot be dark-corrected.**
3. **Our OOI raw fetch stops at 200 m** (checked 2026-12-03:
   `ooi_raw/` depth range ≤ 200 m on wire-following and deep profilers that
   physically reach 500–2,900 m). So an OOI dark needs a deep fetch in
   fish-pace-datasets (not this repo). The 0–200 m 1st percentile on ECO
   profilers is 0.024–0.037, about the Slocum dark (0.025): in the 0–200 m
   range the floor is not yet proven to be dark rather than real Chl.
   Shelf surface-piercing profilers (to ~20–80 m) will never have a dark —
   same situation as shelf gliders.
4. ECO factory calibration vs HPLC: off by up to ×8, ×2 on average (Roesler
   et al. 2017); the guide's worked example (Oregon Slope Base shallow
   profiler, June 2018) shows the sensor ×2 or more above HPLC at the DCM
   (§5.5.6). The Sauzède ratio we apply replaces the Roesler ×½ (Argo
   manual v3.1).
5. NPQ: fixed-depth data → use night only; profiles → Xing et al. 2012,
   2018 (§5.5.5). Biofouling: copper tape on Oregon/Washington photic-zone
   instruments; QARTOD gross range Chl < −0.2 or > 100 = probably bad
   (§5.5.2).

**Do OOI need more than one offset? (checked 2026-12-03, Eli's question).**
Residuals y − ŷ of run `glider-test-spray-split` (argo_bias, 2 repeats,
release 2026_11_26; one OOI offset per bin), OOI rows by instrument class:
- All 30 OOI instruments are ECO (FLORT triplets; FLORD duplets on Global
  risers/upper WFPs and the deep profiler). No Seapoint-like second sensor
  family, so no Spray-style type split.
- Class means are small: shallow profilers +0.10 (0–50 m), WFP FLORT −0.05,
  NSIF −0.05. Exceptions are small groups: FLORD on WFPs at 100–200 m −0.22
  (5,834 preds), FLORD risers at 50–100 m −0.32 (490), shelf SPPs +0.08 / +0.51
  (940 / 144).
- Instrument mean residual (0–50 m) SD 0.17, and class explains only 25% of
  that variance. **Argo float-to-float SD is the same or larger** (0.18–0.20,
  floats with ≥ 50–200 preds), with no type offset. So the OOI spread is the
  ordinary site/regional model error, not an OOI sensor effect.
- Each OOI instrument sits at one site, so a per-instrument offset would
  absorb regional model error (same caveat as glider test 3) and could not
  be used at a new site.
- Offsets also jump between years within an instrument (Irminger NSIF
  −0.34 → −0.02; Pioneer N WFP −0.18 → +0.23), as the OOI guide's
  "package exchange" point predicts. A fix would be a per-deployment in-situ
  dark, which needs deployment IDs and the deep fetch (not in our table).
- Conclusion: keep one OOI offset for the poster.

Possible OOI follow-ups (not done; Eli to decide):
- Deep OOI fetch (wire-following/deep profilers) → Argo-style dark per
  deployment, then refit; test whether the §3 per-site offsets shrink.
- Ask OOI for post-recovery calibration sheets (drift between pre and post).
- Per-deployment OOI offset in the model (like glider test 3) as a ceiling.

## Spray

Rudnick, Davis & Sherman 2016, *Spray Underwater Glider Operations*, JTECH
33:1113 [read]: operations and survival statistics only. CUGN gliders
"routinely carried … chlorophyll fluorometers"; **nothing on fluorometer
calibration, dark or gain**. Davis et al. 2008 (acetone-calibrated gain in
DCFE, no in-water zero; PR #30 note) remains the only description found.
Rudnick et al. 2017, "A climatology of the California Current System from a
network of underwater gliders", Prog. Oceanogr. 154:64–106,
doi:10.1016/j.pocean.2017.03.002 [searched in full; file not kept, 45 MB of
vector figures]: CUGN standard payload is a Doppler sonar and a **Seapoint**
fluorometer, which "provides a metric of phytoplankton"; fluorescence is
**not** in that climatology and nothing is said about its calibration.
No published Spray-vs-bottle Chl gain was found. Our Argo-model calibration
(Spray gain ≈ 0.6 of Argo, intercept = deep dark; §12g) is therefore new
evidence; CUGN (Rudnick lab) is the source to ask, as PR #30 §9.6 suggests.

## Quenching (NPQ)

- Thomalla et al. 2018, L&O Methods 16:132, doi:10.1002/lom3.10234
  [abstract]: daytime Chl = mean night (fluorescence / backscatter) profile ×
  daytime backscatter, down to the depth where day and night profiles
  diverge; < 10% from the adjacent night. Needs backscatter (Slocum FLBBCD
  has it; Spray does not).
- Xing et al. 2018, Optics Express 26:24734 [abstract]: NPQ threshold iPAR
  = 15 µmol m⁻² s⁻¹ with mixed-layer depth; needs an iPAR radiometer (few
  gliders).
- Relevance: test 4 (night-only glider training, §12h) gave no gain, so the
  solar-hour input already handles quenching for the model. An explicit NPQ
  correction is low priority for this work.

## CalCOFI 0901NH: Seapoint voltage vs bottle Chl *a*

`references/0901NH_FlVvsChla.pdf` (one figure from calcofi.org, added by Eli
2026-12-03; data not available) [read]. Ship CTD Seapoint, 4 s voltage vs
extracted bottle Chl *a* (0.02–1.07 µg/L, ~500 samples), cruise January
2009. Linear fit V = 2.45 Chl − 0.020 (R² 0.69); quadratic R² 0.71.
- **Linear to zero:** the < 0.15 µg/L points sit tightly on the line and the
  intercept is −0.008 µg/L equivalent. No weak or non-linear response near
  zero for this sensor model, so PR #30 explanation D is not supported; the
  Spray problem is gain (agrees with test 2, §12g).
- **Gain spread ~2–3×** above ~0.2 µg/L (a steep branch ~4 V per µg/L and a
  shallow one ~1.5), likely station / daytime-quenching / community
  differences; supports a per-deployment rather than one fixed Spray gain.
- Not usable for the CUGN Spray gain: different unit and units (volts vs
  DCFE), extracted Chl, one winter cruise. The decisive data would be
  CalCOFI bottles matched to CUGN glider night profiles on lines 66.7/80/90
  (Mayot 2017 rules).

## CUGN's own Spray calibration (Castelão & Rudnick slides)

`references/number11-Guilherme-Castelao-Castelao_Guilherme.pdf`, "A
Climatology of Fluorescence off the California Coast", G. Castelão and
D. Rudnick (SIO), conference slides, undated [read, figures inspected].
The CUGN group's method for >100,000 Spray profiles in ~150 missions, **one
calibration per mission**:
- Sensor: Seapoint, in line with the pumped CTD; manual QC.
- **Offset (zero reference):** deep levels show "spurious" non-zero values; a
  single constant offset helps but leaves a time dependence, which is an
  **exponential decay over the mission** (insets: e.g. 0.55 → 0.45 over ~100
  dives, others 0.06 → 0.045). Two steps: remove the exponential decay where
  needed, then the offset = a **robust minimum over the full mission**.
  Our `argo_7d` (running median of profile minima) follows the same drift;
  `argo5` (first five profiles) is wrong for exactly this reason (§12d: low
  for Sprays).
- **Gain:** robust weighted linear regression of MODIS-Aqua daily 4 km Chl
  on Spray, **Spray night profiles only**, matchups within 10 km and 1 day,
  "following Boss et al. 2008 and Lavigne et al. 2012". Example missions:
  satellite = **0.91** × Spray (18105801) and **0.85** × Spray (17A03001).
- Conclusion on the slides: Spray fluorescence is consistent with satellite
  after this calibration; products to appear at spraydata.ucsd.edu (not
  checked whether the calibrated fluorescence is published there).

**What this means for us.** Their gain applies to raw (offset-removed) Spray
fluorescence, with no Sauzède ratio. Our Spray rows are divided by the
Sauzède ratio (median 1.47, 10–90% 1.04–2.10 in release 2026_11_26), and
test 2 found Spray = 0.59 × Argo after it. So raw dark-corrected Spray ≈
0.59 × 1.47 ≈ **0.87 × Argo-model Chl**, and by CUGN ≈ 1.1–1.2 × MODIS:
both references put raw dark-corrected Spray within ~±20% of the right
scale. **The low Spray gain comes from applying the ECO-derived Sauzède
ratio to a Seapoint sensor**, as PR #30 §9.2 suspected ("don't apply the
Sauzède ratio to Spray data"). Caveats: two example missions, MODIS vs Argo
model are different yardsticks, and ratio values vary by region.
Test to run: Spray dark-corrected without the Sauzède ratio (glider gain
table with gain = 1 / chla_ratio on Spray rows), compared with test 1.

## Satellite calibration of fluorescence profiles

- Lavigne et al. 2012, Biogeosciences 9:2111, doi:10.5194/bg-9-2111-2012
  [abstract + method summary]: set Chl to zero at depth, then multiply the
  profile by a factor that makes its integrated Chl over the first optical
  depth match the concurrent ocean-colour value; tested at BATS, HOT,
  DYFAMED against bottles (error ~31%); similar accuracy to Boss 2008. The
  basis of Mayot 2017's satellite calibration of gliders and of CUGN's.
- Boss et al. 2008, L&O 53:2112 [calibration section read]: ECO float; dark
  from a pressure-tank test (25 counts); the Chl slope differed by ~2–5×
  between manufacturer, University of Maine lab, vicarious mooring
  calibration (4.2 × 10⁻³) and MODIS (2 × 10⁻³ mg m⁻³ count⁻¹); they used
  the MODIS slope. Factory gain can be off by ×2 or more even for ECO.
- Relation to our tests: test 2 is this family of methods with an
  Argo-trained Rrs model in place of the satellite Chl product (we avoid
  satellite Chl as the reference because PACE Rrs are the model inputs).
