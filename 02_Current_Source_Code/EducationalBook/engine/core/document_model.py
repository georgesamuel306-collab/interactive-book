from collections import Counter

from .walk import count_images


def count_summary(elements):
    by = Counter(e["type"] for e in elements)
    return {
        "paragraphs": by["paragraph"],
        "headings": by["heading"],
        "lists": by["list_item"],
        "tables": by["table"],
        "images": count_images(elements),
        "text_boxes": by["text_box"],
        "equations": by["equation"],
        "unsupported": by["unsupported"],
        "page_breaks": by["page_break"],
        "top_level_elements": len(elements),
    }


def build_document(rec, page_setup, headers, elements, issues):
    return {
        "doc_id": rec["doc_id"],
        "filename": rec["filename"],
        "relative_path": rec["relative_path"],
        "document_type": rec["document_type"],
        "page_setup": page_setup,
        "headers_footers": headers,
        "counts": count_summary(elements),
        "issues": issues,
        "elements": elements,
    }
