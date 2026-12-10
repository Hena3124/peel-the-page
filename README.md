# Peel the Page

*A model that pulls scrapbook pages apart into their pieces.*

Upload a photo of a journal or scrapbook page. A segmentation model trained in
PyTorch finds each piece on it (handwriting, doodles, photos, stickers, washi
tape and printed ephemera), and the demo turns each piece into a cut-out you can
see separately, as if the page came apart.

> **Status:** project scaffold. The infrastructure is in place (data downloads,
> COCO/visualisation helpers, demo shell, docs). The core ML code is left as
> stubs for me to write: see [What's done vs what's mine](#whats-done-vs-whats-mine).

## The pitch

Scrapbook and journal pages are little collages: a photo taped at the corners, a
ticket stub, stickers, a doodled heart, a handwritten note. Peel the Page learns
to separate a photo of such a page into those pieces.

The interesting ML question behind it: **labelled real pages are expensive, but
fake pages are free.** I generate thousands of synthetic pages by pasting pieces
onto paper backgrounds, train on them, and then measure how much adding just
10, 25 or 50 real labelled pages improves results on real photos.

## How it works

```mermaid
flowchart LR
  src[Source pieces: Quick, Draw! doodles, paper, photos, stickers, tape, ephemera] --> synth[Synthetic page generator]
  synth --> train[Train Mask R-CNN in PyTorch]
  real[Real pages, hand-labelled in COCO] -->|a few added to training| train
  real -->|held-out test pages| eval[Evaluation: mask mAP]
  train --> eval
  train --> demo[Web demo: upload a page, see it come apart]
```

1. **Synthetic pages.** A generator places pieces on paper backgrounds with random
   rotation, overlap, lighting and phone-photo effects, and writes perfect labels.
2. **Real pages.** About 100 photos of real pages, labelled by hand (see
   [`docs/LABELING_GUIDE.md`](docs/LABELING_GUIDE.md)). Split into train / val / test.
3. **Baselines.** A classical image-processing method and an off-the-shelf SAM model.
4. **Model.** Mask R-CNN (torchvision), fine-tuned on synthetic pages, then with
   increasing amounts of real pages.
5. **Demo.** A Gradio app that shows the labelled page and the cut-out pieces.

### Classes

| id | class | examples |
| --- | --- | --- |
| 1 | handwriting | diary text, captions, hand-lettered titles |
| 2 | doodle | hearts, stars, drawn borders, sketches |
| 3 | photo | prints, Polaroids, photo-booth strips |
| 4 | sticker | stickers, shaped die-cuts |
| 5 | washi_tape | decorative tape strips |
| 6 | printed_ephemera | tickets, receipts, postcards, clippings |

## Results

_To be filled in after training and evaluation._

| Method | Training data | Mask mAP (real test) | AP50 (real test) |
| --- | --- | --- | --- |
| Classical baseline | none | | |
| SAM (off-the-shelf) | none | | |
| Mask R-CNN | synthetic only | | |
| Mask R-CNN | synthetic + 10 real | | |
| Mask R-CNN | synthetic + 25 real | | |
| Mask R-CNN | synthetic + 50 real | | |

## Data sources and licenses

Full record: [`data/SOURCES.md`](data/SOURCES.md).

| Source | Used for | License |
| --- | --- | --- |
| [Quick, Draw! Dataset](https://github.com/googlecreativelab/quickdraw-dataset) (simplified drawings) | doodles for synthetic pages | CC BY 4.0 |
| Wikimedia Commons public-domain scrapbook pages (e.g. [Brandenburger family World's Fair scrapbook, page 16](https://commons.wikimedia.org/wiki/File:Brandenburger_family_World%27s_Fair_scrapbook,_page_16,_1904_-_DPLA_-_da0ea953dcc1435c6f4708d0e2f9b134_(page_1).jpg), [Scrapbook old Womens Museum](https://commons.wikimedia.org/wiki/File:Scrapbook_old_Womens_Museum.jpg)) | real reference pages, demo samples | Public domain |
| My own and friends' journal/scrapbook photos | real train / val / test set | Private; used with consent |

Download the public sources:

```bash
python scripts/download_data.py --qd-per-category 200
```

## Honest limits

- **Synthetic ≠ real.** Fake pages won't capture every paper texture, lighting
  condition or handwriting style. The real test set is what counts.
- **Small real dataset.** ~100 real pages is enough for a portfolio experiment,
  but per-class numbers for rare classes (e.g. washi tape) will be noisy.
- **Ambiguous classes.** Handwriting vs doodle, tape vs sticker: some pieces are
  genuinely in between. The labeling guide fixes rules, but labels carry some subjectivity.
- **Occlusion.** Pieces overlap; masks cover visible parts only, so hidden parts
  of a piece are not reconstructed.
- **Old scrapbook samples.** The public-domain Commons pages are from ~1900 and
  look different from modern journals; they're references and demo samples, not training labels.
- **Privacy.** Real pages can contain personal writing; they stay out of git.

## What's done vs what's mine

| Part | Status |
| --- | --- |
| Repo structure, requirements, setup docs | done |
| `scripts/download_data.py` + `data/SOURCES.md` (license-checked) | done |
| `src/peel/viz.py` COCO helpers, overlays, cut-outs, contact sheets | done |
| `demo/app.py` Gradio shell (placeholder until a checkpoint exists) | done |
| `notebooks/00_explore_data.ipynb` | done |
| `src/peel/synth.py` synthetic page generator | **mine to write** |
| `src/peel/dataset.py` PyTorch dataset | **mine to write** |
| `src/peel/train.py` training loop | **mine to write** |
| `src/peel/evaluate.py` metrics | **mine to write** |
| `src/peel/baselines.py` baselines | **mine to write** |

## Getting started

See [`docs/SETUP.md`](docs/SETUP.md). The week-by-week plan is in [`PLAN.md`](PLAN.md).

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[demo,dev]"
pytest
python scripts/download_data.py --qd-per-category 50
python demo/app.py
```

## Project layout

```
peel-the-page/
├── README.md
├── PLAN.md                  8-week plan + interview questions
├── docs/
│   ├── LABELING_GUIDE.md    classes, edge cases, photography, CVAT / Label Studio
│   └── SETUP.md             local venv + free Colab
├── scripts/
│   └── download_data.py     Quick, Draw! + public-domain Commons samples
├── data/
│   └── SOURCES.md           licenses for every data source
├── src/peel/
│   ├── classes.py           the six classes
│   ├── viz.py               COCO helpers + visualisation + cut-outs
│   ├── download.py          license-checked download helpers
│   ├── synth.py             stub: synthetic page generator
│   ├── dataset.py           stub: PyTorch dataset
│   ├── train.py             stub: training
│   ├── evaluate.py          stub: evaluation
│   └── baselines.py         stub: baselines
├── demo/
│   ├── app.py               Gradio demo shell
│   └── samples/             public-domain sample pages
├── notebooks/
│   └── 00_explore_data.ipynb
├── tests/
│   └── test_smoke.py
└── checkpoints/             trained weights (not in git)
```

## License

Code: MIT (see [`LICENSE`](LICENSE)). Data keeps its own license; see [`data/SOURCES.md`](data/SOURCES.md).
