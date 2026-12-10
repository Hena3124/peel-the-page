#!/usr/bin/env python3
"""UNVERIFIED automatic pre-labels for the archive pages (a convenience for Hena to correct).

Pipeline per page
-----------------
1. Segment Anything (smallest checkpoint, ViT-B, CPU is fine) proposes masks.
2. Filter: drop tiny masks, page-sized masks, and near-duplicates (IoU) of larger masks.
3. CLIP zero-shot guesses one of the six classes in ``peel.classes`` for each mask
   (or "background" -> the mask is dropped).
4. Export COCO polygons to ``data/real_archive/prelabels_coco.json`` and a contact sheet
   with overlays to ``data/real_archive/prelabel_preview.png``.

These guesses are WRONG a lot (see docs/PRELABELS.md). They are only a starting point
to import into CVAT / Label Studio and correct by hand. This file is tooling and is
separate from your stub ``baselines.py``; it is not a baseline and not part of the model.

Setup:  pip install segment-anything transformers opencv-python-headless
        checkpoint: https://dl.fbaipublicfiles.com/segment_anything/sam_vit_b_01ec64.pth
        -> checkpoints/sam_vit_b_01ec64.pth

Usage:  python scripts/prelabel.py [--limit 5] [--points-per-side 16]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from peel import viz  # noqa: E402
from peel.classes import CLASS_IDS, CLASS_NAMES, coco_categories  # noqa: E402

SAM_URL = "https://dl.fbaipublicfiles.com/segment_anything/sam_vit_b_01ec64.pth"
CLIP_ID = "openai/clip-vit-base-patch32"

# Zero-shot prompts. "background" has no class: masks that look like bare paper are dropped.
PROMPTS: dict[str, list[str]] = {
    "handwriting": ["handwritten text on paper", "a handwritten note in ink", "cursive handwriting"],
    "doodle": ["a hand-drawn doodle", "a pen sketch or drawing", "a hand-drawn decorative border"],
    "photo": ["a photograph", "a black and white photo print", "a portrait photograph"],
    "sticker": ["a sticker", "a colourful die-cut paper scrap", "a decorative paper cut-out"],
    "washi_tape": ["a strip of decorative washi tape", "a piece of tape"],
    "printed_ephemera": ["a printed ticket", "a newspaper clipping", "a printed card or postcard"],
    "background": ["a blank piece of paper", "an empty page", "a page margin", "a book binding"],
}


def load_sam(checkpoint: Path, points_per_side: int, device: str):
    from segment_anything import SamAutomaticMaskGenerator, sam_model_registry

    if not checkpoint.exists():
        raise SystemExit(f"Missing SAM checkpoint: {checkpoint}\nDownload it from {SAM_URL}")
    sam = sam_model_registry["vit_b"](checkpoint=str(checkpoint)).to(device)
    return SamAutomaticMaskGenerator(
        sam,
        points_per_side=points_per_side,
        pred_iou_thresh=0.86,
        stability_score_thresh=0.90,
        min_mask_region_area=200,
    )


def load_clip(device: str):
    import torch
    from transformers import CLIPModel, CLIPProcessor

    model = CLIPModel.from_pretrained(CLIP_ID).to(device).eval()
    proc = CLIPProcessor.from_pretrained(CLIP_ID)
    labels, texts = [], []
    for cls, prompts in PROMPTS.items():
        for p in prompts:
            labels.append(cls)
            texts.append(p)
    with torch.no_grad():
        tok = proc(text=texts, return_tensors="pt", padding=True).to(device)
        text_emb = model.get_text_features(**tok)
        text_emb = text_emb if hasattr(text_emb, "norm") else text_emb.pooler_output
        text_emb = text_emb / text_emb.norm(dim=-1, keepdim=True)
    return model, proc, labels, text_emb


def classify(crops: list[Image.Image], clip, device: str) -> list[tuple[str, float]]:
    """Zero-shot class guess for each crop: (class or "background", probability)."""
    import torch

    model, proc, labels, text_emb = clip
    out: list[tuple[str, float]] = []
    classes = list(PROMPTS)
    with torch.no_grad():
        for i in range(0, len(crops), 16):
            batch = proc(images=crops[i : i + 16], return_tensors="pt").to(device)
            emb = model.get_image_features(**batch)
            emb = emb if hasattr(emb, "norm") else emb.pooler_output
            emb = emb / emb.norm(dim=-1, keepdim=True)
            logits = 100.0 * emb @ text_emb.T  # [B, n_prompts]
            for row in logits:
                per_class = []
                for cls in classes:
                    idx = [j for j, l in enumerate(labels) if l == cls]
                    per_class.append(row[idx].max())
                probs = torch.softmax(torch.stack(per_class), dim=0)
                k = int(probs.argmax())
                out.append((classes[k], float(probs[k])))
    return out


def filter_masks(masks: list[dict], page_area: int, min_frac: float, max_frac: float, dup_iou: float) -> list[dict]:
    """Drop tiny / page-sized masks and near-duplicates of larger masks."""
    keep: list[dict] = []
    for m in sorted(masks, key=lambda m: -m["area"]):
        frac = m["area"] / page_area
        if frac < min_frac or frac > max_frac:
            continue
        seg = m["segmentation"]
        dup = False
        for k in keep:
            inter = np.logical_and(seg, k["segmentation"]).sum()
            union = m["area"] + k["area"] - inter
            contained = inter / max(1, m["area"])  # how much of the smaller mask lies inside a kept one
            if inter / max(1, union) > dup_iou or contained > 0.92:
                dup = True
                break
        if not dup:
            keep.append(m)
    return keep


def mask_to_polygons(mask: np.ndarray, scale: float, epsilon: float = 2.0) -> list[list[float]]:
    import cv2

    cnts, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    polys = []
    for c in cnts:
        if cv2.contourArea(c) < 20:
            continue
        c = cv2.approxPolyDP(c, epsilon, True).reshape(-1, 2) * scale
        if len(c) >= 3:
            polys.append([round(float(v), 1) for v in c.flatten()])
    return polys


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--archive", type=Path, default=ROOT / "data" / "real_archive")
    ap.add_argument("--checkpoint", type=Path, default=ROOT / "checkpoints" / "sam_vit_b_01ec64.pth")
    ap.add_argument("--limit", type=int, default=None, help="only the first N pages (for a quick test)")
    ap.add_argument("--points-per-side", type=int, default=16)
    ap.add_argument("--sam-long-side", type=int, default=1024, help="resize pages to this before SAM")
    ap.add_argument("--min-area-frac", type=float, default=0.004)
    ap.add_argument("--max-area-frac", type=float, default=0.85)
    ap.add_argument("--dup-iou", type=float, default=0.75)
    ap.add_argument("--max-masks", type=int, default=40)
    ap.add_argument("--min-class-prob", type=float, default=0.30)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--no-preview", action="store_true")
    args = ap.parse_args(argv)

    img_dir = args.archive / "images"
    pages = sorted(img_dir.glob("*.jpg"))[: args.limit]
    if not pages:
        raise SystemExit(f"No images in {img_dir}. Run scripts/collect_archive.py first.")

    gen = load_sam(args.checkpoint, args.points_per_side, args.device)
    clip = load_clip(args.device)

    coco = {
        "info": {
            "description": "UNVERIFIED automatic pre-labels (SAM masks + CLIP zero-shot class guesses). "
            "Correct by hand before using for anything.",
            "version": "prelabels-0",
            "date_created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "unverified": True,
        },
        "licenses": [],
        "images": [],
        "annotations": [],
        "categories": coco_categories(),
    }
    ann_id, t0 = 1, time.time()
    for n, path in enumerate(pages, 1):
        image = Image.open(path).convert("RGB")
        W, H = image.size
        scale_down = min(1.0, args.sam_long_side / max(W, H))
        small = image.resize((round(W * scale_down), round(H * scale_down))) if scale_down < 1 else image
        raw = gen.generate(np.asarray(small))
        kept = filter_masks(raw, small.size[0] * small.size[1], args.min_area_frac, args.max_area_frac, args.dup_iou)
        kept = kept[: args.max_masks]
        crops = []
        for m in kept:
            x, y, w, h = (int(v) for v in m["bbox"])
            region = np.asarray(small).copy()
            region[~m["segmentation"]] = 255  # blank out everything outside the mask
            crops.append(Image.fromarray(region).crop((x, y, x + max(w, 1), y + max(h, 1))))
        guesses = classify(crops, clip, args.device) if crops else []

        image_id = n
        coco["images"].append({"id": image_id, "file_name": path.name, "width": W, "height": H})
        added = 0
        for m, (cls, prob) in zip(kept, guesses):
            if cls == "background" or prob < args.min_class_prob:
                continue
            scale_up = 1.0 / scale_down
            polys = mask_to_polygons(m["segmentation"], scale_up)
            if not polys:
                continue
            x, y, w, h = (v * scale_up for v in m["bbox"])
            coco["annotations"].append(
                {
                    "id": ann_id,
                    "image_id": image_id,
                    "category_id": CLASS_IDS[cls],
                    "segmentation": polys,
                    "bbox": [round(x, 1), round(y, 1), round(w, 1), round(h, 1)],
                    "area": round(float(m["area"]) * scale_up**2, 1),
                    "iscrowd": 0,
                    "attributes": {"unverified": True, "clip_prob": round(prob, 3), "sam_iou": round(float(m["predicted_iou"]), 3)},
                }
            )
            ann_id += 1
            added += 1
        print(f"[{n}/{len(pages)}] {path.name}: {len(raw)} raw -> {len(kept)} filtered -> {added} labelled ({time.time()-t0:.0f}s)", flush=True)

    out_json = args.archive / "prelabels_coco.json"
    out_json.write_text(json.dumps(coco))
    counts = viz.count_instances_per_class(coco)
    print("\nUNVERIFIED pre-labels written to", out_json)
    print("pages:", len(coco["images"]), "annotations:", len(coco["annotations"]), "per class:", counts)

    if not args.no_preview:
        id_to_name = viz.category_id_to_name(coco)
        by_img = viz.annotations_by_image(coco)
        tiles, caps = [], []
        for im in coco["images"]:
            page = Image.open(img_dir / im["file_name"]).convert("RGB")
            tiles.append(viz.draw_coco_annotations(page, by_img[im["id"]], id_to_name, labels=False))
            caps.append(f'{im["file_name"][:-4]} ({len(by_img[im["id"]])})')
        sheet = viz.make_contact_sheet(tiles, caps, cols=6, thumb=300)
        legend = viz.class_legend(width=sheet.width)
        full = Image.new("RGB", (sheet.width, sheet.height + legend.height), "white")
        full.paste(legend, (0, 0))
        full.paste(sheet, (0, legend.height))
        full.save(args.archive / "prelabel_preview.png")
        print("preview:", args.archive / "prelabel_preview.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
