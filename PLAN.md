# Peel the Page: 8-week plan

*A model that pulls scrapbook pages apart into their pieces.*

**Ground rule:** you write the core ML code yourself: the synthetic-page generator
(`src/peel/synth.py`), the dataset (`dataset.py`), training (`train.py`),
evaluation (`evaluate.py`) and baselines (`baselines.py`). Those files are stubs
with TODOs and hints. Setup, data downloads, visualisation and the demo shell are
already done.

Tick boxes as you go. Each week ends with interview questions: if you can answer
them out loud, you understand that week's work.

---

## Week 1: Setup, data and labeling rules
**Goal:** environment working, source data downloaded, labeling guide understood, first real photos taken.

- [ ] Set up the venv and run `pytest` (see `docs/SETUP.md`)
- [ ] Run `python scripts/download_data.py` and read `data/SOURCES.md`
- [ ] Run `notebooks/00_explore_data.ipynb` and look at the doodles and scrapbook samples
- [ ] Read `docs/LABELING_GUIDE.md`; decide your tape-vs-sticker and doodle-vs-handwriting rules
- [ ] Photograph 10–20 real pages (your own, or friends' with consent)
- [ ] Try CVAT or Label Studio with SAM assist on 3 pages; export COCO

**You learn:** instance segmentation vs detection, the COCO format, data licensing.
**Interview questions**
- What is instance segmentation, and how is it different from semantic segmentation and object detection?
- What does a COCO annotation contain? Polygon vs RLE?
- Why do licenses matter for a portfolio project?

## Week 2: Label real pages
**Goal:** ~60 real pages labelled in COCO; splits decided.

- [ ] Photograph more pages (aim for ~100 total by week 4)
- [ ] Label ~60 pages; keep class names exactly as in the guide
- [ ] Split by journal/owner into train / val / test
- [ ] Check class counts and overlay a few labelled pages with `peel.viz`

**You learn:** annotation consistency, data leakage, why test sets stay frozen.
**Interview questions**
- How did you split your data, and why by journal instead of by photo?
- Which classes are rare, and how could that affect results?
- How do you know your labels are consistent?

## Week 3: Synthetic page generator (yours)
**Goal:** generate 1,000+ labelled fake pages.

- [ ] Implement `load_assets`, `make_background` in `synth.py`
- [ ] Implement `place_piece` with overlap / visible-mask tracking
- [ ] Implement `apply_camera_effects`
- [ ] Write COCO output (`pieces_to_coco_annotations`, `generate_dataset`)
- [ ] Compare a grid of synthetic pages to real photos; list the differences

**You learn:** synthetic data, domain gap, compositing and alpha masks.
**Interview questions**
- Why generate synthetic data instead of labelling more real pages?
- What is the domain gap, and what did you do to shrink it?
- How do you compute the visible mask when pieces overlap?

## Week 4: Baselines (yours)
**Goal:** two simple baselines scored on the real test pages.

- [ ] Classical baseline (thresholding + connected components)
- [ ] Off-the-shelf SAM baseline (no fine-tuning)
- [ ] Finish photographing ~100 real pages and labelling them

**You learn:** baselines, fair comparison, evaluation protocol.
**Interview questions**
- Why do you need baselines?
- Where does the classical baseline fail, and why?

## Week 5: Train the model (yours)
**Goal:** fine-tune Mask R-CNN on synthetic pages.

- [ ] Implement `PageDataset` and `collate_fn` (`dataset.py`)
- [ ] Implement `build_model` and `train_one_epoch` (`train.py`)
- [ ] Train on synthetic pages only (Colab GPU if needed)
- [ ] Save checkpoints to `checkpoints/`

**You learn:** transfer learning, fine-tuning detection heads, losses in Mask R-CNN.
**Interview questions**
- What are the losses in Mask R-CNN, and what does each one do?
- Why replace the heads when fine-tuning? Why is 0 the background class?
- How do you know if the model is overfitting?

## Week 6: Evaluation and the headline experiment (yours)
**Goal:** measure how much 0, 10, 25, 50 real pages help.

- [ ] Implement `predict`, `predictions_to_coco_results`, `compute_coco_mask_metrics`
- [ ] Evaluate synthetic-only model on the real test set
- [ ] Fine-tune with +10, +25, +50 real training pages; evaluate each
- [ ] Per-class results; collect failure cases

**You learn:** mAP / AP50, IoU, sim-to-real transfer.
**Interview questions**
- Explain mask mAP and IoU in plain words.
- What was your headline result? Why did real pages help (or not)?
- Which class is hardest, and why?

## Week 7: Demo
**Goal:** a web demo where an uploaded page comes apart into cut-outs.

- [ ] Wire `load_model` and `predict_pieces` in `demo/app.py`
- [ ] Turn predicted masks into cut-outs (`peel.viz.extract_cutouts`)
- [ ] Add labelled sample pages for visitors without a journal
- [ ] (Optional) deploy to a Hugging Face Space

**You learn:** inference, post-processing, packaging a model.
**Interview questions**
- How does the demo go from masks to draggable cut-outs?
- How fast is inference, and how would you speed it up?

## Week 8: Write-up and polish
**Goal:** a README and repo a recruiter can understand in 2 minutes.

- [ ] Fill in the Results section of `README.md`
- [ ] Add charts (mAP vs number of real pages) and example images
- [ ] Write "what went wrong" and "what I'd try next"
- [ ] Record a short demo GIF
- [ ] Practise a 2-minute walkthrough

**You learn:** communicating results honestly.
**Interview questions**
- Walk me through the project in two minutes.
- What would you do differently with more time or data?
- What are the limits of your model?
