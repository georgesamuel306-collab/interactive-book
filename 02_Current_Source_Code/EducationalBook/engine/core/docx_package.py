"""Read-only access to the parts of a DOCX package (opened in 'r' mode only)."""
import posixpath
import zipfile

from lxml import etree

from .ns import PKG_REL, XML_PARSER, get_val, qw


class DocxPackage:
    def __init__(self, path):
        self._zip = zipfile.ZipFile(path, mode="r")
        self._names = set(self._zip.namelist())
        self.document = self._parse("word/document.xml")
        self.body = self.document.find(qw("body"))
        self.styles = self._load_styles()
        self.list_nums, self.abstract_levels = self._load_numbering()
        self.rels = self._load_rels()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def close(self):
        self._zip.close()

    def read(self, name):
        if not name or name not in self._names:
            return None
        return self._zip.read(name)

    def parse_part(self, name):
        data = self.read(name)
        return None if data is None else etree.fromstring(data, XML_PARSER)

    def _parse(self, name):
        root = self.parse_part(name)
        if root is None:
            raise ValueError(f"الجزء {name} غير موجود داخل الملف")
        return root

    def _load_styles(self):
        styles = {}
        root = self.parse_part("word/styles.xml")
        if root is None:
            return styles
        for s in root.findall(qw("style")):
            sid = s.get(qw("styleId"))
            name_el = s.find(qw("name"))
            name = name_el.get(qw("val")) if name_el is not None else sid
            numbering = None
            numpr = s.find(f"{qw('pPr')}/{qw('numPr')}")
            if numpr is not None and get_val(numpr, "numId") is not None:
                numbering = {"numId": get_val(numpr, "numId"),
                             "ilvl": int(get_val(numpr, "ilvl") or 0)}
            styles[sid] = {"name": name, "numbering": numbering}
        return styles

    def _load_numbering(self):
        nums, abstracts = {}, {}
        root = self.parse_part("word/numbering.xml")
        if root is None:
            return nums, abstracts
        for an in root.findall(qw("abstractNum")):
            levels = {}
            for lvl in an.findall(qw("lvl")):
                levels[int(lvl.get(qw("ilvl")) or 0)] = get_val(lvl, "numFmt")
            abstracts[an.get(qw("abstractNumId"))] = levels
        for num in root.findall(qw("num")):
            nums[num.get(qw("numId"))] = get_val(num, "abstractNumId")
        return nums, abstracts

    def list_kind(self, num_id, ilvl):
        aid = self.list_nums.get(num_id)
        fmt = self.abstract_levels.get(aid, {}).get(ilvl)
        if fmt is None:
            return "unknown"
        return "bullet" if fmt == "bullet" else "numbered"

    def _load_rels(self):
        rels = {}
        root = self.parse_part("word/_rels/document.xml.rels")
        if root is None:
            return rels
        for rel in root.iter(f"{{{PKG_REL}}}Relationship"):
            if rel.get("TargetMode") == "External":
                continue
            target = rel.get("Target") or ""
            if target.startswith("/"):
                full = target.lstrip("/")
            else:
                full = posixpath.normpath(posixpath.join("word", target))
            rels[rel.get("Id")] = full
        return rels
