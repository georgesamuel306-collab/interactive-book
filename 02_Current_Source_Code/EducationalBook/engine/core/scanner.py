"""Discovers DOCX files and fingerprints them. Read-only."""
import hashlib
from datetime import datetime, timezone
from pathlib import Path


def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def scan_folder(folder, doc_type, settings, root):
    sc = settings["scanner"]
    folder = Path(folder)
    if not folder.exists():
        return []
    pattern = "**/*" if sc["recursive"] else "*"
    records = []
    for p in sorted(folder.glob(pattern)):
        if not p.is_file():
            continue
        if p.suffix.lower() not in sc["extensions"]:
            continue
        if any(p.name.startswith(prefix) for prefix in sc["ignore_prefixes"]):
            continue
        st = p.stat()
        records.append({
            "filename": p.name,
            "relative_path": p.resolve().relative_to(Path(root).resolve()).as_posix(),
            "document_type": doc_type,
            "size_bytes": st.st_size,
            "modified_at": datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat(),
            "sha256": sha256_file(p) if sc["compute_sha256"] else None,
        })
    return records


def assign_ids(records):
    for i, rec in enumerate(records, 1):
        rec["doc_id"] = f"DOC_{i:03d}"


def mark_duplicates(records):
    seen = {}
    for rec in records:
        h = rec.get("sha256")
        rec["duplicate_of"] = seen.get(h) if h else None
        if h:
            seen.setdefault(h, rec["doc_id"])
