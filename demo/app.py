"""Peel the Page web demo (shell).

Run locally:
    python demo/app.py

Behaviour
---------
- If a trained checkpoint exists (``checkpoints/model.pt`` or the path in the
  ``PEEL_CHECKPOINT`` environment variable), the app loads it and runs it on the
  uploaded photo.
- If there is no checkpoint yet, the app says so kindly and still shows a
  **preview** built from hand-labelled sample pages, using the ground-truth
  masks, so visitors can see what "coming apart" will look like.

The model-prediction step is left for you (see ``predict_pieces``), because it
depends on the inference code you write in ``src/peel/evaluate.py``.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import gradio as gr
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from peel.classes import CLASS_NAMES  # noqa: E402
from peel.viz import (  # noqa: E402
    annotations_by_image,
    category_id_to_name,
    class_legend,
    cutout_gallery,
    cutouts_from_coco_image,
    draw_coco_annotations,
    load_coco,
)

CHECKPOINT = Path(os.environ.get("PEEL_CHECKPOINT", ROOT / "checkpoints" / "model.pt"))
SAMPLES_DIR = ROOT / "demo" / "samples"

NOT_TRAINED_MSG = (
    "### The model isn't trained yet 🌱\n"
    "Peel the Page is still learning. Once training is done, upload a photo of a "
    "journal or scrapbook page here and watch it come apart into handwriting, "
    "doodles, photos, stickers, washi tape and printed bits.\n\n"
    "For now, the **sample pages** below show a preview using hand-drawn labels."
)


def find_checkpoint() -> Path | None:
    return CHECKPOINT if CHECKPOINT.is_file() else None


def load_model(checkpoint: Path):
    """Load trained weights. TODO(Hena): use your ``build_model`` from train.py."""
    raise NotImplementedError("TODO(Hena): load the trained model from a checkpoint")


def predict_pieces(model, image: Image.Image) -> tuple[list, list[str], list[float]]:
    """Return (masks, labels, scores) for one page.

    TODO(Hena): call ``peel.evaluate.predict`` and convert outputs to lists.
    """
    raise NotImplementedError("TODO(Hena): run the model on an uploaded page")


def list_samples() -> list[tuple[Path, Path | None]]:
    """Sample pages in demo/samples, each optionally with a COCO label file."""
    if not SAMPLES_DIR.is_dir():
        return []
    samples = []
    for img in sorted(SAMPLES_DIR.glob("*.jpg")) + sorted(SAMPLES_DIR.glob("*.png")):
        ann = img.with_suffix(".coco.json")
        samples.append((img, ann if ann.is_file() else None))
    return samples


def sample_preview(image_path: str) -> tuple[Image.Image | None, Image.Image | None, str]:
    """Show a labelled overlay and cut-outs for a sample page (ground-truth labels)."""
    image_path = Path(image_path)
    image = Image.open(image_path).convert("RGB")
    ann_path = image_path.with_suffix(".coco.json")
    if not ann_path.is_file():
        return image, None, "This sample has no labels yet, so there is nothing to peel apart."
    coco = load_coco(ann_path)
    id_to_name = category_id_to_name(coco)
    anns = [a for group in annotations_by_image(coco).values() for a in group]
    overlay = draw_coco_annotations(image, anns, id_to_name)
    gallery = cutout_gallery(cutouts_from_coco_image(image, anns, id_to_name))
    return overlay, gallery, f"Preview from **hand-drawn labels** ({len(anns)} pieces), not model predictions."


def run_model(image: Image.Image | None):
    if image is None:
        return None, None, "Upload a photo of a page first."
    ckpt = find_checkpoint()
    if ckpt is None:
        return image, None, NOT_TRAINED_MSG
    try:
        model = load_model(ckpt)
        masks, labels, scores = predict_pieces(model, image)
    except NotImplementedError:
        return image, None, (
            "### A checkpoint exists, but inference isn't wired up yet\n"
            "Fill in `load_model` / `predict_pieces` in `demo/app.py`."
        )
    from peel.viz import extract_cutouts  # local import keeps top of file tidy

    cutouts = extract_cutouts(image, masks, labels, scores)
    return image, cutout_gallery(cutouts) if cutouts else None, f"Found {len(cutouts)} pieces."


def build_ui() -> gr.Blocks:
    with gr.Blocks(title="Peel the Page") as app:
        gr.Markdown(
            "# Peel the Page\n"
            "*A model that pulls scrapbook pages apart into their pieces.*\n\n"
            "Classes: " + ", ".join(CLASS_NAMES)
        )
        status = (
            f"Checkpoint found: `{find_checkpoint()}`"
            if find_checkpoint()
            else "No trained checkpoint yet. Uploads will show a friendly placeholder."
        )
        gr.Markdown(f"**Status:** {status}")
        with gr.Row():
            with gr.Column():
                inp = gr.Image(type="pil", label="Upload a page photo")
                btn = gr.Button("Peel it!", variant="primary")
            with gr.Column():
                out_page = gr.Image(label="Page")
                out_cutouts = gr.Image(label="Pieces")
                out_msg = gr.Markdown()
        btn.click(run_model, inputs=inp, outputs=[out_page, out_cutouts, out_msg])

        samples = list_samples()
        if samples:
            gr.Markdown("## Sample pages (preview from hand-drawn labels)")
            choices = [str(p) for p, _ in samples]
            sample_dd = gr.Dropdown(choices=choices, value=choices[0], label="Sample page")
            sample_btn = gr.Button("Show sample preview")
            with gr.Row():
                s_overlay = gr.Image(label="Labelled page")
                s_gallery = gr.Image(label="Pieces")
            s_msg = gr.Markdown()
            sample_btn.click(sample_preview, inputs=sample_dd, outputs=[s_overlay, s_gallery, s_msg])

        gr.Markdown("_Legend_")
        gr.Image(value=class_legend(), show_label=False, interactive=False, height=70)
    return app


if __name__ == "__main__":
    build_ui().launch()
