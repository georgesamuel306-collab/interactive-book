"""Table grid: rows, cells, horizontal spans, vertical merges, nested tables."""
from ..core.ns import get_val, local, qw


def _span(tc):
    v = get_val(tc.find(qw("tcPr")), "gridSpan")
    return int(v) if v else 1


def _vmerge(tc):
    tcpr = tc.find(qw("tcPr"))
    if tcpr is None:
        return None
    vm = tcpr.find(qw("vMerge"))
    if vm is None:
        return None
    return vm.get(qw("val")) or "continue"


def extract_table(tbl, describe_paragraph):
    rows = []
    for r_i, tr in enumerate(tbl.findall(qw("tr"))):
        row, col = [], 0
        for tc in tr.findall(qw("tc")):
            span = _span(tc)
            descs, nested, extra = [], [], []
            for child in tc:
                if not isinstance(child.tag, str):
                    continue
                tag = local(child)
                if tag == "p":
                    descs.append(describe_paragraph(child))
                elif tag == "tbl":
                    nested.append(extract_table(child, describe_paragraph))
                elif tag == "tcPr":
                    continue
                else:
                    extra.append("".join(t.text or "" for t in child.iter(qw("t"))))
            texts = [d["text"] for d in descs] + [e for e in extra if e]
            row.append({
                "row": r_i,
                "col": col,
                "span": span,
                "vmerge": _vmerge(tc),
                "text": "\n".join(texts),
                "image_ids": [i for d in descs for i in d["image_ids"]],
                "text_boxes": [b for d in descs for b in d["text_boxes"]],
                "nested_tables": nested,
            })
            col += span
        rows.append(row)
    columns = max((sum(c["span"] for c in r) for r in rows), default=0)
    first = tbl.find(qw("tr"))
    header = first is not None and first.find(f"{qw('trPr')}/{qw('tblHeader')}") is not None
    bidi = tbl.find(f"{qw('tblPr')}/{qw('bidiVisual')}") is not None
    return {
        "rows": len(rows),
        "columns": columns,
        "has_header_row": header,
        "direction": "rtl" if bidi else "auto",
        "cells": rows,
    }
