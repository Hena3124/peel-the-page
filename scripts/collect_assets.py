#!/usr/bin/env python3
"""Fill small gaps in the synthetic asset pools (data/raw/assets/) with openly licensed images.

`scripts/download_data.py` provides doodles (Quick, Draw!, CC BY 4.0). The other classes and the
page backgrounds had no open pool, so this script adds a *small* hand-picked pool for each from
the Openverse API (CC0 / Public Domain Mark / CC BY only, license re-read per item; Wikimedia
items are cross-checked with the Commons API):

  background        paper textures, kraft, lined and graph paper
  washi_tape        photos of washi tape rolls and strips (texture / crop sources)
  sticker           clip-art stickers, background removed -> PNG with alpha
  printed_ephemera  ticket stubs, postcards, labels, stamps
  photo             public-domain snapshots, portraits and landscapes to paste in as "photos"
  handwriting       historical letters and modern handwriting samples (crop sources)

Nothing here is a trained or finished asset: crops, colour work and compositing are what your
`synth.py` will do. Outputs: data/raw/assets/<pool>/*.jpg|png, data/raw/assets_manifest.csv and an
"Asset pools" block in data/SOURCES.md.

Usage:  python scripts/collect_assets.py [--dry-run]
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from peel.download import ASSETS_END, ASSETS_START, write_manifest  # noqa: E402
from peel.openverse import collect_selection, update_marked_block  # noqa: E402

POOL_LONG_SIDE = {"sticker": 768}  # everything else 1024
CUTOUT_POOLS = frozenset({"sticker"})
MIN_PER_POOL = 8

# (pool, Openverse id)  # index in the review sheet: title / provider / license
SELECTION: list[tuple[str, str]] = [
    ("background", "8aadb9f3-77ab-42c5-8b78-3d5c07ca3604"),  # 4: 'old paper texture' / flickr / pdm
    ("background", "001abdd8-4f17-4e5b-b915-90b3e8159f9e"),  # 5: 'Paper texture, beige background, simple' / rawpixel / cc0
    ("background", "044f5160-473a-4d5d-84c4-ca2bbbfc6d3e"),  # 7: 'Free old paper texture image' / rawpixel / cc0
    ("background", "6449c0d3-2ce9-4205-b00b-76769f94b5cc"),  # 9: 'Free crumpled paper texture background' / rawpixel / cc0
    ("background", "83c69c94-490a-476f-b58e-22d183384082"),  # 13: 'Whitw wrinkled paper texture' / rawpixel / cc0
    ("background", "83cea7b9-27fe-421a-aa66-ee934da58ba2"),  # 16: 'Paper texture background, old yellow' / rawpixel / cc0
    ("background", "e5feb487-0bd3-4bb4-8dab-e9da838f5697"),  # 19: 'Paper textured background' / rawpixel / cc0
    ("background", "23309555-72b5-4394-9b2f-f79fa20f4fb1"),  # 20: 'Old paper texture mobile wallpaper' / rawpixel / cc0
    ("background", "49d75b7a-21cf-4ba0-aaa0-2bb4ece57332"),  # 22: 'Old paper texture background, simple' / rawpixel / cc0
    ("background", "835dec6d-da57-4e78-8238-687ddcacb873"),  # 27: 'Old paper texture background, simple' / rawpixel / cc0
    ("background", "9ec62234-54c3-46b1-979c-ca975cfdacd7"),  # 31: 'Old paper texture computer wallpaper' / rawpixel / cc0
    ("background", "1ca4300a-6cf3-4dfa-8f71-fd5db36d7100"),  # 41: 'Yellow Paper' / stocksnap / cc0
    ("washi_tape", "8d67bcdc-6c5f-43f3-9133-da5ca7dd9659"),  # 1: '2 pm - organizing some washi tape. #10on10' / flickr / by
    ("washi_tape", "0fdf406b-3341-48f4-b3f7-e2fc79ee619d"),  # 6: 'Ritmo Washi Tape' / flickr / pdm
    ("washi_tape", "40f2ebf9-59d5-45fd-930a-40f07223364a"),  # 8: 'washi tape cebu 3' / flickr / by
    ("washi_tape", "af70be10-b24c-4a58-a161-0c05737cc604"),  # 9: 'Having fun with the washi tape I received in ' / flickr / by
    ("washi_tape", "6d3cd921-c5bb-4efb-834b-344e4e994440"),  # 13: 'washi tape feathers' / flickr / by
    ("washi_tape", "216bf851-ec9d-4e11-9b2f-89b4c6894909"),  # 14: 'washi tape cebu 1' / flickr / by
    ("washi_tape", "2312c1c4-491a-4678-b251-2f946d1ea32f"),  # 17: 'Yay for pretty washi tape! {and #epiphaniebag' / flickr / by
    ("washi_tape", "0f8e55ef-9a87-4053-9c0c-24b26ed0a3e9"),  # 27: 'MOXIX 48 Rolls Washi Tape Set,Foil Gold Skinn' / flickr / cc0
    ("washi_tape", "6eb73d4e-59cb-4c87-a730-3c956f1a1b25"),  # 44: 'A Messy Pile of Washi Tape' / flickr / by
    ("washi_tape", "bac071a9-6a05-4f62-8bf2-d8fadde7e60e"),  # 46: 'A Pile of Washi Tape' / flickr / by
    ("washi_tape", "868419ef-d7d7-4bfc-b3bd-9bb8fe85a323"),  # 47: 'Six Stacks of Washi Tape' / flickr / by
    ("washi_tape", "25309b64-95fd-472f-958c-3fe5a39aa679"),  # 50: 'Colorful rolls scotch tape, scissors' / rawpixel / cc0
    ("sticker", "63d5d51b-f377-4733-8270-c25805fb1245"),  # 25: 'Red lips clipart, illustration vector' / rawpixel / cc0
    ("sticker", "f1422a00-a15b-45bc-8feb-e97db4a873a8"),  # 26: 'Black cat clipart, animal illustration' / rawpixel / cc0
    ("sticker", "602cddfa-ff77-422a-9997-aedb921020c4"),  # 27: 'Chili pepper sticker, vegetable illustration' / rawpixel / cc0
    ("sticker", "8973ba5f-9282-4bf6-9b0b-2238c606e4e2"),  # 29: 'Colorful eagle sticker, animal illustration' / rawpixel / cc0
    ("sticker", "45157ca4-547d-437b-abe3-4212ef14c834"),  # 31: 'Sleeping fox sticker, animal cartoon' / rawpixel / cc0
    ("sticker", "11843bce-c52e-442f-b594-79a1b4ddf8f4"),  # 32: 'Volcanic mountain sticker, Japanese illustrat' / rawpixel / cc0
    ("sticker", "e3e43907-810d-41e6-a892-e50e01dacbfc"),  # 33: 'Film camera clipart, object illustration' / rawpixel / cc0
    ("sticker", "101272ce-828e-4bab-9dcc-d47857a3917f"),  # 34: 'Cute skull collage element, cute' / rawpixel / cc0
    ("sticker", "bb43fd07-29a2-4253-a124-5bd7802cb8de"),  # 36: 'Blue sparrow bird clipart, vintage' / rawpixel / cc0
    ("sticker", "82c218f4-5eba-49b4-a796-e037d76e8017"),  # 38: 'Seafood pizza clipart, food illustration' / rawpixel / cc0
    ("sticker", "125351f6-0376-460a-928a-d4ba5ec944e7"),  # 39: 'Rainbow sticker, cartoon illustration vector' / rawpixel / cc0
    ("sticker", "f83100eb-38cb-4961-86d8-8bc9f75498a3"),  # 40: 'Bulldog png sticker, cute animal' / rawpixel / cc0
    ("sticker", "6479e99b-5f9c-40c8-8ba9-eef6b7abb17e"),  # 42: 'Star collage element, cute illustration' / rawpixel / cc0
    ("sticker", "ee685992-a9d8-4e06-9c5f-e4d0b804f530"),  # 43: 'Purple giraffe sticker, animal illustration' / rawpixel / cc0
    ("sticker", "60a234e8-4e30-4f98-b52a-87dbac01a5d2"),  # 47: 'Reindeer sticker, cartoon animal illustration' / rawpixel / cc0
    ("sticker", "bd4f1ec0-ebdc-4ec3-9187-b849822a2029"),  # 48: 'Stegosaurus dinosaur collage element, cute' / rawpixel / cc0
    ("sticker", "f931b7b6-b75b-4abe-9ba4-d426556bf32a"),  # 49: 'Panda sticker, cartoon animal illustration' / rawpixel / cc0
    ("sticker", "b212d707-4524-48ed-b2b0-882e77194ab3"),  # 51: 'Cute elephant collage element, cute' / rawpixel / cc0
    ("sticker", "4a396ead-cb41-4d6d-bdd4-48e5ecc0e53e"),  # 54: 'Strawberry fruit png sticker illustration' / rawpixel / cc0
    ("sticker", "45c322d1-0497-40c5-b846-69be99969850"),  # 55: 'Chocolate cupcake clipart, cute dessert' / rawpixel / cc0
    ("sticker", "58d67b6d-af26-4817-ac35-1cdc4f3d966d"),  # 58: 'Panda clipart, animal illustration vector' / rawpixel / cc0
    ("sticker", "a5b6758c-f946-4abb-a351-4a514ac108ec"),  # 59: 'Kiss emoji png sticker, social' / rawpixel / cc0
    ("sticker", "f937e266-ec5c-4756-8129-4230e968bc5e"),  # 60: 'Devil emoji png sticker, transparent' / rawpixel / cc0
    ("printed_ephemera", "19f897b0-e1a7-4f3f-93b6-8668ef69dd19"),  # 0: 'Dead Kennedys ticket stub' / flickr / pdm
    ("printed_ephemera", "c76c7b93-494a-4d37-ba1e-b6597dc37f35"),  # 12: 'Lake Shore & Michigan Southern Special Round ' / flickr / pdm
    ("printed_ephemera", "b5ffaefc-a3c2-48b3-90d1-59a80bbfeeb0"),  # 17: "Ticket Stub - 'The Big Show', Melbourne, 19 M" / museumsvictoria / pdm
    ("printed_ephemera", "42661fc5-1bd7-4d7b-9223-f88f1c1e441e"),  # 18: "Ticket Stub - 'Hiawatha', Melbourne, 4 Nov 19" / museumsvictoria / pdm
    ("printed_ephemera", "2666d8c4-c7b4-4465-b775-497de99b0319"),  # 20: 'BCER Streetcar Ticket' / flickr / pdm
    ("printed_ephemera", "0f6581e5-f4fd-4dae-8e4d-172c2f6b7e73"),  # 22: 'Just Resting in the Shade at Chautauqua, Ohio' / flickr / pdm
    ("printed_ephemera", "c725df74-145a-4da6-9e05-ee08de2e6a74"),  # 29: 'Kiev 4 - Students in Queue for Monthly Season' / flickr / cc0
    ("printed_ephemera", "6d73dc54-ad9c-45cc-9b61-680e77e84a6a"),  # 33: 'Advertising for the Boomerang Caravan Park in' / flickr / pdm
    ("printed_ephemera", "f92d0ec7-d24b-4181-8ff0-282fe39f14de"),  # 35: 'Vintage Tasmanian Government Tourist and Immi' / flickr / pdm
    ("printed_ephemera", "f33303da-78ca-495c-8433-37f1eee2b791"),  # 38: 'Land of Oz NC' / flickr / pdm
    ("printed_ephemera", "fc7fb539-8c39-4509-9071-399a127bc197"),  # 39: 's-l1600 (3)' / flickr / pdm
    ("printed_ephemera", "03701800-52a9-48ba-a06e-93b6685510c8"),  # 43: 'Vintage Postcard' / flickr / pdm
    ("printed_ephemera", "3012d396-37c3-4580-83fd-beec2bc58163"),  # 44: 'Vintage postcard from Brisbane, Australia' / flickr / pdm
    ("printed_ephemera", "047ded57-cb23-4c4f-bca5-7fb3635a25eb"),  # 60: 'Nairn Transport Co. luggage label.' / flickr / pdm
    ("printed_ephemera", "857ce27d-b004-4cde-951e-6168b1b12092"),  # 80: '0aabf88daad68b3d31d17efc0dd45222--vintage-pri' / flickr / pdm
    ("printed_ephemera", "59600c13-7400-4e07-a879-8974f535ee6c"),  # 81: 'ef570b5d9d2bea316fdc8e3d65b4ed13--vintage-pac' / flickr / pdm
    ("printed_ephemera", "22505d24-3f03-47ce-9c78-9dd8a09c4a95"),  # 82: '59c5bfb93b7e44cd58431a26f55df2e3--calling-car' / flickr / pdm
    ("printed_ephemera", "35d8310d-e166-4aae-bd5a-b6b760f5e82b"),  # 84: 'dc89720e3a2c2fdb2ae3b8335b45fb54--collector-c' / flickr / pdm
    ("printed_ephemera", "a27e3a8c-2c52-44cb-8130-acb9a522f9d1"),  # 87: '5783d2f1f7e250707efa30d094440584--vintage-lab' / flickr / pdm
    ("printed_ephemera", "0ea5b289-3035-4131-b8fe-2ec6305442a2"),  # 88: '0faf44b5373e34b891db84867d700252--vintage-pac' / flickr / pdm
    ("printed_ephemera", "590b6f47-107c-4780-99c7-754fa7d0fb68"),  # 104: 'Postage Stamp -- 1920' / flickr / cc0
    ("printed_ephemera", "02f2b3d7-d657-44b8-babc-f1e1d27128c6"),  # 116: 'Postage stamp' / flickr / pdm
    ("printed_ephemera", "53f3f387-ebfa-4c90-a429-35915d17ff87"),  # 118: 'Puffins Postage Stamp -- 1978' / flickr / cc0
    ("printed_ephemera", "6df1b006-803e-4d55-8a84-dad51e0bdec1"),  # 119: 'Commemorative Postage Stamp' / flickr / pdm
    ("photo", "a8d4f159-f042-48c6-a0a7-7177a2cf2b45"),  # 2: 'Group Of Kids' / flickr / pdm
    ("photo", "912a018b-d765-48ce-9dcc-f73e9fad1b98"),  # 3: 'Vintage Furries' / flickr / pdm
    ("photo", "96430032-5dba-437e-b873-3a0456a09a07"),  # 4: 'The Monsters Are Due On Maple Street' / flickr / pdm
    ("photo", "25322f78-f571-4449-874a-9f8a51a640df"),  # 5: 'Wild And Crazy Guys' / flickr / pdm
    ("photo", "996b4398-70e8-4b8d-a306-dbe4c91f3e16"),  # 6: 'Florida Man' / flickr / pdm
    ("photo", "90b8b99f-9eb8-4711-b458-a40211e23fe5"),  # 8: 'Good Old Boys' / flickr / pdm
    ("photo", "0cdb94e3-6ba0-4aae-a136-7506db007bb2"),  # 9: 'Easter Sunday' / flickr / pdm
    ("photo", "c228885c-3582-47b0-a9f1-b4e951457988"),  # 10: 'And I Want a New Bike And A Sled And...' / flickr / pdm
    ("photo", "f2e98571-7c75-4285-994d-f438ad0d3228"),  # 11: 'Dr. Suhr, Murray Hill, 1936' / flickr / pdm
    ("photo", "3ce23a54-6886-4729-8bcc-6dafcf6b46b9"),  # 12: 'He Was Big For His Age' / flickr / pdm
    ("photo", "dc3b51e2-64ae-4cfe-91da-941d4272fac8"),  # 13: 'Snapshot; Paris (1911) Alfred Stieglitz' / rawpixel / cc0
    ("photo", "760e73fe-79dd-474b-8ceb-0824331278f6"),  # 15: 'Serene vintage landscape photograph' / rawpixel / cc0
    ("photo", "59781580-7b0e-457c-8e77-bbdda8194c4a"),  # 16: 'Historic bridge landscape photograph' / rawpixel / cc0
    ("photo", "d58d5dc2-48bb-4cd8-8a9e-c74d04f51e90"),  # 18: 'Historic castle landscape photograph' / rawpixel / cc0
    ("photo", "04c984b0-f937-4c74-a079-e64e30e5c0f0"),  # 21: 'Historic spa town landscape photograph' / rawpixel / cc0
    ("photo", "060b497b-7cd3-4d60-b6c0-15e283fbab0d"),  # 22: 'Historic sepia landscape photograph' / rawpixel / cc0
    ("photo", "db4ce429-2a3a-47fa-addf-c20217086a44"),  # 29: 'High-angle landscape photograph showcasing Ma' / wordpress / cc0
    ("photo", "41dc9ca5-3883-4509-b00e-1c9d7affa3a9"),  # 35: 'Beach Photographer -- about 1912' / flickr / cc0
    ("photo", "2345403b-9b26-40d9-a74c-9a2d3ed6cb7e"),  # 39: 'Fletcher Beach. Photograph by Bassano' / rawpixel / cc0
    ("photo", "972f7835-153f-4233-9698-c3977e95ac81"),  # 41: 'Fletcher Beach. Photograph Martin &' / rawpixel / cc0
    ("photo", "d0199430-42f9-477c-ac3c-f47d3b3985c8"),  # 43: 'Standing on the beach photographing along the' / wordpress / cc0
    ("photo", "af3fccae-626e-4ad4-bf0e-00af2a22a9c7"),  # 51: 'Acitrezza Faraglioni Moon Rise Sicilia Italy ' / flickr / cc0
    ("handwriting", "b8c1993c-5c85-42ab-8fc7-f726f60dfb7b"),  # 1: 'Handwritten letter from Thomas Jefferson, 180' / flickr / pdm
    ("handwriting", "98d4ad82-08a5-477e-8a56-aaa8ba58fe8e"),  # 3: 'Handwritten letter to Miss Gilder, 1885 Septe' / flickr / pdm
    ("handwriting", "697a1fae-1c27-46a1-a577-35bd554afbb1"),  # 5: 'Handwritten letter to Etta Russell, 1906 Octo' / flickr / pdm
    ("handwriting", "915967ea-a594-426e-92a3-98f0f55db640"),  # 7: 'Handwritten letter to Etta Russell, 1906 Nove' / flickr / pdm
    ("handwriting", "e9e96487-d1cc-4553-8f24-d2561b116224"),  # 9: 'Handwritten letter from Henry Wadsworth Longf' / flickr / pdm
    ("handwriting", "96d1267a-225d-4c13-ad82-2b223ef00155"),  # 11: 'Handwritten letter to Etta Russell, 1897 Augu' / flickr / pdm
    ("handwriting", "e454f927-c60a-4528-9eb0-c24356650b23"),  # 13: 'Handwritten letter from Oliver Wendell Holmes' / flickr / pdm
    ("handwriting", "d62110bb-4214-4a17-a478-a6c2e25dd2c1"),  # 14: 'Handwritten letter from Sarah Hammond Palfrey' / flickr / pdm
    ("handwriting", "7de64ac5-6697-43b4-8f0f-adc770c4cd4f"),  # 16: 'Handwritten letter from Sarah Hammond Palfrey' / flickr / pdm
    ("handwriting", "5aac5ee5-49ff-4239-9e34-92dd9295dbbb"),  # 19: 'Handwritten letter from Alexander McKenzie, 1' / flickr / pdm
    ("handwriting", "09b3ba61-dec4-4994-9a8a-4462f4abc859"),  # 23: 'Writing samples' / flickr / by
    ("handwriting", "5cd647c6-813e-498e-b38d-0feef8759559"),  # 26: 'Italigraph Style Page 1' / flickr / by
    ("handwriting", "ad7aaf37-2d59-44af-8bd0-7969699c794e"),  # 29: 'Italigraph Style Page 2' / flickr / by
    ("handwriting", "891c99d7-742c-4397-8901-ef9cea4f1ccf"),  # 36: 'Small Habana writing sample' / flickr / by
    ("handwriting", "0326488e-98a2-48a5-8f9e-cff3bff48374"),  # 47: "Cryptic words meander. One day you'll learn t" / flickr / by
    ("handwriting", "a5cc376b-dbfc-42f0-9dc1-00c5314f6bcb"),  # 49: 'Correspondence' / flickr / by
    ("handwriting", "3ba1a5d7-2892-4493-9b97-c9b02481682b"),  # 55: "Paul Sarcia's Handwriting (cursive)" / flickr / by
    ("sticker", "ea010893-30c9-4ca5-8571-578fb092124a"),  # 44: 'Knife collage element, cute illustration' / rawpixel / cc0
    ("sticker", "6ff4ac1b-fbab-4cc8-b11e-d315e9fc15be"),  # 45: 'Reserved sign collage element, cute' / rawpixel / cc0
    ("sticker", "24bd552b-f64b-40d1-8e10-1915bdccf109"),  # 46: 'Blue car collage element, cute' / rawpixel / cc0
    ("sticker", "39fda1f5-87e3-4ab1-8774-0daee44a0917"),  # 50: 'Sushi collage element, cute illustration' / rawpixel / cc0
    ("sticker", "7522a51b-c33e-45a6-af99-2440a510b470"),  # 52: 'Fork collage element, cute illustration' / rawpixel / cc0
    ("sticker", "795d69ab-1dd4-4c46-ac32-8afd3fe87bfe"),  # 53: 'Tomatoes collage element, cute illustration' / rawpixel / cc0
    ("sticker", "16262c76-01b7-4181-8fe7-98279112d5cf"),  # 56: 'Giraffe animal png sticker illustration' / rawpixel / cc0
    ("sticker", "be228d5e-801e-42ee-8805-f999aa7b807b"),  # 57: 'Collie dog drawing png, animal' / rawpixel / cc0
]


def render_section(rows: list[dict]) -> str:
    by_pool = Counter(r["series"] for r in rows)
    by_lic = Counter(r["license"] for r in rows)
    lines = [
        ASSETS_START,
        "## Asset pools (`data/raw/assets/`)",
        "",
        "Small open pools for the synthetic page generator, added by `scripts/collect_assets.py` from the "
        "[Openverse](https://openverse.org) API. Only CC0, Public Domain Mark and CC BY items; the license of each "
        "item was re-read from its Openverse record (Wikimedia items also cross-checked with the Commons API). "
        "**CC BY items need attribution** if you publish generated pages. Stickers were cut out from flat "
        "backgrounds automatically (PNG with alpha). Files are not committed; the record is "
        "`data/raw/assets_manifest.csv`.",
        "",
        "Pools: " + ", ".join(f"{k}: {v}" for k, v in sorted(by_pool.items())) + ".  ",
        "Licenses: " + ", ".join(f"{k}: {v}" for k, v in sorted(by_lic.items())) + ".",
        "",
        "| Asset | Pool | Title | Creator | License | Link |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        title = r["title"].replace("|", "/")[:60]
        creator = (r["creator"] or "unknown").replace("|", "/")[:40]
        lines.append(f"| `{r['page_id']}` | {r['series']} | {title} | {creator} | {r['license']} | [{r['origin']}]({r['source_url']}) |")
    lines.append(ASSETS_END)
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "raw" / "assets")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    rows: list[dict] = []
    for pool in dict.fromkeys(p for p, _ in SELECTION):
        sel = [(p, i) for p, i in SELECTION if p == pool]
        print(f"[{pool}] {len(sel)} candidates")
        rows += collect_selection(
            sel, args.out / pool, ROOT, prefix="as", long_side=POOL_LONG_SIDE.get(pool, 1024),
            cutout_series=CUTOUT_POOLS if pool in CUTOUT_POOLS else frozenset(), dry_run=args.dry_run,
        )
    if args.dry_run:
        return 0
    write_manifest(rows, ROOT / "data" / "raw" / "assets_manifest.csv")
    update_marked_block(ROOT / "data" / "SOURCES.md", ASSETS_START, ASSETS_END, render_section(rows))
    counts = Counter(r["series"] for r in rows)
    print("\nPool sizes:", dict(counts))
    print(f"Wrote {len(rows)} assets -> data/raw/assets_manifest.csv; updated data/SOURCES.md")
    return 0 if all(counts.get(p, 0) >= MIN_PER_POOL for p in dict.fromkeys(p for p, _ in SELECTION)) else 1


if __name__ == "__main__":
    raise SystemExit(main())
