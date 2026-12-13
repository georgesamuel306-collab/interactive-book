# PROJECT STATUS — Arabic Educational Book Publishing Project

Written at handoff time. Read this fully before writing any code or making
any design decision. Where this document and the files disagree, trust the
files — verify, don't just read.

## 1. Project objective

Build a reusable, Python-based publishing system that turns ten Arabic
Bible-lesson explanation documents (مذكرات شرح, currently in DOCX) into one
professionally designed, visually engaging Arabic educational book —
and each lesson as a standalone document — for boys aged approximately
12–15. The explicit priority order, stated repeatedly by the project
owner, is:

**Content integrity → Arabic typesetting quality → visual design →
reliable publishing → scalability.**

The most recent, most important instruction from the owner was that
**technical correctness (RTL, fonts, DOCX validity) is necessary but is
NOT the deliverable.** The deliverable is a book that is genuinely
beautiful and engaging to a 12–15-year-old boy, benchmarked against a
real professionally designed school textbook. Do not mistake "the DOCX
opens and the bytes are valid" for "the design task is done."

## 2. Original content — availability

Ten lessons are intended. Only **one** DOCX was ever uploaded across the
whole project:

- `مذكرة_خيمة_الاجتماع.docx` ("The Tabernacle of Meeting") — PRESENT,
  in `03_Original_Content/Lessons/`.
- The other nine lessons (أستير ومردخاي، البنوة والحرية، الذبائح والأعياد،
  العبودية والضربات العشرة، القديس استفانوس، الكهنوت وملكي صادق، تذمرات
  شعب بني إسرائيل، خروف الفصح وعبور البحر الأحمر، وصية وعد حقيقة تشبيه) —
  **MISSING. Never uploaded.** See
  `03_Original_Content/Lessons/MISSING_LESSONS.md`.
- Both Phase 1 and Phase 2 zip archives, as originally uploaded, ship with
  an **empty** `source/explanations/` folder. This — not a code bug — is
  why the engine originally reported "لا توجد ملفات DOCX للاستخراج".
- A second, differently-named PDF of "خيمة الاجتماع" was uploaded
  (`__label___heading_h_wf4jrx39ha4q___strong_خيمة_الاجتماع_.pdf`). This
  is **not** a tenth lesson — it is a Matn-typeset PDF export of the SAME
  lesson #9, used only as a visual reference for how Matn (a separate
  Arabic book-typesetting tool, https://matn.hakim.ma/studio) laid out
  this content in ~28 pages. It is stored under
  `03_Original_Content/Design_References/Matn_Reference_Export_of_Lesson09...pdf`.
  **Do not treat it as additional source content to extract from.**

**Do not invent, summarize, paraphrase, or reconstruct the nine missing
lessons.** Ask the project owner for them before attempting a full
ten-lesson build.

## 3. Completed work (verified)

### Phase 1 — extraction engine (DOCX → structured JSON)
- Original Phase 1 archive: `01_Original_Project_Archives/Phase1/`.
- Reads DOCX read-only, extracts paragraphs/headings/lists/tables/images in
  original order, computes SHA-256 of sources, refuses to write inside
  `source/`.
- Run against the one real lesson file: `python -m engine all` →
  **1/1 file extracted, all integrity checks (text/order/table/media)
  passed.** Log: `06_Reports_and_Tests/engine_extraction_report.html`
  and `engine_integrity_report.json`.
- An EARLIER, separate 10-document extraction report (from before this
  session's own work, apparently from a prior run on the real ten-file
  project the owner has locally) was uploaded as `extraction_report.html`
  and shows 10/10 files passing (543 paragraphs, 137 headings, 217 tables,
  309 lists, 1 image total) — this is **not reproducible here** because
  only one of the ten source files was ever uploaded to this conversation.
  It is preserved as-is in
  `03_Original_Content/Design_References/extraction_report_ORIGINAL_uploaded.html`
  as evidence of what the owner's local Phase 1 run previously produced.
  Treat its numbers as historical/unverified by this session, not as a
  current test result.

### Phase 2 — design/publishing engine (JSON → styled DOCX/PDF via LibreOffice)
- Original Phase 2 archive (as uploaded, untouched):
  `01_Original_Project_Archives/Phase2/EducationalBook_Phase2_Design_Engine_ORIGINAL.zip`.
- **Modified/RTL-fixed version** (current, working):
  `01_Original_Project_Archives/Phase2/EducationalBook_Phase2_v2_RTL_Fix_MODIFIED.zip`,
  identical in content to the live tree in `02_Current_Source_Code/EducationalBook/`.
- Fixes made and verified by rendering actual pages (not just "the code
  runs"):
  1. **Font**: switched from `Arial` (not installed, not Arabic-capable in
     this environment) to **Tajawal** (OFL-licensed), set via
     `config/design_tokens.json → typography.arabic_family`.
  2. **RTL alignment bug (the most important fix):** in a `<w:bidi/>`
     paragraph, Word/LibreOffice treat `jc="left"` as the *start* edge,
     i.e. the visual **right** side. The code originally wrote `jc="right"`,
     which pushed headings, list items, table text, and callout titles to
     the **visual left** — wrong for an RTL book. Fixed in
     `engine/design/book_builder.py` (`_rtl()` method) and in the custom
     numbering fix below.
  3. **List numbering:** Word's built-in `List Bullet`/`List Number`
     numbering **levels** (`w:numbering.xml`) are LTR by definition
     (left-justified, left-side indent) regardless of the paragraph's own
     `bidi`. A new `_fix_numbering()` method rewrites every bullet/decimal
     `w:lvl` to be right-justified with a right-side (`w:start`) indent.
  4. **Source "layout boxes" misrendered as data tables:** the source DOCX
     uses 2-column, 1-row tables with one column *always empty* as a
     visual device (verse box, key-terms box, closing message) — Phase 2
     was rendering these as navy-header data tables. Added
     `_is_layout_box()` detection (a table where one whole column is empty
     everywhere) and `_layout_box()` rendering (single shaded callout,
     text kept in original order) in `book_builder.py`.
  5. **Empty source paragraphs** (spacer paragraphs in the original DOCX)
     were rendering as full blank text lines, creating large gaps. Now
     rendered as a small fixed-height spacer (`_spacer()`).
- Verified: 18/18 existing unit tests pass
  (`06_Reports_and_Tests/phase2_unittest_run_log.txt`); the
  text-match/table-count/PDF-generated checks in `design_report.json` pass
  for both the single lesson and `Book_Complete`; all 11 pages of the
  resulting `Book_Complete.pdf` were rendered and visually reviewed in this
  session (not just the first page).
- **This DOCX/LibreOffice design is intentionally plain** — navy/gold/
  burgundy boxes, Word-native tables. It was explicitly rejected by the
  project owner as insufficiently visually engaging. Do not present it as
  the final design. It remains useful as the baseline/fallback DOCX-editable
  path.

### Reference research (Science textbook + Arabic design standards)
See `05_Research_and_Analysis/REFERENCE_ANALYSIS_NOTES.md` for the full,
explicitly-labeled-incomplete notes. Summary:
- Science textbook (`Pages_from_Science_Prep1_T1.pdf`, 57 pages): full
  contact sheet rendered; 8 pages rendered at readable resolution; 5 of
  those 8 actually examined and described in writing (pp. 8, 10, 13, 18,
  21). Key patterns found: full-bleed photographic unit openers with a
  numbered-outcomes panel; colored section banners; icon-labeled activity/
  concept boxes; two-level-header tables with inline-colored keywords and
  numbered captions; numbered circular badges for sub-sections and
  exercises; a biography card with portrait illustration; a faint
  full-width background motif (periodic table) reused as a page-footer
  texture rather than repeated illustration.
- Arabic design standards (`maeayir_tasmim_kitab_allughat_alearabiat_almadrasii.pdf`,
  210 pages): its embedded text layer does not extract reliably (see
  Known Findings below); read from rendered page images instead. Chapter 6
  ("المعايير الفنية", technical/visual standards) starts at PDF page 171.
  Read and summarized: pp. 172–179 — standards for images (credible
  sources, size/color clarity, link to lesson objectives, avoid repetition),
  standards for diagrams (clarify rather than decorate, right-to-left
  reading flow, avoid overcrowding a page, icons only when meaning is
  already conventional), and the start of a 23-item checklist + a 5-point
  rating table used to *evaluate* a textbook's images/diagrams.
  **Chapters 1–5, 7, and the rest of chapter 6 (~pp. 180–193) were not
  read.**

### Prototype generator and three design directions
Location: `04_Design_Prototypes/`. Generator: `Scripts/build_prototypes.py`
(WeasyPrint HTML→PDF, not the Phase 2 DOCX/LibreOffice path — a second,
parallel rendering pipeline built specifically to explore visual
directions faster than DOCX/OOXML allows).

- Reads the real, already-extracted content from Phase 1's
  `document_model.json` for the one available lesson. **No placeholder or
  invented text was used** — every string block in all three prototypes
  traces back to the source DOCX. Verified: all 173 source text fragments
  (paragraphs, list items, table cells) appear **verbatim** in each
  direction's generated HTML — see
  `06_Reports_and_Tests/prototype_verbatim_html_check_output.txt`
  (0 missing, all three directions).
- **Direction A — "Textbook pattern":** colored section ribbons with
  numbered circular badges (modelled on the Science textbook's banner +
  badge pattern), icon-free callout boxes for verse/terms/closing message,
  zebra-striped tables with a navy header.
- **Direction B — "Editorial":** Amiri serif headings, hairline rules,
  almost no boxes — restrained, typographic, closer to the Arabic
  standards document's own plain, text-forward layout.
- **Direction C — "Diagram-led":** adds two custom SVG/HTML diagrams drawn
  from the lesson's own tables: a schematic floor plan of the tabernacle
  (Outer Court / Holy Place / Holy of Holies with 7 numbered furniture
  items and a legend) and a horizontal journey timeline (8 stops, Sinai →
  the Temple) — both built from data already in the source tables, not
  invented content.
- All three currently build to **11 pages** for the one available lesson —
  page count does not yet differentiate the three directions.
- Font note: Direction B uses Amiri for headings/verse text; A and C use
  Tajawal throughout (same family as the Phase 2 DOCX path).

## 4. Current technical state

- **Architecture, two parallel rendering paths:**
  1. `02_Current_Source_Code/EducationalBook/engine/` — Python package,
     DOCX-in → styled-DOCX/PDF-out via `python-docx` + LibreOffice headless
     conversion. This is the "reusable publishing engine" the owner asked
     for; it produces an **editable** DOCX.
  2. `04_Design_Prototypes/Scripts/build_prototypes.py` — a standalone
     script, DOCX-model-in → HTML+CSS-out → PDF via WeasyPrint. Built to
     explore visual directions quickly; does **not** produce an editable
     DOCX. If a visual direction from here is chosen, it must either be
     ported back into the `python-docx` engine (likely losing some visual
     fidelity — OOXML cannot do everything CSS can) or kept as a second,
     PDF-only output path alongside the DOCX path. **This decision has not
     been made** and is explicitly flagged for the next session.
- **Main source files:**
  - `engine/pipeline.py` — orchestrates extract/validate/report/design.
  - `engine/core/document_parser.py`, `engine/extractors/*.py` — Phase 1
    DOCX reading.
  - `engine/design/book_builder.py` — Phase 2 DOCX styling (the file with
    all the RTL/font/layout-box fixes described above).
  - `engine/design/ooxml.py` — low-level OOXML helper functions (bidi,
    shading, borders, numbering order).
  - `engine/design/render.py` — LibreOffice headless DOCX→PDF wrapper.
  - `config/design_tokens.json` — all design values (colors, fonts, sizes,
    margins, callout rules) — **not yet updated** to reflect any of the
    three new prototype directions; still describes the old navy/gold/
    burgundy DOCX look.
  - `04_Design_Prototypes/Scripts/build_prototypes.py` — the three-direction
    HTML/CSS prototype generator; reads
    `02_Current_Source_Code/EducationalBook/workspace/extracted/DOC_001_.../document_model.json`.
- **Dependencies / tools installed and confirmed working in this session's
  container:** Python 3.12.3; `python-docx` 1.2.0, `lxml` 6.1.3,
  `pillow` 13.0.0.post1, `pdf2image` 1.17.0, `weasyprint` 70.0,
  `fonttools` 4.67.0, `brotli` 1.2.1; system `soffice`/`libreoffice`,
  `pandoc`, `pdftoppm`/`pdftotext`/`pdfinfo` (Poppler). Full list:
  `07_Environment_and_Instructions/python_pip_freeze_relevant.txt`.
- **Fonts:** Tajawal and Amiri, merged from `@fontsource` npm packages
  (Arabic+Latin subsets merged into one TTF per weight — see
  `07_Environment_and_Instructions/ENVIRONMENT_SETUP.md` for exactly why
  and how). Ready-to-install files + OFL licenses in
  `07_Environment_and_Instructions/fonts/`.
- **Commands verified to succeed:** see "commands that succeeded" in
  `ENVIRONMENT_SETUP.md`. In short: `python -m engine all`,
  `python -m engine design`, `python -m unittest discover -s tests -v`,
  `python3 build_prototypes.py A B C`.
- **Commands that failed:** `apt-get install fonts-noto-core fonts-amiri`
  (no mirror candidate in this container — worked around via npm).
- **Known environment limitations:** no headless Chrome/Playwright
  available (WeasyPrint was the only HTML→PDF engine used/verified);
  `pdftotext` cannot be trusted for Arabic reading-order or presence
  checks (see Known Findings below).

## 5. Remaining work (explicit, not started or not finished)

- **Prototype inspection is incomplete.** Only the opener pages (all
  three directions) and Direction C's pages 4–5 were reviewed at high
  resolution with close attention. Direction A's and B's interior pages
  (lists, tables, callouts, dense sections) have only been seen in
  low-resolution contact sheets, not reviewed closely.
- **Known open defects, status unconfirmed after the last fix attempt:**
  - Tent/pyramid SVG illustration clipped at the right edge in openers A
    and C — a CSS fix was applied (`text-align:center` wrapper,
    fixed-width tent) but **the result was never re-rendered or
    re-reviewed before this handoff task began.** Verify before trusting
    it is fixed.
  - Amiri title in Direction B's opener showed a visible letter-spacing
    gap ("الا جتماع" instead of "الاجتماع") in the one screenshot taken.
    **Not diagnosed, not fixed.** Likely an Amiri ligature/shaping issue
    specific to WeasyPrint's text shaper at that font size — needs
    investigation, possibly a different weight/feature setting or a
    fallback to Tajawal for very large display text.
  - The `قدس الأقداس` label position in Direction C's floor plan was
    nudged down by one coordinate edit but **not re-rendered or
    re-reviewed** before this handoff began.
- **No formal reference-analysis evidence table** has been produced (see
  `05_Research_and_Analysis/REFERENCE_ANALYSIS_NOTES.md`, final section).
- **No A/B/C comparison or recommendation has been made.** The owner
  explicitly wants a recommended direction *supported by rendered
  evidence*, not a written description. This has not happened.
- **The chosen direction has not been ported into the reusable Python
  engine.** The three prototypes exist only as the standalone WeasyPrint
  script; `engine/design/book_builder.py` (the actual "reusable publishing
  system") still reflects the old, explicitly-rejected navy/gold/burgundy
  design.
- **Nine of ten lesson source files are missing.** No full-book build is
  possible until the project owner supplies them.
- **No full-book visual QA** (print-contact-sheet review of every page,
  checking for overflow, bad breaks, isolated headings, crowding) has been
  done on any of the three prototypes or on the Phase 2 DOCX output beyond
  the single-lesson, 11-page review already described above.
- **RTL correctness has been verified only for the single available
  lesson and only by visual inspection of rendered pages** (confirmed:
  headings/lists/tables/callouts align correctly after the fixes). It has
  NOT been stress-tested against a dedicated RTL torture-test document
  (mixed Arabic/English runs, nested lists, footnotes, etc.) as the
  original master brief requested.
- **No design-system/config file exists yet for any of the A/B/C
  directions** — their colors/type scales/spacing currently live only as
  inline CSS inside `build_prototypes.py`, not as an editable token file
  the way `config/design_tokens.json` works for the DOCX path.

## 6. Important previous findings (verified vs. hypothesis)

**Verified (reproduced and visually confirmed in this session):**
- In an OOXML paragraph with `<w:bidi/>`, Word/LibreOffice interpret
  `w:jc val="left"` as the paragraph's *start* edge — which is the visual
  **right** side for an RTL paragraph — and `val="right"` as the visual
  left. This is counter-intuitive and was the single largest source of
  "everything is on the wrong side" bugs. Confirmed by direct before/after
  page renders.
- Word's built-in bullet/decimal **numbering level definitions**
  (`w:numbering.xml` `w:lvl` entries) carry their own `w:lvlJc` and `w:ind`
  that are independent of the paragraph's `bidi`/`jc` — an RTL paragraph
  using the default "List Bullet" style still shows an LTR-positioned
  bullet/indent unless the numbering level itself is rewritten.
- A table with one column empty in every row is a reliable signal (in this
  source material) that the table is being used as a **visual layout
  device** (verse box, key-terms box, etc.), not as tabular data, and
  should be rendered as a single styled block, not a data table with a
  colored header row.
- **WeasyPrint does not correctly shape/reorder Arabic text placed inside
  an SVG `<text>` element** — it rendered reversed/garbled glyphs for
  every Arabic label tried inside `<svg>`. Confirmed by direct before/after
  screenshots (`04_Design_Prototypes/Direction_C/pages_4-5_BEFORE_fix_BUGGED_svg_arabic.png`
  vs. `..._after_svg_label_fix.png`). Workaround that worked: put all
  Arabic text as normal HTML elements absolutely positioned over the SVG
  (which only holds shapes/numerals), never inside `<text>` tags.
- **`pdftotext` (Poppler) does not preserve correct Arabic logical reading
  order and emits presentation-form/ligature artifacts** — a naive
  substring search for source Arabic strings inside `pdftotext` output
  returns false negatives even when the PDF visually displays the text
  correctly (confirmed: the lesson title itself registered as "missing"
  by a substring check while being clearly visible and correct in the
  rendered page image). **Do not use raw `pdftotext` string-matching as a
  content-integrity proof for Arabic PDFs.** The reliable method used here
  was checking that every source string appears verbatim in the
  **HTML source** fed to the PDF renderer (pre-rendering), which is a
  legitimate proxy but is NOT the same thing as verifying the final PDF's
  actual text layer. A true PDF-level Arabic text-integrity check remains
  an open problem for this project.

**Hypothesis / not fully verified:**
- The Amiri letter-spacing gap in Direction B's title is *likely* a
  shaping/ligature issue at large display sizes, but no root-cause
  investigation was done — this is a guess, not a finding.
- Whether the same RTL/numbering/layout-box fixes are sufficient for the
  other nine (currently missing) lessons is unverified — they were only
  proven against the one available lesson's specific table/list shapes.
