"""The six things Peel the Page learns to find on a journal or scrapbook page.

Category ids start at 1 because id 0 is reserved for "background" in COCO and in
torchvision's Mask R-CNN. Keep this list in sync with docs/LABELING_GUIDE.md.
"""

from __future__ import annotations

# (id, name, short description, display colour as RGB)
_CLASSES: list[tuple[int, str, str, tuple[int, int, int]]] = [
    (1, "handwriting", "Handwritten words, letters, numbers and dates", (230, 80, 80)),
    (2, "doodle", "Hand-drawn pictures, sketches, hearts, borders, arrows", (255, 160, 40)),
    (3, "photo", "Printed photographs (including photo-booth strips)", (60, 140, 230)),
    (4, "sticker", "Stickers and shaped die-cuts", (150, 90, 220)),
    (5, "washi_tape", "Decorative tape strips holding or decorating pieces", (60, 190, 140)),
    (6, "printed_ephemera", "Tickets, receipts, postcards, clippings, printed cards", (240, 210, 60)),
]

CLASS_NAMES: list[str] = [name for _, name, _, _ in _CLASSES]
CLASS_IDS: dict[str, int] = {name: cid for cid, name, _, _ in _CLASSES}
CLASS_DESCRIPTIONS: dict[str, str] = {name: desc for _, name, desc, _ in _CLASSES}
CLASS_COLORS: dict[str, tuple[int, int, int]] = {name: color for _, name, _, color in _CLASSES}

NUM_CLASSES_WITH_BACKGROUND = len(_CLASSES) + 1


def coco_categories() -> list[dict]:
    """Return the ``categories`` list for a COCO annotation file."""
    return [
        {"id": cid, "name": name, "supercategory": "scrapbook_piece"}
        for cid, name, _, _ in _CLASSES
    ]
