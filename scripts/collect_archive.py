#!/usr/bin/env python3
"""Collect ~50 real scrapbook / album page images from public archives.

Every page is a photo or scan of a *physical* page. A page is kept only if its
license is verified per file through the source's own API as public domain or CC0
(see ``peel.download``). Images are saved at <= 1600 px on the long side to
``data/real_archive/images/`` (git-ignored); the committed record is
``data/real_archive/manifest.csv`` plus a block in ``data/SOURCES.md``.

Usage
-----
    python scripts/collect_archive.py --dry-run     # show what would be picked
    python scripts/collect_archive.py               # download + write manifest

Re-running is safe: pages already in the manifest (and on disk) are kept, and
pages listed in EXCLUDE (rejected during visual review) are skipped, with
the next-best page of the same series used instead.
"""

from __future__ import annotations

import argparse
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from peel.download import (  # noqa: E402
    ArchiveCandidate,
    commons_candidates,
    commons_search_titles,
    commons_thumb_url,
    fetch_image_bytes,
    read_manifest,
    save_resized_jpeg,
    sha1_of_file,
    smithsonian_candidates,
    smithsonian_search,
    spread_order,
    update_sources_md_archive_section,
    write_manifest,
)

# (series id, Commons search query, regex the file title must match, how many pages)
COMMONS_SERIES: list[tuple[str, str, str, int]] = [
    ("brandenburger", "Brandenburger family World's Fair scrapbook", r"scrapbook, page \d+", 4),
    ("southend", "1930s South End Scrapbook", r"South End Scrapbook", 4),
    ("phelps", "Adele Quinette Phelps World's Fair Chronicle", r"Chronicle- Chapter", 3),
    ("fowler", "Scrapbook of Charles Fowler and Alice Latimer Fowler", r"Fowler", 3),
    ("prints", "Page from a Scrapbook containing Drawings and Several Prints", r"^File:Page from a Scrapbook", 3),
    ("born", "Born family album", r"Born family album", 2),
    ("eaton", "Album of Eaton family snapshots", r"Eaton family snapshots", 2),
    ("longfellow", "Longfellow san's album", r"Longfellow", 2),
    ("wittig", "Wittig scrapbook japanese art", r"Wittig", 2),
    ("miller", "Men's League for Woman Suffrage Miller Scrapbook", r"Miller Scrapbook LCCN2002719620\.tif", 1),
    ("makingscrap", "Making the scrap book LCCN2003656536", r"Making the scrap book LCCN2003656536\.jpg", 1),
    ("metcomtesse", "Album page with ten photographs of La Comtesse", r"La Comtesse", 1),
    ("womensmuseum", "Scrapbook old Womens Museum", r"Scrapbook old Womens Museum", 1),
    ("cleveland", "Woman Suffrage Party of Greater Cleveland Scrapbooks", r"Greater Cleveland\. Scrapbooks", 3),
    ("kearney", "Scrapbook of Jefferson Kearney Clark", r"Jefferson Kearney Clark", 3),
    ("sells", "Sells Family Photo Album", r"Sells Family Photo Album", 2),
    ("moyer", "Moyer Family Photo Album", r"Moyer Family Photo Album", 2),
    ("friendship", "School friendship book", r"School friendship book", 3),
    ("spiritual", "My Spiritual Autograph Album", r"My Spiritual Autograph Album", 3),
    ("hackman", "Autograph Album of Alma Hackman", r"Alma Hackman", 1),
    ("autograph18", "Autograph Album with Illustrations 18th century", r"Autograph Album with Illustrations", 1),
    ("reklame", "Reklame Marken album", r"Reklame", 1),
    ("pemberton", "Carrie Pemberton Scrapbook", r"Pemberton Scrapbook", 1),
    ("metscrapbook", "Scrapbook MET DP", r"^File:Scrapbook .*MET DP", 1),
]

# Smithsonian Open Access (Cooper Hewitt scrapbook albums, CC0):
# (series id, query, regex the record title must match, how many pages)
SMITHSONIAN_SERIES: list[tuple[str, str, str, int]] = [
    ("chndm", 'scrapbook AND unit_code:"CHNDM"', r"Commemorative Scrapbook", 8),
]

# Pages rejected during visual review. Each entry can be a Commons file title (without "File:"),
# a Smithsonian image id (idsId, e.g. "CHSDM-97787_01-000001") or a source URL. Add and re-run.
EXCLUDE: set[str] = {
    "CHSDM-97787_01-000001",  # album cover, not a page
}


def _ids(c: ArchiveCandidate) -> set[str]:
    return {c.title, c.source_url, c.extra.get("ids_id", "")} - {""}


def pick(cands: list[ArchiveCandidate], n: int, exclude: set[str], already: set[str]) -> list[ArchiveCandidate]:
    """Pick ``n`` pages spread evenly across a series, skipping excluded pages.

    Pages already collected (their source URL is in ``already``) are always kept first.
    """
    cands = sorted(cands, key=lambda c: (_natural_key(c.title), c.source_url))
    usable = [c for c in cands if not (_ids(c) & exclude)]
    picked = [c for c in usable if c.source_url in already]
    for idx in spread_order(len(usable)):
        if len(picked) >= n:
            break
        c = usable[idx]
        if c not in picked:
            picked.append(c)
    return picked[:n]


def _natural_key(s: str):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def gather(plan_commons, plan_si, cache_dir: Path, only: set[str] | None) -> dict[str, list[ArchiveCandidate]]:
    out: dict[str, list[ArchiveCandidate]] = {}
    for sid, query, pattern, _n in plan_commons:
        if only and sid not in only:
            continue
        titles = [t for t in commons_search_titles(query) if re.search(pattern, t)]
        out[sid] = commons_candidates(titles, series=sid)
        print(f"[commons] {sid}: {len(titles)} matching titles, {len(out[sid])} verified PD/CC0 >= 1280px")
        time.sleep(0.5)
    for sid, query, pattern, _n in plan_si:
        if only and sid not in only:
            continue
        data = smithsonian_search(query, rows=100, cache_dir=cache_dir)
        cands = [
            c
            for c in smithsonian_candidates(data, series=sid)
            if re.search(pattern, c.title) and "CHP" not in c.extra.get("ids_id", "")
        ]
        out[sid] = cands
        print(f"[smithsonian] {sid}: {len(cands)} CC0 page images")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "real_archive")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", nargs="+", help="only these series ids")
    ap.add_argument("--exclude-file", type=Path, default=None, help="text file, one title/id/url per line, to skip")
    args = ap.parse_args(argv)

    out_dir: Path = args.out
    img_dir = out_dir / "images"
    manifest_path = out_dir / "manifest.csv"
    exclude = set(EXCLUDE)
    if args.exclude_file and args.exclude_file.exists():
        exclude |= {l.strip() for l in args.exclude_file.read_text().splitlines() if l.strip()}

    existing = {r["source_url"]: r for r in read_manifest(manifest_path)}
    already = {u for u, r in existing.items() if (ROOT / r["local_path"]).exists()}

    pools = gather(COMMONS_SERIES, SMITHSONIAN_SERIES, out_dir / "_cache", set(args.only) if args.only else None)
    wanted: list[ArchiveCandidate] = []
    for sid, _q, _p, n in COMMONS_SERIES:
        if sid in pools:
            wanted += pick(pools[sid], n, exclude, already)
    for sid, _q, _p, n in SMITHSONIAN_SERIES:
        if sid in pools:
            wanted += pick(pools[sid], n, exclude, already)

    print(f"\nSelected {len(wanted)} pages")
    for c in wanted:
        print(f"  {c.series:12s} {c.width}x{c.height} {c.license:14s} {c.title[:80]}")
    if args.dry_run:
        return 0

    rows: list[dict] = []
    counters: dict[str, int] = {}
    failures = 0
    for c in wanted:
        counters[c.series] = counters.get(c.series, 0) + 1
        prev = existing.get(c.source_url)
        page_id = prev["page_id"] if prev else f"{'si' if c.source.startswith('Smith') else 'cm'}-{c.series}-{counters[c.series]:02d}"
        local = img_dir / f"{page_id}.jpg"
        if not (local.exists() and prev):
            url = c.download_url if c.source.startswith("Smith") else commons_thumb_url(c)
            try:
                raw = fetch_image_bytes(url)
                w, h = save_resized_jpeg(raw, local)
            except Exception as e:  # keep going; report at the end
                failures += 1
                print(f"  FAILED {c.title[:70]}: {e}", file=sys.stderr)
                continue
            time.sleep(1.0)
            print(f"  saved {local.name} ({w}x{h})")
        else:
            from PIL import Image

            with Image.open(local) as im:
                w, h = im.size
        rows.append(
            {
                "page_id": page_id,
                "source": c.source,
                "origin": c.origin,
                "title": c.title,
                "date": c.date,
                "creator": c.creator,
                "license": c.license,
                "license_basis": c.license_basis,
                "source_url": c.source_url,
                "download_url": c.download_url,
                "local_path": str(local.relative_to(ROOT)),
                "width": w,
                "height": h,
                "sha1": sha1_of_file(local),
                "series": c.series,
                "notes": c.notes,
            }
        )
    write_manifest(rows, manifest_path)
    update_sources_md_archive_section(ROOT / "data" / "SOURCES.md", rows)
    print(f"\nWrote {len(rows)} pages -> {manifest_path}\nUpdated data/SOURCES.md")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
