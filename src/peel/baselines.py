"""Baselines to beat.  >>> YOURS TO WRITE <<<

Why baselines
-------------
A trained model is only impressive if it beats something simple. Plan two:

1. **Classic image processing**: threshold / colour clustering to separate
   "stuff on the page" from paper, connected components for instances, then a
   tiny classifier (or simple rules like shape and colour) to label each
   component. Struggles with overlaps and low-contrast pieces.
2. **Off-the-shelf model, no fine-tuning**: e.g. SAM (Segment Anything) prompted
   with a grid of points to propose masks, then assign classes somehow. Great
   at outlines, but doesn't know our six classes.

Report both next to your trained model on the same real test set.

Docs
----
- scikit-image segmentation: https://scikit-image.org/docs/stable/api/skimage.segmentation.html
- OpenCV contours: https://docs.opencv.org/4.x/d4/d73/tutorial_py_contours_begin.html
- Segment Anything: https://github.com/facebookresearch/segment-anything
"""

from __future__ import annotations

from pathlib import Path


def classical_baseline(image) -> dict:
    """Segment a page with thresholding + connected components.

    Returns dict with "masks" (list of HxW bool arrays) and "labels" (class names).
    TODO(Hena): pick a thresholding method, clean small components, assign classes.
    """
    raise NotImplementedError("TODO(Hena): implement the classical baseline")


def pretrained_sam_baseline(image, checkpoint: str | Path | None = None) -> dict:
    """Use an off-the-shelf SAM model to propose masks (no fine-tuning).

    TODO(Hena): run SAM's automatic mask generator, filter duplicates, and decide
    how to label masks (or report class-agnostic mask quality separately).
    """
    raise NotImplementedError("TODO(Hena): implement the pretrained SAM baseline")
