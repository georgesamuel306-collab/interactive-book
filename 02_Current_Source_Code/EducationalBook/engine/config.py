"""Project paths and settings loading."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_settings(root):
    with open(Path(root) / "config" / "book_settings.json", encoding="utf-8") as f:
        return json.load(f)


class Paths:
    def __init__(self, root):
        self.root = Path(root).resolve()
        p = load_settings(self.root)["paths"]
        self.source_explanations = self.root / p["source_explanations"]
        self.source_questions = self.root / p["source_questions"]
        self.workspace = self.root / p["workspace"]
        self.manifests = self.root / p["manifests"]
        self.extracted = self.root / p["extracted"]
        self.reports = self.root / p["reports"]
        self.output_docx = self.root / p["output_docx"]
        self.output_pdf = self.root / p["output_pdf"]
        self.chapter_mapping = self.root / "config" / "chapter_mapping.json"

    def ensure_dirs(self):
        for d in (self.workspace, self.manifests, self.extracted, self.reports,
                  self.output_docx, self.output_pdf):
            d.mkdir(parents=True, exist_ok=True)
