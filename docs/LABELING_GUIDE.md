# Labeling guide

How to photograph and label real journal and scrapbook pages for **Peel the Page**.
These real pages are the "exam" for the model, so consistent labels matter more than speed.

- Target: **about 100 real pages** (label ~60 to start; 100 is the goal).
- Output format: **COCO instance segmentation** (polygons or RLE).
- Tool: **CVAT** or **Label Studio**, ideally with **SAM assist** to speed up outlines.

---

## 1. The six classes

| id | class | What it is | Examples |
| --- | --- | --- | --- |
| 1 | `handwriting` | Words, letters, numbers or dates written by hand | diary text, captions, signatures, hand-lettered titles |
| 2 | `doodle` | Pictures drawn by hand that are not text | hearts, stars, flowers, arrows, drawn borders, sketches |
| 3 | `photo` | Printed photographs | photo prints, Polaroids, photo-booth strips |
| 4 | `sticker` | Stickers and shaped die-cuts | puffy stickers, sticker sheets, shaped paper cut-outs sold as embellishments |
| 5 | `washi_tape` | Decorative tape strips | patterned tape, masking tape used to stick things down |
| 6 | `printed_ephemera` | Printed paper items kept as mementos | tickets, ticket stubs, receipts, postcards, boarding passes, newspaper clippings, printed cards |

Background (paper, binding, table) is **not** labelled. Category ids start at 1; 0 means background.

### Edge cases

**Tape vs sticker**
- A long, strip-shaped piece with straight or torn ends, often semi-transparent or patterned, is `washi_tape`, even if it is only decorative.
- A pre-cut shape (heart, animal, word bubble) with its own outline is a `sticker`.
- Tape cut into a shape: if it still reads as a strip, label `washi_tape`; if it was sold as a shaped sticker, label `sticker`. Write down any rule you settle on and apply it everywhere.
- Clear tape or glue dots: don't label (too hard to see, not interesting).

**Doodle vs handwriting**
- If you can read it as words, it is `handwriting`, including hand-lettered titles and decorative lettering.
- If it is a picture (hearts, stars, swirls, borders), it is a `doodle`.
- Underlines, boxes around text and arrows that point at text: label as part of the `handwriting` block if they belong to it.
- A doodle with a word inside it: label two instances if they are clearly separable; otherwise pick the dominant one and note it.

**Photos vs printed ephemera**
- A printed photograph is `photo`.
- A printed ticket, receipt, postcard, clipping or card is `printed_ephemera`, even if it has a picture on it.
- A photo printed on a postcard: `printed_ephemera` (the object is a postcard).
- Photo-booth strips: `photo`.

**Text on printed items**
- Printed text that is part of a ticket, photo or sticker belongs to that object. Do **not** label it as `handwriting`.

**Overlaps and occlusion**
- Label each piece as its own instance.
- Trace the **visible** outline of each piece (what you can see). If tape crosses a photo, the tape is on top and the photo's mask has a gap where the tape covers it.
- If a piece is mostly hidden (less than ~20% visible), skip it and note it.

**Grouping**
- A block of handwriting (a paragraph) is **one** instance, not one per word.
- Several small doodles drawn as one cluster (a bunch of stars) can be one instance.
- Separate stickers are separate instances.

---

## 2. How to photograph pages

Goal: photos that look like what a user would upload to the demo, with enough variety that the model generalises.

- **Lighting:** soft, even daylight near a window. Avoid flash and hard shadows. Watch for glare on glossy photos or tape.
- **Angle:** mostly straight overhead, camera parallel to the page. Add some shots at a slight tilt (10–20°) so the model handles casual phone photos.
- **Framing:** fill the frame with the page; include a little of the background around the edges sometimes.
- **Resolution:** phone camera is fine (at least ~1500 px on the long side). Don't use heavy filters.
- **Flatness:** flatten curled pages gently; a book weight is fine if it doesn't cover content.
- **Variety:** different paper colours (white, cream, kraft, black), lined/grid/plain, different journals, different lighting times of day.
- **Count:** aim for ~100 pages. Try to get every class in at least ~30 pages.
- **File names:** `page_0001.jpg`, `page_0002.jpg`, ... and keep a small log (owner, date, consent yes/no, notes).

### Consent for friends' pages

Journal pages can be very personal.

- Ask before photographing anyone else's journal or scrapbook, and explain what it's for (training and evaluating a model, possibly shown in a portfolio).
- Record their answer in your log. Only use pages where the owner said yes.
- Ask separately whether the page may be **shown publicly** (README, demo, social media). "Yes to training" is not "yes to publishing".
- Offer to crop or blur names, addresses and private details.
- Keep real photos **out of git** (they're ignored in `.gitignore`). If you use an online labeling tool, check its privacy terms first; prefer a local install for private pages.

---

## 3. Labeling in CVAT (with SAM assist)

1. Install or open CVAT (local: https://docs.cvat.ai/docs/administration/basics/installation/ ; hosted: https://app.cvat.ai).
2. Create a project and add the six labels exactly as named above: `handwriting`, `doodle`, `photo`, `sticker`, `washi_tape`, `printed_ephemera`.
3. Create a task and upload page photos.
4. Use the polygon tool, or **AI tools → SAM / Segment Anything** to click a piece and get an outline, then fix the edges by hand. Docs: https://docs.cvat.ai/docs/annotation/auto-annotation/segment-anything/
5. Export the task as **COCO 1.0** (instance segmentation). Docs: https://docs.cvat.ai/docs/dataset_management/formats/format-coco/

## 4. Labeling in Label Studio (with SAM backend)

1. Install Label Studio locally: https://labelstud.io/guide/install
2. Use a labeling config with `PolygonLabels` and the six labels.
3. Optionally connect the SAM ML backend for click-to-segment: https://labelstud.io/guide/ml_tutorials/segment_anything
4. Export as **COCO** (with masks). Docs: https://labelstud.io/guide/export

---

## 5. Splits

Split real pages into **train / validation / test** (for example 50 / 20 / 30 pages).

- Split by **journal or owner**, not by photo, so pages from the same journal don't leak across splits.
- The **test** split is frozen: never train on it, never tune on it.
- Use validation for choosing thresholds and settings.

## 6. Quality check

- Re-check 10 random labelled pages after a few days. Do you label the same way?
- Look at class counts (`peel.viz.count_instances_per_class`) to spot rare classes.
- View overlays with `peel.viz.draw_coco_annotations` to catch missed pieces.

## References

- COCO data format: https://cocodataset.org/#format-data
- pycocotools: https://github.com/cocodataset/cocoapi/tree/master/PythonAPI
