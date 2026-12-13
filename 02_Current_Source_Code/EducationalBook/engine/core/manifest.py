import hashlib
import json
from datetime import datetime


def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def settings_hash(settings):
    raw = json.dumps(settings, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def build_manifest(settings, documents):
    return {
        "project": settings["project"],
        "engine_version": settings["engine_version"],
        "phase": settings["phase"],
        "mode": settings["mode"],
        "generated_at": now_iso(),
        "extraction_settings_hash": settings_hash(settings),
        "documents": documents,
    }
