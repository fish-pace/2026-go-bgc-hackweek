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
- **[unverified]** In Schmechtig et al. ("Processing BGC-Argo chlorophyll-A
  concentration at the DAC level", doi:10.13155/39468), the dark value
  (`DARK_CHLA`) is the median of the deep part of the profile. Later profiles
  are compared against it to catch drift. Check the exact depth window and
  rules in the manual.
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

## 7. Suggested next checks

1. Plot deep profiles (300–500 m) of the flagged CA Sprays against depth and
   temperature.
   - Flat with depth but varying with temperature → a temperature-dependent
     dark count, so subtract it.
   - Rising with depth → red fluorescence, so use minimum-offset or leave the
     data uncorrected.
2. Read the Spray DAC `instrument_fluorometer` metadata and ask the CUGN group
   (Rudnick lab) whether the published `chlorophyll_a` already includes an
   offset or MODIS-fit calibration. If it does, subtracting the deep value
   double-counts it, which would match the 1.19 → 1.99 jump.
3. Read the Argo manual's dark section and Xing et al. (2017) in full, and
   decide between deep offset and minimum offset for the flagged deployments.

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
