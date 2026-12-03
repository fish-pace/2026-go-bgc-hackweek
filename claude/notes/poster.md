# AGU26 poster: decisions

Session A43L, Thursday 10 December 2026, 14:15–17:45 PST, Moscone Halls ABC.
The poster board number arrives by email in mid-November 2026.

## Decisions (Eli, 2026-11-03)

- **Quarto → Typst**, not MyST, HTML/CSS or LaTeX. The source should be plain
  text that renders to a print-ready PDF.
- **Location:** `poster/` in this repo.
- **Figures are reproducible:** each one is made by a script you can read.
  Captions link to the script; the plotting code is not in the `.qmd`.
- **Order of work:** setup (#2), then the story (#3), then Eli works through
  the blocks one at a time (#4).

## Design choices made while building #2

- **44 × 44 in**, AGU26's maximum (Eli, 2026-12-03; was 42, then 43, to fit the glider table).
  Boards are shared between two presenters; 44 leaves no margin on the board.
- **Figure scripts are a separate step** (`make figures`), not Quarto
  `pre-render`, because real figure scripts will be slow. Generated figures are
  committed; `poster.pdf` is not.
- **Figures are drawn at printed size** (one column is 12.5 in, at 300 dpi), so
  font sizes in points match the poster. The width is set in
  `scripts/poster_style.py` and has to stay in step with the column math in
  `typst-template.typ`: (44 − 2 margin − 2 × 0.7 gutter) / 3 − 2 × 0.5 inset = 12.53 in, rounded to 12.5 (11.8 at 42 in).
- **Roboto is bundled in `poster/fonts/`.** With system fonts, Typst on the hub
  chose Roboto *Condensed* for "Roboto", and other machines would fall back to
  something else.
- **Hand-written Typst template** in `_extensions/poster/`, not the
  `peace-of-posters` package. It needs no package download at render time and
  is about 100 lines.

## Things that look odd but are deliberate

- `poster.lua` runs `at: pre-ast`. Later than that, Quarto has already turned
  `#fig-` figures into its own node type, and the "Code:" caption link
  silently doesn't appear.
- `poster.lua` passes `qr:` to Typst as raw text, because otherwise pandoc
  escapes `qr_code.svg` to `qr\_code.svg`.
- `biblio.typ` is empty on purpose. The bibliography goes where `::: {#refs}`
  is, inside the References block, not at the end of the document.
- Authors' affiliations in the YAML must use `- ref: <id>`. A bare list like
  `[noaa, uw]` makes new affiliations named "noaa" and "uw".

## Open

- Authors: only Eli is real so far. Whether and how hackweek participants are
  co-authors is Eli's call (#3).
- The sections are the standard set (Key Points, Introduction, Objectives,
  Data, Methods, Results, Conclusions, Next Steps, References,
  Acknowledgements), with dummy text. #3 decides the actual blocks.
- Logos: none yet. The header has a QR code to the CHLA-Z website on the right.

## Layout changes, 2026-11-24

- **Page-level columns.** `typst-template.typ` sets `columns: ncols` on the
  page and places the title banner as a top float, instead of wrapping the
  body in `columns()`. Inside `columns()` a full-width float sits at the
  bottom of the column container, which ends where the tallest column ends,
  so it landed mid-page.
- **`.bottom` div** (poster.lua): full width across all columns at the foot of
  page 1, no box. Used for Acknowledgements; it must come before the column
  content in `poster.qmd`.
- **Untitled blocks**: `::: {.block}` with no `title=` gives a box without a
  header (the data map, `blocks/data-map.qmd`).
- **`code-links: false`** in the YAML hides the "Code:" caption links on the
  printed poster; `script=` stays in the source as a record of which script
  made each figure.
- **Spacing**: block inset 0.4 in (was 0.5, so a column is now ~12.1 in; figures are still drawn at 11.8 in and scale up ~2%), gap 0.5 in, `.bottom` clearance 0.4 in.
  Raw Typst `#v(0.15in)` adds space inside a block (Introduction).
- **Fitting**: overflow pushes whole blocks into the next column, then onto a
  page 2 (`pdfinfo poster.pdf | grep Pages`). `pdftotext -bbox` gives block
  positions in points to measure how much is over.
- Unused block files kept for their source notes: `existing-approaches.qmd`,
  `leakage.qmd`, `conclusions.qmd`.

## Candidate focus for a redo (Eli, 2026-12-02)

"How do the platforms compare in helping estimate CHLA-Z?" — a table of
held-out r² by water-depth class × depth band × platform (Argo, glider,
OOI), with median observed Chl *a* where the offset matters. Numbers and
caveats: notes/paper-leakage-and-ooi-sites.md §12c; script
`poster/analysis/split_design/skill_by_depth_platform.py <run>`. Rerun on the
dark-corrected glider refit (§12d) before it goes on a poster. A possible key
result, not a decision to reprint.
