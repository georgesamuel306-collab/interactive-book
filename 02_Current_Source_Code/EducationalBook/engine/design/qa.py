"""Verifies the produced DOCX still contains every word of the source model."""
import re

from docx import Document
from docx.oxml.ns import qn

from ..core.walk import collect_text


def _norm(s):
    return re.sub(r"\s+", "", s)


def verify_output(docx_path, models, placeholder):
    doc = Document(str(docx_path))
    out_raw = "".join(t.text or "" for t in doc.element.body.iter(qn("w:t")))
    placeholders = out_raw.count(placeholder)
    out_text = out_raw.replace(placeholder, "")

    parts = []
    for m in models:
        collect_text(m["elements"], parts)
    src_text = "".join(parts)

    ns, no = _norm(src_text), _norm(out_text)
    match = ns == no
    diff = None
    if not match:
        i = next((k for k, (a, b) in enumerate(zip(ns, no)) if a != b), min(len(ns), len(no)))
        diff = {"position": i, "source": ns[i:i + 40], "output": no[i:i + 40]}
    return {
        "text_match": match,
        "source_chars": len(ns),
        "output_chars": len(no),
        "placeholders": placeholders,
        "tables_in_output": len(doc.tables),
        "first_difference": diff,
    }
