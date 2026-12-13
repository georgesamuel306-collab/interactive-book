# Environment & Reproduction Notes

This describes the sandbox environment used to do all work so far
(Claude's own Linux container), **not** the project owner's Windows
machine. The Phase 1/2 engine's own README targets Windows + PowerShell;
those commands were not re-verified on Windows in this session.

## What was actually run here (Linux container)

```bash
# Python
python3 --version                     # Python 3.12.3

# Phase 1/2 engine dependencies (already present in this container)
pip list | grep -i -E "python-docx|lxml|pymupdf|pdf2image|pillow"
# python-docx 1.2.0, lxml 6.1.3, pdf2image 1.17.0, pillow 13.0.0.post1

# System tools already installed in this container
which soffice libreoffice pandoc python3     # all present at /usr/bin/...

# Prototype (WeasyPrint/HTML) path — had to be installed:
pip install -q weasyprint --break-system-packages      # succeeded -> weasyprint 70.0
pip install -q fonttools brotli --break-system-packages # succeeded, needed to merge font subsets

# Fonts: this container ships ONLY DejaVu/Noto-CJK/Unifont — no usable
# Arabic text face out of the box. Two things were tried:
apt-get install -y fonts-noto-core fonts-amiri   # FAILED: "no installation candidate" (no apt mirror for these)
npm pack @fontsource/tajawal @fontsource/amiri @fontsource/noto-naskh-arabic  # SUCCEEDED (npm registry is allow-listed)
```

## Font pipeline that worked (must be repeated identically on any new machine)

`@fontsource/*` npm packages ship Arabic and Latin as **separate subset
files** (e.g. `tajawal-arabic-700-normal.woff` and `tajawal-latin-700-normal.woff`).
Neither subset alone is a complete usable font for a document that mixes
Arabic and Latin/numerals. The working pipeline was:

1. `npm pack @fontsource/tajawal @fontsource/amiri` → unpack the `.tgz`.
2. For each weight, convert both the `-arabic-` and `-latin-` `.woff` files
   to `.ttf` with `fontTools.ttLib.TTFont(...).save(...)` (flavor=None strips
   WOFF compression).
3. **Merge** the Arabic + Latin TTFs of the same weight into one font file
   with `fontTools.merge.Merger()`, then rename via the `name` table so the
   merged font identifies itself as e.g. `Tajawal-Bold` / family `Tajawal`.
4. Install the merged `.ttf` files under `~/.fonts/` (or
   `/usr/share/fonts/...` with `fc-cache -f`) so both LibreOffice (DOCX→PDF)
   and WeasyPrint (HTML→PDF) can find them by family name.

The finished, ready-to-install merged fonts are in `../fonts/Tajawal/` and
`../fonts/Amiri/` next to this file, with their SIL Open Font License
(`LICENSE_OFL.txt`) in each folder. **On Windows, install these `.ttf`
files via "Install for all users" before opening any generated DOCX/PDF in
Word, and before running the WeasyPrint prototypes**, or the documents will
silently fall back to a substitute font.

## Phase 1/2 engine — commands that succeeded in this container

```bash
cd EducationalBook
cp مذكرة_خيمة_الاجتماع.docx source/explanations/
python3 -m engine all        # extract + validate + report -> SUCCESS, 1/1 file passed
python3 -m engine design     # build styled DOCX + PDF via LibreOffice -> SUCCESS
python3 -m unittest discover -s tests -v   # 18 tests -> OK
```

No command failed once the font/content setup above was done. The earlier
failure ("لا توجد ملفات DOCX للاستخراج") was caused by
`source/explanations/` being empty in the as-uploaded zip — it is a missing
input file, not a code or environment defect.

## Prototype generator — commands that succeeded

```bash
cd 04_Design_Prototypes/Scripts
python3 build_prototypes.py A B C     # builds proto_A/B/C .html and .pdf, 11 pages each
python3 integrity_check.py            # word-level cross-check (see report for caveats)
```

`build_prototypes.py` reads
`02_Current_Source_Code/EducationalBook/workspace/extracted/DOC_001_.../document_model.json`
by a `glob` pattern — if you move folders around, check the `MODEL = glob.glob(...)`
line at the top of the script and fix the path.

## Known environment limitations

- No Chromium/Playwright available in this container — HTML→PDF prototyping
  used WeasyPrint only, not a browser engine. Headless Chrome print-to-PDF
  was not tried and might render some CSS (e.g. flexbox edge cases, SVG
  text) differently.
- `pdftotext` (Poppler) does not reconstruct correct Arabic reading order or
  presentation-form-to-logical-character mapping. Any future automated
  "does the PDF contain string X" check must either avoid pdftotext for
  Arabic or accept a weaker word-set comparison — see
  `06_Reports_and_Tests/prototype_word_level_integrity_check_output.txt`
  for a worked example of why this is unreliable, and
  `prototype_verbatim_html_check_output.txt` for the check that is
  reliable (source text present verbatim in the generated HTML, pre-PDF).
- `apt-get` has no working mirror for `fonts-noto-core` / `fonts-amiri` in
  this container; `npm` (registry.npmjs.org) is allow-listed and was used
  instead. If the next session's container differs, re-verify this.
