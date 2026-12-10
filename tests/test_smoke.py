"""Smoke tests for the implemented utilities (classes, COCO helpers, viz, download, demo).

Run:  pytest
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "demo"))

from peel.classes import CLASS_IDS, CLASS_NAMES, NUM_CLASSES_WITH_BACKGROUND, coco_categories  # noqa: E402
from peel.download import license_is_acceptable, quickdraw_url  # noqa: E402
from peel import viz  # noqa: E402


def _toy_coco(tmp_path: Path) -> tuple[Path, Path]:
    """A 200x150 page with two labelled rectangles: a photo and a strip of tape."""
    img = Image.new("RGB", (200, 150), (245, 238, 220))
    ImageDraw.Draw(img).rectangle([20, 20, 100, 90], fill=(90, 120, 160))
    img_path = tmp_path / "page.png"
    img.save(img_path)
    coco = {
        "images": [{"id": 1, "file_name": "page.png", "width": 200, "height": 150}],
        "categories": coco_categories(),
        "annotations": [
            {
                "id": 1,
                "image_id": 1,
                "category_id": CLASS_IDS["photo"],
                "segmentation": [[20, 20, 100, 20, 100, 90, 20, 90]],
                "bbox": [20, 20, 80, 70],
                "area": 5600,
                "iscrowd": 0,
            },
            {
                "id": 2,
                "image_id": 1,
                "category_id": CLASS_IDS["washi_tape"],
                "segmentation": [[10, 100, 190, 100, 190, 120, 10, 120]],
                "bbox": [10, 100, 180, 20],
                "area": 3600,
                "iscrowd": 0,
            },
        ],
    }
    ann_path = tmp_path / "annotations.json"
    ann_path.write_text(json.dumps(coco))
    return img_path, ann_path


def test_classes():
    assert len(CLASS_NAMES) == 6
    assert "washi_tape" in CLASS_NAMES
    assert sorted(CLASS_IDS.values()) == [1, 2, 3, 4, 5, 6]
    assert NUM_CLASSES_WITH_BACKGROUND == 7
    assert {c["id"] for c in coco_categories()} == set(range(1, 7))


def test_coco_loading_and_counts(tmp_path):
    _, ann_path = _toy_coco(tmp_path)
    coco = viz.load_coco(ann_path)
    assert len(coco["images"]) == 1
    counts = viz.count_instances_per_class(coco)
    assert counts["photo"] == 1 and counts["washi_tape"] == 1 and counts["doodle"] == 0
    grouped = viz.annotations_by_image(coco)
    assert len(grouped[1]) == 2


def test_load_coco_rejects_non_coco(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"hello": "world"}))
    with pytest.raises(ValueError):
        viz.load_coco(bad)


def test_polygon_to_mask(tmp_path):
    _, ann_path = _toy_coco(tmp_path)
    coco = viz.load_coco(ann_path)
    mask = viz.annotation_to_mask(coco["annotations"][0], 150, 200)
    assert mask.shape == (150, 200)
    assert mask.dtype == bool
    # rectangle [20,20]-[100,90] -> about 80*70 = 5600 pixels
    assert 5000 < mask.sum() < 6200


def test_draw_and_cutouts(tmp_path):
    img_path, ann_path = _toy_coco(tmp_path)
    image = Image.open(img_path)
    coco = viz.load_coco(ann_path)
    overlay = viz.draw_coco_annotations(image, coco["annotations"], viz.category_id_to_name(coco))
    assert overlay.size == image.size
    cutouts = viz.cutouts_from_coco_image(image, coco["annotations"], viz.category_id_to_name(coco))
    assert [c["label"] for c in cutouts] == ["photo", "washi_tape"]
    photo = cutouts[0]
    assert photo["image"].mode == "RGBA"
    assert photo["image"].size[0] < image.size[0]  # cropped to the piece
    gallery = viz.cutout_gallery(cutouts)
    assert gallery.size[0] > 0


def test_quickdraw_render(tmp_path):
    rows = [{"drawing": [[[0, 128, 255], [128, 0, 128]]], "recognized": True}]
    p = tmp_path / "toy.ndjson"
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    loaded = viz.read_quickdraw_ndjson(p)
    assert len(loaded) == 1
    img = viz.render_quickdraw(loaded[0]["drawing"], size=128)
    assert img.size == (128, 128) and img.mode == "RGBA"
    alpha = np.asarray(img)[..., 3]
    assert alpha.sum() > 0  # something was drawn


def test_download_helpers():
    assert quickdraw_url("smiley face").endswith("smiley%20face.ndjson")
    assert license_is_acceptable("Public domain")
    assert license_is_acceptable("CC0")
    assert not license_is_acceptable("CC BY-SA 4.0")
    assert not license_is_acceptable("")


def test_demo_without_checkpoint(monkeypatch, tmp_path):
    import app

    monkeypatch.setattr(app, "CHECKPOINT", tmp_path / "missing.pt")
    assert app.find_checkpoint() is None
    _, _, msg = app.run_model(Image.new("RGB", (64, 64)))
    assert "isn't trained yet" in msg
    assert app.build_ui() is not None


def test_core_ml_stubs_are_left_for_hena():
    """The core ML files are stubs on purpose; they should refuse to run."""
    from peel import baselines, synth

    with pytest.raises(NotImplementedError):
        synth.generate_dataset(synth.SynthConfig())
    with pytest.raises(NotImplementedError):
        baselines.classical_baseline(None)
