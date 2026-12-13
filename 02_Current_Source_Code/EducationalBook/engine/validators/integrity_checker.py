"""Compares the source DOCX (independently re-read) against the extracted model."""
import re
from pathlib import Path

from ..core.docx_package import DocxPackage
from ..core.issues import make_issue
from ..core.ns import qa, qw
from ..core.walk import collect_text, count_cells, count_images


def _norm(s):
    return re.sub(r"\s+", "", s)


def _first_diff(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i
    return min(len(a), len(b))


def check_document(src, model, assets, root):
    issues, checks = [], {}

    with DocxPackage(src) as pkg:
        body = pkg.body
        raw_text = "".join(t.text or "" for t in body.iter(qw("t")))
        raw_tables = len(body.findall(qw("tbl")))
        raw_cells = len(list(body.iter(qw("tc"))))
        raw_images = len(list(body.iter(qa("blip"))))

    parts = []
    collect_text(model["elements"], parts)
    ext_text = "".join(parts)
    nr, ne = _norm(raw_text), _norm(ext_text)
    if nr == ne:
        checks["text_match"] = "pass"
    else:
        checks["text_match"] = "fail"
        pos = _first_diff(nr, ne)
        issues.append(make_issue(
            "blocking",
            f"النص المستخرج لا يطابق الأصل عند الموضع {pos}: الأصل «{nr[pos:pos+30]}» / المستخرج «{ne[pos:pos+30]}»",
            "TEXT_MISMATCH"))

    idxs = [el["source_location"]["body_child_index"]
            for el in model["elements"] if "source_location" in el]
    checks["order_match"] = "pass" if all(a <= b for a, b in zip(idxs, idxs[1:])) else "fail"
    if checks["order_match"] == "fail":
        issues.append(make_issue("error", "ترتيب العناصر المستخرجة لا يطابق ترتيب الأصل", "ORDER_MISMATCH"))

    ext_tables = sum(1 for el in model["elements"] if el["type"] == "table")
    ext_cells = count_cells(model["elements"])
    checks["table_match"] = "pass" if (raw_tables == ext_tables and raw_cells == ext_cells) else "fail"
    if checks["table_match"] == "fail":
        issues.append(make_issue(
            "error",
            f"الجداول لا تطابق الأصل (أصل: {raw_tables} جدول / {raw_cells} خلية، مستخرج: {ext_tables} / {ext_cells})",
            "TABLE_MISMATCH"))

    ext_images = count_images(model["elements"])
    missing = [a["asset_id"] for a in assets if not (Path(root) / a["copied_to"]).exists()]
    checks["media_match"] = "pass" if (raw_images == ext_images and not missing) else "fail"
    if checks["media_match"] == "fail":
        issues.append(make_issue(
            "error",
            f"الصور لا تطابق الأصل (أصل: {raw_images}، مستخرج: {ext_images}، ملفات مفقودة: {len(missing)})",
            "MEDIA_MISMATCH"))

    return {
        "doc_id": model["doc_id"],
        "checks": checks,
        "counts": {
            "source_text_chars": len(nr),
            "extracted_text_chars": len(ne),
            "source_tables": raw_tables,
            "extracted_tables": ext_tables,
            "source_cells": raw_cells,
            "extracted_cells": ext_cells,
            "source_images": raw_images,
            "extracted_images": ext_images,
        },
        "issues": issues,
    }
