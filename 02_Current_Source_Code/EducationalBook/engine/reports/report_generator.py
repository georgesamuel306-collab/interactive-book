"""Builds extraction_report.html (RTL, self-contained, no external assets)."""
import html

from ..core.walk import gather_issues

CSS = """body{font-family:Arial,sans-serif;background:#F3F3F0;color:#1F2A33;margin:24px;line-height:1.6}
h1{color:#173957}h2{color:#173957;margin-top:0}
table{border-collapse:collapse;width:100%;background:#fff;margin-bottom:24px}
th{background:#173957;color:#fff;padding:8px}td{border:1px solid #d8dde2;padding:6px;text-align:center}
section{background:#fff;padding:12px 16px;margin-bottom:16px;border-right:4px solid #D6B65D}
.blocking,.error,.fail{color:#A64D61;font-weight:bold}.warning{color:#8a6d1d}
.info{color:#405D70}.pass{color:#2e7d32;font-weight:bold}.skipped{color:#5B6770}"""


def _e(v):
    return html.escape(str(v))


def build_html(manifest, integrity, models, mapping):
    integ = {d["doc_id"]: d for d in integrity["documents"]} if integrity else {}
    if integrity is None:
        overall = "لم يُشغَّل فحص السلامة بعد (شغّل validate)"
    elif integrity["all_passed"]:
        overall = "كل الفحوص ناجحة"
    else:
        overall = "توجد فحوص فاشلة أو ملفات غير صالحة"

    out = [
        "<!DOCTYPE html><html lang='ar' dir='rtl'><head><meta charset='utf-8'>",
        "<title>تقرير الاستخراج</title>", f"<style>{CSS}</style></head><body>",
        "<h1>تقرير الاستخراج — المرحلة الأولى</h1>",
        f"<p>تاريخ الإنشاء: {_e(manifest['generated_at'])} — الإصدار: {_e(manifest['engine_version'])}</p>",
        f"<p><strong>الحالة العامة:</strong> {_e(overall)}</p>",
        "<table><tr><th>الرقم</th><th>الملف</th><th>النوع</th><th>صلاحية الملف</th>"
        "<th>الاستخراج</th><th>فقرات</th><th>عناوين</th><th>جداول</th><th>صور</th>"
        "<th>قوائم</th><th>سلامة المحتوى</th></tr>",
    ]
    for d in manifest["documents"]:
        c = d["counts"]
        out.append(
            f"<tr><td>{_e(d['doc_id'])}</td><td>{_e(d['filename'])}</td><td>{_e(d['document_type'])}</td>"
            f"<td>{_e(d['validation_status'])}</td><td>{_e(d['extraction_status'])}</td>"
            f"<td>{c.get('paragraphs', 0)}</td><td>{c.get('headings', 0)}</td><td>{c.get('tables', 0)}</td>"
            f"<td>{c.get('images', 0)}</td><td>{c.get('lists', 0)}</td>"
            f"<td>{_e(d.get('integrity_status', 'not_checked'))}</td></tr>")
    out.append("</table>")

    for d in manifest["documents"]:
        entry = integ.get(d["doc_id"], {})
        out.append(f"<section><h2>{_e(d['filename'])}</h2>")
        checks = entry.get("checks", {})
        if checks:
            out.append("<p>" + " — ".join(
                f"{_e(k)}: <span class='{_e(v)}'>{_e(v)}</span>" for k, v in checks.items()) + "</p>")
        issues = []
        if d["doc_id"] in models:
            issues += gather_issues(models[d["doc_id"]])
        issues += entry.get("issues", [])
        if issues:
            out.append("<ul>")
            for i in issues:
                out.append(f"<li class='{_e(i['severity'])}'>[{_e(i['severity'])}] {_e(i['message'])}</li>")
            out.append("</ul>")
        else:
            out.append("<p>لا توجد ملاحظات.</p>")
        out.append("</section>")

    if mapping:
        out.append("<section><h2>ربط الفصول</h2><ul>")
        for ch in mapping.get("chapters", []):
            out.append(f"<li>{_e(ch.get('chapter_id', ''))} — {_e(ch.get('title', ''))}: "
                       f"{_e(ch.get('mapping_status', ''))}</li>")
        out.append("</ul></section>")

    out.append("</body></html>")
    return "".join(out)
