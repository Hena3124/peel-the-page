"""License-checked downloads of public source data (implemented).

Two kinds of source data feed the *synthetic* page generator that you will write
in ``synth.py``:

1. **Quick, Draw!** simplified doodles (CC BY 4.0) for hand-drawn doodles.
2. **Wikimedia Commons scrapbook pages** (public domain) as real examples of how
   pieces sit on a page, and as sample images for the demo.

Before any Commons file is saved, this module asks the Commons API for that
file's license metadata and refuses to download it unless it is public domain or
CC0. Every downloaded file is recorded, with its license, in ``data/SOURCES.md``.

Archive pages (``scripts/collect_archive.py``) use the second half of this module:
real photos/scans of physical scrapbook and album pages from Wikimedia Commons
(including DPLA hub uploads) and Smithsonian Open Access. A page is only kept if
its license is verified *per file* from the source's API as public domain or CC0.
Library of Congress items are deliberately not accepted automatically: the LoC API
says "No known restrictions on publication", which is a rights statement and not a
public-domain / CC0 declaration.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

USER_AGENT = "PeelThePage/0.1 (portfolio project; https://github.com/Hena3124)"

QUICKDRAW_BASE = "https://storage.googleapis.com/quickdraw_dataset/full/simplified/"
QUICKDRAW_LICENSE = "CC BY 4.0"
QUICKDRAW_LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
QUICKDRAW_SOURCE = "https://github.com/googlecreativelab/quickdraw-dataset"

# Doodle-like categories that show up in journals and scrapbooks.
DEFAULT_QUICKDRAW_CATEGORIES = [
    "flower", "star", "butterfly", "cloud", "sun", "moon", "rainbow", "smiley face", "envelope",
    "birthday cake", "leaf", "ice cream", "umbrella", "camera", "airplane", "key", "lightning",
    "crown", "hot air balloon", "bird", "cat", "fish", "palm tree", "strawberry", "bicycle",
    "lollipop", "book", "pencil", "mushroom", "snowflake", "diamond",
]  # note: Quick, Draw! has no "heart" or "kite" category (404)

# Public-domain scrapbook samples found during the project research
# (local copies in /workspace/proj-ideas/scrap1.jpg and scrap2.jpg were matched
# to these Commons files by image comparison).
DEFAULT_COMMONS_TITLES = [
    "File:Brandenburger family World's Fair scrapbook, page 16, 1904 - DPLA - da0ea953dcc1435c6f4708d0e2f9b134 (page 1).jpg",
    "File:Scrapbook old Womens Museum.jpg",
]

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
ACCEPTED_LICENSE_PREFIXES = ("public domain", "cc0", "pd")


@dataclass
class DownloadRecord:
    kind: str  # "quickdraw" | "commons"
    name: str
    local_path: str
    source_url: str
    license: str
    license_url: str = ""
    credit: str = ""
    sha1: str = ""
    notes: str = ""
    extra: dict = field(default_factory=dict)


# --------------------------------------------------------------------------- #
# HTTP helpers
# --------------------------------------------------------------------------- #


def _open(url: str, timeout: int = 60, retries: int = 3):
    last: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            return urllib.request.urlopen(req, timeout=timeout)
        except (urllib.error.URLError, TimeoutError) as e:  # pragma: no cover - network
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last}")


def sha1_of_file(path: Path) -> str:
    h = hashlib.sha1()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# --------------------------------------------------------------------------- #
# Quick, Draw!
# --------------------------------------------------------------------------- #


def quickdraw_url(category: str) -> str:
    return QUICKDRAW_BASE + urllib.parse.quote(category) + ".ndjson"


def download_quickdraw_category(category: str, out_dir: Path, max_drawings: int = 200) -> DownloadRecord:
    """Stream the first ``max_drawings`` lines of a category's simplified .ndjson.

    The full files are hundreds of MB, so we stop reading once we have enough
    lines instead of downloading everything.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    safe = category.replace(" ", "_")
    out_path = out_dir / f"{safe}.ndjson"
    url = quickdraw_url(category)
    n = 0
    with _open(url) as resp, out_path.open("w") as out:
        for raw in resp:
            line = raw.decode("utf-8").strip()
            if not line:
                continue
            json.loads(line)  # validate
            out.write(line + "\n")
            n += 1
            if n >= max_drawings:
                break
    return DownloadRecord(
        kind="quickdraw",
        name=f"Quick, Draw! simplified doodles: {category}",
        local_path=str(out_path),
        source_url=url,
        license=QUICKDRAW_LICENSE,
        license_url=QUICKDRAW_LICENSE_URL,
        credit="The Quick, Draw! Dataset, Google Creative Lab",
        sha1=sha1_of_file(out_path),
        notes=f"{n} drawings (first {max_drawings} lines of the category file)",
    )


# --------------------------------------------------------------------------- #
# Wikimedia Commons
# --------------------------------------------------------------------------- #


def _strip_html(s) -> str:
    import html
    import re

    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", str(s or "")))).strip()


def commons_file_info(title: str, thumb_width: int | None = 1280) -> dict:
    """Ask the Commons API for a file's URL and license metadata."""
    params = {
        "action": "query",
        "titles": title,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|size|sha1|mime",
        "format": "json",
    }
    if thumb_width:
        params["iiurlwidth"] = str(thumb_width)
    data = json.load(_open(COMMONS_API + "?" + urllib.parse.urlencode(params)))
    pages = list(data.get("query", {}).get("pages", {}).values())
    if not pages or "imageinfo" not in pages[0]:
        raise ValueError(f"Commons file not found: {title}")
    ii = pages[0]["imageinfo"][0]
    em = ii.get("extmetadata", {})
    return {
        "title": pages[0]["title"],
        "url": ii["url"].split("?")[0],
        "thumb_url": ii.get("thumburl", ii["url"]).split("?")[0],
        "description_url": ii.get("descriptionurl", ""),
        "sha1": ii.get("sha1", ""),
        "license": _strip_html(em.get("LicenseShortName", {}).get("value")),
        "license_code": _strip_html(em.get("License", {}).get("value")),
        "license_url": _strip_html(em.get("LicenseUrl", {}).get("value")),
        "artist": _strip_html(em.get("Artist", {}).get("value")),
        "description": _strip_html(em.get("ImageDescription", {}).get("value")),
    }


def license_is_acceptable(license_name: str) -> bool:
    return license_name.strip().lower().startswith(ACCEPTED_LICENSE_PREFIXES)


def download_commons_file(title: str, out_dir: Path, thumb_width: int | None = 1280) -> DownloadRecord:
    """Download a Commons file after checking that it is public domain / CC0."""
    info = commons_file_info(title, thumb_width=thumb_width)
    if not license_is_acceptable(info["license"]):
        raise PermissionError(
            f"Refusing to download {title!r}: license is {info['license']!r}, not public domain/CC0"
        )
    out_dir.mkdir(parents=True, exist_ok=True)
    url = info["thumb_url"] if thumb_width else info["url"]
    fname = urllib.parse.unquote(url.rsplit("/", 1)[-1])
    out_path = out_dir / fname
    with _open(url) as resp, out_path.open("wb") as out:
        while chunk := resp.read(1 << 20):
            out.write(chunk)
    return DownloadRecord(
        kind="commons",
        name=info["title"],
        local_path=str(out_path),
        source_url=info["description_url"] or info["url"],
        license=info["license"],
        license_url=info["license_url"] or "https://commons.wikimedia.org/wiki/Commons:Licensing",
        credit=info["artist"],
        sha1=sha1_of_file(out_path),
        notes=info["description"][:200],
        extra={"download_url": url, "commons_original_sha1": info["sha1"]},
    )


# --------------------------------------------------------------------------- #
# data/SOURCES.md
# --------------------------------------------------------------------------- #


def write_sources_md(records: list[DownloadRecord], path: Path, data_root: Path) -> None:
    """Write (overwrite) the license record for everything downloaded."""
    lines = [
        "# Data sources and licenses",
        "",
        f"_Generated by `scripts/download_data.py` on {date.today().isoformat()}. "
        "Re-running the script rewrites the downloaded-files table._",
        "",
        "## Summary",
        "",
        "| Source | Used for | License | Link |",
        "| --- | --- | --- | --- |",
        f"| Quick, Draw! Dataset (Google Creative Lab), simplified drawings | Doodles to paste into synthetic pages | {QUICKDRAW_LICENSE} (attribution required) | {QUICKDRAW_SOURCE} |",
        "| Wikimedia Commons: public-domain scrapbook pages | Real reference pages; demo samples | Public domain (checked per file through the Commons API) | https://commons.wikimedia.org |",
        "| Photos of real journal / scrapbook pages (Hena + friends, with consent) | Real train / val / test set, labelled by hand | Private. Not in git. Only share pages whose owner agreed. | n/a |",
        "",
        "## Downloaded files",
        "",
        "| File | Source | License | Credit | Details |",
        "| --- | --- | --- | --- | --- |",
    ]
    for r in records:
        try:
            rel = Path(r.local_path).resolve().relative_to(data_root.resolve().parent)
        except ValueError:
            rel = Path(r.local_path)
        lic = f"[{r.license}]({r.license_url})" if r.license_url else r.license
        lines.append(
            f"| `{rel}` | [{r.name}]({r.source_url}) | {lic} | {r.credit or '-'} | {r.notes or '-'} |"
        )
    lines += [
        "",
        "## Notes",
        "",
        "- **Quick, Draw!** is CC BY 4.0: if you publish generated pages or a model trained on them, credit Google Creative Lab and link the license.",
        "- **Public domain** files on Commons can be used freely, but some are only public domain in the US. Fine for a portfolio; re-check before commercial use.",
        "- **Real photos of friends' pages** may contain private writing. Keep them out of git and out of the public demo unless the owner says yes (see `docs/LABELING_GUIDE.md`).",
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        previous = path.read_text()
        for start, end in PRESERVED_BLOCKS:  # keep archive / modern / asset blocks written by other scripts
            block = _extract_marked_block(previous, start, end)
            if block:
                lines += ["", block, ""]
    path.write_text("\n".join(lines))


# =========================================================================== #
# Archive pages: real photos / scans of physical scrapbook and album pages
# =========================================================================== #

ARCHIVE_START = "<!-- ARCHIVE:START -->"
ARCHIVE_END = "<!-- ARCHIVE:END -->"
MODERN_START = "<!-- MODERN:START -->"
MODERN_END = "<!-- MODERN:END -->"
ASSETS_START = "<!-- ASSETS:START -->"
ASSETS_END = "<!-- ASSETS:END -->"
PRESERVED_BLOCKS = [(ARCHIVE_START, ARCHIVE_END), (MODERN_START, MODERN_END), (ASSETS_START, ASSETS_END)]

SMITHSONIAN_API = "https://api.si.edu/openaccess/api/v1.0/search"
SMITHSONIAN_IDS = "https://ids.si.edu/ids/deliveryService"

MANIFEST_FIELDS = [
    "page_id",
    "source",
    "origin",
    "title",
    "date",
    "creator",
    "license",
    "license_basis",
    "source_url",
    "download_url",
    "local_path",
    "width",
    "height",
    "sha1",
    "series",
    "notes",
]

TARGET_LONG_SIDE = 1600  # downscale anything larger than this
MIN_LONG_SIDE = 1280  # do not keep anything smaller than this


def is_verified_open_license(license_name: str, license_code: str = "") -> bool:
    """True only for public domain / CC0 (never "No restrictions", CC BY, etc.)."""
    name = (license_name or "").strip().lower()
    code = (license_code or "").strip().lower()
    if name.startswith(("public domain", "cc0")):
        return True
    # Commons "License" codes: "pd", "pd-old", "cc0" ... but not "pd-restricted" style oddities.
    return code in {"pd", "cc0"} or code.startswith(("pd-", "pd ")) and "restrict" not in code


def spread_order(n: int) -> list[int]:
    """Indices 0..n-1 ordered so any prefix is spread evenly (van der Corput order).

    Used to pick a few pages from a long scrapbook that are far apart from each
    other, and to pick replacements deterministically if a page is rejected.
    """
    seen: list[int] = []
    taken: set[int] = set()
    k = 0
    while len(seen) < n and k < 16 * max(n, 1) + 16:
        f, x, base = 1.0, 0.0, 2
        i = k
        while i > 0:
            f /= base
            x += f * (i % base)
            i //= base
        idx = min(n - 1, int(x * n))
        if idx not in taken:
            taken.add(idx)
            seen.append(idx)
        k += 1
    for idx in range(n):  # safety net
        if idx not in taken:
            seen.append(idx)
    return seen


def _get_json(url: str, retries: int = 4, timeout: int = 60) -> dict:
    last: Exception | None = None
    for attempt in range(retries):
        try:
            with _open(url, timeout=timeout, retries=1) as resp:
                return json.load(resp)
        except Exception as e:  # pragma: no cover - network
            last = e
            time.sleep(2.0 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch JSON from {url}: {last}")


def clean_date(raw: str, title: str = "") -> str:
    """Item date for the manifest.

    Commons sometimes returns Wikidata junk ("1904 date QS:P571,+1904-...") or only the *upload*
    timestamp ("2025-01-15 19:54:50"). Strip the junk, never report an upload date as the item date,
    and fall back to a year in the title, else "n.d.".
    """
    raw = re.sub(r"\s*date QS:.*$", "", (raw or "").strip())
    if raw and not re.match(r"^(19|20)\d\d-\d\d(-\d\d)?( \d\d:\d\d(:\d\d)?)?$", raw):
        return raw[:60]
    m = re.search(r"(?:ca\. )?1[5-9]\d\d(?:s|-\d{4})?", title or "")
    return m.group(0) if m else "n.d."


@dataclass
class ArchiveCandidate:
    """A page that passed per-file license verification and can be downloaded."""

    source: str  # "Wikimedia Commons" | "Smithsonian Open Access"
    origin: str  # holding institution / collection (e.g. "DPLA / Missouri Historical Society")
    title: str
    date: str
    creator: str
    license: str
    license_basis: str  # where the license was verified
    source_url: str
    download_url: str
    width: int
    height: int
    series: str = ""
    notes: str = ""
    extra: dict = field(default_factory=dict)


# ----- Wikimedia Commons ---------------------------------------------------- #


def commons_search_titles(query: str, limit: int = 200) -> list[str]:
    """File titles matching a Commons full-text search (namespace 6 = File)."""
    titles: list[str] = []
    offset = 0
    while len(titles) < limit:
        params = {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "srnamespace": "6",
            "srlimit": "50",
            "sroffset": str(offset),
            "format": "json",
        }
        data = _get_json(COMMONS_API + "?" + urllib.parse.urlencode(params))
        titles += [m["title"] for m in data.get("query", {}).get("search", [])]
        if "continue" in data:
            offset = data["continue"]["sroffset"]
        else:
            break
    return titles


def commons_candidates(titles: list[str], series: str = "") -> list[ArchiveCandidate]:
    """Look up each Commons file and keep only verified public-domain / CC0 images."""
    out: list[ArchiveCandidate] = []
    for i in range(0, len(titles), 40):
        params = {
            "action": "query",
            "titles": "|".join(titles[i : i + 40]),
            "prop": "imageinfo",
            "iiprop": "url|extmetadata|size|mime",
            "format": "json",
        }
        data = _get_json(COMMONS_API + "?" + urllib.parse.urlencode(params))
        for page in data.get("query", {}).get("pages", {}).values():
            ii = (page.get("imageinfo") or [None])[0]
            if not ii or ii.get("mime") not in {"image/jpeg", "image/png", "image/tiff"}:
                continue
            em = ii.get("extmetadata", {})
            lic = _strip_html(em.get("LicenseShortName", {}).get("value"))
            code = _strip_html(em.get("License", {}).get("value"))
            if not is_verified_open_license(lic, code):
                continue
            w, h = int(ii.get("width") or 0), int(ii.get("height") or 0)
            if max(w, h) < MIN_LONG_SIDE:
                continue
            date_ = _strip_html(em.get("DateTimeOriginal", {}).get("value")) or _strip_html(
                em.get("DateTime", {}).get("value")
            )
            credit = _strip_html(em.get("Credit", {}).get("value"))
            out.append(
                ArchiveCandidate(
                    source="Wikimedia Commons",
                    origin=_origin_from_credit(credit, page["title"]),
                    title=page["title"].removeprefix("File:"),
                    date=clean_date(date_, page["title"]),
                    creator=_strip_html(em.get("Artist", {}).get("value"))[:120],
                    license=lic or code,
                    license_basis="Commons API extmetadata (LicenseShortName / License)",
                    source_url=ii.get("descriptionurl", ""),
                    download_url=ii["url"],
                    width=w,
                    height=h,
                    series=series,
                    notes=_strip_html(em.get("ImageDescription", {}).get("value"))[:200],
                    extra={"commons_sha1": ii.get("sha1", "")},
                )
            )
    return out


def _origin_from_credit(credit: str, title: str) -> str:
    if "Digital Public Library of America" in credit or "DPLA" in title:
        m = re.search(r"contributed to Wikimedia Commons by (.+?) as part of", credit)
        inst = m.group(1).strip() if m else "contributing institution"
        return f"DPLA hub upload ({inst})"
    if "MET" in title or "Metropolitan Museum" in credit:
        return "The Metropolitan Museum of Art (Open Access)"
    return credit[:80] or "Wikimedia Commons"


def commons_thumb_url(candidate: ArchiveCandidate) -> str:
    """URL of a rendition whose long side is about TARGET_LONG_SIDE (or the original)."""
    w, h = candidate.width, candidate.height
    long_side = max(w, h)
    if long_side <= TARGET_LONG_SIDE:
        return candidate.download_url
    width = max(1, round(w * TARGET_LONG_SIDE / long_side))
    # Standard Commons thumbnail URL via Special:FilePath (redirects to upload.wikimedia.org/thumb)
    return "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(candidate.title.replace(" ", "_")) + f"?width={width}"


# ----- Smithsonian Open Access --------------------------------------------- #


def smithsonian_search(query: str, rows: int = 100, cache_dir: Path | None = None, api_key: str | None = None) -> dict:
    """Search Smithsonian Open Access (cached on disk: the demo key is rate limited)."""
    api_key = api_key or os.environ.get("SI_API_KEY", "DEMO_KEY")
    key = hashlib.sha1(f"{query}|{rows}".encode()).hexdigest()[:12]
    cache_file = (cache_dir / f"si_{key}.json") if cache_dir else None
    if cache_file and cache_file.exists():
        return json.loads(cache_file.read_text())
    params = {"q": query, "rows": str(rows), "api_key": api_key}
    data = _get_json(SMITHSONIAN_API + "?" + urllib.parse.urlencode(params), retries=2)
    if cache_file:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(data))
    return data


def smithsonian_candidates(data: dict, series: str = "") -> list[ArchiveCandidate]:
    """Pages from a Smithsonian search response, only where the record AND the image say CC0."""
    out: list[ArchiveCandidate] = []
    seen: set[str] = set()
    for row in data.get("response", {}).get("rows", []):
        content = row.get("content", {})
        dn = content.get("descriptiveNonRepeating", {})
        if dn.get("metadata_usage", {}).get("access") != "CC0":
            continue
        dates = content.get("freetext", {}).get("date", [])
        date_ = dates[0].get("content", "") if dates else ""
        for m in (dn.get("online_media") or {}).get("media", []):
            ids_id = m.get("idsId", "")
            if m.get("type") != "Images" or m.get("usage", {}).get("access") != "CC0":
                continue
            if not ids_id or ids_id in seen or int(m.get("width") or 0) < MIN_LONG_SIDE:
                continue
            seen.add(ids_id)
            out.append(
                ArchiveCandidate(
                    source="Smithsonian Open Access",
                    origin=f"Smithsonian ({dn.get('data_source', dn.get('unit_code', ''))})",
                    title=(row.get("title") or dn.get("title", {}).get("content", ""))[:200],
                    date=date_,
                    creator="",
                    license="CC0",
                    license_basis="Smithsonian Open Access API: record metadata_usage.access and media usage.access = CC0",
                    source_url=m.get("guid") or dn.get("guid", ""),
                    download_url=f"{SMITHSONIAN_IDS}?id={ids_id}&max={TARGET_LONG_SIDE}",
                    width=int(m.get("width") or 0),
                    height=int(m.get("height") or 0),
                    series=series,
                    notes=(m.get("extDescrAccessibility") or "")[:200],
                    extra={"ids_id": ids_id, "record_id": row.get("id", "")},
                )
            )
    return out


# ----- Downloading + manifest ---------------------------------------------- #


def fetch_image_bytes(url: str, retries: int = 5) -> bytes:
    """Download an image politely (Commons thumbnails can answer 429 under load)."""
    last: Exception | None = None
    for attempt in range(retries):
        try:
            with _open(url, timeout=120, retries=1) as resp:
                return resp.read()
        except Exception as e:  # pragma: no cover - network
            last = e
            time.sleep(4.0 * (attempt + 1))
    raise RuntimeError(f"Failed to download {url}: {last}")


def save_resized_jpeg(raw: bytes, out_path: Path, long_side: int = TARGET_LONG_SIDE) -> tuple[int, int]:
    """Decode, downscale so the long side is <= ``long_side``, save as JPEG q90."""
    from PIL import Image

    im = Image.open(io.BytesIO(raw))
    im.load()
    if im.mode not in ("RGB", "L"):
        im = im.convert("RGB")
    elif im.mode == "L":
        im = im.convert("RGB")
    w, h = im.size
    scale = long_side / max(w, h)
    if scale < 1:
        im = im.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path, "JPEG", quality=90, optimize=True)
    return im.size


def write_manifest(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k, "") for k in MANIFEST_FIELDS})


def read_manifest(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def _extract_marked_block(text: str, start: str, end: str) -> str | None:
    i, j = text.find(start), text.find(end)
    if i == -1 or j == -1 or j < i:
        return None
    return text[i : j + len(end)]


def render_archive_section(rows: list[dict]) -> str:
    """Markdown block for data/SOURCES.md describing every archive page."""
    from collections import Counter

    by_source = Counter(r["source"] for r in rows)
    by_license = Counter(r["license"] for r in rows)
    lines = [
        ARCHIVE_START,
        "## Archive pages (`data/real_archive/`)",
        "",
        "Photos and scans of **physical** scrapbook / album pages from public archives, collected by "
        "`scripts/collect_archive.py`. Each file's license was checked individually through the source's API "
        "and only public domain or CC0 files were kept. The images themselves are **not committed** "
        "(re-download with the script); the committed record is `data/real_archive/manifest.csv`.",
        "",
        "Pages per source: " + ", ".join(f"{k}: {v}" for k, v in sorted(by_source.items())) + ".  ",
        "Licenses: " + ", ".join(f"{k}: {v}" for k, v in sorted(by_license.items())) + ".",
        "",
        "| Page | Source | Title | Date | License | Link |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        title = r["title"].replace("|", "/")
        if len(title) > 90:
            title = title[:87] + "..."
        lines.append(
            f"| `{r['page_id']}` | {r['source']} ({r['origin']}) | {title} | {r['date'] or '-'} | {r['license']} | [source]({r['source_url']}) |"
        )
    lines += [
        "",
        "Pages from DPLA hubs are accessed through their Wikimedia Commons uploads (each carries its own "
        "per-file public-domain tag); the DPLA API itself needs a key and was not used. Library of Congress "
        "items were not auto-accepted because the LoC API gives \"No known restrictions on publication\", "
        "which is a rights statement, not a public-domain / CC0 declaration.",
        ARCHIVE_END,
    ]
    return "\n".join(lines)


def update_sources_md_archive_section(sources_md: Path, rows: list[dict]) -> None:
    """Insert or replace the archive block in data/SOURCES.md, leaving everything else alone."""
    section = render_archive_section(rows)
    text = sources_md.read_text() if sources_md.exists() else "# Data sources and licenses\n"
    old = _extract_marked_block(text, ARCHIVE_START, ARCHIVE_END)
    if old:
        text = text.replace(old, section)
    else:
        text = text.rstrip() + "\n\n" + section + "\n"
    sources_md.write_text(text)
