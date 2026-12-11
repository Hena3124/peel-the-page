#!/usr/bin/env python3
"""Download public source data for Peel the Page and record licenses.

Examples
--------
Small sample (good for a first run)::

    python scripts/download_data.py --qd-per-category 50

Pick categories::

    python scripts/download_data.py --qd-categories flower star --qd-per-category 100

Skip one of the sources::

    python scripts/download_data.py --skip-commons
    python scripts/download_data.py --skip-quickdraw

Outputs
-------
data/raw/quickdraw/<category>.ndjson   Quick, Draw! simplified doodles (CC BY 4.0)
data/raw/commons/<file>.jpg            public-domain scrapbook pages
data/SOURCES.md                        license record for every downloaded file
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from peel.download import (  # noqa: E402
    DEFAULT_COMMONS_TITLES,
    DEFAULT_QUICKDRAW_CATEGORIES,
    DownloadRecord,
    download_commons_file,
    download_quickdraw_category,
    write_sources_md,
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data-dir", type=Path, default=ROOT / "data", help="where to put downloads")
    p.add_argument("--qd-categories", nargs="+", default=DEFAULT_QUICKDRAW_CATEGORIES)
    p.add_argument("--qd-per-category", type=int, default=300, help="drawings per Quick, Draw! category")
    p.add_argument("--commons-titles", nargs="+", default=DEFAULT_COMMONS_TITLES)
    p.add_argument("--commons-width", type=int, default=1280, help="thumbnail width to download (0 = original)")
    p.add_argument("--skip-quickdraw", action="store_true")
    p.add_argument("--skip-commons", action="store_true")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    records: list[DownloadRecord] = []
    failures = 0

    if not args.skip_quickdraw:
        qd_dir = args.data_dir / "raw" / "quickdraw"
        for cat in args.qd_categories:
            try:
                rec = download_quickdraw_category(cat, qd_dir, max_drawings=args.qd_per_category)
                records.append(rec)
                print(f"[quickdraw] {cat}: {rec.notes} -> {rec.local_path}")
            except Exception as e:
                failures += 1
                print(f"[quickdraw] {cat}: FAILED ({e})", file=sys.stderr)

    if not args.skip_commons:
        cm_dir = args.data_dir / "raw" / "commons"
        width = args.commons_width or None
        for title in args.commons_titles:
            try:
                rec = download_commons_file(title, cm_dir, thumb_width=width)
                records.append(rec)
                print(f"[commons] {title}: {rec.license} -> {rec.local_path}")
            except Exception as e:
                failures += 1
                print(f"[commons] {title}: FAILED ({e})", file=sys.stderr)

    sources = args.data_dir / "SOURCES.md"
    write_sources_md(records, sources, args.data_dir)
    print(f"Wrote license record: {sources}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
