"""Pipeline stages: scan -> extract -> validate -> report.
Source files are only ever read. All writes go to workspace/ and reports/."""
from pathlib import Path

from .core.document_model import build_document
from .core.document_parser import parse_docx
from .core.io_utils import read_json, write_json
from .core.issues import count_severities, make_issue
from .core.manifest import build_manifest, now_iso
from .core.safety import ensure_outside_source
from .core.scanner import assign_ids, mark_duplicates, scan_folder, sha256_file
from .core.walk import gather_issues
from .reports.report_generator import build_html
from .design.book_builder import EQUATION_PLACEHOLDER, BookBuilder
from .design.qa import verify_output
from .design.render import docx_to_pdf
from .design.tokens import load_tokens
from .validators.document_validator import validate_docx
from .validators.integrity_checker import check_document


class PipelineError(Exception):
    pass


def _save(paths, path, obj):
    ensure_outside_source(path, paths.root)
    write_json(path, obj)


def _sources(paths, settings):
    records = []
    records += scan_folder(paths.source_explanations, "explanation", settings, paths.root)
    records += scan_folder(paths.source_questions, "question", settings, paths.root)
    assign_ids(records)
    mark_duplicates(records)
    return records


def _assert_sources_unchanged(paths, records):
    changed = [r["relative_path"] for r in records
               if r.get("sha256") and sha256_file(paths.root / r["relative_path"]) != r["sha256"]]
    if changed:
        raise PipelineError("تغيّر ملف أصلي أثناء المعالجة، وتم إيقاف التشغيل: " + ", ".join(changed))


def _extraction_status(issues, failed):
    if failed:
        return "failed"
    c = count_severities(issues)
    if c["blocking"] or c["error"]:
        return "partial"
    if c["warning"]:
        return "extracted_with_warnings"
    return "extracted"


def _manifest_entry(rec, model):
    return {
        "doc_id": rec["doc_id"],
        "filename": rec["filename"],
        "relative_path": rec["relative_path"],
        "document_type": rec["document_type"],
        "sha256": rec.get("sha256"),
        "size_bytes": rec["size_bytes"],
        "modified_at": rec["modified_at"],
        "duplicate_of": rec.get("duplicate_of"),
        "validation_status": rec["validation_status"],
        "counts": model["counts"],
        "extraction_status": model["extraction_status"],
        "issues": count_severities(gather_issues(model)),
        "integrity_status": "not_checked",
    }


def cmd_scan(paths, settings):
    records = _sources(paths, settings)
    if not records:
        print("لا توجد ملفات DOCX داخل source/explanations أو source/questions.")
    for r in records:
        print(f"{r['doc_id']}  {r['document_type']:<12} {r['relative_path']}  ({r['size_bytes'] / 1024:.0f} KB)")
    return records


def cmd_extract(paths, settings):
    paths.ensure_dirs()
    records = _sources(paths, settings)
    if not records:
        print("لا توجد ملفات DOCX للاستخراج. ضعها في source/explanations ثم أعد التشغيل.")
        return None

    catalog, docs = [], []
    for rec in records:
        src = paths.root / rec["relative_path"]
        print(f"[extract] {rec['doc_id']} {rec['filename']}")
        validation = validate_docx(src)
        rec["validation_status"] = validation["status"]
        failed = validation["status"] in ("invalid", "protected")
        ws = paths.extracted / rec["doc_id"]
        page, headers, elements = {}, [], []
        issues = list(validation["issues"])

        if not failed:
            try:
                result = parse_docx(src, rec, settings, paths.root, ws / "assets")
                page, headers, elements = result["page_setup"], result["headers_footers"], result["elements"]
                issues += result["issues"]
                catalog += result["assets"]
            except Exception as exc:
                failed = True
                issues.append(make_issue("blocking", f"فشل الاستخراج: {exc}", "EXTRACT_FAILED"))

        model = build_document(rec, page, headers, elements, issues)
        model["extraction_status"] = _extraction_status(gather_issues(model), failed)
        _save(paths, ws / "document_model.json", model)
        docs.append(_manifest_entry(rec, model))

    _save(paths, paths.extracted / "assets_catalog.json", {"assets": catalog})
    manifest = build_manifest(settings, docs)
    _save(paths, paths.manifests / "book_manifest.json", manifest)
    _assert_sources_unchanged(paths, records)
    print(f"تم استخراج {len(docs)} ملف.")
    return manifest


def cmd_validate(paths, settings):
    manifest_path = paths.manifests / "book_manifest.json"
    if not manifest_path.exists():
        raise PipelineError("لا يوجد book_manifest.json. شغّل extract أولًا.")
    manifest = read_json(manifest_path)
    catalog_path = paths.extracted / "assets_catalog.json"
    catalog = read_json(catalog_path)["assets"] if catalog_path.exists() else []

    results, all_ok = [], True
    for doc in manifest["documents"]:
        src = paths.root / doc["relative_path"]
        unchanged = doc["sha256"] is None or sha256_file(src) == doc["sha256"]
        model = read_json(paths.extracted / doc["doc_id"] / "document_model.json")
        failed = doc["validation_status"] in ("invalid", "protected")

        if failed:
            result = {"doc_id": doc["doc_id"], "checks": {k: "skipped" for k in
                      ("text_match", "order_match", "table_match", "media_match")},
                      "counts": {}, "issues": []}
            ok = False
        else:
            assets = [a for a in catalog if a["doc_id"] == doc["doc_id"]]
            result = check_document(src, model, assets, paths.root)
            ok = all(v == "pass" for v in result["checks"].values())

        if not unchanged:
            result["issues"].append(make_issue("blocking", "الملف الأصلي تغيّر منذ الاستخراج", "SOURCE_CHANGED"))
            ok = False

        result["filename"] = doc["filename"]
        result["source_file_unchanged"] = unchanged
        all_issues = gather_issues(model) + result["issues"]
        doc["integrity_status"] = "pass" if ok else "fail"
        doc["issues"] = count_severities(all_issues)
        doc["extraction_status"] = _extraction_status(all_issues, failed)
        results.append(result)
        all_ok = all_ok and ok
        mark = "✔" if ok else "✖"
        print(f"{mark} {doc['filename']}: " + ", ".join(f"{k}={v}" for k, v in result["checks"].items()))

    _save(paths, paths.reports / "integrity_report.json",
          {"generated_at": now_iso(), "all_passed": all_ok, "documents": results})
    _save(paths, manifest_path, manifest)
    print("النتيجة: " + ("كل الفحوص ناجحة" if all_ok else "توجد فحوص فاشلة — راجع integrity_report.json"))
    return all_ok


def cmd_report(paths, settings):
    manifest_path = paths.manifests / "book_manifest.json"
    if not manifest_path.exists():
        raise PipelineError("لا يوجد book_manifest.json. شغّل extract أولًا.")
    manifest = read_json(manifest_path)
    integ_path = paths.reports / "integrity_report.json"
    integrity = read_json(integ_path) if integ_path.exists() else None
    models = {d["doc_id"]: read_json(paths.extracted / d["doc_id"] / "document_model.json")
              for d in manifest["documents"]}
    mapping = read_json(paths.chapter_mapping) if paths.chapter_mapping.exists() else None
    out = paths.reports / "extraction_report.html"
    ensure_outside_source(out, paths.root)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_html(manifest, integrity, models, mapping), encoding="utf-8")
    print(f"تم إنشاء التقرير: {out}")
    return True


def cmd_all(paths, settings):
    if cmd_extract(paths, settings) is None:
        return False
    ok = cmd_validate(paths, settings)
    cmd_report(paths, settings)
    return ok


def cmd_design(paths, settings):
    """Builds styled DOCX/PDF from documents that passed validate. Refuses unverified content."""
    manifest_path = paths.manifests / "book_manifest.json"
    if not manifest_path.exists():
        raise PipelineError("لا يوجد book_manifest.json. شغّل extract ثم validate أولًا.")
    manifest = read_json(manifest_path)
    eligible = [d for d in manifest["documents"] if d.get("integrity_status") == "pass"]
    skipped = [d["filename"] for d in manifest["documents"] if d.get("integrity_status") != "pass"]
    if not eligible:
        raise PipelineError("لا توجد مذكرات اجتازت فحص السلامة. راجع integrity_report.json أولًا.")

    catalog_path = paths.extracted / "assets_catalog.json"
    catalog = read_json(catalog_path)["assets"] if catalog_path.exists() else []
    assets = {a["asset_id"]: a for a in catalog}
    tokens = load_tokens(paths.root)
    models = {d["doc_id"]: read_json(paths.extracted / d["doc_id"] / "document_model.json") for d in eligible}

    targets = [(f"{d['doc_id']}_{Path(d['filename']).stem}", [models[d["doc_id"]]]) for d in eligible]
    targets.append(("Book_Complete", [models[d["doc_id"]] for d in eligible]))

    results, all_ok = [], True
    for name, mods in targets:
        out_docx = paths.output_docx / f"{name}.docx"
        ensure_outside_source(out_docx, paths.root)
        out_docx.parent.mkdir(parents=True, exist_ok=True)
        builder = BookBuilder(tokens, paths.root, assets, tokens.get("book_title", "منهج تعليمي"))
        build_info = builder.build(mods, out_docx)
        qa = verify_output(out_docx, mods, EQUATION_PLACEHOLDER)
        pdf, pdf_err = docx_to_pdf(out_docx, paths.output_pdf)
        ok = qa["text_match"]
        all_ok = all_ok and ok
        results.append({"output": name, "docx": out_docx.relative_to(paths.root).as_posix(),
                        "pdf": pdf.relative_to(paths.root).as_posix() if pdf else None,
                        "pdf_message": pdf_err, "build": build_info, "qa": qa})
        print(f"{'✔' if ok else '✖'} {name}.docx  نص مطابق={qa['text_match']}  "
              f"جداول={qa['tables_in_output']}  PDF={'نعم' if pdf else pdf_err}")

    _save(paths, paths.reports / "design_report.json",
          {"generated_at": now_iso(), "all_passed": all_ok, "skipped_not_verified": skipped,
           "outputs": results})
    if skipped:
        print("تم استبعاد مذكرات لم تجتز الفحص: " + ", ".join(skipped))
    return all_ok
