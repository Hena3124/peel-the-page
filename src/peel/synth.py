"""Synthetic scrapbook-page generator.  >>> YOURS TO WRITE <<<

Why this exists
---------------
Labelling real pages by hand is slow, so we make thousands of *fake* pages by
pasting cut-out pieces (doodles, handwriting, photos, stickers, washi tape,
printed ephemera) onto paper backgrounds. Because the script places every piece,
it knows exactly where each piece is, so every synthetic page comes with perfect
labels for free.

The key research question of the project: *how much do a few real labelled pages
help a model trained mostly on synthetic pages?*

Sources you can paste from
--------------------------
- Doodles: Quick, Draw! (``data/raw/quickdraw/*.ndjson``). Render strokes with
  ``peel.viz.render_quickdraw`` (already implemented).
- Paper backgrounds, photos, stickers, tape, ephemera: you choose. Only use
  sources whose license you have checked, and add them to ``data/SOURCES.md``.

Output format
-------------
Write images to ``data/synth/images/`` and one COCO JSON file
``data/synth/annotations.json`` with the six classes from ``peel.classes``.
Make each piece its own instance, and record the *visible* part when pieces
overlap (decide and write down how you handle occlusion; it matters for eval).

Hints
-----
- Vary what real phone photos vary: rotation, scale, perspective, lighting
  gradients, shadows under raised pieces, blur, JPEG artefacts, paper colour.
- Let pieces overlap like real scrapbooks (tape on top of photo corners).
- Keep a fixed random seed per page so a page can be regenerated exactly.
- Save a small preview grid and look at it. If fake pages don't *look* like
  your real photos, the model will learn the wrong things ("domain gap").

Docs
----
- COCO format: https://cocodataset.org/#format-data
- Pillow Image transforms (rotate, paste with mask): https://pillow.readthedocs.io/en/stable/reference/Image.html
- torchvision transforms v2: https://pytorch.org/vision/stable/transforms.html
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class SynthConfig:
    """Knobs for the generator. Adjust as you learn what makes pages realistic."""

    n_pages: int = 1000
    page_size: tuple[int, int] = (1024, 1024)  # (width, height)
    min_pieces: int = 3
    max_pieces: int = 12
    seed: int = 0
    assets_dir: Path = Path("data/raw")
    out_dir: Path = Path("data/synth")
    # TODO: add ranges for rotation, scale, shadow strength, blur, etc.


@dataclass
class PlacedPiece:
    """One piece placed on a page, with the mask of its visible pixels."""

    class_name: str
    mask: object = None  # TODO: a HxW boolean numpy array of visible pixels
    extra: dict = field(default_factory=dict)


def load_assets(assets_dir: Path) -> dict[str, list]:
    """Load source pieces (doodles, backgrounds, ...) grouped by class.

    TODO: read Quick, Draw! files with ``peel.viz.read_quickdraw_ndjson`` and
    render them with ``peel.viz.render_quickdraw``. Add loaders for any other
    asset sources you collect.
    """
    raise NotImplementedError("TODO(Hena): load and group source assets by class")


def make_background(rng, config: SynthConfig):
    """Create one paper background (colour, texture, lines/grid, lighting).

    TODO: start simple (plain off-white paper), then add texture and lighting.
    """
    raise NotImplementedError("TODO(Hena): generate a paper background")


def place_piece(page, piece, class_name: str, rng):
    """Paste one piece onto the page at a random position/rotation/scale.

    TODO: return the updated page and the visible mask of the new piece. When a
    new piece covers an older one, shrink the older piece's visible mask.
    """
    raise NotImplementedError("TODO(Hena): paste a piece and track visible masks")


def apply_camera_effects(page, rng):
    """Make the composite look like a phone photo (blur, noise, JPEG, colour cast).

    TODO: keep masks unchanged here; these effects change pixels, not geometry.
    """
    raise NotImplementedError("TODO(Hena): add photo-like degradations")


def pieces_to_coco_annotations(pieces: list[PlacedPiece], image_id: int, start_ann_id: int) -> list[dict]:
    """Convert placed pieces into COCO annotation dicts (segmentation, bbox, area).

    TODO: use ``pycocotools.mask.encode`` to turn boolean masks into RLE, and
    ``mask.toBbox`` / ``mask.area`` for bbox and area.
    https://github.com/cocodataset/cocoapi/blob/master/PythonAPI/pycocotools/mask.py
    """
    raise NotImplementedError("TODO(Hena): convert pieces to COCO annotations")


def generate_page(rng, assets: dict, config: SynthConfig):
    """Generate one synthetic page and its list of placed pieces.

    TODO: background -> place N pieces -> camera effects -> return (image, pieces).
    """
    raise NotImplementedError("TODO(Hena): generate one synthetic page")


def generate_dataset(config: SynthConfig) -> Path:
    """Generate ``config.n_pages`` pages and write images + COCO annotations.

    TODO: loop over pages, save PNGs/JPGs, build the COCO dict with
    ``images``, ``annotations`` and ``categories`` (see ``peel.classes.coco_categories``).
    """
    raise NotImplementedError("TODO(Hena): generate and save the synthetic dataset")


if __name__ == "__main__":
    raise SystemExit("synth.py is a stub for you to fill in. See the TODOs above.")
