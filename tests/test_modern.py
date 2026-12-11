"""Tests for the Openverse helpers and the modern / asset collection scripts (no network)."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from peel.download import MANIFEST_FIELDS, PRESERVED_BLOCKS, write_sources_md  # noqa: E402
from peel.openverse import (  # noqa: E402
    commons_license_matches,
    cutout_flat_background,
    is_allowed_openverse_license,
    license_label,
    update_marked_block,
)


def test_openverse_license_policy():
    for ok in ("cc0", "pdm", "by"):
        assert is_allowed_openverse_license(ok)
    for bad in ("by-nc", "by-nd", "by-nc-sa", "by-nc-nd", "", "sampling+"):
        assert not is_allowed_openverse_license(bad)
    assert not is_allowed_openverse_license("by-sa")
    assert is_allowed_openverse_license("by-sa", allow_sa=True)
    assert license_label("by", "2.0") == "CC BY 2.0"
    assert license_label("cc0", "1.0") == "CC0 1.0"


def test_commons_cross_check():
    assert commons_license_matches("cc0", "CC0")
    assert commons_license_matches("by", "CC BY 4.0")
    assert not commons_license_matches("by", "CC BY-SA 4.0")
    assert not commons_license_matches("cc0", "CC BY 2.0")


def test_cutout_removes_flat_background_and_rejects_busy_borders():
    im = Image.new("RGB", (200, 200), (245, 245, 245))
    ImageDraw.Draw(im).ellipse([50, 50, 150, 150], fill=(200, 30, 30))
    rgba, frac = cutout_flat_background(im)
    assert rgba is not None and 0.5 < frac < 0.9
    a = np.asarray(rgba)[..., 3]
    assert a[0, 0] == 0 and a[100, 100] == 255
    noisy = Image.fromarray(np.random.default_rng(0).integers(0, 255, (100, 100, 3), dtype=np.uint8))
    assert cutout_flat_background(noisy)[0] is None


def test_marked_blocks_survive_download_script_rewrite(tmp_path):
    md = tmp_path / "SOURCES.md"
    md.write_text("# x\n")
    for start, end in PRESERVED_BLOCKS:
        update_marked_block(md, start, end, f"{start}\nBLOCK {start}\n{end}")
    write_sources_md([], md, tmp_path / "data")
    text = md.read_text()
    assert all(f"BLOCK {start}" in text for start, _ in PRESERVED_BLOCKS)


def test_collect_scripts_selections_are_well_formed():
    import collect_assets
    import collect_modern

    for sel in (collect_assets.SELECTION, collect_modern.SELECTION):
        ids = [i for _, i in sel]
        assert len(ids) == len(set(ids)), "duplicate Openverse ids"
        assert all(len(i) == 36 for i in ids)
    assert 20 <= len(collect_modern.SELECTION) <= 40
    assert {p for p, _ in collect_assets.SELECTION} == {
        "background", "washi_tape", "sticker", "printed_ephemera", "photo", "handwriting"
    }


def test_modern_manifest_matches_archive_schema_if_present():
    for path in (ROOT / "data/real_archive/manifest.csv", ROOT / "data/real_modern/manifest.csv"):
        if not path.exists():
            continue
        with path.open(newline="") as f:
            rdr = csv.DictReader(f)
            assert rdr.fieldnames == MANIFEST_FIELDS
            for row in rdr:
                assert row["license"] and row["source_url"].startswith("http")
