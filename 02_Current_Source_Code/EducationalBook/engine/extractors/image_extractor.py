"""Copies images from the package into the workspace (never the source) and catalogues them."""
import hashlib
import io
from pathlib import Path

from lxml import etree

from ..core.ns import NS, qa, qr, qwp
from ..core.safety import ensure_outside_source


def _size(data):
    try:
        from PIL import Image
        with Image.open(io.BytesIO(data)) as im:
            return im.size
    except Exception:
        return (None, None)


class ImageRegistry:
    def __init__(self, pkg, doc_id, assets_dir, root, issue):
        self.pkg = pkg
        self.doc_id = doc_id
        self.assets_dir = Path(assets_dir)
        self.root = Path(root).resolve()
        self.issue = issue
        self.assets = []
        self._seq = 0

    def place(self, container):
        placed = []
        for blip in container.iter(qa("blip")):
            rid = blip.get(qr("embed"))
            target = self.pkg.rels.get(rid) if rid else None
            data = self.pkg.read(target) if target else None
            if data is None:
                self.issue("error", "صورة بمرجع غير صالح داخل المستند ولم تُستخرج", "IMAGE_MISSING")
                continue
            self._seq += 1
            asset_id = f"{self.doc_id}_IMG_{self._seq:03d}"
            ext = Path(target).suffix.lower() or ".bin"
            dest = self.assets_dir / f"{asset_id}{ext}"
            ensure_outside_source(dest, self.root)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)

            anchor = blip.xpath("ancestor::wp:inline | ancestor::wp:anchor", namespaces=NS)
            inline = bool(anchor) and etree.QName(anchor[0]).localname == "inline"
            docpr = anchor[0].find(qwp("docPr")) if anchor else None
            alt = docpr.get("descr") if docpr is not None else None
            width, height = _size(data)
            asset = {
                "asset_id": asset_id,
                "doc_id": self.doc_id,
                "internal_name": target,
                "extension": ext.lstrip("."),
                "width_px": width,
                "height_px": height,
                "size_bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "copied_to": dest.resolve().relative_to(self.root).as_posix(),
                "alt_text": alt or None,
                "inline": inline,
                "status": "catalogued",
            }
            self.assets.append(asset)
            placed.append(asset)
        return placed
