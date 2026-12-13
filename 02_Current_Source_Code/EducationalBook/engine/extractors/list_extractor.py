"""List detection from direct numbering, style numbering, or list style names."""
from ..core.ns import get_val, qw


def _entry(num_id, ilvl, pkg):
    return {"list_id": f"LIST_{num_id}", "list_kind": pkg.list_kind(num_id, ilvl), "level": ilvl}


def resolve_list(p, style_id, style_name, pkg):
    ppr = p.find(qw("pPr"))
    numpr = ppr.find(qw("numPr")) if ppr is not None else None
    if numpr is not None:
        num_id = get_val(numpr, "numId")
        if num_id is None or num_id == "0":
            return None
        return _entry(num_id, int(get_val(numpr, "ilvl") or 0), pkg)

    style = pkg.styles.get(style_id) if style_id else None
    if style and style["numbering"]:
        num = style["numbering"]
        if num["numId"] == "0":
            return None
        return _entry(num["numId"], num["ilvl"], pkg)

    name = (style_name or "").lower()
    if name.startswith("list bullet"):
        return {"list_id": f"STYLE_{style_id}", "list_kind": "bullet", "level": 0}
    if name.startswith("list number"):
        return {"list_id": f"STYLE_{style_id}", "list_kind": "numbered", "level": 0}
    return None
