# START HERE

## 1. What this project does

Converts Arabic Bible-lesson explanation documents (مذكرات شرح, currently
Word/DOCX) into one professionally designed, visually engaging Arabic
educational book — plus each lesson as its own standalone document — aimed
at boys aged about 12–15. The end goal is a **beautiful, compact, reusable
Python publishing system**, not just a technically valid Word file. Visual
quality, benchmarked against a real school textbook, is the main objective.

## 2. Read these three files first, in this order

1. This file (`START_HERE.md`).
2. `PROJECT_STATUS.md` — the full, detailed account of what's done, what's
   verified, what's broken, and what's missing. Long but essential.
3. `NEXT_SESSION_PROMPT.txt` — paste this into the new session after you
   (the human) have skimmed the two files above, if you want the assistant
   to pick up the work itself.

## 3. Most important files, in priority order

1. `03_Original_Content/Lessons/مذكرة_خيمة_الاجتماع.docx` — the ONE real
   lesson source document available. **Original, read-only. Never modify.**
2. `03_Original_Content/Lessons/MISSING_LESSONS.md` — explains that 9 of
   10 lessons were never uploaded and must be requested from the project
   owner.
3. `04_Design_Prototypes/` — three rendered design directions (A, B, C) of
   the real lesson content, built with real extracted text. This is the
   most recent creative work and the most likely starting point.
4. `02_Current_Source_Code/EducationalBook/` — the working Python
   publishing engine (Phase 1 extraction + Phase 2 DOCX/PDF design), with
   RTL and font fixes already applied and verified.
5. `05_Research_and_Analysis/REFERENCE_ANALYSIS_NOTES.md` — informal,
   explicitly incomplete notes on what was learned from the two design
   reference PDFs.

## 4. Which design references to inspect first

- `03_Original_Content/Design_References/Pages_from_Science_Prep1_T1.pdf`
  — the primary visual/educational benchmark (a real school science
  textbook). Look especially at pages 8, 10, 13, 18, 21 — already rendered
  at readable size in `05_Research_and_Analysis/Science_Textbook_Pages/`.
- `03_Original_Content/Design_References/maeayir_tasmim_kitab_allughat_alearabiat_almadrasii.pdf`
  — Arabic school-textbook design standards (210 pages). Its text layer
  does not extract cleanly — use the rendered page images in
  `05_Research_and_Analysis/Arabic_Standards_Pages/` instead of running
  `pdftotext` on it. Chapter 6 (PDF page 171 onward) is the most relevant
  chapter; pages 172–179 are already read and summarized.
- `03_Original_Content/Design_References/Matn_Reference_Export_of_Lesson09...pdf`
  — a different tool's (Matn) typeset PDF of the SAME one lesson we have,
  kept only as a visual comparison. It is NOT a tenth content source.

## 5. Which prototype files to open first

Open these three PDFs side by side — they are the actual current design
work, not descriptions of it:
- `04_Design_Prototypes/Direction_A/proto_A.pdf`
- `04_Design_Prototypes/Direction_B/proto_B.pdf`
- `04_Design_Prototypes/Direction_C/proto_C.pdf`

Then look at `04_Design_Prototypes/Contact_Sheets/` for full-book overviews
of all three, and at the `opener_after_tent_fix.png` /
`pages_4-5_after_svg_label_fix.png` files inside each direction's folder
for close-up crops of specific pages that were already reviewed.

## 6. What has already been done (short version — see PROJECT_STATUS.md for full detail)

- Phase 1 extraction engine runs cleanly on the one available lesson:
  content extracted, integrity-checked, SHA-256-verified against the
  original, zero issues.
- Phase 2 DOCX/PDF design engine had real RTL bugs (wrong-side alignment,
  wrong-side bullets, source layout-tables misrendered as data tables,
  oversized blank gaps) that were found and fixed by rendering actual
  pages, not by reading code. Fixes are verified against rendered output.
- Three visually distinct design directions were prototyped (HTML/CSS →
  PDF, using real lesson content, not placeholder text): a textbook-style
  direction, an editorial/typographic direction, and a diagram-led
  direction with a custom tabernacle floor plan and journey timeline.
- Partial research into the two design reference PDFs (textbook + Arabic
  standards) — informal notes exist, but no structured evidence table yet.

## 7. What must happen next

1. **Finish reviewing the three prototype directions** at high resolution
   (not just the openers) and fix the known open defects listed in
   `PROJECT_STATUS.md` section 5 (clipped tent illustration, Amiri title
   spacing, a diagram label position) — verify, don't assume they're fixed.
2. **Build the structured reference-evidence table** the project owner
   explicitly asked for (page number → screenshot → feature → why it
   works → how to adapt → impact), using the renders already collected in
   `05_Research_and_Analysis/`.
3. **Make and justify a design-direction recommendation**, backed by
   rendered evidence, not by written description alone.
4. **Only then** port the chosen direction into the reusable Python engine
   in `02_Current_Source_Code/EducationalBook/engine/`, deciding explicitly
   whether the DOCX (python-docx/LibreOffice) path or a new HTML/PDF
   (WeasyPrint) path — or both — is the production pipeline.
5. **Ask the project owner for the nine missing lesson DOCX files** before
   attempting a full ten-lesson book build.

## 8. Files that are original and must remain unchanged

- `03_Original_Content/Lessons/مذكرة_خيمة_الاجتماع.docx`
- Everything in `03_Original_Content/Design_References/` (all three PDFs)
- `01_Original_Project_Archives/Phase1/EducationalBook_Phase1_Engine.zip`
- `01_Original_Project_Archives/Phase2/EducationalBook_Phase2_Design_Engine_ORIGINAL.zip`

The "MODIFIED" Phase 2 zip and everything in `02_Current_Source_Code/` are
working copies that have already been changed — they are expected to be
edited further, but keep the "_ORIGINAL" archive untouched as a reference
point you can always diff against.
