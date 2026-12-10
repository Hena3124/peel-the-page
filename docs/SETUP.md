# Setup

## Local (your computer or this box)

Requires Python 3.10 or newer.

```bash
cd peel-the-page

# create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# install the project in editable mode, plus demo and dev tools
pip install -e ".[demo,dev]"
```

If you have an NVIDIA GPU, install the matching PyTorch build from
https://pytorch.org/get-started/locally/ . On a machine without a GPU the CPU
build is fine for data work, tests and small experiments.

### Check that it works

```bash
pytest                                   # smoke tests for the implemented utilities
python scripts/download_data.py --qd-per-category 50   # small sample download
jupyter notebook notebooks/00_explore_data.ipynb
python demo/app.py                       # demo shell at http://127.0.0.1:7860
```

### Where things go

| Folder | Contents | In git? |
| --- | --- | --- |
| `data/raw/` | downloaded Quick, Draw! doodles and Commons samples | no |
| `data/synth/` | synthetic pages you generate | no |
| `data/real/` | your photos of real pages + COCO labels | no (private) |
| `checkpoints/` | trained model weights | no |
| `data/SOURCES.md` | license record for data sources | yes |

## Free Google Colab (for training on a GPU)

1. Open https://colab.research.google.com and create a new notebook.
2. Runtime → Change runtime type → **T4 GPU** (free tier).
3. Get the code into Colab. Until the repo is on GitHub, upload a zip of the
   project folder, or copy it to Google Drive and mount Drive:

   ```python
   from google.colab import drive
   drive.mount("/content/drive")
   %cd /content/drive/MyDrive/peel-the-page
   ```

   Once it's on GitHub:

   ```bash
   !git clone <your-repo-url>
   %cd peel-the-page
   ```

4. Install dependencies:

   ```bash
   !pip install -q -e ".[demo,dev]"
   ```

5. Check the GPU:

   ```python
   import torch
   print(torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu")
   ```

Tips
- Colab sessions disconnect when idle and have time limits. Save checkpoints to
  Google Drive so you don't lose a long run.
- Keep data in Drive too; `/content` is wiped when the session ends.
- The free tier is enough for Mask R-CNN on ~1k–5k synthetic pages at moderate resolution.

## Troubleshooting

- `ModuleNotFoundError: peel`: install with `pip install -e .` from the repo root, or set `PYTHONPATH=src`.
- Download errors from Wikimedia: the script checks licenses through the Commons API and retries a few times; re-run it.
