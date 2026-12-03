# Correcting the deep (dark) offset in glider chlorophyll fluorescence

Research note, first written 2026-12-02 and revised the same day after network
access was widened. Question: how do people correct the non-zero deep signal in
glider chlorophyll fluorescence, especially on Spray and Slocum gliders? Is
there a standard method? And how does our approach (fish-pace-datasets
`dark_offset` and issue #27) compare?

**Intended reader:** an agent refining the glider dark-offset handling in
fish-pace-datasets (issue #19) and the hackweek model runs (issue #27). Section
8 maps each step we tried to published practice.

**Source markers**
- **[read]** read in full from the primary source. This covers:
  - the BGC-Argo Chl QC manual v3.1;
  - Euro-Argo D4.2 and D4.10;
  - Xing et al. 2017;
  - the GliderTools paper and code;
  - the Southern Ocean glider paper (Frontiers 2017);
  - the OceanGliders SOP source;
  - Spray ERDDAP metadata and one full-resolution Spray mission file;
  - our own repos.
- **[read, PDFs in `references/`]** supplied by the user: Mitchell et al.
  2024, Cetinić et al. 2009, Zaba et al. 2021, Mayot et al. 2017, Carvalho
  et al. 2020, Earp et al. 2011 and the Seapoint user manual. The Davis et
  al. 2008 methods section was supplied
  as screenshots.
- **[snippet]** from search-result text only. Wiley (Rollo 2020) blocks
  automated downloads, and calcofi.org, agu.confex.com and ResearchGate were
  not reachable.
- **[ours]** our own analysis: fish-pace-datasets notes, issue #27, or the
  Spray file check in Section 3.

## Short answer

1. **There is no glider standard.**
   - The OceanGliders Chl *a* SOP (draft) says to subtract the mean deep
     fluorescence "when possible", with no window, statistic or time scale.
   - Its Slocum, Spray and Seaglider sections say "input from expert needed"
     [read].
2. **The de facto standard is BGC-Argo** (QC manual v3.1, July 2026) [read]:
   - `CHLA_ADJUSTED = (FLUORESCENCE_CHLA − DARK'_CHLA) × SCALE_CHLA`,
     subtracted at all depths, then NPQ, then `÷ PHYSIO_RATIO` (Sauzède 2025
     look-up table, which replaced Roesler's factor of 2).
   - **Dark = the profile minimum** of a 5-point running median (pressure
     > 5 dbar) on profiles deeper than 950 dbar.
   - The float dark is the median of the first 5 such minima, kept for the
     float's life. Delayed mode may re-estimate it over the whole record,
     with "a large running median filter when sensor drift is present"
     (D4.2).
   - **Argo dropped the deep-value dark** because it "leads to an
     overestimation of the DARK correction which leads to negative value"
     below the DCM, in OMZs and gyres (D4.2) [read].
3. **Spray is a special case** [ours, from a full-resolution CUGN file]:
   - CUGN Sprays carry a **Seapoint** fluorometer, not a WET Labs ECO.
   - The Spray processing history logs a gain/offset calibration for oxygen
     but **no calibration step for fluorescence**: only a bad-value flag
     (`flagbad_fl(Min_Fl=0.05)`).
   - So the published `chlorophyll_a` is the sensor's nominal conversion,
     with **no dark removed and no fit to bottles or satellite**.
   - In mission sp013-2022 the deep floor is ~0.32 mg m⁻³. It is flat with
     depth, drifts 0.34 → 0.30 over the mission, never goes below 0.28, and
     moves in 0.003 steps (single counts). That is an unremoved electronic
     zero.
   - Correction to the first version of this note: the floor is **not** an
     offset that Scripps' calibration already accounts for.
   - Davis et al. 2008 (CUGN methods): before and after each mission, the
     Seapoint's **gain** is calibrated in the lab against Chl *a* in acetone.
     Values are in "dissolved Chl *a* fluorescence equivalents", with 1 DCFE
     taken as "very approximately" 1 µg L⁻¹ Chl. No in-water zero is
     measured.
4. **Why our subtraction overcorrects is still open.**
   - Subtracting the Spray floor is right in principle: Argo would do it.
   - But issue #27 found that Spray surface readings in the clearest water
     equal the deep floor. PACE and Argo there say Chl ≈ 0.07–0.1.
   - So for these sensors either the response near zero is weak, or the
     nominal Seapoint gain combined with the ECO-derived Sauzède ratio is
     wrong.
   - Published practice for this situation is to **fit offset and gain
     together against reference data** (bottles, or Argo/satellite), or to
     **use only bins well above the offset**. Our "glider bins < 100 m" rule
     is the second option.
5. **Most of what we did matches published practice** (Section 8):
   - the below-300 m median;
   - the running window for drift;
   - subtracting before the Sauzède ratio;
   - trying the profile minimum;
   - checking the depth gradient;
   - setting temperature aside;
   - comparing against satellites.

   The main differences:
   - Argo uses the **profile minimum from ≥ 950 dbar profiles**, not a
     below-300 m median.
   - **Argo's whole chain (dark → factory scale → physiological ratio) is
     calibrated for ECO sensors.** Applying the Sauzède ratio to Seapoint
     data has no published basis.

## 1. Why the deep value isn't zero

For ECO-type sensors, `Chl = SCALE × (counts − DARK)`, with both factors from
the factory. The Argo manual lists why the in-situ dark differs from the
factory value [read]: "changes in the sensor dark current when the sensor is
integrated with the float, responses to pressure or temperature in the ocean,
or aging of the sensor". It adds that "dissolved organic matter can provide
significant fluorescence in the deep sea, especially in low oxygen waters".

1. **Integration, drift, ageing, biofouling.** Argo handles these with an
   in-situ dark and delayed-mode drift checks.
2. **Temperature.** Xing et al. 2017 [read] say that LEDs emit more light in
   colder water (Proctor & Roesler 2010), but "recently built fluorometers
   and scattering sensors do not exhibit this temperature effect (Cetinić et
   al. 2009; Sullivan et al. 2013; C. Roesler unpubl.). Therefore, in this
   study, the temperature effect is ignored." Argo doesn't correct for
   temperature either.
3. **Deep "red fluorescence" (humic-like FDOM / non-algal matter).**
   - It rises with depth below the Chl minimum.
   - It is strong in the Black Sea (deep gradient 0.31 mg m⁻³ km⁻¹).
   - It is moderate in subtropical gyres (0.014–0.018) and the Southern Ocean
     (0.012).
   - It is negligible in the Mediterranean and subpolar North Atlantic
     (≤ 0) [read, Xing 2017 Table 2].
   - Humic FDOM rises with AOU and is highest in North Pacific intermediate
     water [snippet].

## 2. Methods in use

| Method | Dark estimate | Time scale | Who | Status |
|---|---|---|---|---|
| Argo RT (current) | Profile minimum of a 5-pt running median, P > 5 dbar, profiles > 950 dbar | Median of the first 5 profile minima, then fixed | BGC-Argo manual v3.1 | [read] |
| Argo DM "Median" method | Minima of 5-pt running-median-filtered profiles deeper than 800 dbar | Median over the whole float life; large running median if drift | Euro-Argo D4.2 | [read] |
| Old Argo RT (pre-2021) | Deep values | Per profile | Schmechtig et al. 2014 | Replaced: overcorrected [read] |
| Deep offset (DO) | "Generally the deepest value from the profile" | Per profile | Xing 2011, 2014; Guinet 2013 (cited in Xing 2017) | [read] |
| Minimum offset (MO) | Profile minimum, and FChla set to 0 below the minimum | Per profile; a robust value over the float life if no drift | Xing 2017, for platforms without FDOM | [read] |
| FDOM-based | Regression of FChla on FDOM over 400–1000 m, subtracted at all depths | Per profile | Xing 2017 | [read] |
| Median below 300 m | Median fluorescence below 300 m | Per deployment | Southern Ocean gliders (ECO BB2Fl), Frontiers 2017 | [read] |
| Deep percentile, 300–400 m | Paper: "95th percentile between 300 and 400 m". Code default: 5th percentile | Arrays passed in (deployment) | GliderTools, Gregor et al. 2019 | [read]; the paper and code disagree |
| Median below 600 m | Median | Per deployment | Seaglider dataset (NSF PAR) | [snippet] |
| Mission-specific median at 150–180 m in Jordan Basin (the only place reliably dark all year), subtracted from all counts after the factory calibration | Median | Per mission | Mitchell et al. 2024, Gulf of Maine Slocums (ECO puck) | [read] |
| Tuned dark | Dark set 8% below factory so that readings are 0 below 150 m | Per deployment | Rollo et al. 2020, Iberian margin glider | [snippet] |
| Mission minimum | Factory dark, then the minimum Chl per profile across the mission | Mission | AlterEco North Sea Slocums, ESSD 2022 | [snippet] |
| Deep median 950–1000 m, then HPLC regression (satellite regression for gliders) | Median 950–1000 m | Per profile | Mayot et al. 2017 (NW Mediterranean, ships + BGC-Argo + gliders) | [read] |
| Bottle regression, no dark | Offset and gain fitted to bottles | Deployment | OceanGliders SOP main recommendation; Mayot 2017; Spray (Rudnick slides: "calibrate by profiling next to CalCOFI stations") | [read] SOP, Mayot; [snippet] Rudnick |

**Glider bottle-calibration details** [read]:
- **GliderTools:** Huber regression against bottles with "the y-intercept
  forced to zero". The paper adds that the approach "requires the user to not
  fit the intercept as doing so will result in anomalously high (~0.1 mg m⁻³)
  chlorophyll values at depth (>200 m)". It suggests a power law as an
  alternative.
- **Southern Ocean gliders (2017):**
  - They dark-corrected with the median below 300 m, then regressed against
    83 bottle samples.
  - Result: slope 4.12, intercept −0.21, r² 0.66. The factory calibration
    read ~4× too high.
  - They applied the slope only.
- **Mayot et al. 2017** (NW Mediterranean; ship CTDs, BGC-Argo, gliders):
  1. Factory calibration "to convert the fluorescence signal into a nominal
     [Chl-a]".
  2. Deep offset = "the median value of fluorescence over the 950–1000 m
     range", removed from the whole profile "except for deep mixing
     conditions".
  3. Median despiking.
  4. NPQ correction (Xing 2012). For gliders, "only night profiles (between
     22 P.M. and 2 A.M.)", averaged.
  5. Per-platform least-squares regression against HPLC: same day, within
     35 km, at matched density (Δσ < 0.03 kg m⁻³).
  - **The intercept test:** "The linear regression provided two
    coefficients: a scale factor (the slope) and a dark value (the
    intercept). For each linear regression, the dark value was
    systematically null (i.e., not statistically different from zero …), as
    an offset had already been applied … Thus, only the scale factor needed
    to be applied."
  - **Slopes:** 1.5–3.5 for ship sensors, 0.44–0.88 for floats, so the gain
    must be fitted per sensor.
  - **Gliders without bottles** were calibrated against satellite ocean
    colour (Lavigne et al. 2012). MAPD was 38% vs satellite and 23% vs HPLC:
    "satisfying and similar results".
  - **Lesson for us:** fitting a free intercept is the published test of
    whether the deep offset is the true zero. For ECO sensors in water with
    a small deep gradient (Mediterranean; Xing 2017 Table 2), it passed.
    Our Spray PACE comparison in #27 is the same test in another form, and
    it fails. Section 9 step 1 repeats it properly.

## 3. Spray specifics

**What the published Spray chlorophyll is** [read, spraydata.ucsd.edu
full-resolution file `SPRAY-FRSQ-22501301-sp013-20220513T1730.nc` and the
CUGN Line 56 ERDDAP `.das`]:
- The fluorometer metadata (`instrument_fchl`) gives maker "Seapoint
  Sensors, Inc." and model "Seapoint chlorophyll fluorometer".
  - CUGN uses the same sensor across missions (mission catalogue pages, sp014
    2010 onward) [read/snippet].
  - Only the comment "Chlorophyll-a concentration estimated from fluorescence
    measurements" describes the conversion. No calibration attributes are
    given.
- **The processing `history` has no fluorescence calibration step.** It logs
  `calox(..., Gain=1.0689, Offset=-0.0567)` for oxygen, but for fluorescence
  only `flagbad_fl(Ctd_Bad=7, Min_Fl=0.05)`.
- **The values carry an electronic zero:**
  - minimum 0.282 mg m⁻³ over 268,862 good samples, and none ≤ 0;
  - step size 0.003 (one A/D count);
  - QC-4 samples are 0.0 (sensor off).
- **Depth structure** (median, mg m⁻³):

  | Depth | 0–10 m | 50–100 m | 100–200 m | 200–300 m | 300–400 m | 400–510 m |
  |---|---:|---:|---:|---:|---:|---:|
  | Median Chl | 0.82 | 0.35 | 0.315 | 0.318 | 0.321 | 0.324 |

  - The minimum sits at 100–200 m, ~0.01 below the 400–500 m value.
  - The rise with depth is ~0.01 per 300 m, the same sign and size as issue
    #27's deep slope.
- **Drift over the mission:** median below 300 m was 0.342, 0.324, 0.312 and
  0.303 for days 0–20, 20–40, 40–60 and 60–80. Its correlation with deep
  temperature is r = 0.42, while deep temperature barely changes (6.7 → 6.3
  °C).
- **What a Seapoint offset is** [read, Seapoint Chlorophyll Fluorometer
  user manual, 4/97, `references/scf_um_user_manual.pdf`]:
  - **Output:** analog 0–5 V. "Sensitivities of 0.033, 0.1, 0.33, 1.0 V per
    µg/l" at gains 1×, 3×, 10× and 30×. Minimum detectable level 0.02 µg/l.
    RMS noise 3 mV at 30×, 1 mV at 10×.
  - **"The offset voltage is proportional to the selected gain."** The
    manual gives no value and no procedure for measuring or removing it.
    - The design uses 700 Hz modulated LEDs with synchronous detection, and
      the layout is meant "to prevent any stray coupling of signals
      synchronous with the modulation of the light source into the detection
      circuitry". Any coupling that remains would appear as exactly this kind
      of constant, gain-proportional offset.
    - **Implication [ours]:** offset and sensitivity both scale with gain, so
      the offset in Chl units (offset V ÷ sensitivity V per µg/l) is a fixed
      per-unit constant at any gain. That matches a per-unit Spray floor that
      is flat with depth. Whether CUGN subtracts this offset is undocumented;
      the data (Section 3, sp013 file) say it doesn't.
  - **Not ambient light:** "ambient light will not be a concern when the
    instrument is capped and operated with a pump", which is the Spray
    configuration. With an open volume, ambient light "will not contribute
    an offset", only noise.
  - **Not temperature:** "The instrument is very stable with temperature and
    time … The overall temperature coefficient of the instrument is less
    than 0.2%/°C." That is under 2% of signal over the ~10 °C surface-to-deep
    range, far too small for a 0.15 mg m⁻³ offset.
  - **Ageing:** "about 10% reduction in sensitivity after 5000 hours of
    operation" (lamp output and scratched windows).
  - **Calibration:** "Specified sensitivities and ranges are nominal values.
    Instrument should be calibrated for quantitative measurements." The
    sensor "is adjusted at the factory for the nominal range and
    sensitivity". It gets no factory dark count and no per-unit calibration
    sheet as ECO sensors do.
  - **Acetone:** "Never immerse the instrument in acetone solutions or pump
    acetone into the sensing volume, which will result in damage." So the
    Davis et al. 2008 acetone calibration must hold the standard in a
    separate cuvette at the optics. The geometry of that calibration differs
    from the in-water geometry, through cuvette walls versus the capped flow
    path. This is consistent with an in-water zero the calibration doesn't
    capture [ours; inference, not stated by either source].
  - There is no Roesler/Sauzède-type global correction for Seapoint
    sensors.
- **Context:**
  - The CUGN repeats 0–500 m dives on CalCOFI lines 66.7, 80 and 90 [read].
  - Rudnick's slides say sensors are calibrated "by profiling next to CalCOFI
    stations" [snippet].
  - An AGU OSM 2020 abstract mentions an offset + gain against MODIS for a
    fluorescence climatology [snippet]. That is a research product, not the
    published data, which carry no such step (history above).

**How CUGN calibrates the Seapoint: Davis et al. 2008** [read, methods
section supplied by the user]. Davis et al. 2008,
"Glider surveillance of physics and biology in the southern California Current
System", L&O 53(5, part 2):2151, doi:10.4319/lo.2008.53.5_part_2.2151.
- **A lab calibration with acetone dilutions, not an in-situ one.** "In the
  laboratory, before and after each glider mission, we measured the optical
  response of the fluorometer to serial dilutions of pure Chl a (Sigma C6144)
  in 90% acetone contained in a cuvette with an 11-mm light path."
- **Gain stability:** "only small changes in fluorometer response (a mean
  change of 9% with a 95% confidence limit of 8%) after up to 97 d at sea,
  reflecting long-term stability and negligible effects of biofouling."
  Offset (zero) stability is not reported.
- **The units are DCFE, not Chl:**
  - "we report them in dissolved Chl a fluorescence equivalents (DCFE). A
    DCFE is defined as the fluorescence signal produced by a 10 µg L⁻¹
    solution of pure Chl a in 90% acetone."
  - "For in vivo fluorescence of naturally occurring phytoplankton in
    seawater, measured by a Seapoint fluorometer with excitation centered at
    470 nm and emission at 685 nm …, one DCFE corresponds very approximately
    to 1 µg L⁻¹ phytoplankton Chl a."
  - The authors stress that "the complex fluorescence vs. biomass relation is
    yet to be clarified … this does not directly relate our measurements to
    phytoplankton biomass".
- **Plumbing:**
  - "plumbing optics into the exhaust stream of the CTD" (the Sea-Bird 41CP
    pumped flow path) prevents biofouling.
  - Sensors run "only during ascent".
  - Profiles go to 500 m or the bottom.
- **No in-situ dark or deep-offset step** is described, which agrees with the
  processing history of the 2022 file.
- **Implications:**
  1. The published `chlorophyll_a` (mg m⁻³) is presumably DCFE relabelled as
     Chl, assuming 1 DCFE ≈ 1 mg m⁻³. That assumption is "very approximate"
     and has no in-vivo or regional correction. The Sauzède/Roesler ratios
     were derived for ECO factory calibrations, so they have no defined
     meaning for DCFE.
  2. The zero comes from acetone in a cuvette, not from the sensor in the
     flow tube in seawater. **Hypothesis (untested, no literature found):**
     the in-water zero differs from the cuvette zero because of the enclosed
     flow-path geometry, i.e. stray light or reflections in the CTD exhaust
     tube. That would give a sensor-specific, nearly constant floor like the
     one we see (0.15–0.35, flat with depth, drifting slowly), and would
     explain why only Sprays have it.
  3. A gain calibration exists and is stable to ~9% per mission. The offset
     is the uncalibrated part, which is what we observe.
  4. **Acetone standards are not recommended for in-situ fluorometers.**
     Earp et al. 2011 [read]: Chl-a in 90% acetone is the benchtop standard,
     "However, this approach is not used for in situ fluorometers because
     absorbance by in vivo Chl-a is shifted 8-10 nm to the longer
     wavelengths compared to solvent extracted Chl-a." The DCFE gain is
     therefore not an in-vivo Chl gain. Davis et al. say as much ("very
     approximately"). Earp et al. recommend instead:
     - fluorescein for linear scale-factor calibrations (2.5% repeatability);
     - a solid standard (Plexiglas Satinice plum) for pre- and
       post-deployment drift checks (≤ 1% over 18 days);
     - a zero in two parts: "a dark signal (with the sensors covered in
       black electrical tape and submerged in MilliQ), followed by … a 2 L
       ultrapure water blank".

     They also note scale factors "may change when … the original
     calibrations were conducted prior to the particular instrument being
     incorporated into a measurement platform", which agrees with Cetinić
     2009.

**How others use Spray fluorescence: Zaba et al. 2021** [read; Spray and
Seapoint, CalCOFI line 80, 2017]. The authors kept fluorescence in raw
**fluorometer volts** throughout: "Fk is the in situ fluorometer reading for a
discrete depth bin in units of volts". No dark subtraction and no Chl
conversion; data were binned to 10 m. Spray fluorescence used as a relative
index, comparing sections within one deployment, needs no dark correction.
Absolute Chl across sensors and platforms, as we need, does.

**What this means for us:** the floor in our DAC data (CA Spray median ~0.16,
up to 0.35) is the raw Seapoint electronic zero. It differs per unit and drifts
within a mission. In principle it should be removed, as Argo removes an ECO
dark. The open problem is the surface (Section 7).

## 4. Slocum and other ECO-based gliders

- **Standard reference:** Cetinić et al. 2009, "Calibration procedure for
  Slocum glider deployed optical instruments", Optics Express 17:15420
  [read]. Two ECO fluorometers mounted on Slocums off southern California.
  - **Dark counts (sensor taped, glider immersed in Milli-Q):**
    - unit R: 50–53 counts vs factory 50;
    - unit H: 53–58 vs factory 60;
    - in the field, unit H read 10–20% below factory.
    - "Observed offsets from the factory calibration dark … may result from
      the different procedure … as well as the fact that the instruments were
      not mounted within the glider bodies when the factory calibrations were
      performed."
  - **No temperature effect:** in the lab at 16, 20 and 25 °C, "no trend
    associated with temperature was observed". In the field to 40 m: "no
    significant temperature or pressure dependency". This corrects the
    earlier snippet-based claim in this note; Xing 2017 cites it the same
    way.
  - **Mounting changes the gain:**
    - Scale factors from a local culture were 0.0305 and 0.0293 µg L⁻¹
      count⁻¹ vs factory 0.0131 and 0.0121, i.e. "up to 3 times higher".
    - For a stand-alone ECO triplet the factory vs lab difference was "only
      5%", which "suggests that large differences between scale factors are
      due to the placement of the instrument in the body of the glider".
  - **Biofouling:** a biofilm on the windows that fluoresces at the detector
    wavelength raises readings. They interpolated the scale factor linearly
    between pre- and post-deployment calibrations.
  - **In-situ options named:** "subtracting the deep water values in case of
    chlorophyll fluorescence", side-by-side instrument packages, or
    satellites (unreliable in coastal water).
  - **Relevance to Spray:** this is published evidence that integrating a
    fluorometer into a glider body changes its calibration, by up to 3× for
    the gain and 10–20% for the dark, compared with a stand-alone
    calibration. It supports the Spray hypothesis in Section 3 that the
    flow-tube mounting sets an in-water zero the cuvette calibration doesn't
    see.
- **IOOS DAC Slocum data:** factory dark only, with QARTOD gross-range flags
  [ours].
- **Shelf Slocums** often never reach 300 m. The options are a mission
  minimum (AlterEco), bottles, or the factory dark.
- **Long-term stability:** an ECOPuck stability study found scale factors
  stable across missions and recommends the Roesler factor of 2 at the user
  level [snippet].
- **Our data:** Slocum deep readings are small (median 0.033; ~0.05 in Pacific
  NW/OOI water) [ours]. They behave like Argo ECO darks, so the Argo chain
  applies directly.
- **Deep "blank" vs measured blank, Carvalho et al. 2020** [read; FIRe
  variable-fluorescence sensor on a Slocum, coastal Antarctica, profiles to
  ~100 m]:
  - Blank sources: DOM and phytoplankton degradation products, "electronic
    artifacts (Laney et al. 2001) and the effect of scatter by water itself
    (Laney et al. 2001)". The last two "can be eliminated by improving the
    electronic and optical design".
  - "blanks should be routinely collected and subtracted … in DOM-rich, low
    chlorophyll waters the blank correction may become critical" (citing
    Bibby et al. 2008; Cullen & Davis 2003 on the importance of blanks in
    clear water).
  - Their measured DI-water blank was 39 ± 3.4 a.u., < 3% of the lowest
    sample signal. Filtered-seawater blanks were < 5% of Fm at typical
    upper-ocean Chl.
  - **Deep values overestimated the blank:** "Deep blanks, i.e., average
    signal in deep waters where we expect to find no phytoplankton, have
    been previously used when there is no chance to collect discrete in situ
    blanks … we found that the average 'blank' signal at depth was higher
    (~450 a.u.) than the discrete blanks ran in the lab (~330 a.u.), likely
    due to the shallow profiling (100 m)."
  - "In situ discrete water samples should be collected and analyzed in the
    lab bench before and after deployment" to get region-specific blanks.
  - Relevance: a second published case, after Argo's move away from deep
    values, where the deep reading exceeds the true blank. Their cause
    (residual Chl at 100 m) differs from the Spray case. Their list of
    possible sources (DOM, electronics, water scatter) is the same set we
    are weighing.

## 5. BGC-Argo in detail (manual v3.1, D4.2, D4.10) [read]

**Real-time dark (manual §3.2.1):**
- The deep-value assumption "does not hold in certain oceanic regions, for
  example where oxygen concentrations at depth are low (e.g., Xing et al.,
  2017, Wojtasiewicz et al., 2020). Instead, the new recommendation is that
  the minimum fluorescence value of a given profile be used."
- Profiles qualify only if `Depth_Deepest_Obs > 950 dbar` (Test 3).
- `iDARK_CHLA = MIN(RUN_MED(FLUORESCENCE_CHLA(PRES > 5 dbar)))`, window 5 at
  Coriolis.
- Before 5 qualifying profiles exist, a preliminary median is used, or the
  factory dark.
- **Test 5:** `|FLOAT_DARK − DARK_factory| < 0.25 × DARK_factory`. Otherwise
  `FLOAT_DARK_CHLA_QC = 3`, and the whole profile's `CHLA_ADJUSTED_QC` is
  set to 3. The dark is still applied: a large departure flags the data
  rather than excluding it.

**Delayed mode (manual §4.2.1; D4.2 §3.2.1):**
- "In delayed mode, it is possible to use information from the entire life of
  the float."
- D4.2's "Median" method:
  1. use profiles deeper than 800 dbar;
  2. apply a 5-point centred running median;
  3. take each profile's minimum;
  4. take the median of the minima.
- It gives slightly lower darks than the old RT method and "less negative
  values below the DCM".
- Recommended: "a large running median filter when sensor drift is present".

**Scale:**
- Roesler et al. 2017 found WET Labs ECO sensors overestimate Chl ~2× on
  average, with ~8-fold regional variation.
- v3.1 replaces the factor 2 with `PHYSIO_RATIO` from the Sauzède et al. 2025
  look-up table (default 2).
- **The manual's scope is ECO/MCOMS sensors at 470/695 nm.**

**Satellite comparison (D4.10):**
- Uses OC5 and GSM matchups for DMQC.
- "BGC-Argo floats appear to overestimate low chlorophyll concentrations."
- Delayed-mode dark + NPQ correction **improved** agreement with satellites
  at low Chl. The slope rose from 0.4 to 0.6 against OC5 and from 0.7 to 0.9
  against GSM.
- In the trade-wind (lowest-Chl) biome, Argo's error is 0.03 mg m⁻³. "The
  relatively high uncertainties for BGC-Argo can be explained by the error
  induced by the dark correction."
- For ECO floats, then, dark correction moves data toward satellites. For
  CA Sprays it moved data away from PACE (issue #27). This points to a
  sensor-specific problem, not a flaw in the general method.

**Xing et al. 2017 recommendations (p. 91):**
1. Deploy a DOM fluorometer alongside the Chl sensor and profile to at least
   1000 m.
2. Without FDOM, check the deep FChla gradient.
   - If it is negligible (< 0.01 mg m⁻³ km⁻¹), the deep offset is fine.
   - Otherwise use the minimum offset and set FChla to 0 below the minimum.
   - Minima "should be recorded for a range of profiles … and, assuming the
     sensor does not drift, use a robust value over the life of the float."
3. Error of DO vs MO against the FDOM reference (Table 3):
   - Black Sea: 0.102 vs 0.006 mg m⁻³;
   - subtropical gyres: 0.010–0.013 vs 0.003–0.004;
   - Mediterranean and subpolar North Atlantic: about equal.
4. Caveat: MO "provides the same profile as the deep-offset correction above
   the minimum of FChla, thus the very low even negative surface values may
   appear in some specific regions (e.g., the subtropical waters)".

## 6. What our pipeline does now [ours]

From fish-pace-datasets release `2026_11_26`, `claude/notes/chla-z-glider.md`,
and issue #27:
- **`dark_offset`:** a centred 3-day running median of QC-passing
  `CHLA_FLUOR` samples below 300 m, with at least 10 samples per window.
  - It uses samples rather than per-profile medians because real-time
    Slocums have ~2 deep samples per profile.
  - It is NaN if the deployment never reaches 300 m (138 of 280
    deployments).
- **Not subtracted.** Subtracting raised the night PACE/glider ratio from
  1.19 to 1.99 (Argo ~1.25), and in CA clear water up to 24×.
- **`deep_offset_flag`:** deep reading > 0.2. Flagged rows are dropped in
  the hackweek runs.
- **Issue #27 tests:**
  - Argo profile minimum vs deep value: nearly the same. The profile minimum
    ≈ the deep value in these data.
  - Deep slope from 300 to 1000 m: +0.0012 per 100 m in the CA Current. That
    is ~1/6 of what a temperature dark would need, so temperature was set
    aside.
  - The deep offset by platform: Spray median 0.159, Slocum 0.033, Seaglider
    0.048.
  - Refits that drop Sprays or offsets > 0.1 helped only a little.
  - Dropping glider bins ≥ 100 m recovered Argo-level pooled skill.

## 7. The open problem: why subtraction overcorrects the Spray surface

Facts:
- The Spray floor is an unremoved electronic zero (Section 3).
- In CA clear water at night, the Spray surface ≈ the floor (0.164 vs 0.159,
  issue #27), while PACE and Argo (same box) say Chl ≈ 0.07–0.1.
- A DCM is clearly visible (0.39 at ~80 m), so the sensor responds.

| Explanation | Evidence | Literature |
|---|---|---|
| **A. The nominal Seapoint gain and the ECO-derived Sauzède ratio don't fit; the surface agreement without dark is two errors cancelling** | Davis et al. 2008: Spray values are acetone-calibrated DCFE, with 1 DCFE taken as "very approximately" 1 µg L⁻¹ Chl, so the in-vivo gain is unknown. No published chain exists for DCFE → Chl → physiological ratio. Without the dark, the PACE/glider ratio is flat at ~1 across Chl bins (#27), as if offset and gain were jointly tuned by chance. With the dark it climbs from 1.6 to 24, so a gain change alone can't fix it | The Southern Ocean glider study's bottle fit gave slope 4.1 and intercept −0.21: factory calibrations can be far off in both. The SOP and GliderTools recommend a bottle regression |
| **B. Deep red fluorescence (FDOM) adds to the deep floor, so the deep floor exceeds the true zero** | The Spray minimum sits at 100–200 m, ~0.01 below 400–500 m, and the deep slope is positive (Section 3; #27). That is the Xing shape, but it accounts for only ~0.01–0.02 of a 0.15 gap. Slocums in the same water read ~0.05 | Xing 2017 MO / FDOM methods; Argo uses the profile minimum. Expected effect: ≤ 0.02 here |
| **C. Temperature- or pressure-dependent dark** | Deep slope ~1/6 of what is needed (#27). The sp013 deep floor tracks deep temperature weakly (r 0.42) over a tiny range | Xing 2017: newer sensors don't show it; Argo ignores it; Cetinić 2009 measured none on glider ECOs; the Seapoint manual gives < 0.2%/°C. Not supported |
| **D. Non-linear or low Seapoint response near zero** (e.g. an offset that depends on signal level, or electronics) | Would explain surface ≈ floor at Chl 0.07. Untested; no literature found | The Seapoint manual gives a minimum detectable level of 0.02 µg/l and a gain-proportional electronic offset of unspecified size; nothing on linearity near zero. Would need bench data or a CalCOFI comparison |

Most likely: A, with B as a small extra term. A and D both imply that **the
dark and the gain must be fitted together against reference Chl**, not
estimated separately.

## 8. Our approach vs published practice

| What we did | Matches | Differs from | Comment for refinement |
|---|---|---|---|
| Dark from samples below 300 m | Southern Ocean gliders 2017 ("median fluorescence below 300 m"); GliderTools (300–400 m); old Argo RT (deep values) | Current Argo: profile minimum on ≥ 950 dbar profiles; D4.2: minima of profiles > 800 dbar | Sprays reach only 500 m, so the Argo depth test can't be met; Argo keeps the factory dark when profiles are too shallow. Spray minima sit ~0.01 below the deep value, so switching to the minimum changes little (#27 agrees) |
| Median statistic | D4.2 "Median" method; Southern Ocean 2017 | GliderTools percentile (5th in code, "95th" in the paper) | Fine. A robust statistic is the consensus |
| 3-day running window | D4.2: "large running median filter when sensor drift is present"; Xing: a robust value over the float life if no drift | Argo RT: one fixed dark from the first 5 profiles | Drift is real on Sprays (sp013 0.34 → 0.30; sp020 0.28 → 0.17 → 0.20), so a running window is justified. Consider a longer window (e.g. 10–15 days) to cut noise; Argo prefers stability |
| Keep the dark as a column; flag > 0.2 | Argo Test 5 flags a dark that differs > 25% from factory, with QC 3 for the whole profile | Argo still subtracts the dark when flagged | No factory dark exists for Seapoint, so a fixed threshold is our only option. Keeping both raw and corrected columns is good DMQC practice |
| Subtract before the Sauzède ratio (planned) | Argo order: dark → scale → NPQ → physiological ratio | — | Correct order. But the Sauzède ratio is defined for ECO sensors; applying it to Seapoint data has no published basis |
| Profile-minimum test | Argo v3.1 RT; Xing MO; D4.2 | Xing MO also sets values below the minimum to 0 | Done in #27; little change, consistent with Xing (MO ≈ DO where the minimum is near the profile bottom) |
| Deep-gradient check (+0.0012 per 100 m ≈ 0.012 per km, CA) | Xing's test: DO is valid if the deep gradient is < 0.01 mg m⁻³ km⁻¹ | — | **CA and Pacific NW are just above Xing's threshold**, similar to Xing's subtropical gyres (0.014–0.018). By Xing, the minimum offset is preferred there, but the expected difference is only ~0.01 |
| Set temperature aside | Cetinić 2009 measured no temperature or pressure effect on glider ECO darks (16–25 °C lab; field to 40 m); Xing 2017 ignores temperature; Argo has no temperature term | Proctor & Roesler 2010 (older sensors) | Well supported for ECO. Not documented for Seapoint, but our data argue against it too |
| 3-day running dark rather than one value per mission | Profile-specific darks (Thomalla 2018; Ryan-Keogh & Smith 2021, as cited by Mitchell 2024) allow for drift | Mission-specific darks (Ross 2017; Mitchell 2024), used when not every profile reaches a dark zone | Mitchell 2024 frames this as the field's main choice: per profile if every profile reaches a dark zone, per mission otherwise. A 3-day window is in between and suits drifting Sprays |
| Night comparison against satellite (PACE) and Argo | D4.10 uses satellite matchups (OC5, GSM) for Argo DMQC; Mayot 2017 calibrated glider fluorometers against satellite (Lavigne 2012), night profiles 22:00–02:00 only, and found it close to the HPLC calibration | D4.10 found dark correction improved agreement; ours made it worse for Sprays | The contrast is evidence of a Spray-specific calibration problem (Section 7 A/D), not a flaw in dark correction itself |
| Drop glider bins ≥ 100 m (or where fluorescence < k × dark) | D4.10: the dark is the dominant error at low Chl; Xing MO zeroes data below the minimum | Argo doesn't mask by depth; it flags | No published standard for masking. A defensible statement is that bins where the dark is a large share of the signal carry dark-dominated error (D4.10). A signal-to-dark rule is closer to Argo-style QC than a fixed depth; a depth rule is needed where no dark exists |
| Not subtracting the dark for Sprays | — | All published methods subtract a dark | Only defensible together with a reference calibration showing that raw Spray values match Chl (they do vs PACE/Argo in #27). Better: fit offset + gain per sensor type against Argo/CalCOFI (Section 9) |

## 9. Suggested next steps (ordered)

1. **Fit offset and gain together for Sprays against reference Chl**, as in
   bottle regressions (SOP, GliderTools, Southern Ocean 2017, Mayot 2017):
   - **Reference:** CalCOFI bottle Chl on lines 66.7/80/90 (CUGN runs the same
     lines, and Rudnick calibrates "by profiling next to CalCOFI stations"),
     or night Argo `CHLA_ADJUSTED` in the same box. Use PACE only as a check,
     to avoid circularity.
   - **Model:** `Chl_ref = g × (CHLA_spray − d)`. Free `d` vs `d` fixed at
     `dark_offset`: if the free fit gives `d ≈ dark_offset` with a larger
     `g`, explanation A holds.
   - **Precedent: Mayot et al. 2017.** After removing the deep median, the
     free intercept against HPLC was statistically zero, so only the slope
     was applied. Use their matching rules: same day, within 35 km, density
     difference < 0.03 kg m⁻³, night profiles 22:00–02:00 for gliders, with
     a satellite fit (Lavigne 2012) where no bottles exist. If the Spray
     intercept is significantly non-zero after subtracting `dark_offset`,
     the deep floor is not the in-water zero (Section 7 D).
   - Fit per deployment or per sensor serial number. The Spray file gives the
     model but not the serial; check the DAC `instrument_fluorometer`
     attributes.
2. **Don't apply the Sauzède ratio to Spray data** without a reference fit.
   It is calibrated for ECO factory scales.
3. **For ECO gliders (Slocum, Seaglider), adopt the Argo chain as is:**
   - profile-minimum dark (or a below-300 m median where the minimum ≈ the
     deep value);
   - a running window for drift;
   - subtract at all depths, then the Sauzède ratio.

   Their darks are small (median 0.03–0.05), so this should behave as it
   does for Argo. Check against PACE as D4.10 does.
4. **Keep a signal-to-dark mask in the paper's QC**, citing D4.10 for why
   dark-dominated bins are unreliable. Keep the < 100 m depth rule for
   deployments with no dark.
5. **If FDOM channels exist** (Slocum FLBBCD in the CA Current), test Xing's
   FDOM method to bound explanation B.
6. **Contact CUGN (Rudnick lab, Scripps)** for the per-unit Seapoint offsets.
   Davis et al. 2008 describe the gain calibration (acetone dilutions, DCFE)
   but not the zero. Questions to ask:
   - Is the published `chlorophyll_a` DCFE with 1 DCFE = 1 mg m⁻³?
   - Is the acetone-blank zero subtracted?
   - Have they seen the deep floor, and does it vary by unit?
   - Do they keep pre- and post-mission calibration files?

## Sources

Read in full (primary):
- BGC-Argo QC manual for chlorophyll-a, **v3.1, 1 July 2026**, Schmechtig et
  al., doi:10.13155/35385:
  <https://archimer.ifremer.fr/doc/00243/35385/132386.pdf>
- Euro-Argo RISE D4.2, "Recommendations for enhancement of CHLA QC methods":
  <https://www.euro-argo.eu/content/download/157287/file/D4.2_v1.0.pdf>
- Euro-Argo RISE D4.10, "Report on use of remote sensing to improve delayed
  mode QC": <https://www.euro-argo.eu/content/download/157290/file/D4.10_v1.1.pdf>
- Xing et al. 2017, L&O Methods 15:80–93, doi:10.1002/lom3.10144
  (PDF: <https://pace.oceansciences.org/docs/lom310144.pdf>)
- Gregor et al. 2019, GliderTools, Front. Mar. Sci.:
  <https://www.frontiersin.org/articles/10.3389/fmars.2019.00738/full>;
  code: <https://github.com/GliderToolsCommunity/GliderTools/blob/master/glidertools/optics.py>
- Southern Ocean glider optics, Front. Mar. Sci. 2017:
  <https://www.frontiersin.org/journals/marine-science/articles/10.3389/fmars.2017.00034/full>
- OceanGliders Chl *a* SOP source: <https://github.com/OceanGlidersCommunity/Chla_SOP>
- Spray: mission catalogue <https://spraydata.ucsd.edu/catalog/frsq_22501301/>;
  full-resolution file
  <https://spraydata.ucsd.edu/data/frsq/mission_nc_traj_prof/SPRAY-FRSQ-22501301-sp013-20220513T1730.nc>;
  CUGN Line 56 metadata <https://spraydata.ucsd.edu/erddap/tabledap/binnedCUGN56.das>
- Mitchell et al. 2024, L&O Methods 22:149–158, doi:10.1002/lom3.10597
  (`references/Limnology   Ocean Methods - 2024 - Mitchell - ….pdf`)
- Cetinić et al. 2009, Optics Express 17:15420 (`references/oe-17-18-15420.pdf`)
- Zaba, Franks & Ohman 2021, JGR Oceans, doi:10.1029/2020JC016602
  (`references/JGR Oceans - 2021 - Zaba - ….pdf`)
- Mayot et al. 2017, JGR Oceans 122:9999–10019, doi:10.1002/2016JC012052
  (`references/JGR Oceans - 2017 - Mayot - ….pdf`)
- Carvalho et al. 2020, "FIRe glider: Mapping in situ chlorophyll variable
  fluorescence with autonomous underwater gliders", L&O Methods 18:531–545,
  doi:10.1002/lom3.10380 (`references/Limnology   Ocean Methods - 2020 - Carvalho - ….pdf`)
- Earp et al. 2011, "Review of fluorescent standards for calibration of in
  situ fluorometers: Recommendations applied in coastal and ocean observing
  programs", Optics Express 19(27):26768 (`references/oe-19-27-26768.pdf`)
- Seapoint Chlorophyll Fluorometer user manual (Seapoint Sensors, 4/97),
  `references/scf_um_user_manual.pdf` (also <http://www.seapoint.com/pdf/scf_um.pdf>)
- Davis et al. 2008, L&O 53(5, part 2):2151, methods section (supplied by the
  user): <https://aslopubs.onlinelibrary.wiley.com/doi/abs/10.4319/lo.2008.53.5_part_2.2151>
- Ours: [fish-pace/fish-pace-datasets#18](https://github.com/fish-pace/fish-pace-datasets/pull/18),
  release [2026_11_26](https://github.com/fish-pace/fish-pace-datasets/releases/tag/2026_11_26),
  [`claude/notes/chla-z-glider.md`](https://github.com/fish-pace/fish-pace-datasets/blob/main/claude/notes/chla-z-glider.md),
  [fish-pace/2026-go-bgc-hackweek#27](https://github.com/fish-pace/2026-go-bgc-hackweek/issues/27)

Search snippets only (not opened; check before citing):
- Rollo et al. 2020, JGR Oceans: <https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2019JC015804>
- Sea-Bird Application Note 54 (Seapoint setup in Seasoft): <https://calcofi.org/downloads/Instrument%20Manuals/SeaBird/Seapoint_appnote54.pdf>
- Rudnick, Spray operations slides: <https://www.northerngulfinstitute.org/gulf-hypoxia/workshops/2013/presentations/D1G4P3-Rudnick.pdf>
- AGU OSM 2020 CUGN fluorescence climatology abstract: <https://agu.confex.com/agu/osm20/preliminaryview.cgi/Paper647764.html>
- AlterEco North Sea gliders, ESSD 2022: <https://essd.copernicus.org/articles/14/3997/2022/>
- Seaglider at Station ALOHA, Sci. Data 2025: <https://www.nature.com/articles/s41597-025-04622-8>
- Seaglider dataset (median below 600 m): <https://par.nsf.gov/servlets/purl/10088004>
- ECOPuck long-term stability: <https://www.researchgate.net/publication/400400858_Understanding_the_stability_of_the_ECOPuck_optical_sensor_evaluation_of_long-term_ocean_glider_data_streams_across_decades>
- Black Sea DCM with BGC-Argo, BG 2021: <https://bg.copernicus.org/articles/18/755/2021/>
- FDOM vs AOU, North Pacific: <https://www.nature.com/articles/srep05292>
- ECO Triplet user guide: <https://www.whoi.edu/fileserver.do?id=199126&pt=2&p=207009>
