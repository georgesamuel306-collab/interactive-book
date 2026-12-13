"""Page setup, and header/footer text from section references."""
from ..core.ns import qa, qr, qw, local
from . import text_extractor as tx


def _cm(value):
    return round(int(value) / 567, 2) if value else None


def page_setup(body):
    sect = body.find(qw("sectPr"))
    if sect is None:
        return {}
    pg = sect.find(qw("pgSz"))
    mar = sect.find(qw("pgMar"))
    return {
        "paper_width_cm": _cm(pg.get(qw("w"))) if pg is not None else None,
        "paper_height_cm": _cm(pg.get(qw("h"))) if pg is not None else None,
        "orientation": (pg.get(qw("orient")) if pg is not None else None) or "portrait",
        "margins_cm": {k: (_cm(mar.get(qw(k))) if mar is not None else None)
                       for k in ("top", "bottom", "left", "right")},
    }


def header_footer_parts(pkg, body):
    sect = body.find(qw("sectPr"))
    out = []
    if sect is None:
        return out
    for ref in sect:
        tag = local(ref)
        if tag not in ("headerReference", "footerReference"):
            continue
        kind = "header" if tag.startswith("header") else "footer"
        kind_type = ref.get(qw("type")) or "default"
        root = pkg.parse_part(pkg.rels.get(ref.get(qr("id"))))
        if root is None:
            out.append({"kind": kind, "type": kind_type, "text": "", "image_count": 0, "missing": True})
            continue
        lines = [tx.paragraph_text(p) for p in root.iter(qw("p"))]
        out.append({
            "kind": kind,
            "type": kind_type,
            "text": "\n".join(x for x in lines if x.strip()),
            "image_count": len(list(root.iter(qa("blip")))),
        })
    return out
