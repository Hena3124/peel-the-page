"""License-checked downloads of public source data (implemented).

Two kinds of source data feed the *synthetic* page generator that you will write
in ``synth.py``:

1. **Quick, Draw!** simplified doodles (CC BY 4.0) for hand-drawn doodles.
2. **Wikimedia Commons scrapbook pages** (public domain) as real examples of how
   pieces sit on a page, and as sample images for the demo.

Before any Commons file is saved, this module asks the Commons API for that
file's license metadata and refuses to download it unless it is public domain or
CC0. Every downloaded file is recorded, with its license, in ``data/SOURCES.md``.
"""

from __future__ import annotations

import hashlib
import json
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
    "flower",
    "star",
    "butterfly",
    "cloud",
    "sun",
    "moon",
    "rainbow",
    "smiley face",
    "envelope",
    "birthday cake",
]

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
    path.write_text("\n".join(lines))
