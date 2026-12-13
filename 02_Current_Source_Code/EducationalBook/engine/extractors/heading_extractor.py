"""Heading detection. Style-based headings are 'high' confidence.
Visual headings (bold + large, no style) are only suggestions for review."""
import re

HEADING_NAME = re.compile(r"^(heading|عنوان)\s*(\d)$", re.IGNORECASE)
HEADING_ID = re.compile(r"^Heading(\d)$", re.IGNORECASE)


def heading_from_style(style_id, style_name):
    name = (style_name or "").strip()
    m = HEADING_NAME.match(name)
    if m:
        return int(m.group(2)), "high"
    if name.lower() == "title":
        return 1, "high"
    m = HEADING_ID.match(style_id or "")
    if m:
        return int(m.group(1)), "high"
    return None, None


def visual_heading_candidate(runs, min_size_pt, requires_bold):
    """Return a suggested level (1 or 2) or None."""
    texts = [r for r in runs if r["text"].strip()]
    if not texts:
        return None
    if requires_bold and not all(r["bold"] for r in texts):
        return None
    sizes = [r["size_pt"] for r in texts]
    if any(s is None for s in sizes):
        return None
    biggest = max(sizes)
    if biggest < min_size_pt:
        return None
    return 1 if biggest >= 22 else 2
