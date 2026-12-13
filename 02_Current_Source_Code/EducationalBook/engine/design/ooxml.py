"""Low-level OOXML helpers. Property elements are inserted in schema order
so Word does not flag the file as damaged."""
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import RGBColor

PPR_ORDER = ["pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl", "numPr",
             "suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens", "kinsoku", "wordWrap",
             "overflowPunct", "topLinePunct", "autoSpaceDE", "autoSpaceDN", "bidi", "adjustRightInd",
             "snapToGrid", "spacing", "ind", "contextualSpacing", "mirrorIndents", "suppressOverlap", "jc",
             "textDirection", "textAlignment", "textboxTightWrap", "outlineLvl", "divId", "cnfStyle",
             "rPr", "sectPr", "pPrChange"]
RPR_ORDER = ["rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps", "strike", "dstrike",
             "outline", "shadow", "emboss", "imprint", "noProof", "snapToGrid", "vanish", "webHidden",
             "color", "spacing", "w", "kern", "position", "sz", "szCs", "highlight", "u", "effect", "bdr",
             "shd", "fitText", "vertAlign", "rtl", "cs", "em", "lang", "eastAsianLayout", "specVanish", "oMath"]
TBLPR_ORDER = ["tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize",
               "tblStyleColBandSize", "tblW", "jc", "tblCellSpacing", "tblInd", "tblBorders", "shd",
               "tblLayout", "tblCellMar", "tblLook"]
TCPR_ORDER = ["cnfStyle", "tcW", "gridSpan", "hMerge", "vMerge", "tcBorders", "shd", "noWrap",
              "tcMar", "textDirection", "tcFitText", "vAlign", "hideMark"]


FONT = "Arial"


def _local(el):
    return el.tag.split("}")[1] if "}" in el.tag else el.tag


def set_child(parent, name, order, attrs=None, children=None):
    old = parent.find(qn(f"w:{name}"))
    if old is not None:
        parent.remove(old)
    el = OxmlElement(f"w:{name}")
    for k, v in (attrs or {}).items():
        el.set(qn(f"w:{k}"), v)
    for c in children or []:
        el.append(c)
    idx = order.index(name)
    for i, sib in enumerate(list(parent)):
        n = _local(sib)
        if n in order and order.index(n) > idx:
            parent.insert(i, el)
            return el
    parent.append(el)
    return el


def rgb(hex_color):
    h = hex_color.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def rtl_paragraph(p):
    set_child(p._p.get_or_add_pPr(), "bidi", PPR_ORDER)


def complex_script(run, size_pt):
    rpr = run._r.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is not None:
        rfonts.set(qn("w:cs"), FONT)
    set_child(rpr, "rtl", RPR_ORDER)
    set_child(rpr, "szCs", RPR_ORDER, {"val": str(int(size_pt * 2))})


def shade_cell(cell, fill):
    set_child(cell._tc.get_or_add_tcPr(), "shd", TCPR_ORDER,
              {"val": "clear", "color": "auto", "fill": fill.lstrip("#")})


def _borders(color, size, edges):
    out = []
    for edge in edges:
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(size))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color.lstrip("#"))
        out.append(el)
    return out


ALL_EDGES = ("top", "left", "bottom", "right")


def cell_borders(cell, color, size):
    set_child(cell._tc.get_or_add_tcPr(), "tcBorders", TCPR_ORDER,
              children=_borders(color, size, ALL_EDGES))


def table_borders(table, color, size):
    set_child(table._tbl.tblPr, "tblBorders", TBLPR_ORDER,
              children=_borders(color, size, ("top", "left", "bottom", "right", "insideH", "insideV")))


def bidi_table(table):
    set_child(table._tbl.tblPr, "bidiVisual", TBLPR_ORDER)


def bottom_border(paragraph, color, size):
    set_child(paragraph._p.get_or_add_pPr(), "pBdr", PPR_ORDER,
              children=_borders(color, size, ("bottom",)))


def picture_alt(run, alt):
    for docpr in run._r.xpath(".//wp:docPr"):
        docpr.set("descr", alt or "")


def add_page_field(paragraph):
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    r = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = "1"
    r.append(t)
    fld.append(r)
    paragraph._p.append(fld)
