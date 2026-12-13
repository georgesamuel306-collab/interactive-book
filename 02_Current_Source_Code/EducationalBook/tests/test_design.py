import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from docx import Document  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402

from engine import pipeline  # noqa: E402
from engine.config import Paths, load_settings  # noqa: E402
from engine.core.io_utils import read_json  # noqa: E402
from engine.design.render import find_soffice  # noqa: E402
from make_sample_docx import make_sample  # noqa: E402


class DesignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="edbook_design_"))
        shutil.copytree(ROOT / "config", cls.tmp / "config")
        src = cls.tmp / "source" / "explanations"
        src.mkdir(parents=True)
        make_sample(src / "01_Sample.docx", cls.tmp / "pic.png")
        (src / "broken.docx").write_bytes(b"not a docx")
        cls.paths = Paths(cls.tmp)
        cls.settings = load_settings(cls.tmp)
        pipeline.cmd_extract(cls.paths, cls.settings)
        pipeline.cmd_validate(cls.paths, cls.settings)
        cls.ok = pipeline.cmd_design(cls.paths, cls.settings)
        cls.report = read_json(cls.tmp / "reports" / "design_report.json")

    def test_outputs_created(self):
        names = {o["output"] for o in self.report["outputs"]}
        self.assertIn("DOC_001_01_Sample", names)
        self.assertIn("Book_Complete", names)
        for o in self.report["outputs"]:
            self.assertTrue((self.tmp / o["docx"]).exists())

    def test_text_preserved(self):
        for o in self.report["outputs"]:
            self.assertTrue(o["qa"]["text_match"], o["output"])
            self.assertIsNone(o["qa"]["first_difference"])

    def test_unverified_document_excluded(self):
        self.assertIn("broken.docx", self.report["skipped_not_verified"])
        names = {o["output"] for o in self.report["outputs"]}
        self.assertFalse(any("broken" in n for n in names))

    def test_rtl_and_tables_in_output(self):
        path = self.tmp / "output" / "DOCX" / "Book_Complete.docx"
        doc = Document(str(path))
        body = doc.element.body
        self.assertGreater(len(body.findall(".//" + qn("w:bidi"))), 0)
        self.assertGreaterEqual(len(doc.tables), 1)
        footer = doc.sections[0].footer._element
        self.assertGreater(len(footer.findall(".//" + qn("w:fldSimple"))), 0)

    def test_source_still_untouched_by_design(self):
        self.assertEqual(len(list((self.tmp / "source" / "explanations").glob("*.docx"))), 2)

    @unittest.skipUnless(find_soffice(), "LibreOffice غير مثبت")
    def test_pdf_rendered(self):
        pdf = self.tmp / "output" / "PDF" / "Book_Complete.pdf"
        self.assertTrue(pdf.exists())
        self.assertGreater(pdf.stat().st_size, 1000)


if __name__ == "__main__":
    unittest.main()
