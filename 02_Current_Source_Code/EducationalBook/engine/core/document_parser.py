"""Walks the body of a DOCX in its real order and builds the element list."""
from ..core.ns import NS, get_val, local, qw
from ..core.docx_package import DocxPackage
from ..core.issues import make_issue
from ..extractors import text_extractor as tx
from ..extractors.heading_extractor import heading_from_style, visual_heading_candidate
from ..extractors.image_extractor import ImageRegistry
from ..extractors.list_extractor import resolve_list
from ..extractors.structure_extractor import header_footer_parts, page_setup
from ..extractors.table_extractor import extract_table

SKIP_TAGS = {"sectPr", "bookmarkStart", "bookmarkEnd", "proofErr", "permStart",
             "permEnd", "commentRangeStart", "commentRangeEnd"}


class _Parser:
    def __init__(self, pkg, rec, settings, root, assets_dir):
        self.pkg = pkg
        self.cfg = settings["heading_detection"]
        self.elements = []
        self.doc_issues = []
        self._pending = []
        self.images = ImageRegistry(pkg, rec["doc_id"], assets_dir, root, self._issue)

    def _issue(self, severity, message, code=None):
        self._pending.append(make_issue(severity, message, code))

    def _add(self, el):
        n = len(self.elements) + 1
        el["id"] = f"EL_{n:04d}"
        el["order"] = n
        el["issues"] = self._pending
        self._pending = []
        self.elements.append(el)

    def run(self):
        for idx, child in enumerate(self.pkg.body):
            if not isinstance(child.tag, str):
                continue
            tag = local(child)
            if tag == "p":
                self._paragraph(child, idx)
            elif tag == "tbl":
                self._add(self._table(child, idx))
            elif tag in SKIP_TAGS:
                continue
            else:
                self._unsupported(child, idx, tag)
        return self.elements

    def _describe_cell(self, p):
        return {
            "text": tx.paragraph_text(p),
            "image_ids": [a["asset_id"] for a in self.images.place(p)],
            "text_boxes": tx.textboxes(p),
        }

    def _table(self, tbl, idx):
        t = extract_table(tbl, self._describe_cell)
        return {
            "type": "table",
            "rows": t["rows"],
            "columns": t["columns"],
            "has_header_row": t["has_header_row"],
            "direction": t["direction"],
            "cells": t["cells"],
            "source_location": {"body_child_index": idx},
        }

    def _paragraph(self, p, idx):
        src = {"body_child_index": idx}
        ppr = p.find(qw("pPr"))
        style_id = get_val(ppr, "pStyle")
        style_name = self.pkg.styles.get(style_id, {}).get("name") if style_id else None

        text = tx.paragraph_text(p)
        runs = tx.paragraph_runs(p)
        level, confidence = heading_from_style(style_id, style_name)
        lst = None if level else resolve_list(p, style_id, style_name, self.pkg)
        images = self.images.place(p)
        boxes = [b for b in tx.textboxes(p) if b.strip()]
        page_breaks = tx.page_break_count(p)
        equations = len(p.xpath(".//m:oMath", namespaces=NS))

        if level:
            etype = "heading"
        elif lst:
            etype = "list_item"
        else:
            etype = "paragraph"

        candidate = None
        if etype == "paragraph" and text.strip() and self.cfg["use_visual_heuristics"]:
            candidate = visual_heading_candidate(
                runs, self.cfg["visual_min_size_pt"], self.cfg["visual_requires_bold"])

        if text.strip() or not (images or boxes or page_breaks or equations):
            el = {
                "type": etype,
                "text": text,
                "direction": tx.paragraph_direction(p, text),
                "alignment": tx.paragraph_alignment(p),
                "style": style_name or style_id,
                "runs": runs,
                "source_location": src,
            }
            if etype == "heading":
                el["level"] = level
                el["heading_confidence"] = confidence
            if etype == "list_item":
                el.update(list_id=lst["list_id"], list_kind=lst["list_kind"], level=lst["level"])
            if candidate:
                el["heading_review"] = {"suggested_level": candidate, "confidence": "low"}
                self._issue("info", "عنوان بصري محتمل (خط عريض وكبير بدون Style) يحتاج مراجعة",
                            "VISUAL_HEADING_CANDIDATE")
            self._add(el)

        for _ in range(page_breaks):
            self._add({"type": "page_break", "text": "", "source_location": src})

        if equations:
            self._issue("warning", "معادلة (OMML) لم تُستخرج نصيًا في المرحلة الأولى",
                        "EQUATION_NOT_EXTRACTED")
            self._add({"type": "equation", "text": "", "omml_count": equations, "source_location": src})

        for box in boxes:
            self._issue("info", "نص داخل مربع نص مستخرج كعنصر منفصل", "TEXT_BOX")
            self._add({"type": "text_box", "text": box, "source_location": src})

        for img in images:
            self._add({"type": "image", "asset_id": img["asset_id"], "alt_text": img["alt_text"],
                       "inline": img["inline"], "source_location": src})

    def _unsupported(self, child, idx, tag):
        text = "".join(t.text or "" for t in child.iter(qw("t")))
        images = self.images.place(child)
        severity = "warning" if (text.strip() or images) else "info"
        self._issue(severity, f"عنصر غير مدعوم بالكامل في المرحلة الأولى: {tag}", "UNSUPPORTED_BLOCK")
        self._add({
            "type": "unsupported",
            "xml_tag": f"w:{tag}",
            "text": text,
            "image_ids": [a["asset_id"] for a in images],
            "source_location": {"body_child_index": idx},
        })


def parse_docx(src, rec, settings, root, assets_dir):
    with DocxPackage(src) as pkg:
        parser = _Parser(pkg, rec, settings, root, assets_dir)
        elements = parser.run()
        headers = header_footer_parts(pkg, pkg.body)
        for h in headers:
            if h.get("image_count"):
                parser.doc_issues.append(make_issue(
                    "warning", f"صور داخل {h['kind']} لم تُستخرج في المرحلة الأولى", "HEADER_IMAGE"))
        return {
            "elements": elements,
            "page_setup": page_setup(pkg.body),
            "headers_footers": headers,
            "assets": parser.images.assets,
            "issues": parser.doc_issues,
        }
