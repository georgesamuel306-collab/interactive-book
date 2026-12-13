import hashlib
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from engine import pipeline  # noqa: E402
from engine.config import Paths, load_settings  # noqa: E402
from engine.core.io_utils import read_json  # noqa: E402
from engine.core.safety import SourceWriteError, ensure_outside_source  # noqa: E402
from make_sample_docx import make_sample  # noqa: E402


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="edbook_"))
        shutil.copytree(ROOT / "config", cls.tmp / "config")
        src = cls.tmp / "source" / "explanations"
        src.mkdir(parents=True)
        make_sample(src / "01_Sample.docx", cls.tmp / "pic.png")
        (src / "~$lock.docx").write_bytes(b"temp")
        (src / "broken.docx").write_bytes(b"not a docx")
        cls.paths = Paths(cls.tmp)
        cls.settings = load_settings(cls.tmp)
        cls.before = _sha(src / "01_Sample.docx")
        cls.manifest = pipeline.cmd_extract(cls.paths, cls.settings)
        cls.ok = pipeline.cmd_validate(cls.paths, cls.settings)
        pipeline.cmd_report(cls.paths, cls.settings)
        cls.model = read_json(cls.tmp / "workspace" / "extracted" / "DOC_001" / "document_model.json")
        cls.integrity = read_json(cls.tmp / "reports" / "integrity_report.json")

    def test_temp_files_ignored(self):
        names = [d["filename"] for d in self.manifest["documents"]]
        self.assertIn("01_Sample.docx", names)
        self.assertNotIn("~$lock.docx", names)

    def test_source_untouched(self):
        self.assertEqual(_sha(self.tmp / "source" / "explanations" / "01_Sample.docx"), self.before)

    def test_element_types_present(self):
        types = {e["type"] for e in self.model["elements"]}
        for t in ("heading", "list_item", "table", "image", "page_break", "paragraph"):
            self.assertIn(t, types)

    def test_first_element_is_heading_in_order(self):
        first = self.model["elements"][0]
        self.assertEqual(first["type"], "heading")
        self.assertEqual(first["text"], "مقدمة الدرس")
        orders = [e["order"] for e in self.model["elements"]]
        self.assertEqual(orders, sorted(orders))

    def test_merged_cell_span(self):
        table = next(e for e in self.model["elements"] if e["type"] == "table")
        self.assertEqual(table["cells"][0][0]["span"], 2)
        self.assertEqual(table["cells"][0][0]["text"], "عنوان مدمج")

    def test_visual_heading_only_suggested(self):
        flagged = [e for e in self.model["elements"] if "heading_review" in e]
        self.assertEqual(len(flagged), 1)
        self.assertEqual(flagged[0]["type"], "paragraph")
        self.assertEqual(flagged[0]["text"], "عنوان بصري بدون Style")

    def test_list_kinds(self):
        kinds = [e["list_kind"] for e in self.model["elements"] if e["type"] == "list_item"]
        self.assertIn("bullet", kinds)
        self.assertIn("numbered", kinds)

    def test_image_catalogued_inside_workspace(self):
        catalog = read_json(self.tmp / "workspace" / "extracted" / "assets_catalog.json")["assets"]
        self.assertEqual(len(catalog), 1)
        self.assertTrue((self.tmp / catalog[0]["copied_to"]).exists())
        self.assertNotIn("source", Path(catalog[0]["copied_to"]).parts[:1])

    def test_integrity_all_pass_for_sample(self):
        doc = next(d for d in self.integrity["documents"] if d["doc_id"] == "DOC_001")
        self.assertEqual(set(doc["checks"].values()), {"pass"})

    def test_broken_file_marked_and_overall_fails(self):
        broken = next(d for d in self.manifest["documents"] if d["filename"] == "broken.docx")
        self.assertEqual(broken["validation_status"], "invalid")
        self.assertEqual(broken["extraction_status"], "failed")
        self.assertFalse(self.ok)

    def test_html_report_written(self):
        html = (self.tmp / "reports" / "extraction_report.html").read_text(encoding="utf-8")
        self.assertIn("تقرير الاستخراج", html)

    def test_writes_into_source_are_refused(self):
        with self.assertRaises(SourceWriteError):
            ensure_outside_source(self.tmp / "source" / "explanations" / "x.json", self.tmp)


if __name__ == "__main__":
    unittest.main()
