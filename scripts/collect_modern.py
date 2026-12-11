#!/usr/bin/env python3
"""Collect modern, openly licensed photos of real scrapbook / journal / planner pages.

Source: the Openverse API (https://api.openverse.org/v1/images/), which indexes Flickr,
Wikimedia Commons and others with the exact license, creator and landing page for each item.
Only CC0, Public Domain Mark and CC BY (no NC, no ND, no SA) are accepted, re-verified per item
through the item's own API record (and cross-checked with the Commons API for Commons items).

The pages below were picked by eye from Openverse searches (queries listed in QUERIES) because a
keyword search alone returns lots of noise (stock icons, book covers, digital layouts). The
selection is a fixed list of Openverse ids, so the script is reproducible.

Outputs
-------
data/real_modern/images/<page_id>.jpg   pages, long side <= 1280 px (gitignored)
data/real_modern/manifest.csv           same columns as data/real_archive/manifest.csv
data/SOURCES.md                         "Modern pages" block (between MODERN markers)

Usage:  python scripts/collect_modern.py [--dry-run]
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from peel.download import MODERN_END, MODERN_START, write_manifest  # noqa: E402
from peel.openverse import collect_selection, update_marked_block  # noqa: E402

# Queries used to find candidates (Openverse, license=cc0,pdm,by, mature=false).
QUERIES = [
    "scrapbook page", "scrapbooking layout", "bullet journal", "junk journal", "travel journal page",
    "art journal page", "planner stickers", "washi tape journal", "journal spread", "smash book",
    "polaroid scrapbook", "bujo", "traveler's notebook", "happy planner", "erin condren planner",
]

# (series, Openverse id)  # label from review: title / creator / license
SELECTION: list[tuple[str, str]] = [
    ("scrapbook-layout", "682c4d50-4ec0-48c8-a8ed-d4c4bd3ebd75"),  # A4: 'Scrapbook Pages' / 'DNAMichaud' / by
    ("scrapbook-layout", "07127198-e3fb-470f-b512-b85c14087448"),  # A8: 'Scrapbook Pages' / 'DNAMichaud' / by
    ("scrapbook-layout", "8651efd4-5ad0-42ea-b4b9-2abca3f50fcc"),  # A13: 'Scrapbook Pages' / 'DNAMichaud' / by
    ("scrapbook-layout", "7516e9cd-1036-4a9f-8624-33964a721bda"),  # A20: 'Rhode Island Scrapbook Page' / 'happyskrappy' / by
    ("scrapbook-layout", "308d235e-0b3e-40e0-8a48-8a22ab2684bd"),  # A21: 'Hawaii Scrapbook Page 2' / 'happyskrappy' / by
    ("scrapbook-layout", "0bbbe04d-b187-42af-813d-4df5fdd8c395"),  # A22: 'My first scrapbook page' / 'WordRidden' / by
    ("scrapbook-layout", "e4967f41-7c44-400e-90ec-a9efb73d311d"),  # B273: '2011 Cruise opener page' / 'happyskrappy' / by
    ("scrapbook-layout", "ac98ed05-c122-4709-a12e-5aaf661f9f14"),  # B272: '2009 Hawaii opener page' / 'happyskrappy' / by
    ("scrapbook-layout", "14eeb617-e96e-499d-9306-04ec1fa955be"),  # B276: "Cousin's Wedding Scrapbook" / 'E Vön Zita' / by
    ("scrapbook-layout", "4506b2f8-12cd-42e2-a8be-2fb14d4d6f33"),  # A277: 'Moustaches are epic.' / 'shimelle' / by
    ("scrapbook-layout", "7cf8592f-6512-4d78-b381-88260da88d1e"),  # A278: 'the summer my life became an episode of glee' / 'shimelle' / by
    ("scrapbook-layout", "44c150e2-7d6f-403a-9c82-5089e6423fad"),  # B35: '25 Years of Happiness' / 'cardinalskate' / by
    ("scrapbook-layout", "3e034c34-7681-4c63-af81-c5dd2276b4d9"),  # B32: 'Gone to the Dogs' / 'SoccerWidow1' / by
    ("polaroids-photos", "bb3f34ce-94b2-4cfe-98aa-77a6a52e7598"),  # A272: '3.7' / 'vivianjoskowicz' / by
    ("polaroids-photos", "c870ecd5-56d6-47cc-92c7-6deac01055f1"),  # A270: 'Portraits Polaroids des participants récoltés tout' / 'Sylvia Fredriksson' / by
    ("polaroids-photos", "7cae19c3-8b47-4ac2-a436-c74d54a7c973"),  # A281: 'You’re The One That I Want' / 'sjpowermac' / cc0
    ("polaroids-photos", "295e0603-5d37-4f1a-aaba-8f0bc314652c"),  # A316: 'Travel Diary Moleskine' / 'MyLifeStory' / by
    ("bullet-journal", "383c98e9-f459-4d9a-8a42-33c61a45169c"),  # A60: 'Bullet Journal - Daily Log' / 'y0mbo' / by
    ("bullet-journal", "c2ecbd98-a098-40e6-a335-8fc972d73672"),  # A63: 'Bullet Journal' / 'Stephen Oldham' / by
    ("bullet-journal", "98ba8ab5-2ef2-42e8-8740-328e187cd0c5"),  # A69: 'Day 4 #planwithmechallenge - Today. Daily logs are' / 'jacquib19' / by
    ("bullet-journal", "cce6672d-6a4f-49e3-9bc8-11463eec16f1"),  # A70: 'Bullet Journal experiments' / 'twelvety' / by
    ("bullet-journal", "29f5d3f3-1ed1-4c07-9cec-28b3744e711d"),  # A75: "Because I'm a glutton for punishment, and I want t" / 'jacquib19' / by
    ("bullet-journal", "54840684-2d4b-4b81-8fa2-3ed7f4417baf"),  # B1: 'Mein #planwithmedecember tracker #bulletjournaling' / 'distelfliege' / by
    ("bullet-journal", "bc626916-eb8e-4830-a4db-1763cf45d59d"),  # B2: 'bujo achievements' / 'distelfliege' / by
    ("bullet-journal", "7c463ed8-db9c-4bcb-80b9-d2dbcebf90ed"),  # B18: 'planwithmechallenge 4' / 'distelfliege' / by
    ("bullet-journal", "3179ae4b-f1dc-415f-91f9-453a34b5a445"),  # B24: 'gratitude log december' / 'distelfliege' / by
    ("bullet-journal", "8aec5bf7-3fac-43e8-9741-718e617bc32f"),  # B6: '#inktober #inktober2017 nachgeholt v gestern: es i' / 'distelfliege' / by
    ("bullet-journal", "680b4a31-4b9e-44dd-a0ce-cf2c3c7262d9"),  # B63: 'Midori thin paper front' / 'redspotted' / by
    ("art-junk-journal", "844ac74e-912e-4f64-8a20-a9a132d86fa4"),  # A92: 'Junk Journal from okellyhh' / 'craft-martingale' / by
    ("art-junk-journal", "39cf05fb-b687-4f69-ba7e-605e57ea4022"),  # A102: 'Junk Journal pages' / 'snowqueen1426' / by
    ("art-junk-journal", "eb829e7d-17ba-4a7a-8122-6a718bd78011"),  # A161: 'my aim for this year art journaling page' / 'Rita H Cobbs' / by
    ("art-junk-journal", "4bed211e-6079-410a-82b8-9bd89bcc7099"),  # A165: 'how do I see myself now art journaling page' / 'Rita H Cobbs' / by
    ("art-junk-journal", "8bf1c8a7-f960-4e03-b855-b45814dfe349"),  # A166: 'the 1st things I think of each morning art journal' / 'Rita H Cobbs' / by
    ("art-junk-journal", "d07bc49f-ea25-443c-8c0f-e5035b6692d9"),  # A196: 'Art journal spread' / 'anotherdaysjourney' / by
    ("art-junk-journal", "81598e08-910f-493b-9c26-0d2ab6c06c26"),  # B184: 'Art Journaling by Rita Hutcheson-Cobbs' / 'Rita H Cobbs' / by
    ("art-junk-journal", "65cffe95-9614-4d8e-8e69-f4bffb54c4c1"),  # B185: 'Art Journaling: remember' / 'Rita H Cobbs' / by
    ("art-junk-journal", "b6f32e5e-2b83-4b2a-a76b-ab46e929fe12"),  # B98: 'Inside Ediciones Vigia book' / 'runneralan2004' / by
    ("planner", "30355f58-e6c4-4ea3-a2a9-ca19fa7a61f9"),  # A173: 'Free School-Themed Planner Stickers' / 'pure.sugar' / by
    ("planner", "78bd4146-41ec-4dce-ac59-4fc5ee03f552"),  # B140: 'My Erin Condren Planner - March 2014' / 'pure.sugar' / by
    ("planner", "68ff24f3-ba60-441a-ab8b-b455190a895b"),  # B138: 'my erin condren planner' / 'pure.sugar' / by
]

MIN_LONG_SIDE = 900  # most Flickr "large" files are 1024 px; nothing smaller than 900 is kept


def render_section(rows: list[dict]) -> str:
    by_lic = Counter(r["license"] for r in rows)
    by_series = Counter(r["series"] for r in rows)
    lines = [
        MODERN_START,
        "## Modern pages (`data/real_modern/`)",
        "",
        "Photos of real, modern scrapbook / bullet-journal / junk-journal / planner pages from the "
        "[Openverse](https://openverse.org) index, collected by `scripts/collect_modern.py`. Only CC0, "
        "Public Domain Mark and CC BY items were kept (no NC / ND / SA); the license of every item was "
        "re-read from its own Openverse API record. **CC BY requires attribution**: creator, title and link "
        "are below and in `data/real_modern/manifest.csv`. Images are not committed (re-download with the "
        "script); the license for Flickr items is the one Openverse reports from Flickr, so click the link to re-check.",
        "",
        "Licenses: " + ", ".join(f"{k}: {v}" for k, v in sorted(by_lic.items())) + ".  ",
        "Series: " + ", ".join(f"{k}: {v}" for k, v in sorted(by_series.items())) + ".",
        "",
        "| Page | Title | Creator | License | Link |",
        "| --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        title = r["title"].replace("|", "/")[:70]
        creator = (r["creator"] or "unknown").replace("|", "/")
        lines.append(f"| `{r['page_id']}` | {title} | {creator} | {r['license']} | [{r['origin']}]({r['source_url']}) |")
    lines.append(MODERN_END)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "real_modern")
    ap.add_argument("--dry-run", action="store_true", help="verify licenses only; download nothing")
    args = ap.parse_args(argv)

    rows = collect_selection(
        SELECTION, args.out / "images", ROOT, prefix="om", long_side=1280, min_long_side=MIN_LONG_SIDE,
        dry_run=args.dry_run,
    )
    if args.dry_run:
        return 0
    write_manifest(rows, args.out / "manifest.csv")
    update_marked_block(ROOT / "data" / "SOURCES.md", MODERN_START, MODERN_END, render_section(rows))
    print(f"\nWrote {len(rows)} pages -> {args.out / 'manifest.csv'}\nUpdated data/SOURCES.md")
    return 0 if len(rows) >= len(SELECTION) - 4 else 1


if __name__ == "__main__":
    raise SystemExit(main())
