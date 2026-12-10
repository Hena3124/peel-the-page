"""Peel the Page: a model that pulls scrapbook pages apart into their pieces.

Package layout
--------------
Implemented (infrastructure):
    classes.py   class names, ids and colours used everywhere
    viz.py       COCO loading helpers, mask drawing, contact sheets, cut-out export
    download.py  license-checked downloads of public source data

Yours to write (core ML, see the TODOs in each file):
    synth.py     synthetic scrapbook-page generator
    dataset.py   PyTorch Dataset for COCO page annotations
    train.py     training loop
    evaluate.py  metrics on the real test pages
    baselines.py simple baselines to beat
"""

__version__ = "0.1.0"
