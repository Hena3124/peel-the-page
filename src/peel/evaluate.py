"""Evaluation on real pages.  >>> YOURS TO WRITE <<<

What to report
--------------
- **Mask mAP** (COCO style, averaged over IoU 0.50:0.95) overall and per class.
- **Mask AP50** overall and per class.
- A table comparing: baseline(s) | synthetic-only | synthetic + 10/25/50 real pages.
- Qualitative examples: good predictions and typical failures (overlaps, thin
  washi tape, handwriting vs doodle).

Keep the real test set frozen: never train on it and never tune thresholds on it.
Use the separate real *validation* split for tuning.

Docs
----
- pycocotools COCOeval (set ``iouType="segm"`` for masks):
  https://github.com/cocodataset/cocoapi/blob/master/PythonAPI/pycocotools/cocoeval.py
- torchvision detection references (``CocoEvaluator``):
  https://github.com/pytorch/vision/tree/main/references/detection
- COCO evaluation metrics explained: https://cocodataset.org/#detection-eval
"""

from __future__ import annotations

import argparse
from pathlib import Path


def predict(model, image, device, score_threshold: float = 0.5) -> dict:
    """Run the model on one image and return boxes, labels, scores, masks.

    TODO(Hena): model.eval(); torch.no_grad(); filter by score; convert mask
    probabilities to boolean masks (e.g. > 0.5).
    """
    raise NotImplementedError("TODO(Hena): run inference on one page")


def predictions_to_coco_results(image_id: int, prediction: dict) -> list[dict]:
    """Convert one prediction to COCO *results* entries for COCOeval.

    Each entry: {"image_id", "category_id", "segmentation" (RLE), "score"}.
    TODO(Hena): encode boolean masks as RLE with ``pycocotools.mask.encode`` and
    decode the counts to utf-8 strings for JSON.
    """
    raise NotImplementedError("TODO(Hena): format predictions for COCOeval")


def compute_coco_mask_metrics(gt_annotations: str | Path, results: list[dict]) -> dict:
    """Compute mask mAP / AP50 overall and per class with pycocotools.

    TODO(Hena): COCO(gt) -> loadRes(results) -> COCOeval(iouType="segm")
    -> evaluate/accumulate/summarize. Per-class AP lives in
    ``coco_eval.eval["precision"]`` (shape [T, R, K, A, M]).
    """
    raise NotImplementedError("TODO(Hena): compute COCO mask metrics")


def parse_args(argv=None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Evaluate Peel the Page on real test pages")
    p.add_argument("--checkpoint", type=Path, default=Path("checkpoints/model.pt"))
    p.add_argument("--images", type=Path, default=Path("data/real/images"))
    p.add_argument("--ann", type=Path, default=Path("data/real/test.json"))
    p.add_argument("--out", type=Path, default=Path("runs/eval"))
    return p.parse_args(argv)


def main(argv=None) -> None:
    args = parse_args(argv)  # noqa: F841
    # TODO(Hena): load checkpoint, run predict on every test page, compute metrics,
    # save a metrics JSON and a few overlay images (peel.viz.draw_coco_annotations).
    raise NotImplementedError("TODO(Hena): put the evaluation pipeline together")


if __name__ == "__main__":
    main()
