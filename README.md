# Peel the Page

Instance segmentation for physical scrapbook and journal pages.

![Four public-domain archive scrapbook pages on top, the same pages with zero-shot SAM+CLIP pre-labels below](docs/assets/dataset_showcase.jpg)

Top row: four public-domain archive pages. Bottom row: the same pages with zero-shot SAM + CLIP pre-labels, before any training. These pre-labels are unverified and are not model results.

## Why this exists

When you scan or photograph a physical journal, family album, or historical scrapbook, you end up with a flat image where everything is stuck together. Separating a page back into its pieces makes those scans actually usable:

- **Personal journals and family albums:** pull out individual photos without manual cropping, run handwriting OCR only on the written sections, or lift stickers and doodles into a digital notebook.
- **Museums and libraries:** catalog archival scrapbooks by content type (clippings, photographs, handwritten notes) instead of storing them as unsearchable full-page scans.

Existing tools only cover narrow parts of this problem. Photo-album splitters crop rectangular prints off flatbed scans, and archival document layout models focus on structured text blocks and tables. General zero-shot models (like SAM + CLIP, shown in the bottom row above) struggle when handwriting, tape, stickers, and overlapping photos share the same page.

## What I'm trying to do

I'm building an instance-segmentation model that takes a photo of a physical scrapbook or journal page and outputs a mask and class label for every element on it across six categories: handwriting, doodles, photos, stickers, washi tape, and printed ephemera.

Because no labeled dataset exists for mixed-media scrapbook pages, the core ML question is **how far synthetic data can go**. Synthetic pages can be composited with exact pixel masks from open asset pools, while real pages are slow to annotate by hand. The goal is to train on synthetic pages first, then fine-tune with 0, 10, 25, and 50 real labeled pages to measure how much real data is needed to close the sim-to-real gap on a held-out real test set — and wrap the trained model in a simple Gradio demo.

## Classes

| id | class | description |
| --- | --- | --- |
| 1 | `handwriting` | Handwritten words, letters, numbers and dates |
| 2 | `doodle` | Hand-drawn pictures: hearts, stars, borders, arrows, sketches |
| 3 | `photo` | Printed photographs, including Polaroids and photo-booth strips |
| 4 | `sticker` | Stickers and shaped die-cuts |
| 5 | `washi_tape` | Decorative tape strips |
| 6 | `printed_ephemera` | Tickets, receipts, postcards, clippings, printed cards |

Background (paper, binding, table) is not labelled. Rules and edge cases: [`docs/LABELING_GUIDE.md`](docs/LABELING_GUIDE.md).

## Pipeline

```mermaid
flowchart LR
  A[Open asset pools<br/>Quick, Draw! + 118 CC0/PD/CC BY files] --> B[Synthetic page compositor<br/>exact masks]
  B --> C[Instance segmentation<br/>Mask R-CNN or YOLOv8-seg]
  C --> D[Sim-to-real fine-tuning<br/>0 / 10 / 25 / 50 real pages]
  D --> E[Gradio demo]
```

Asset pools are collected. The compositor, model, fine-tuning and demo integration are not built yet.

## Data

Images are not stored in git. They can be re-downloaded with the scripts. Licenses, source URLs and creators are in [`data/SOURCES.md`](data/SOURCES.md) and the manifests.

| dataset | count | source | license | record |
| --- | --- | --- | --- | --- |
| Archive pages (`data/real_archive/`) | 58 pages | Wikimedia Commons (incl. DPLA hub uploads), Smithsonian Open Access | 44 public domain, 14 CC0 | [`manifest.csv`](data/real_archive/manifest.csv) |
| Modern pages (`data/real_modern/`) | 40 pages | Flickr via Openverse | 39 CC BY 2.0, 1 CC0 | [`manifest.csv`](data/real_modern/manifest.csv) |
| Quick, Draw! doodles (`data/raw/quickdraw/`) | 9,300 drawings | Google Creative Lab, 31 categories | CC BY 4.0 | [`SOURCES.md`](data/SOURCES.md) |
| Asset pools (`data/raw/assets/`) | 118 files | Openverse: backgrounds 12, washi tape 12, stickers 31, ephemera 24, photos 22, handwriting 17 | 59 CC0, 43 Public Domain Mark, 16 CC BY 2.0 | [`assets_manifest.csv`](data/raw/assets_manifest.csv) |
| Pre-labels | 834 guesses | SAM masks + CLIP zero-shot classes (377 archive, 457 modern) | unverified | [`docs/PRELABELS.md`](docs/PRELABELS.md) |

The archive pages are mostly from the 1750s to 1930s. None of the public-domain archive pages shows stickers or washi tape, so those two classes will depend on synthetic pages and on modern pages.

## Results

No model has been trained or evaluated yet.

| method | training data | mask mAP (real test) |
| --- | --- | --- |
| Classical baseline | none | - |
| SAM (off-the-shelf) | none | - |
| Mask R-CNN | synthetic only | - |
| Mask R-CNN | synthetic + 10 real | - |
| Mask R-CNN | synthetic + 25 real | - |
| Mask R-CNN | synthetic + 50 real | - |

## Status

Done:
- [x] Scaffold, setup docs, labeling guide, tests (20 passing)
- [x] License-checked download of Quick, Draw! doodles and public-domain Commons samples
- [x] 58 archive pages and 40 modern pages, with manifests
- [x] 118 open-licensed asset files
- [x] SAM + CLIP pre-labels and previews
- [x] COCO / visualisation helpers and a Gradio demo shell (placeholder)

To do:
- [ ] Correct the pre-labels by hand and add photographed pages
- [ ] Synthetic page compositor (`synth.py`)
- [ ] Dataset (`dataset.py`)
- [ ] Baselines (`baselines.py`)
- [ ] Training and evaluation, sim-to-real curve (`train.py`, `evaluate.py`)
- [ ] Model inference in the demo (`demo/app.py`)

## Quickstart

See [`docs/SETUP.md`](docs/SETUP.md) and [`PLAN.md`](PLAN.md).

```bash
git clone https://github.com/Hena3124/peel-the-page.git
cd peel-the-page
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[demo,dev]"
pytest

python scripts/download_data.py
python scripts/collect_archive.py
python scripts/collect_modern.py
python scripts/collect_assets.py

pip install -e ".[prelabel]"
python scripts/prelabel.py --archive data/real_archive
```

## Layout

```
docs/            setup, labeling guide, pre-label guide, figure
scripts/         download, collection and pre-labeling scripts
data/SOURCES.md  licenses for every data source
src/peel/        classes, visualisation, download helpers; ML stubs
demo/            Gradio demo shell
notebooks/       data exploration
tests/           20 tests
```

## License

Code: MIT ([`LICENSE`](LICENSE)). Data keeps its own license; CC BY items need attribution. See [`data/SOURCES.md`](data/SOURCES.md).
