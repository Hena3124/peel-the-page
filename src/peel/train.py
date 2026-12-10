"""Model training.  >>> YOURS TO WRITE <<<

Goal
----
Fine-tune an instance-segmentation model so it finds and outlines each piece on
a page. Two good starting points:

1. **torchvision Mask R-CNN** (``maskrcnn_resnet50_fpn``, pretrained on COCO).
   Clear code, easy to inspect every loss. Recommended first.
2. **Ultralytics YOLOv8/YOLO11-seg**. Fast, strong, but more of a black box and
   wants labels in YOLO polygon format.

Training plan for the headline experiment
-----------------------------------------
- Train on synthetic pages only.
- Then fine-tune copies with 0, 10, 25 and 50 *real* labelled pages added.
- Evaluate every run on the same held-out **real** test pages (see evaluate.py).

Tips
----
- Replace the box and mask heads so the number of classes is 6 + background
  (``peel.classes.NUM_CLASSES_WITH_BACKGROUND``).
- Use a small learning rate for fine-tuning (e.g. 0.005 SGD with momentum).
- Log losses per epoch; save the best checkpoint by validation mAP to
  ``checkpoints/``.
- Fix seeds for reproducibility.

Docs
----
- torchvision Mask R-CNN fine-tuning tutorial:
  https://pytorch.org/tutorials/intermediate/torchvision_tutorial.html
- torchvision models: https://pytorch.org/vision/stable/models.html#object-detection-instance-segmentation-and-person-keypoint-detection
- Ultralytics instance segmentation: https://docs.ultralytics.com/tasks/segment/
"""

from __future__ import annotations

import argparse
from pathlib import Path


def build_model(num_classes: int, pretrained: bool = True):
    """Create a Mask R-CNN with heads sized for ``num_classes`` (incl. background).

    TODO(Hena): load ``torchvision.models.detection.maskrcnn_resnet50_fpn`` with
    pretrained weights, then swap ``roi_heads.box_predictor`` and
    ``roi_heads.mask_predictor`` (the tutorial shows the exact helper functions).
    """
    raise NotImplementedError("TODO(Hena): build the model")


def train_one_epoch(model, optimizer, data_loader, device, epoch: int, print_freq: int = 20) -> float:
    """Run one training epoch and return the average loss.

    TODO(Hena): model.train(); for each batch move images/targets to device;
    the model returns a dict of losses in train mode; sum them; backward; step.
    """
    raise NotImplementedError("TODO(Hena): write the training loop for one epoch")


def save_checkpoint(model, path: str | Path, extra: dict | None = None) -> None:
    """Save model weights (infrastructure-ish, but keep it yours to shape).

    TODO(Hena): ``torch.save({"model": model.state_dict(), **(extra or {})}, path)``
    """
    raise NotImplementedError("TODO(Hena): save a checkpoint")


def parse_args(argv=None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Train Peel the Page")
    p.add_argument("--train-images", type=Path, default=Path("data/synth/images"))
    p.add_argument("--train-ann", type=Path, default=Path("data/synth/annotations.json"))
    p.add_argument("--real-train-ann", type=Path, default=None, help="optional real pages to add")
    p.add_argument("--val-images", type=Path, default=Path("data/real/images"))
    p.add_argument("--val-ann", type=Path, default=Path("data/real/val.json"))
    p.add_argument("--epochs", type=int, default=10)
    p.add_argument("--lr", type=float, default=0.005)
    p.add_argument("--batch-size", type=int, default=2)
    p.add_argument("--out", type=Path, default=Path("checkpoints/model.pt"))
    return p.parse_args(argv)


def main(argv=None) -> None:
    args = parse_args(argv)  # noqa: F841
    # TODO(Hena): build datasets + loaders, model, optimizer, LR schedule;
    # loop over epochs: train_one_epoch -> evaluate on val -> save best.
    raise NotImplementedError("TODO(Hena): put the training pipeline together")


if __name__ == "__main__":
    main()
