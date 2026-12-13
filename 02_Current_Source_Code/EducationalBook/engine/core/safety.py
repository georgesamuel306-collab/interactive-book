"""Guards that keep every write away from the source folder."""
from pathlib import Path


class SourceWriteError(PermissionError):
    pass


def ensure_outside_source(path, root):
    source = (Path(root) / "source").resolve()
    target = Path(path).resolve()
    if target == source or source in target.parents:
        raise SourceWriteError(f"رفض الكتابة داخل مجلد المصدر: {target}")
