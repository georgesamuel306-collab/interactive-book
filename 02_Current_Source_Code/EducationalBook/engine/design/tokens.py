import json
from pathlib import Path


def load_tokens(root):
    return json.loads((Path(root) / "config" / "design_tokens.json").read_text(encoding="utf-8"))
