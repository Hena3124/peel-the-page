"""PyTorch Dataset for COCO-labelled pages.  >>> YOURS TO WRITE <<<

What it should do
-----------------
Read a COCO annotation file (synthetic or real) and return, for each page, the
tuple ``(image, target)`` that torchvision's Mask R-CNN expects:

- ``image``: float tensor of shape [3, H, W], values in [0, 1]
- ``target``: dict with
    - ``boxes``    FloatTensor [N, 4] in (x1, y1, x2, y2) format
    - ``labels``   Int64Tensor [N]   (class ids, 1..6; 0 is background)
    - ``masks``    UInt8Tensor [N, H, W]
    - ``image_id`` Int64Tensor [1]
    - ``area``     FloatTensor [N]
    - ``iscrowd``  Int64Tensor [N]

Watch out: COCO stores boxes as (x, y, width, height); torchvision wants
(x1, y1, x2, y2).

Docs
----
- torchvision Mask R-CNN fine-tuning tutorial (Penn-Fudan dataset section shows
  exactly this target format):
  https://pytorch.org/tutorials/intermediate/torchvision_tutorial.html
- torch.utils.data.Dataset: https://pytorch.org/docs/stable/data.html
- pycocotools COCO API: https://github.com/cocodataset/cocoapi
"""

from __future__ import annotations

from pathlib import Path


class PageDataset:
    """Dataset of page photos with instance masks.

    TODO(Hena): inherit from ``torch.utils.data.Dataset`` and implement
    ``__len__`` and ``__getitem__``.
    """

    def __init__(
        self,
        images_dir: str | Path,
        annotations_file: str | Path,
        transforms=None,
    ) -> None:
        # TODO: load the COCO JSON (peel.viz.load_coco) and index it by image id.
        self.images_dir = Path(images_dir)
        self.annotations_file = Path(annotations_file)
        self.transforms = transforms

    def __len__(self) -> int:
        raise NotImplementedError("TODO(Hena): number of pages")

    def __getitem__(self, idx: int):
        """Return (image_tensor, target_dict) for page ``idx``.

        TODO:
        1. open the image, convert to RGB
        2. get its annotations; rasterise each segmentation to a mask
           (peel.viz.annotation_to_mask handles polygons and RLE)
        3. convert COCO (x, y, w, h) boxes to (x1, y1, x2, y2)
        4. drop degenerate boxes (zero width/height) if any
        5. apply transforms (augmentation) consistently to image and masks
        """
        raise NotImplementedError("TODO(Hena): build image + target for one page")


def collate_fn(batch):
    """Pages have different numbers of pieces, so batch items can't be stacked.

    TODO(Hena): return ``tuple(zip(*batch))``. The tutorial explains why.
    """
    raise NotImplementedError("TODO(Hena): collate a list of (image, target) pairs")
