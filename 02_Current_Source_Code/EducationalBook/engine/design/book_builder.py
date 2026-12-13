"""Turns document_model.json elements into a styled RTL DOCX.
Content is never rewritten: only styling and layout change."""
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from . import ooxml as ox

EQUATION_PLACEHOLDER = "[معادلة — تحتاج إدخالًا يدويًا]"
ARABIC = re.compile(r"[\u0600-\u06FF]")


class BookBuilder:
    def __init__(self, tokens, root, assets, book_title):
        self.t = tokens
        self.c = tokens["colors"]
        self.s = tokens["typography"]["size_pt"]
        self.root = Path(root)
        self.assets = assets
        self.book_title = book_title
        self.rules = tokens.get("callout_rules", [])
        self.placeholders = 0
        self.missing_assets = 0
        self.doc = None
        self.font = tokens["typography"].get("arabic_family", "Arial")
        ox.FONT = self.font

    # ---------- document setup ----------
    def build(self, models, out_path):
        self.doc = Document()
        self._setup()
        for i, model in enumerate(models):
            if i:
                self.doc.add_page_break()
            self._render_model(model)
        self.doc.save(str(out_path))
        return {"placeholders": self.placeholders, "missing_assets": self.missing_assets}

    def _style_font(self, style, size, color, bold=False):
        f = style.font
        f.name = self.font
        f.size = Pt(size)
        f.bold = bold
        f.color.rgb = ox.rgb(color)
        rpr = style.element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is not None:
            rfonts.set(qn("w:cs"), self.font)

    def _setup(self):
        d = self.doc
        sec = d.sections[0]
        sec.page_width, sec.page_height = Cm(21), Cm(29.7)
        m = self.t["page"]["margins_cm"]
        sec.top_margin, sec.bottom_margin = Cm(m["top"]), Cm(m["bottom"])
        sec.left_margin, sec.right_margin = Cm(m["outside"]), Cm(m["inside"])

        typo = self.t["typography"]
        normal = d.styles["Normal"]
        self._style_font(normal, self.s["body"], self.c["text_primary"])
        normal.paragraph_format.line_spacing = typo["line_spacing"]
        normal.paragraph_format.space_after = Pt(typo["paragraph_spacing_after_pt"])

        for lvl, key in ((1, "heading_1"), (2, "heading_2"), (3, "heading_3")):
            st = d.styles[f"Heading {lvl}"]
            color = self.c["navy"] if lvl == 1 else self.c["slate_blue"]
            self._style_font(st, self.s[key], color, bold=True)
            st.paragraph_format.space_before = Pt(18 if lvl == 1 else 12)
            st.paragraph_format.space_after = Pt(8)
            st.paragraph_format.keep_with_next = True

        names = [s.name for s in d.styles]
        for name in ("List Bullet", "List Number"):
            if name in names:
                self._style_font(d.styles[name], self.s["body"], self.c["text_primary"])

        self._fix_numbering()

        header = sec.header
        header.is_linked_to_previous = False
        hp = header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._run(hp, self.book_title, self.s["caption"], color=self.c["text_muted"])

        footer = sec.footer
        footer.is_linked_to_previous = False
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        ox.add_page_field(fp)

    def _fix_numbering(self):
        """Word's built-in list levels are LTR (left-justified, left indent). For RTL books
        every bullet/decimal level is right-justified with a start (right-side) indent."""
        from docx.oxml import OxmlElement
        numbering = self.doc.part.numbering_part.element
        for lvl in numbering.iter(qn("w:lvl")):
            fmt = lvl.find(qn("w:numFmt"))
            if fmt is None or fmt.get(qn("w:val")) not in ("bullet", "decimal"):
                continue
            jc = lvl.find(qn("w:lvlJc"))
            if jc is None:
                jc = OxmlElement("w:lvlJc")
                fmt.addnext(jc)
            jc.set(qn("w:val"), "left")  # start edge in a bidi paragraph
            ppr = lvl.find(qn("w:pPr"))
            if ppr is None:
                ppr = OxmlElement("w:pPr")
                lvl.append(ppr)
            for old in ppr.findall(qn("w:tabs")) + ppr.findall(qn("w:ind")):
                ppr.remove(old)
            ind = OxmlElement("w:ind")
            ind.set(qn("w:start"), "567")
            ind.set(qn("w:hanging"), "283" if fmt.get(qn("w:val")) == "bullet" else "360")
            ppr.insert(0, ind)

    # ---------- inline helpers ----------
    def _run(self, p, text, size, bold=False, italic=False, color=None):
        r = p.add_run(text)
        r.bold = True if bold else None
        r.italic = True if italic else None
        r.font.name = self.font
        r.font.size = Pt(size)
        if color:
            r.font.color.rgb = ox.rgb(color)
        ox.complex_script(r, size)
        return r

    def _runs(self, p, el, size, color, bold=False):
        if el.get("runs"):
            for run in el["runs"]:
                self._run(p, run["text"], size, bold=bold or run.get("bold", False),
                          italic=run.get("italic", False), color=color)
        else:
            self._run(p, el.get("text", ""), size, bold=bold, color=color)

    def _rtl(self, p, alignment=None):
        ox.rtl_paragraph(p)
        # In a bidi paragraph Word/LibreOffice read jc="left" as the start edge (the right side).
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if alignment == "justify" else WD_ALIGN_PARAGRAPH.LEFT

    def _callout_style(self, text):
        stripped = text.strip()
        for rule in self.rules:
            if any(stripped.startswith(pref) for pref in rule["prefixes"]):
                return rule["style"]
        return None

    # ---------- elements ----------
    def _render_model(self, model):
        els = model["elements"]
        for el in els:
            t = el["type"]
            if t == "heading":
                if el is els[0] and el.get("level") == 1:
                    self._opener(el)
                else:
                    self._heading(el)
            elif t == "paragraph":
                if not el.get("text", "").strip() and not el.get("runs") and not el.get("image_ids"):
                    self._spacer()
                else:
                    self._paragraph(el)
            elif t == "list_item":
                self._list_item(el)
            elif t == "table":
                self._table(self.doc, el, in_cell=False)
                self._spacer(10)
            elif t == "image":
                self._picture(self.doc, el["asset_id"], in_cell=False)
            elif t == "page_break":
                self.doc.add_page_break()
            elif t == "text_box":
                self._callout(el, "info")
            elif t == "equation":
                p = self.doc.add_paragraph()
                self._run(p, EQUATION_PLACEHOLDER, self.s["body"], color=self.c["burgundy"])
                self.placeholders += 1
            elif t == "unsupported":
                if el.get("text", "").strip():
                    self._paragraph(el)
                for asset_id in el.get("image_ids", []):
                    self._picture(self.doc, asset_id, in_cell=False)

    def _spacer(self, pts=6):
        """Empty source paragraphs become a small fixed gap instead of a full text line."""
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = Pt(pts)
        return p

    def _opener(self, el):
        tbl = self.doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = tbl.cell(0, 0)
        ox.shade_cell(cell, self.c["navy"])
        ox.bidi_table(tbl)
        p = cell.paragraphs[0]
        self._rtl(p)
        p.paragraph_format.space_before = Pt(20)
        p.paragraph_format.space_after = Pt(20)
        self._runs(p, el, self.s["title_chapter"], self.c["paper"], bold=True)
        self.doc.add_paragraph()

    def _heading(self, el):
        lvl = min(max(el.get("level", 1), 1), 3)
        key = f"heading_{lvl}"
        p = self.doc.add_paragraph(style=f"Heading {lvl}")
        self._rtl(p)
        color = self.c["navy"] if lvl == 1 else self.c["slate_blue"]
        self._runs(p, el, self.s[key], color, bold=True)
        if lvl == 2:
            ox.bottom_border(p, self.c["gold"], 8)

    def _paragraph(self, el):
        style = self._callout_style(el.get("text", ""))
        if style:
            return self._callout(el, style)
        p = self.doc.add_paragraph()
        if el.get("direction") in ("rtl", "mixed"):
            self._rtl(p, el.get("alignment"))
        self._runs(p, el, self.s["body"], self.c["text_primary"])

    def _list_item(self, el):
        names = [s.name for s in self.doc.styles]
        wanted = "List Bullet" if el.get("list_kind") == "bullet" else "List Number"
        p = self.doc.add_paragraph(style=wanted if wanted in names else None)
        self._rtl(p)
        self._runs(p, el, self.s["body"], self.c["text_primary"])

    def _callout(self, el, style):
        bg, border = {
            "important": (self.c["callout_gold_bg"], self.c["gold"]),
            "application": (self.c["callout_blue_bg"], self.c["burgundy"]),
            "info": (self.c["callout_blue_bg"], self.c["slate_blue"]),
        }.get(style, (self.c["callout_blue_bg"], self.c["slate_blue"]))
        tbl = self.doc.add_table(rows=1, cols=1)
        cell = tbl.cell(0, 0)
        ox.shade_cell(cell, bg)
        ox.cell_borders(cell, border, 12)
        ox.bidi_table(tbl)
        p = cell.paragraphs[0]
        self._rtl(p)
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(6)
        self._runs(p, el, self.s["body"], self.c["text_primary"])
        self.doc.add_paragraph()

    def _picture(self, container, asset_id, in_cell):
        asset = self.assets.get(asset_id)
        if asset is None or not (self.root / asset["copied_to"]).exists():
            self.missing_assets += 1
            return
        p = container.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        run.add_picture(str(self.root / asset["copied_to"]), width=Cm(6 if in_cell else 12))
        ox.picture_alt(run, asset.get("alt_text") or "")

    def _write_cell_text(self, cell, text, size, bold, color, first_paragraph):
        lines = text.split("\n") if text else []
        for i, line in enumerate(lines):
            p = cell.paragraphs[0] if (i == 0 and first_paragraph) else cell.add_paragraph()
            if ARABIC.search(line):
                self._rtl(p)
            self._run(p, line, size, bold=bold, color=color)

    def _is_layout_box(self, el):
        """A table with a column that is empty everywhere is a source layout box, not data."""
        rows = el.get("cells", [])
        ncols = el.get("columns") or 1
        if ncols < 2 or not rows:
            return False
        used = {cd["col"] for row in rows for cd in row if cd["text"].strip()}
        return len(used) < ncols

    def _layout_box(self, container, el):
        """Renders a source layout box as one shaded callout with its text kept in order."""
        tbl = container.add_table(rows=1, cols=1)
        cell = tbl.cell(0, 0)
        ox.shade_cell(cell, self.c["callout_blue_bg"])
        ox.cell_borders(cell, self.c["gold"], 12)
        ox.bidi_table(tbl)
        first = True
        for r_i, row in enumerate(el.get("cells", [])):
            for cd in row:
                if not cd["text"].strip():
                    continue
                for i, line in enumerate(cd["text"].split("\n")):
                    if not line.strip():
                        continue
                    p = cell.paragraphs[0] if first else cell.add_paragraph()
                    first = False
                    self._rtl(p)
                    p.paragraph_format.space_before = Pt(4)
                    p.paragraph_format.space_after = Pt(4)
                    is_title = r_i == 0 and i == 0
                    self._run(p, line, self.s["heading_3"] if is_title else self.s["body"],
                              bold=is_title, color=self.c["navy"] if is_title else self.c["text_primary"])
        self._spacer(10)

    def _table(self, container, el, in_cell):
        rows = el.get("cells", [])
        if not rows:
            return
        if self._is_layout_box(el):
            return self._layout_box(container, el)
        ncols = max(el.get("columns") or 1, 1)
        tbl = container.add_table(rows=len(rows), cols=ncols)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        ox.table_borders(tbl, self.c["table_border"], 4)
        if el.get("direction") == "rtl":
            ox.bidi_table(tbl)
        header = bool(el.get("has_header_row"))
        vspans = {}

        for r_i, row in enumerate(rows):
            for cd in row:
                col, span = cd["col"], cd["span"]
                cell = tbl.cell(r_i, col)
                if span > 1:
                    cell = cell.merge(tbl.cell(r_i, col + span - 1))
                vm = cd.get("vmerge")
                if vm == "continue" and col in vspans:
                    if cd["text"].strip():
                        self._write_cell_text(tbl.cell(vspans[col][0], col), cd["text"],
                                              self.s["table_body"], False, self.c["text_primary"], False)
                    vspans[col][1] = r_i
                    continue
                is_header = header and r_i == 0
                if is_header:
                    ox.shade_cell(cell, self.c["table_header_bg"])
                elif r_i % 2 == 1:
                    ox.shade_cell(cell, self.c["table_zebra"])
                if vm == "restart":
                    vspans[col] = [r_i, r_i]
                self._write_cell_text(
                    cell, cd["text"], self.s["table_body"], is_header,
                    self.c["table_header_text"] if is_header else self.c["text_primary"], True)
                for asset_id in cd.get("image_ids", []):
                    self._picture(cell, asset_id, in_cell=True)
                for box in cd.get("text_boxes", []):
                    self._write_cell_text(cell, box, self.s["table_body"], False,
                                          self.c["text_primary"], False)
                for nested in cd.get("nested_tables", []):
                    self._table(cell, nested, in_cell=True)

        for col, (start, last) in vspans.items():
            if last > start:
                tbl.cell(start, col).merge(tbl.cell(last, col))
