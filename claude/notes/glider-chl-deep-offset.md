# Correcting the deep (dark) offset in glider chlorophyll fluorescence

Research note, 2026-12-02. Question: how do people correct the non-zero deep
signal in glider chlorophyll fluorescence, especially on Spray and Slocum
gliders, and is there a standard method?

**How this was researched.** This session's network allows only GitHub and
web search. The publisher sites (Wiley, Frontiers, Copernicus), Ifremer/Argo
docs, doi.org, the rendered OceanGliders SOP site, Spray ERDDAP and AGU
abstracts could not be opened. Each claim is marked by source:

- **[read]**: read in full (GitHub-hosted sources).
- **[snippet]**: taken from search-result text only; worth checking against
  the paper.
- **[unverified]**: background knowledge that wasn't checked here.

## Short answer

- **No single standard exists for gliders.** The OceanGliders Chl *a* SOP is
  still a draft. It recommends a deep-offset ("dark count") correction "when
  possible" but sets no depth window, statistic or time scale. Its Slocum,
  Spray and Seaglider sections all say "input from expert needed" [read].
- **The common practice** is to assume no Chl *a* at depth, estimate the
  in-situ dark value from deep samples, and subtract it from the whole
  profile. The choices that vary between groups are:
  - **Statistic:** deepest value, minimum, median, mean, or a low percentile.
  - **Depth window:** for example, 300–400 m, below 300 m, or below 600 m.
  - **Time scale:** per profile, a running window, or per deployment.
- **The closest thing to a standard comes from BGC-Argo**, not gliders. Argo
  uses a deep-offset correction (Schmechtig et al.). Xing et al. (2017) showed
  where it fails and proposed two alternatives: a "minimum-offset" method and
  an FDOM-based method. Glider groups usually cite these.
- **Spray:** I found no published Spray/CUGN dark-offset procedure. The one
  CUGN chlorophyll climatology abstract describes calibrating with an offset
  and gain fitted against MODIS-Aqua chlorophyll, not with a deep dark value
  [snippet]. California Current Sprays in the IOOS DAC read 0.1–0.35 mg m⁻³
  below 300 m, flat with depth and drifting within a deployment (our own
  check, below).
- **Slocum:** the ECO puck manufacturer dark count is applied first, then an
  in-situ deep correction is added in delayed mode. Cetinić et al. (2009) is
  the standard Slocum optics calibration reference. It found dark counts
  depend on temperature [snippet].
- **Why our subtraction fails (Section 7).**
  - CUGN Sprays carry a Seapoint fluorometer, which has no factory dark, not
    an ECO puck. The deep floor of ~0.15 is most likely part of Scripps'
    offset-and-gain calibration, not a dark to remove again. This is
    unconfirmed: ask CUGN or read the Spray processing metadata.
  - When the deep value is about the size of the surface signal, groups
    don't subtract a better dark. They either fit offset and gain together
    against bottles or Argo, or keep only bins well above the offset. Our
    rule of keeping only glider bins shallower than 100 m is the second
    approach.

## 1. Why the deep value isn't zero

The ECO-type fluorometers on Slocum, Spray and Seaglider compute
`Chl = SF × (counts − DC)`, with the scale factor SF and dark count DC from
the factory [read, OceanGliders SOP sensors section]. The in-situ deep reading
differs from the factory DC for several reasons:

1. **Dark-count drift or mounting effects.** The factory DC is measured in the
   lab with the detector taped over. The value in the water differs between
   units, after integration and over time [snippet, IMOS; OOI forum].
2. **Temperature dependence of the dark count** [snippet, Cetinić et al.
   2009]. A deep, cold dark value may not equal the dark value in warm
   surface water. Our pipeline note lists this as one possible reason why
   subtracting the deep value overcorrects (Section 5).
3. **Deep "red fluorescence" from non-algal matter (humic-like DOM).** This
   signal rises with depth instead of staying constant. It is strong in
   low-chlorophyll gyres and the Black Sea, and reported in low-oxygen water.
   Here the deep-offset correction gives non-zero or negative values [snippet,
   Xing et al. 2017; Black Sea BGC-Argo paper 2021].

## 2. Methods in use

| Method | What is subtracted | Who / where | Notes |
|---|---|---|---|
| Factory DC only | Manufacturer dark count | IOOS DAC real-time data; most raw glider data | No in-situ correction |
| Deep offset, per profile | Deepest value or deep minimum of each profile | BGC-Argo heritage (Schmechtig et al.); many glider papers [snippet] | Simple. Fails when deep red fluorescence is present (Xing 2017) |
| Minimum-offset (Xing et al. 2017) | Profile minimum below the DCM; values below the minimum set to 0 | BGC-Argo floats without a CDOM sensor | Partly fixes the deep-red problem; can bias surface values low [snippet] |
| FDOM-based (Xing et al. 2017) | Regression of Chl fluorescence on FDOM below the Chl minimum, extrapolated up the profile | Floats/gliders with an FDOM sensor | Recommended by the OceanGliders SOP for checking deep red fluorescence [read] |
| Deployment-wide deep percentile | 5th percentile between 300 and 400 m over the arrays passed in | GliderTools `fluorescence_dark_count` [read, code] | Negative values clipped to 0. No night filter. Backscatter uses 200–400 m. Applies only to deployments deeper than 300 m |
| Deployment-wide deep median | Median below 600 m, per deployment | Seaglider dataset (NSF PAR record) [snippet] | |
| Deep median below 300 m | Median fluorescence below 300 m | Southern Ocean glider study, Frontiers 2017 [snippet] | |
| Mission minimum (delayed mode) | Factory DC, then the minimum Chl per profile across the mission | AlterEco North Sea Slocums, ESSD 2022 [snippet] | Shelf. Not usable in near-real-time |
| Bottle / CTD intercalibration | Offset and gain from regression against HPLC or CTD-fluorometer casts | OceanGliders SOP, the main recommendation [read] | Needs samples at deployment and recovery. The SOP also asks for one full-depth cast just before recovery |
| Satellite fit | Offset and gain fitted against MODIS-Aqua surface Chl (night, upper ~25 m) | CUGN Spray climatology abstract; a Seaglider study [snippet] | The offset is absorbed into the fit, so no deep assumption is needed |

GliderTools details [read, `glidertools/optics.py`]:
- The fluorescence function's docstring says "calculated from the
  user-defined percentile between 300 and 400m". The default is
  `percentile=5`. A search summary quoting the paper says "95th percentile";
  check the Gregor et al. (2019) paper if it matters.
- It works on flat arrays with no dive index, so passing a whole deployment
  makes it deployment-wide.
- `find_bad_profiles` is a separate per-dive screen. It flags dives whose
  deep median is far above the mean across dives.

## 3. Spray specifics

- **CUGN Sprays carry a Seapoint Chlorophyll Fluorometer (SCF), not a WET Labs
  ECO puck** [snippet]. Sources: the spraydata.ucsd.edu mission catalogue
  pages (e.g. sp014 2010, sp013 2022), the CeNCOOS DAC record for sp028
  (2026), and Zaba et al. 2021 (JGR).
  - The Slocums and Seagliders in our table mostly carry ECO pucks.
  - So the Spray-vs-Slocum split in deep offset (median 0.159 vs 0.033,
    issue #27) is also a split by sensor make, and by how each group turns
    the signal into mg m⁻³.
- **How Seapoint data are converted** [snippet]:
  - The SCF outputs an analog voltage. The Seapoint and Sea-Bird
    (Application Note 54) conversion is `Chl = V × range/5 + offset`.
  - The user sets the offset after calibration, and the manual says the
    offset voltage scales with the selected gain.
  - The manual calls its sensitivities "nominal" and says users should
    calibrate before making quantitative measurements.
  - So for a Seapoint there is no factory "dark count" in the ECO sense.
    Whatever offset Scripps applies is their choice of calibration.
- **What the published product looks like** [snippet]:
  - CUGN describes `chlorophyll_a` only as "estimated from fluorescence
    measurements". The one CUGN fluorescence climatology abstract (AGU OSM
    2020) mentions an offset and gain against MODIS-Aqua.
  - A 2026 Line 56 DAC record lists a range of 0.126–1.278 mg m⁻³, so its
    lowest value is about the deep offset seen in our data.

- Spray gliders in the CUGN profile to 500 m or to the bottom
  [snippet, Rudnick et al. 2017 climatology]. The fluorometer excites at about
  470 nm and measures at 685 nm [snippet, AGU OSM 2020 abstract "A Climatology
  of Chlorophyll Fluorescence in the California Current Region"]. That
  abstract describes calibrating with an offset and gain against MODIS-Aqua.
  I couldn't read the abstract to see whether the offset is a deep dark value.
- Davis et al. (2008, L&O 53, "Glider surveillance of physics and biology in
  the southern California Current System") is the early Spray fluorescence
  reference. I found no dark-offset method stated in it [snippet only].
- No IOOS DAC or Spray ERDDAP metadata could be read here
  (`spraydata.ucsd.edu` and `erddap.cencoos.org` are blocked). Their
  `instrument_fluorometer` and `chlorophyll` attributes are the next things to
  check.
- **Our own measurements** [read, fish-pace-datasets `chla-z-glider.md`]:
  - California Current Sprays read 0.09–0.34 mg m⁻³ from 150 to 500 m. The
    values are flat with depth and drift within a deployment (sp020: 0.28 →
    0.17 → 0.20).
  - East Coast Sprays and the Slocum ru26d read 0.03–0.10.
  - A flat, drifting offset suggests a sensor or calibration offset more than
    deep red fluorescence, which would rise with depth. Plotting deep profiles
    to 500 m would test this.

## 4. Slocum specifics

- Cetinić et al. (2009, Optics Express, "Calibration procedure for Slocum
  glider deployed optical instruments") is the standard reference [snippet].
  - Field-derived scale factors were higher than factory values.
  - Dark counts varied with temperature.
  - The in-situ method it describes is to subtract deep-water values, using
    `SF × (output − dark counts)`.
- Rutgers / IOOS DAC Slocum data carry only a QARTOD gross-range flag. No
  in-situ dark correction is documented in the DAC files [read, our
  pipeline note].
- Shelf Slocums often never reach 300 m, so a deep-offset correction isn't
  possible. Options there:
  - the mission minimum (AlterEco);
  - bottle intercalibration;
  - leaving the factory DC unchanged.
- Mitchell et al. (2024, L&O Methods, Gulf of Maine Slocums, NPQ correction)
  includes a dark-count step. I couldn't read its exact rule [snippet].
- A study of ECO puck stability on long-term gliders found scale factors
  stable across missions. It recommends the Roesler et al. (2017) factor-of-2
  bias correction at the user level [snippet].

## 5. BGC-Argo, the reference most glider work follows

- **Order:** dark (deep-offset) correction, then the NPQ correction, then the
  slope (gain) correction. The slope correction was the Roesler et al. (2017)
  factor of 2, now regional factors (Sauzède) [snippet; the Argo manual was
  not readable].
- **BGC-Argo QC manual for Chl-a, v3.1, July 2026** (doi:10.13155/35385).
  These details come from Eli's reading of the manual in issue #27 and from
  search snippets of the manual and the ADMT24 report:
  - `CHLA_ADJUSTED = (FLUORESCENCE_CHLA − DARK'_CHLA) × SCALE_CHLA`, then NPQ,
    then `÷ PHYSIO_RATIO` (Sauzède 2025). The dark is subtracted at every
    depth.
  - **Real-time dark:** for each profile deeper than 950 dbar, take the
    minimum of a running median of fluorescence above 5 dbar. The float's dark
    is the median of the first 5 such minima, kept for the float's life. It
    is flagged if it differs from the factory dark by more than 25%.
  - **Delayed mode:** the dark may be re-estimated from the whole record,
    including drift.
  - **Why it changed:** Argo moved from "deep value" to "profile minimum"
    because deep fluorescence isn't zero in low-oxygen water.
- **Euro-Argo RISE D4.2** (2022, zenodo 10.5281/zenodo.7369043) [snippet]:
  - The earlier deep-value dark overcorrected and produced negative values.
  - It recommends a "median" method for delayed mode as "more stable and
    less subject to overcorrection".
- **Euro-Argo RISE D4.10** [snippet]:
  - BGC-Argo floats overestimate low Chl relative to satellites.
  - The largest uncertainty in the lowest-Chl biome is attributed to the
    dark correction.
  - So even for Argo, with darks of ~0.01, the dark dominates the error in
    clear water.
- **Xing et al. (2017)**, L&O Methods 15:80–93, doi:10.1002/lom3.10144 [snippet]:
  - Uses the minimum-offset method when the deep Chl fluorescence gradient
    is larger than 0.01 mg m⁻³ km⁻¹. Otherwise the deep-offset method is
    fine.
  - Uses the FDOM method when a CDOM sensor is present.
  - A PDF copy is hosted at `pace.oceansciences.org/docs/lom310144.pdf`.

## 6. What our pipeline does now

From fish-pace-datasets release `2026_11_26` and `claude/notes/chla-z-glider.md` [read]:

- **`dark_offset`:** a centred 3-day running median of all QC-passing
  `CHLA_FLUOR` samples below 300 m, with at least 10 samples per window. It
  uses samples, not per-profile medians, because real-time Slocum files have
  about 2 deep samples per profile. It is NaN for deployments that never
  reach 300 m.
- **Not subtracted.** On the first 20 deployments, subtracting it raised the
  night PACE/glider ratio from 1.19 to 1.99 (Argo is about 1.25). The note's
  candidate causes, none tested:
  - the temperature dependence of the dark count;
  - a dark value already removed from the published CHLA;
  - Sauzède plus the dark correction overcorrecting.
- **`deep_offset_flag`:** set where the deep reading is above 0.2 mg m⁻³
  below 300 m (mostly California Sprays). The hackweek run drops these rows
  (issue #27). The fix is deferred to fish-pace-datasets issue #19.
- **How this compares with the literature:**
  - The window and statistic are within the usual range: GliderTools uses
    300–400 m and the 5th percentile, Argo the deep median.
  - Keeping the offset as a column is defensible, since the SOP gives no
    standard.
  - If it is subtracted later, apply it before the Sauzède ratio (the Argo
    order), as the pipeline note says.

## 7. Why subtracting the deep value overcorrects, and how others handle it

Recap of what issue #27 established (2026-11-26):
- Subtracting the deep value takes the night PACE/glider ratio from ~1 to
  1.6–24, worst in the clearest water. That is the signature of too large an
  additive offset.
- The deep reading barely changes with depth from 300 to 1000 m, about 1/6 of
  what a temperature-driven dark would need. So temperature is unlikely.
- Slocums in the same Pacific water read ~0.05, so deep FDOM in the water is
  unlikely to explain the Spray values.
- Argo in the same box agrees with PACE.

What the literature offers for this situation:

| Explanation | Evidence for / against in our data | What others do |
|---|---|---|
| **A. The offset is part of the operator's calibration, not a dark.** The Seapoint has no factory dark. If Scripps converts V → Chl with an offset and gain (the AGU 2020 abstract mentions an offset + gain fit to MODIS), the published deep value is that offset, and the surface is already calibrated through it | Fits: the issue is specific to Spray; the deep floor (~0.13–0.16) matches the DAC range minimum (0.126); the surface matches PACE without subtraction; the deep value is flat with depth. **Not confirmed**: I couldn't read the CUGN processing docs | Treat each data provider's Chl as already calibrated. Don't apply a second dark. Mask deep bins instead. This is our current release choice |
| **B. Deep non-algal (FDOM / "red") fluorescence** that is absent at the surface because it is photobleached | Partly fits the shape (surface ≈ deep in clear water) but not the platform split. Humic-like FDOM does rise with AOU and peaks in North Pacific intermediate water [snippet] | Xing et al. 2017: minimum-offset, or the FDOM-based correction. The OceanGliders SOP says to check with an FDOM sensor |
| **C. A temperature- or pressure-dependent dark** (Proctor & Roesler 2010; Cetinić 2009) | Ruled out as the main cause by the depth-slope test in #27 | Usually ignored. WET Labs quotes ~10% coefficient change over 0–28 °C; IMOS cites < 1% dark drift over 2–35 °C [snippets] |
| **D. Dark-count drift over a deployment** | Present (sp020 0.28 → 0.17 → 0.20), but it doesn't explain the surface | Running-window dark (our 3-day median), or delayed-mode drift fit (Argo DM) |

Practices for a deep reading that can't be subtracted:
- **Tune the dark so that deep = 0 below a depth.** Rollo et al. 2020 (JGR,
  Iberian margin glider) set the dark 8% below the factory value so that
  readings were 0 below 150 m [snippet]. This works only if the offset is
  really a dark.
- **Recalibrate with offset + gain against bottles or satellites, so the
  intercept is fitted, not assumed.**
  - Mayot et al. 2017 (DEWEX gliders): deep median at 950–1000 m, then a
    regression against HPLC, matched on density [snippet].
  - GliderTools: Huber regression against bottles, with the intercept forced
    to zero after dark removal [snippet].
  - The Seaglider study cited in Section 2: night 0–25 m vs MODIS-Aqua
    [snippet].
  - Rudnick (SIO slides): Sprays are calibrated by profiling next to CalCOFI
    stations [snippet].
  - For us, a per-deployment night-time fit of glider Chl against Argo or
    bottles (not PACE, to avoid circularity) would estimate gain and offset
    together.
- **Leave the surface uncorrected and mask offset-dominated bins.**
  - Argo flags or discards data where the signal is near the dark.
  - Issue #27 found a depth rule (glider bins < 100 m) recovers Argo-level
    skill, and it works for the 138 deployments with no dark value.
- **Treat the dark as a source of uncertainty in clear water.** Euro-Argo
  D4.10 attributes most low-Chl error to the dark. Report a per-deployment
  dark uncertainty instead of forcing a correction.

Bottom line: no paper I found solves "deep offset ≈ surface signal" with a
better dark estimate. Groups either fit offset and gain together against
reference data, or keep only bins where the signal is well above the offset.
Our `< 100 m` rule is the second approach.

## 8. Suggested next checks

1. **Settle explanation A (highest value).** Check what the published Spray
   `chlorophyll_a` already contains:
   - The full-resolution "science quality" Spray files
     (spraydata.ucsd.edu/catalog/frsq_*) or the DAC `instrument_fluorometer`
     attributes may give the calibration equation or a raw voltage.
   - Otherwise ask the CUGN group (Rudnick lab, Scripps) whether an offset is
     applied, and whether it is fitted to satellite or CalCOFI chlorophyll.
   - If the offset is already applied, subtracting a deep dark double-counts
     it.
2. **Per-deployment offset + gain fit against Argo or CalCOFI bottles**
   (CalCOFI lines 66.7, 80, 90 overlap CUGN), not PACE. If the fitted
   intercept is ~0 and the gain is ~1, the published Spray Chl is already
   calibrated.
3. **For explanation B:** check whether any Slocum FLBBCD deployments in the
   California Current carry a CDOM channel, and whether it covaries with the
   deep Chl reading.
4. Read Xing et al. (2017), the Argo manual's dark section and Euro-Argo D4.2
   in full. All three need network access this session doesn't have.

## Sources

Read in full:
- OceanGliders Chl *a* SOP source:
  [github.com/OceanGlidersCommunity/Chla_SOP](https://github.com/OceanGlidersCommunity/Chla_SOP)
  (sections `chla_dmqc.md`, `chla_mission_execution.md`,
  `chla_sensors_integration.md`, `chla_post_recovery.md`; rendered at
  oceangliderscommunity.github.io/Chla_SOP)
- GliderTools `optics.py`:
  [github.com/GliderToolsCommunity/GliderTools](https://github.com/GliderToolsCommunity/GliderTools/blob/master/glidertools/optics.py)
- [fish-pace/fish-pace-datasets#18](https://github.com/fish-pace/fish-pace-datasets/pull/18),
  release [2026_11_26](https://github.com/fish-pace/fish-pace-datasets/releases/tag/2026_11_26),
  [`claude/notes/chla-z-glider.md`](https://github.com/fish-pace/fish-pace-datasets/blob/main/claude/notes/chla-z-glider.md)
- [fish-pace/2026-go-bgc-hackweek#27](https://github.com/fish-pace/2026-go-bgc-hackweek/issues/27)

Added in the second pass (search snippets only):
- Seapoint SCF manual: <http://www.seapoint.com/pdf/scf_um.pdf>;
  Sea-Bird Application Note 54: <https://calcofi.org/downloads/Instrument%20Manuals/SeaBird/Seapoint_appnote54.pdf>
- Spray mission catalogue (Seapoint SCF listed): <https://spraydata.ucsd.edu/catalog/frsq_22501301/>
- Zaba et al. 2021, JGR: <https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2020JC016602>
- Rudnick, Spray operations slides: <https://www.northerngulfinstitute.org/gulf-hypoxia/workshops/2013/presentations/D1G4P3-Rudnick.pdf>
- BGC-Argo Chl QC manual: <https://archimer.ifremer.fr/doc/00243/35385/60181.pdf>;
  ADMT24 report: <https://argo.ucsd.edu/wp-content/uploads/sites/361/2024/02/ADMT24_report.pdf>
- Euro-Argo RISE D4.2: <https://www.euro-argo.eu/content/download/157287/file/D4.2_v1.0.pdf>;
  D4.10: <https://www.euro-argo.eu/content/download/157290/file/D4.10_v1.1.pdf>
- Mayot et al. 2017, JGR: <https://agupubs.onlinelibrary.wiley.com/doi/10.1002/2016JC012052>
- Rollo et al. 2020, JGR: <https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2019JC015804>
- Seaglider at Station ALOHA, Sci. Data 2025: <https://www.nature.com/articles/s41597-025-04622-8>
- ECO Triplet user guide: <https://www.whoi.edu/fileserver.do?id=199126&pt=2&p=207009>
- FDOM vs AOU, North Pacific: <https://www.nature.com/articles/srep05292>

Search snippets only (not opened):
- Xing et al. 2017, L&O Methods: <https://aslopubs.onlinelibrary.wiley.com/doi/10.1002/lom3.10144>,
  PDF <https://pace.oceansciences.org/docs/lom310144.pdf>
- Cetinić et al. 2009, Optics Express:
  <https://www.researchgate.net/publication/26783906_Calibration_procedure_for_Slocum_glider_deployed_optical_instruments>
- Gregor et al. 2019, GliderTools, Frontiers: <https://www.frontiersin.org/articles/10.3389/fmars.2019.00738/full>
- AlterEco North Sea gliders, ESSD 2022: <https://essd.copernicus.org/articles/14/3997/2022/>
- Southern Ocean glider study, Frontiers 2017: <https://www.frontiersin.org/journals/marine-science/articles/10.3389/fmars.2017.00034/full>
- Seaglider dataset (median below 600 m): <https://par.nsf.gov/servlets/purl/10088004>
- Mitchell et al. 2024, L&O Methods: <https://aslopubs.onlinelibrary.wiley.com/doi/full/10.1002/lom3.10597>
- ECO puck long-term stability: <https://www.researchgate.net/publication/400400858_Understanding_the_stability_of_the_ECOPuck_optical_sensor_evaluation_of_long-term_ocean_glider_data_streams_across_decades>
- Black Sea DCM with BGC-Argo, BG 2021: <https://bg.copernicus.org/articles/18/755/2021/>
- CUGN climatology (Rudnick et al. 2017): <https://www.sciencedirect.com/science/article/abs/pii/S0079661116302075>
- Davis et al. 2008: <https://aslopubs.onlinelibrary.wiley.com/doi/abs/10.4319/lo.2008.53.5_part_2.2151>
- AGU OSM 2020 abstract: <https://agu.confex.com/agu/osm20/preliminaryview.cgi/Paper647764.html>
- OOI forum, FLORT dark counts: <https://discourse.oceanobservatories.org/t/3-wavelength-fluorometer-flort-calibrations/405>
- OceanGliders DMQC page: <https://oceangliderscommunity.github.io/Chla_SOP/sections/chla_dmqc.html>
