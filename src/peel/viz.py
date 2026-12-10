"""COCO loading helpers and visualisation utilities (implemented).

These are plumbing, not ML: reading COCO annotation files, turning polygons
into masks, drawing labelled overlays, building contact sheets, and cutting
pieces out of a page as transparent PNGs.

COCO format reference: https://cocodataset.org/#format-data
pycocotools: https://github.com/cocodataset/cocoapi/tree/master/PythonAPI
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from peel.classes import CLASS_COLORS, CLASS_IDS, CLASS_NAMES

# --------------------------------------------------------------------------- #
# COCO loading helpers
# --------------------------------------------------------------------------- #


def load_coco(path: str | Path) -> dict:
    """Load a COCO-format JSON file and check the top-level keys exist."""
    path = Path(path)
    with path.open() as f:
        coco = json.load(f)
    missing = {"images", "annotations", "categories"} - set(coco)
    if missing:
        raise ValueError(f"{path} is not a COCO file; missing keys: {sorted(missing)}")
    return coco


def category_id_to_name(coco: dict) -> dict[int, str]:
    return {c["id"]: c["name"] for c in coco["categories"]}


def image_id_to_info(coco: dict) -> dict[int, dict]:
    return {im["id"]: im for im in coco["images"]}


def annotations_by_image(coco: dict) -> dict[int, list[dict]]:
    """Group annotations by image id (images with no annotations map to [])."""
    grouped: dict[int, list[dict]] = {im["id"]: [] for im in coco["images"]}
    for ann in coco["annotations"]:
        grouped.setdefault(ann["image_id"], []).append(ann)
    return grouped


def count_instances_per_class(coco: dict) -> dict[str, int]:
    """Number of annotated instances for every category in the file."""
    names = category_id_to_name(coco)
    counts = Counter(names.get(a["category_id"], str(a["category_id"])) for a in coco["annotations"])
    return {names[cid]: counts.get(names[cid], 0) for cid in sorted(names)}


def polygon_to_mask(segmentation, height: int, width: int) -> np.ndarray:
    """Rasterise a COCO segmentation (polygon list or RLE dict) to a bool mask."""
    if isinstance(segmentation, dict):  # RLE (compressed or uncompressed)
        from pycocotools import mask as mask_utils

        rle = segmentation
        if isinstance(rle.get("counts"), list):
            rle = mask_utils.frPyObjects(rle, height, width)
        return mask_utils.decode(rle).astype(bool)
    if isinstance(segmentation, list):
        from pycocotools import mask as mask_utils

        if not segmentation:
            return np.zeros((height, width), dtype=bool)
        rles = mask_utils.frPyObjects(segmentation, height, width)
        return mask_utils.decode(mask_utils.merge(rles)).astype(bool)
    raise TypeError(f"Unsupported segmentation type: {type(segmentation)!r}")


def annotation_to_mask(ann: dict, height: int, width: int) -> np.ndarray:
    return polygon_to_mask(ann["segmentation"], height, width)


# --------------------------------------------------------------------------- #
# Drawing helpers
# --------------------------------------------------------------------------- #


def _font(size: int) -> ImageFont.ImageFont:
    try:
        return ImageFont.load_default(size=size)  # Pillow >= 10.1
    except TypeError:  # pragma: no cover
        return ImageFont.load_default()


def color_for(name: str) -> tuple[int, int, int]:
    return CLASS_COLORS.get(name, (200, 200, 200))


def draw_coco_annotations(
    image: Image.Image,
    annotations: Iterable[dict],
    id_to_name: dict[int, str],
    alpha: float = 0.45,
    labels: bool = True,
) -> Image.Image:
    """Overlay translucent, colour-coded masks and class labels on a page photo."""
    base = image.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    w, h = base.size
    font = _font(max(12, w // 60))
    for ann in annotations:
        name = id_to_name.get(ann["category_id"], str(ann["category_id"]))
        rgb = color_for(name)
        mask = annotation_to_mask(ann, h, w)
        tint = Image.new("RGBA", base.size, rgb + (int(255 * alpha),))
        overlay.paste(tint, (0, 0), Image.fromarray((mask * 255).astype(np.uint8)))
        x, y, bw, bh = ann.get("bbox", [0, 0, 0, 0])
        draw.rectangle([x, y, x + bw, y + bh], outline=rgb + (255,), width=max(2, w // 400))
        if labels:
            text = name
            tb = draw.textbbox((x, y), text, font=font)
            pad = 3
            draw.rectangle([tb[0] - pad, tb[1] - pad, tb[2] + pad, tb[3] + pad], fill=rgb + (230,))
            draw.text((x, y), text, fill=(255, 255, 255, 255), font=font)
    return Image.alpha_composite(base, overlay).convert("RGB")


def class_legend(width: int = 900, height: int = 60) -> Image.Image:
    """A small horizontal legend of the six classes and their colours."""
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)
    font = _font(max(12, height // 4))
    step = width // len(CLASS_NAMES)
    for i, name in enumerate(CLASS_NAMES):
        x = i * step + 8
        draw.rectangle([x, height // 4, x + height // 2, 3 * height // 4], fill=color_for(name))
        draw.text((x + height // 2 + 8, height // 3), name, fill="black", font=font)
    return img


def make_contact_sheet(
    images: list[Image.Image],
    captions: list[str] | None = None,
    cols: int = 4,
    thumb: int = 240,
    pad: int = 10,
) -> Image.Image:
    """Lay out images in a grid (used by the exploration notebook)."""
    if not images:
        raise ValueError("No images to put on a contact sheet")
    captions = captions or [""] * len(images)
    rows = (len(images) + cols - 1) // cols
    cap_h = 22
    sheet = Image.new("RGB", (cols * (thumb + pad) + pad, rows * (thumb + cap_h + pad) + pad), "white")
    draw = ImageDraw.Draw(sheet)
    font = _font(14)
    for i, (im, cap) in enumerate(zip(images, captions)):
        r, c = divmod(i, cols)
        t = im.convert("RGB").copy()
        t.thumbnail((thumb, thumb))
        x = pad + c * (thumb + pad) + (thumb - t.width) // 2
        y = pad + r * (thumb + cap_h + pad) + (thumb - t.height) // 2
        sheet.paste(t, (x, y))
        draw.text((pad + c * (thumb + pad), pad + r * (thumb + cap_h + pad) + thumb + 3), cap[:40], fill="black", font=font)
    return sheet


# --------------------------------------------------------------------------- #
# Cut-outs: the "peel" in Peel the Page
# --------------------------------------------------------------------------- #


def extract_cutouts(
    image: Image.Image,
    masks: list[np.ndarray],
    labels: list[str],
    scores: list[float] | None = None,
    crop: bool = True,
) -> list[dict]:
    """Turn predicted masks into transparent PNG cut-outs.

    Returns a list of dicts: ``{"image": RGBA Image, "label": str, "score": float|None,
    "bbox": (x, y, w, h)}``. Works for ground-truth masks too, so you can preview
    what the demo will look like before a model exists.
    """
    rgba = image.convert("RGBA")
    out = []
    for i, (mask, label) in enumerate(zip(masks, labels)):
        mask = np.asarray(mask).astype(bool)
        piece = rgba.copy()
        alpha = Image.fromarray((mask * 255).astype(np.uint8))
        piece.putalpha(alpha)
        ys, xs = np.nonzero(mask)
        if len(xs) == 0:
            continue
        x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
        if crop:
            piece = piece.crop((x0, y0, x1, y1))
        out.append(
            {
                "image": piece,
                "label": label,
                "score": None if scores is None else float(scores[i]),
                "bbox": (x0, y0, x1 - x0, y1 - y0),
            }
        )
    return out


def cutouts_from_coco_image(image: Image.Image, annotations: list[dict], id_to_name: dict[int, str]) -> list[dict]:
    w, h = image.size
    masks = [annotation_to_mask(a, h, w) for a in annotations]
    labels = [id_to_name.get(a["category_id"], str(a["category_id"])) for a in annotations]
    return extract_cutouts(image, masks, labels)


def checkerboard(size: tuple[int, int], cell: int = 12) -> Image.Image:
    """Light checkerboard so transparent cut-outs are visible."""
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    board = ((xx // cell + yy // cell) % 2).astype(np.uint8)
    arr = np.where(board[..., None] == 1, 225, 250).astype(np.uint8).repeat(3, axis=2)
    return Image.fromarray(arr)


def cutout_gallery(cutouts: list[dict], cols: int = 4, thumb: int = 200) -> Image.Image:
    """Contact sheet of cut-outs on a checkerboard, captioned with their labels."""
    tiles, caps = [], []
    for c in cutouts:
        im = c["image"]
        bg = checkerboard(im.size).convert("RGBA")
        bg.alpha_composite(im)
        tiles.append(bg.convert("RGB"))
        cap = c["label"] if c.get("score") is None else f'{c["label"]} ({c["score"]:.2f})'
        caps.append(cap)
    return make_contact_sheet(tiles, caps, cols=cols, thumb=thumb)


# --------------------------------------------------------------------------- #
# Quick, Draw! helpers (source doodles for the synthetic generator)
# --------------------------------------------------------------------------- #


def read_quickdraw_ndjson(path: str | Path, limit: int | None = None, recognized_only: bool = True) -> list[dict]:
    """Read a Quick, Draw! *simplified* .ndjson file (one drawing per line)."""
    rows = []
    with Path(path).open() as f:
        for line in f:
            row = json.loads(line)
            if recognized_only and not row.get("recognized", True):
                continue
            rows.append(row)
            if limit is not None and len(rows) >= limit:
                break
    return rows


def render_quickdraw(drawing: list, size: int = 256, stroke_width: int = 6, ink=(40, 40, 60), background=None) -> Image.Image:
    """Render one Quick, Draw! simplified drawing (list of [xs, ys] strokes).

    Coordinates in the simplified format are already scaled to a 0-255 grid.
    ``background=None`` gives a transparent background, handy for pasting doodles
    onto generated pages later.
    """
    mode = "RGBA"
    bg = (0, 0, 0, 0) if background is None else tuple(background) + (255,)
    img = Image.new(mode, (size, size), bg)
    draw = ImageDraw.Draw(img)
    scale = size / 256.0
    for stroke in drawing:
        xs, ys = stroke
        pts = [(x * scale, y * scale) for x, y in zip(xs, ys)]
        if len(pts) == 1:
            x, y = pts[0]
            r = stroke_width / 2
            draw.ellipse([x - r, y - r, x + r, y + r], fill=tuple(ink) + (255,))
        elif len(pts) > 1:
            draw.line(pts, fill=tuple(ink) + (255,), width=stroke_width, joint="curve")
    return img
