"""Builds a small DOCX that exercises every Phase 1 feature (used by tests only)."""
from docx import Document
from docx.shared import Inches, Pt
from PIL import Image


def make_sample(path, image_path):
    Image.new("RGB", (40, 30), (20, 60, 90)).save(image_path)
    doc = Document()
    doc.add_heading("مقدمة الدرس", level=1)
    p = doc.add_paragraph()
    p.add_run("هذا نص عربي تجريبي ").bold = True
    p.add_run("مع كلمة English داخل الجملة.")
    doc.add_paragraph("نقطة أولى من القائمة", style="List Bullet")
    doc.add_paragraph("نقطة ثانية من القائمة", style="List Bullet")
    doc.add_paragraph("خطوة أولى", style="List Number")
    doc.add_paragraph("a\tb tab test")

    table = doc.add_table(rows=3, cols=2)
    table.cell(0, 0).merge(table.cell(0, 1))
    table.cell(0, 0).text = "عنوان مدمج"
    table.cell(1, 0).text = "خلية ١"
    table.cell(1, 1).text = "خلية ٢"
    table.cell(2, 0).text = "خلية ٣"
    table.cell(2, 1).text = "خلية ٤"

    doc.add_picture(str(image_path), width=Inches(1))
    doc.add_page_break()
    visual = doc.add_paragraph()
    run = visual.add_run("عنوان بصري بدون Style")
    run.bold = True
    run.font.size = Pt(22)
    doc.add_paragraph("نص أخير بعد الصفحة الجديدة.")
    doc.save(str(path))
