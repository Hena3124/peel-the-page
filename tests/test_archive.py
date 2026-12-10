"""Tests for the archive/licence helpers and pre-label filtering (no network, no SAM)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from peel.download import (  # noqa: E402
    is_verified_open_license,
    read_manifest,
    spread_order,
    update_sources_md_archive_section,
    write_manifest,
)


def test_open_license_is_strict():
    assert is_verified_open_license("Public domain")
    assert is_verified_open_license("CC0")
    assert not is_verified_open_license("CC BY 4.0")
    assert not is_verified_open_license("No known restrictions on publication")
    assert not is_verified_open_license("")


def test_spread_order_is_a_permutation_and_spread():
    order = spread_order(10)
    assert sorted(order) == list(range(10))
    assert abs(order[1] - order[0]) >= 4  # first two picks are far apart


def test_manifest_roundtrip_and_sources_block_is_replaced(tmp_path):
    rows = [
        {
            "page_id": "cm-x-01", "source": "Wikimedia Commons", "origin": "X", "license": "Public domain",
            "title": "T", "date": "1900", "source_url": "https://example.org/x",
        }
    ]
    m = tmp_path / "manifest.csv"
    write_manifest(rows, m)
    assert read_manifest(m)[0]["page_id"] == "cm-x-01"

    md = tmp_path / "SOURCES.md"
    md.write_text("# Sources\n\nkeep me\n")
    update_sources_md_archive_section(md, rows)
    update_sources_md_archive_section(md, rows)  # idempotent
    text = md.read_text()
    assert "keep me" in text and text.count("cm-x-01") == 1


def test_prelabel_filter_drops_tiny_huge_and_duplicate_masks():
    from prelabel import filter_masks

    def mk(x0, x1):
        seg = np.zeros((100, 100), bool)
        seg[10:60, x0:x1] = True
        return {"segmentation": seg, "area": int(seg.sum())}

    tiny = {"segmentation": np.zeros((100, 100), bool), "area": 5}
    tiny["segmentation"][0, :5] = True
    big, dup, other = mk(10, 50), mk(11, 50), mk(60, 95)
    kept = filter_masks([tiny, big, dup, other], page_area=10000, min_frac=0.004, max_frac=0.85, dup_iou=0.75)
    assert len(kept) == 2


def test_clean_date_never_reports_upload_timestamp():
    from peel.download import clean_date

    assert clean_date("1904 date QS:P571,+1904-00-00T00:00:00Z/9") == "1904"
    assert clean_date("2025-01-15 19:54:50", "Scrapbook, page 1, 1904 - DPLA - x.jpg") == "1904"
    assert clean_date("2025-01-15 19:54:50", "Moyer Family Photo Album - DPLA - x.jpg") == "n.d."
    assert clean_date("1895?") == "1895?"
