"""Helpers that walk the extracted element tree (used by integrity checks)."""


def collect_text(obj, out):
    """Collect every text string, skipping run-level duplicates."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key == "runs":
                continue
            if key == "text" and isinstance(value, str):
                out.append(value)
            elif key == "text_boxes" and isinstance(value, list):
                out.extend(value)
            else:
                collect_text(value, out)
    elif isinstance(obj, list):
        for item in obj:
            collect_text(item, out)


def count_images(obj):
    total = 0
    if isinstance(obj, dict):
        if "asset_id" in obj:
            total += 1
        if isinstance(obj.get("image_ids"), list):
            total += len(obj["image_ids"])
        for key, value in obj.items():
            if key != "image_ids":
                total += count_images(value)
    elif isinstance(obj, list):
        total += sum(count_images(item) for item in obj)
    return total


def count_cells(obj):
    total = 0
    if isinstance(obj, dict):
        if "span" in obj:
            total += 1
        total += sum(count_cells(v) for v in obj.values())
    elif isinstance(obj, list):
        total += sum(count_cells(item) for item in obj)
    return total


def gather_issues(model):
    out = list(model.get("issues", []))
    for el in model.get("elements", []):
        out.extend(el.get("issues", []))
    return out
