# Handoff

Rolling session state for agents working in this repo. Read this first.

## Repo

Materials from the 2026 GO-BGC Hackweek CHLA-Z project (Aug 18–21, 2026), run
by Eli Holmes, and now the AGU26 poster built from that work. The model code
and the CHLA-Z product live in fish-pace/chla-z-modeling and fish-pace/chla-z
(https://fish-pace.github.io/chla-z/). Training data: fish-pace-datasets
release `2026_11_26` (Argo, OOI, IOOS gliders, 280 glider deployments).

## State (2026-12-04)

**AGU26 poster is final and merged** (Eli, 2026-12-04: "good enough"):
PR #32 merged to `main` (closes #27), tagged **`poster-v2`** (the PDF sent
to print; `poster-v2-first-print` is the earlier 2026_11_24 print). Build: `make` in `poster/`; one 44 × 44 in page (AGU maximum),
printing at posternerd.com. Checked 2026-12-04: 1 page, 3168 pt square,
fonts embedded, figures ~300 ppi at print size, QR code vector.

- **No spare line in columns 2 and 3.** Blocks move whole; check
  `pdfinfo poster.pdf` after any edit. Cuts of Eli's text are her call.
- Layout and why: [notes/poster.md](notes/poster.md); each block's header
  comment records its run, numbers and Eli's decisions.
- Blocks: Intro (defines open ocean > 1000 m, slope 200–1000 m, shelf
  < 200 m) · Data · Methods · 1. Does hyperspectral help? · 2. Does it work in
  coastal waters? (with "Do glider data help?") · Key Findings. Next Steps
  block cut for space (file kept). Metric is r² (squared correlation)
  everywhere; Figure 3 is MAPD by 10 m bin and platform.
- Block 1 runs: `split_design/run_hyperspectral_all.py` (all platforms,
  final glider processing) → `runs/hyperspectral-all-2026_11_26`; Table 1 is
  trained on profiles with both PACE and OLCI, own platform type code, r² by
  water depth (r² computed inline; `score_hyperspectral_all.py` prints
  1 − SSE/SST, not r²). PACE-172 ≥ OLCI-11 everywhere, up to +0.04.
- Block 2 runs: `runs/platform-glider-2026_11_26-final` (design
  `argo_bias`, final glider config: argo_7d dark, DL/2, Spray own offset,
  no Sauzède ratio for Spray). Table 3 = without vs with glider training
  (`no_glider_train`). Framing (Eli): coastal training data are needed to
  predict coastal profiles; having sampled a region is part of the point.
  Error metrics by depth: `split_design/error_by_depth.py`.

## Open threads

- **`poster/analysis/` has no dependency file** (numpy, pandas,
  scikit-learn, joblib); `poster/requirements.txt` covers the figure build only.
- **README** has no "Reuse and citation" section (raised once, 2026-12-04).
- **For the paper, not the poster** (Eli, 2026-12-03):
  - area of applicability (Meyer & Pebesma 2021) to show where predictions
    extrapolate in predictor space, in place of region hold-outs (Eli is
    dubious of out-of-sample extrapolation);
  - hyperspectral-all results not yet written into the paper note;
  - gliders also help OOI (held-out r² +0.02–0.04, shelf/slope 0–100 m);
  - deep glider MAPD dip in Figure 3 unchecked (probably the DL/2 fill).
- Older glider QC findings: [notes/paper-leakage-and-ooi-sites.md](notes/paper-leakage-and-ooi-sites.md)
  §12a–b, #27 comments. Runs in `~/shared-public/chla-z/split-design/runs/*2026_11_26*`.

- **Physics inputs** (#23, Eli later, not for the poster): Argo GLORYS12
  fetch (`physics_pilot/extract_glorys_argo.py`; rerun to resume, then
  `--retry-failed`), then the pilot rerun with the QC'd data.
- **Shelf skill to the bottom** (#24, paper): integrate Chl *a* to the
  seafloor, not to 200 m.
- **Glider dark offset**: Argo-style whole-track dark subtracted
  (memory `glider-chla-sauzede-only`).
- **Bloom prediction test** (Eli): later; paper note §5, §11.
- **OOI QC in the release**: fish-pace/fish-pace-datasets#13.

## Notes

- `notes/paper-leakage-and-ooi-sites.md` §13: 4DMED-Sea comparison (#28,
  from main); `notes/glider-chl-deep-offset.md`: glider deep-offset
  literature (PR #30).

- [notes/paper-leakage-and-ooi-sites.md](notes/paper-leakage-and-ooi-sites.md):
  results for the paper, not on the poster (leakage, OOI site offsets,
  platform test, SOCA metrics; §11 gliders).
- [notes/rebuilt-data-2026-11.md](notes/rebuilt-data-2026-11.md): rebuilt
  training data, OLCI matchups, suspect Pioneer data.
- [notes/hackweek-experiments.md](notes/hackweek-experiments.md): what each
  participant tested; SOCA2024 facts.
- [notes/poster.md](notes/poster.md): how the poster is built.

Facts: `PACE_OCI_L3M_RRS`/`_CHL` are gone from CMR; use `PACE_OCI_L3M_AOP`,
`_BGC`, `_KD` V3.2. A parallel session works in fish-pace-datasets; don't
edit that repo from here. The pre-release glider run is kept as
`runs/platform-glider-prerelease` (agrees with the release run to 0.01).
