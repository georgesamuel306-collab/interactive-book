"""Checks a file is a usable DOCX before any parsing happens. Never writes."""
import zipfile

from lxml import etree

from ..core.issues import make_issue
from ..core.ns import XML_PARSER

OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


def validate_docx(path):
    with open(path, "rb") as f:
        head = f.read(8)
    if head == OLE_MAGIC:
        return {"status": "protected",
                "issues": [make_issue("blocking", "الملف محمي بكلمة مرور أو مشفّر", "PROTECTED")]}
    if not zipfile.is_zipfile(path):
        return {"status": "invalid",
                "issues": [make_issue("blocking", "الملف ليس DOCX صالحًا (ZIP تالف أو امتداد خاطئ)", "NOT_ZIP")]}

    issues = []
    try:
        with zipfile.ZipFile(path, mode="r") as z:
            names = set(z.namelist())
            if "word/document.xml" not in names:
                issues.append(make_issue("blocking", "word/document.xml غير موجود", "MISSING_DOCUMENT_XML"))
            else:
                try:
                    etree.fromstring(z.read("word/document.xml"), XML_PARSER)
                except etree.XMLSyntaxError as exc:
                    issues.append(make_issue("blocking", f"XML تالف داخل المستند: {exc}", "BAD_XML"))
            if z.testzip() is not None:
                issues.append(make_issue("blocking", "يوجد جزء تالف داخل الحزمة (CRC)", "BAD_CRC"))
            if "[Content_Types].xml" not in names:
                issues.append(make_issue("warning", "[Content_Types].xml غير موجود", "NO_CONTENT_TYPES"))
    except zipfile.BadZipFile as exc:
        issues.append(make_issue("blocking", f"ZIP تالف: {exc}", "BAD_ZIP"))

    if any(i["severity"] == "blocking" for i in issues):
        status = "invalid"
    elif issues:
        status = "valid_with_warnings"
    else:
        status = "valid"
    return {"status": status, "issues": issues}
