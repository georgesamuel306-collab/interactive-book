"""Namespaces and small XML helpers shared by the engine."""
from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"

NS = {"w": W, "a": A, "r": R, "wp": WP, "m": M}
XML_PARSER = etree.XMLParser(resolve_entities=False, no_network=True)


def qw(tag):
    return f"{{{W}}}{tag}"


def qa(tag):
    return f"{{{A}}}{tag}"


def qr(tag):
    return f"{{{R}}}{tag}"


def qwp(tag):
    return f"{{{WP}}}{tag}"


def local(el):
    return etree.QName(el).localname


def get_val(parent, tag):
    if parent is None:
        return None
    child = parent.find(qw(tag))
    return None if child is None else child.get(qw("val"))


def flag(parent, tag):
    if parent is None:
        return False
    child = parent.find(qw(tag))
    return child is not None and child.get(qw("val")) not in ("0", "false", "off")
