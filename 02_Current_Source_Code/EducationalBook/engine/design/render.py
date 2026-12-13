"""DOCX -> PDF through LibreOffice (headless). Returns a clear message if it is missing."""
import os
import shutil
import subprocess
from pathlib import Path

CANDIDATES = [
    r"C:\Program Files\LibreOffice\program\soffice.exe",
    r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    "/usr/bin/soffice",
    "/usr/bin/libreoffice",
    "/Applications/LibreOffice.app/Contents/MacOS/soffice",
]


def find_soffice():
    env = os.environ.get("LIBREOFFICE_PATH")
    if env and Path(env).exists():
        return env
    for name in ("soffice", "libreoffice"):
        found = shutil.which(name)
        if found:
            return found
    for c in CANDIDATES:
        if Path(c).exists():
            return c
    return None


def docx_to_pdf(docx, out_dir):
    exe = find_soffice()
    if exe is None:
        return None, "LibreOffice غير مثبت. ثبّته أو حدد المسار في المتغير LIBREOFFICE_PATH"
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    res = subprocess.run([exe, "--headless", "--convert-to", "pdf", "--outdir", str(out_dir), str(docx)],
                         capture_output=True, timeout=300)
    pdf = out_dir / (Path(docx).stem + ".pdf")
    if res.returncode != 0 or not pdf.exists():
        return None, f"فشل التحويل إلى PDF: {res.stderr.decode(errors='ignore')[:200]}"
    return pdf, None
