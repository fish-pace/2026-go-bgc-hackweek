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
