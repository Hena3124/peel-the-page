<p align="center">
  <img src="docs/assets/banner.png" alt="Peel the Page: a scrapbook page peeling apart into six color-coded kinds of pieces" width="900">
</p>

<p align="center">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white">
  <img alt="PyTorch" src="https://img.shields.io/badge/PyTorch-instance%20segmentation-EE4C2C?logo=pytorch&logoColor=white">
  <img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-3DA639">
  <img alt="Status: data and pre-labels ready, model not trained yet" src="https://img.shields.io/badge/Status-Data%20%26%20Pre--labels%20Ready-F0A020">
  <img alt="Tests: 20 passing" src="https://img.shields.io/badge/Tests-20%20passing-3DA639">
</p>

> **Where the project stands:** the data, license records, pre-labeling tooling, visualisation helpers and demo shell are built and tested.
> **No model has been trained yet**, so there are no results or metrics to show. The synthetic page generator, dataset, training, evaluation and baselines are left as stubs for me to write. See [Project status and roadmap](#project-status-and-roadmap).

## What this is

Scrapbook and journal pages are little collages: a photo held down with washi tape, a ticket stub, stickers, a doodled heart, a handwritten note.
**Peel the Page** aims to take a photo of such a page and separate it into those pieces with instance segmentation in PyTorch, so each piece can be shown on its own, as if the page came apart.

The research question behind it: **labelled real pages are expensive, but fake pages are free.**
The plan is to generate thousands of synthetic pages by pasting open-licensed pieces onto paper backgrounds (each paste gives a perfect mask), train on them, and then measure how much adding just 10, 25 or 50 real labelled pages improves results on real photos.
That is a sim-to-real transfer question, and answering it honestly needs a real, held-out test set.

<p align="center">
  <img src="docs/assets/pipeline.png" alt="Sim-to-real pipeline: open asset pools, synthetic page compositor, instance segmentation, sim-to-real fine-tuning, interactive peel demo" width="900">
</p>

## The six classes

Colors match `src/peel/classes.py` and the overlays in the demo and previews.

| | Class | What it covers |
| --- | --- | --- |
| 🟥 | `handwriting` <code>#E65050</code> | Handwritten words, letters, numbers and dates: diary text, captions, hand-lettered titles |
| 🟧 | `doodle` <code>#FFA028</code> | Hand-drawn pictures: hearts, stars, drawn borders, arrows, sketches |
| 🟦 | `photo` <code>#3C8CE6</code> | Printed photographs, including Polaroids and photo-booth strips |
| 🟪 | `sticker` <code>#965ADC</code> | Stickers and shaped die-cuts |
| 🟩 | `washi_tape` <code>#3CBE8C</code> | Decorative tape strips holding or decorating pieces |
| 🟨 | `printed_ephemera` <code>#F0D23C</code> | Tickets, receipts, postcards, newspaper clippings, printed cards |

Background (paper, binding, table) is not labelled. The labeling rules and edge cases are in [`docs/LABELING_GUIDE.md`](docs/LABELING_GUIDE.md).

## Data collected so far

Everything below was collected with a per-item license check, and every file's source URL, creator and license is recorded in [`data/SOURCES.md`](data/SOURCES.md) and the CSV manifests. Images are **not** stored in git (they are re-downloadable with the scripts); the committed record is the manifests.

| Dataset | Count | Source and license | Used for | Record |
| --- | --- | --- | --- | --- |
| Archive pages (`data/real_archive/`) | **58** pages | Wikimedia Commons (incl. DPLA hub uploads) and Smithsonian Open Access; 44 public domain, 14 CC0 | Real reference pages, historical scrapbooks and albums (about 1750s to 1930s) | [`manifest.csv`](data/real_archive/manifest.csv) |
| Modern pages (`data/real_modern/`) | **40** pages | Flickr via the Openverse API; 39 CC BY 2.0, 1 CC0 | Modern scrapbook layouts, bullet, art and junk journals, planners with Polaroids, stickers and washi tape | [`manifest.csv`](data/real_modern/manifest.csv) |
| Quick, Draw! doodles (`data/raw/quickdraw/`) | **9,300** drawings | Google Creative Lab; CC BY 4.0; 31 categories × 300 | Doodle pieces for synthetic pages | [`SOURCES.md`](data/SOURCES.md) |
| Open asset pools (`data/raw/assets/`) | **118** files | Openverse; 59 CC0, 43 Public Domain Mark, 16 CC BY 2.0 | Backgrounds (12), washi tape (12), stickers (31), printed ephemera (24), photos (22), handwriting samples (17) | [`assets_manifest.csv`](data/raw/assets_manifest.csv) |
| Rough pre-labels | **834** guesses | Automatic: SAM masks + CLIP zero-shot class guesses | A starting point for hand correction, **not** ground truth | [`PRELABELS.md`](docs/PRELABELS.md) |

The 834 pre-labels are 377 on the archive pages and 457 on the modern pages. Both files are marked UNVERIFIED.

### Real pages and rough pre-labels

<p align="center">
  <img src="docs/assets/dataset_showcase.jpg" alt="Four public-domain archive pages, original on top and rough zero-shot SAM plus CLIP pre-labels below" width="900">
</p>

The bottom row is what an off-the-shelf SAM + CLIP pipeline guesses, before any training. It is useful as a first draft to correct in CVAT or Label Studio ([`docs/PRELABELS.md`](docs/PRELABELS.md)), but it is not a baseline result and it is not good enough to train on as-is: on dense pages small pieces get merged, page edges and backgrounds get labelled, and the guessed classes are often wrong (for example old photographs guessed as `sticker`).
That gap is the reason for the planned synthetic-then-fine-tune approach.

**Known gaps.** No stickers or washi tape were found among the public-domain archive pages, and the modern set has fewer sticker- and tape-heavy pages than hoped, so those two classes will depend a lot on synthetic pages and on modern pages I photograph myself.

## Results

_No results yet. Nothing has been trained or evaluated. This table will be filled in with real measured numbers only._

| Method | Training data | Mask mAP (real test) | AP50 (real test) |
| --- | --- | --- | --- |
| Classical baseline | none | not run | not run |
| SAM (off-the-shelf) | none | not run | not run |
| Mask R-CNN | synthetic only | not run | not run |
| Mask R-CNN | synthetic + 10 real | not run | not run |
| Mask R-CNN | synthetic + 25 real | not run | not run |
| Mask R-CNN | synthetic + 50 real | not run | not run |

## Project status and roadmap

**Done**

- [x] Repo scaffold, setup docs, labeling guide, smoke tests
- [x] License-checked download of Quick, Draw! doodles and public-domain Commons samples (`scripts/download_data.py`)
- [x] 58 public-domain / CC0 archive pages with manifest (`scripts/collect_archive.py`)
- [x] 40 modern CC BY / CC0 journal and scrapbook pages with manifest (`scripts/collect_modern.py`)
- [x] 118 open-licensed asset files for synthetic pages (`scripts/collect_assets.py`)
- [x] Rough SAM + CLIP pre-labels and previews for the archive and modern pages (`scripts/prelabel.py`)
- [x] COCO / visualisation / cut-out helpers (`src/peel/viz.py`) and a Gradio demo shell with a placeholder
- [x] 20 tests passing (`pytest`)

**Next (mine to write)**

- [ ] Correct the pre-labels by hand in CVAT or Label Studio, and add my own photographed pages
- [ ] Synthetic page compositor with perfect masks (`src/peel/synth.py`)
- [ ] PyTorch dataset (`src/peel/dataset.py`)
- [ ] Baselines: classical image processing and off-the-shelf SAM (`src/peel/baselines.py`)
- [ ] Train Mask R-CNN / YOLOv8-seg and run the sim-to-real curve with 0, 10, 25, 50 real pages (`src/peel/train.py`, `src/peel/evaluate.py`)
- [ ] Connect the trained model to the Gradio demo (`demo/app.py`)

## Quickstart

Full instructions, including free Colab, are in [`docs/SETUP.md`](docs/SETUP.md). The week-by-week plan is in [`PLAN.md`](PLAN.md).

```bash
git clone https://github.com/Hena3124/peel-the-page.git
cd peel-the-page
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[demo,dev]"
pytest                                   # 20 tests

python scripts/download_data.py          # Quick, Draw! doodles + 2 public-domain samples
python scripts/collect_archive.py        # 58 public-domain / CC0 archive pages
python scripts/collect_modern.py         # 40 modern CC BY / CC0 pages
python scripts/collect_assets.py         # 118 open-licensed asset files

pip install -e ".[prelabel]"             # optional: SAM + CLIP pre-labeling
python scripts/prelabel.py --archive data/real_archive
python demo/app.py                       # demo shell (placeholder until a model exists)
```

## Repo map

```
peel-the-page/
├── README.md
├── PLAN.md                     8-week plan + interview questions
├── docs/
│   ├── assets/                 banner, pipeline diagram, dataset showcase
│   ├── LABELING_GUIDE.md       classes, edge cases, photography, CVAT / Label Studio
│   ├── PRELABELS.md            importing and correcting the UNVERIFIED pre-labels
│   └── SETUP.md                local venv + free Colab
├── scripts/
│   ├── download_data.py        Quick, Draw! + public-domain Commons samples
│   ├── collect_archive.py      public-domain / CC0 archive pages
│   ├── collect_modern.py       modern CC BY / CC0 journal and scrapbook pages
│   ├── collect_assets.py       open asset pools for synthetic pages
│   └── prelabel.py             SAM + CLIP rough pre-labels (tooling, not a baseline)
├── data/
│   ├── SOURCES.md              licenses for every data source
│   ├── real_archive/manifest.csv
│   ├── real_modern/manifest.csv
│   └── raw/assets_manifest.csv
├── src/peel/
│   ├── classes.py              the six classes and colors
│   ├── viz.py                  COCO helpers + visualisation + cut-outs
│   ├── download.py             license-checked download helpers
│   ├── openverse.py            Openverse helpers with per-item license check
│   ├── synth.py                stub: synthetic page generator
│   ├── dataset.py              stub: PyTorch dataset
│   ├── train.py                stub: training
│   ├── evaluate.py             stub: evaluation
│   └── baselines.py            stub: baselines
├── demo/
│   ├── app.py                  Gradio demo shell
│   └── samples/                public-domain sample pages
├── notebooks/
│   └── 00_explore_data.ipynb
├── tests/                      20 tests
└── checkpoints/                model weights (not in git)
```

## Honest limits

- **No model yet.** All of the above is data and tooling. Nothing here measures model quality.
- **Pre-labels are guesses.** They are automatic and unverified, and are only useful after hand correction.
- **Synthetic ≠ real.** Fake pages won't capture every paper texture, lighting condition or handwriting style. The real test set is what counts.
- **Small real dataset.** Per-class numbers for rare classes (for example washi tape) will be noisy.
- **Ambiguous classes.** Handwriting vs doodle, tape vs sticker: some pieces are genuinely in between, so labels carry some subjectivity.
- **Occlusion.** Pieces overlap; masks cover visible parts only.
- **Historical vs modern.** The archive pages are mostly from the 1800s to 1930s and look different from modern journals.
- **Privacy.** Real pages of mine or friends' can contain personal writing and faces. They stay out of git and out of this README.

## License

Code: MIT (see [`LICENSE`](LICENSE)). Data keeps its own license; CC BY items need attribution. See [`data/SOURCES.md`](data/SOURCES.md).
