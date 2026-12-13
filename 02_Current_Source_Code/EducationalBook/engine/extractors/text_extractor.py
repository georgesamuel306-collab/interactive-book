"""Text, run formatting, direction, alignment, text boxes and page breaks."""
import re

from ..core.ns import NS, flag, get_val, local, qw

ARABIC = re.compile(r"[\u0600-\u06FF\u0750-\u077F]")
LATIN = re.compile(r"[A-Za-z]")
JC = {"both": "justify", "center": "center", "right": "right",
      "end": "right", "left": "left", "start": "left"}


def _runs(p):
    return p.xpath(".//w:r[not(ancestor::w:txbxContent)]", namespaces=NS)


def run_text(run):
    parts = []
    for child in run:
        if not isinstance(child.tag, str):
            continue
        tag = local(child)
        if tag == "t":
            parts.append(child.text or "")
        elif tag == "tab":
            parts.append("\t")
        elif tag == "br":
            parts.append("" if child.get(qw("type")) == "page" else "\n")
        elif tag == "cr":
            parts.append("\n")
        elif tag == "noBreakHyphen":
            parts.append("-")
    return "".join(parts)


def paragraph_text(p):
    return "".join(run_text(r) for r in _runs(p))


def run_format(rpr):
    sz = get_val(rpr, "sz")
    return {
        "bold": flag(rpr, "b"),
        "italic": flag(rpr, "i"),
        "size_pt": int(sz) / 2 if sz else None,
        "color": get_val(rpr, "color"),
    }


def paragraph_runs(p):
    out = []
    for run in _runs(p):
        text = run_text(run)
        if text:
            out.append({"text": text, **run_format(run.find(qw("rPr")))})
    return out


def paragraph_direction(p, text):
    ppr = p.find(qw("pPr"))
    if ppr is not None and ppr.find(qw("bidi")) is not None:
        return "rtl"
    ar = bool(ARABIC.search(text))
    lat = bool(LATIN.search(text))
    if ar and lat:
        return "mixed"
    if ar:
        return "rtl"
    if lat:
        return "ltr"
    return "neutral"


def paragraph_alignment(p):
    val = get_val(p.find(qw("pPr")), "jc")
    return JC.get(val, val)


def textboxes(container):
    boxes = container.xpath(".//w:txbxContent[not(ancestor::w:txbxContent)]", namespaces=NS)
    return ["".join(t.text or "" for t in box.iter(qw("t"))) for box in boxes]


def page_break_count(p):
    return len(p.xpath('.//w:br[@w:type="page"][not(ancestor::w:txbxContent)]', namespaces=NS))
