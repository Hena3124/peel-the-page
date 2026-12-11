"""Openverse API helpers with a strict, per-item license check (implemented infrastructure).

Openverse (https://api.openverse.org) indexes openly licensed images (Flickr, Wikimedia
Commons, Rawpixel, ...) and returns the exact license, version, creator and landing page for
every item. This module is used by ``scripts/collect_modern.py`` (modern journal / scrapbook
pages) and ``scripts/collect_assets.py`` (small open asset pools for the synthetic generator).

License policy (what is allowed, nothing else):

* ``cc0``  and ``pdm`` (Public Domain Mark): always fine.
* ``by``   (CC BY 2.0 / 2.5 / 3.0 / 4.0): fine, attribution is recorded in the manifest.
* ``by-sa``: only when ``allow_sa=True``; the manifest then says so clearly.
* anything with NC or ND is rejected.

For items that come from Wikimedia Commons the license is cross-checked against the Commons API
(``verify_commons_license``). Flickr / Rawpixel items rely on the license that Openverse reports
for that item (Openverse copies it from the provider); the landing page URL is recorded so a
human can re-check.
"""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = "PeelThePage/0.1 (portfolio project; https://github.com/Hena3124)"
OPENVERSE_API = "https://api.openverse.org/v1/images/"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"

LICENSE_LABELS = {
    "cc0": "CC0 1.0",
    "pdm": "Public Domain Mark 1.0",
}


def get_json(url: str, retries: int = 4, timeout: int = 40) -> dict:
    last: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.load(resp)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:  # pragma: no cover - network
            last = e
            time.sleep(3.0 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last}")


def license_label(code: str, version: str = "") -> str:
    """Human-readable license, e.g. ("by", "2.0") -> "CC BY 2.0"."""
    code = (code or "").lower()
    if code in LICENSE_LABELS:
        return LICENSE_LABELS[code]
    if code.startswith(("by", "cc-by")):
        return f"CC {code.replace('cc-', '').upper()} {version}".strip()
    return f"{code} {version}".strip()


def is_allowed_openverse_license(code: str, allow_sa: bool = False) -> bool:
    """True for cc0 / pdm / by (and by-sa only when allowed); never NC or ND."""
    code = (code or "").lower().strip()
    if "nc" in code.split("-") or "nd" in code.split("-"):
        return False
    if code in {"cc0", "pdm", "by"}:
        return True
    return allow_sa and code == "by-sa"


def search_openverse(
    query: str,
    licenses: str = "cc0,pdm,by",
    pages: int = 1,
    page_size: int = 20,
    category: str | None = None,
    source: str | None = None,
    extension: str | None = None,
    delay: float = 0.4,
) -> list[dict]:
    out: list[dict] = []
    for page in range(1, pages + 1):
        params = {"q": query, "license": licenses, "page_size": page_size, "page": page, "mature": "false"}
        if category:
            params["category"] = category
        if source:
            params["source"] = source
        if extension:
            params["extension"] = extension
        try:
            data = get_json(OPENVERSE_API + "?" + urllib.parse.urlencode(params))
        except RuntimeError:
            break
        out += data.get("results", [])
        time.sleep(delay)
    return out


def openverse_detail(item_id: str) -> dict:
    return get_json(OPENVERSE_API + item_id + "/")


def verify_commons_license(landing_url: str) -> str:
    """License short name for a Commons ``File:`` page, straight from the Commons API ("" if unknown)."""
    m = re.search(r"/wiki/(File:[^?#]+)", landing_url or "")
    if not m:
        return ""
    title = urllib.parse.unquote(m.group(1)).replace("_", " ")
    params = {"action": "query", "titles": title, "prop": "imageinfo", "iiprop": "extmetadata", "format": "json"}
    data = get_json(COMMONS_API + "?" + urllib.parse.urlencode(params))
    for page in data.get("query", {}).get("pages", {}).values():
        em = page.get("imageinfo", [{}])[0].get("extmetadata", {})
        return re.sub(r"<[^>]+>", "", str(em.get("LicenseShortName", {}).get("value", ""))).strip()
    return ""


def commons_license_matches(code: str, commons_short_name: str) -> bool:
    """Does the Commons license short name agree with Openverse's code?"""
    name = commons_short_name.lower()
    if code == "cc0":
        return name.startswith("cc0") or name.startswith("public domain")
    if code == "pdm":
        return name.startswith("public domain") or name.startswith("pd") or name.startswith("cc0")
    if code == "by":
        return name.startswith("cc by") and "sa" not in name.split() and "-sa" not in name
    if code == "by-sa":
        return name.startswith("cc by-sa")
    return False


def clean_creator(creator: str | None) -> str:
    return re.sub(r"\s+", " ", (creator or "").replace("'", "'")).strip().strip("'\u2018\u2019")


def candidate_row(item: dict) -> dict:
    """Flatten an Openverse result into the fields we record."""
    return {
        "openverse_id": item["id"],
        "title": re.sub(r"\s+", " ", (item.get("title") or "").strip()),
        "creator": clean_creator(item.get("creator")),
        "license_code": item.get("license", ""),
        "license_version": item.get("license_version", ""),
        "license": license_label(item.get("license", ""), item.get("license_version", "")),
        "license_url": item.get("license_url", ""),
        "provider": item.get("provider", ""),
        "source_url": item.get("foreign_landing_url", ""),
        "download_url": item.get("url", ""),
        "width": int(item.get("width") or 0),
        "height": int(item.get("height") or 0),
        "tags": [t["name"] for t in item.get("tags", [])][:12],
    }


def update_marked_block(path, start: str, end: str, section: str) -> None:
    """Insert or replace ``section`` (which must start with ``start`` and end with ``end``) in a text file."""
    from pathlib import Path

    path = Path(path)
    text = path.read_text() if path.exists() else "# Data sources and licenses\n"
    i, j = text.find(start), text.find(end)
    if i != -1 and j != -1 and j > i:
        text = text[:i] + section + text[j + len(end) :]
    else:
        text = text.rstrip() + "\n\n" + section + "\n"
    path.write_text(text)


# --------------------------------------------------------------------------- #
# Collecting a fixed, hand-picked selection (used by collect_modern / collect_assets)
# --------------------------------------------------------------------------- #

PROVIDER_NAMES = {
    "flickr": "Flickr",
    "wikimedia": "Wikimedia Commons",
    "rawpixel": "Rawpixel (public domain collection)",
    "smithsonian": "Smithsonian Open Access",
    "stocksnap": "StockSnap",
    "wordpress": "WordPress Photo Directory",
    "museum_victoria": "Museums Victoria",
}


def verify_item(item_id: str, allow_sa: bool = False) -> dict:
    """Fetch one item from Openverse and verify its license. Raises PermissionError if not allowed."""
    item = openverse_detail(item_id)
    row = candidate_row(item)
    if not is_allowed_openverse_license(row["license_code"], allow_sa=allow_sa):
        raise PermissionError(f"{item_id}: license {row['license']!r} is not allowed")
    basis = f"Openverse API item metadata: license={row['license_code']} {row['license_version']}, provider={row['provider']}"
    if row["provider"] == "wikimedia":
        short = verify_commons_license(row["source_url"])
        if not commons_license_matches(row["license_code"], short):
            raise PermissionError(f"{item_id}: Commons says {short!r}, Openverse says {row['license']!r}")
        basis += f"; cross-checked with Commons API ({short})"
    row["license_basis"] = basis
    row["attribution"] = item.get("attribution", "")
    return row


def save_image(raw: bytes, out_path, long_side: int = 1280, keep_alpha: bool = False, cutout: bool = False) -> tuple[int, int]:
    """Decode, optionally downscale, save as JPEG (default) or PNG with alpha. Returns (w, h)."""
    import io
    from pathlib import Path

    from PIL import Image

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(io.BytesIO(raw))
    im.load()
    scale = long_side / max(im.size)
    if scale < 1:
        im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.LANCZOS)
    if cutout:
        rgba, frac = cutout_flat_background(im)
        if rgba is None or not 0.12 <= frac <= 0.92:
            raise ValueError(f"no clean flat background to cut out (transparent fraction {frac:.2f})")
        rgba.save(out_path, "PNG", optimize=True)
    elif keep_alpha:
        im.convert("RGBA").save(out_path, "PNG", optimize=True)
    else:
        if im.mode in ("RGBA", "LA", "P"):
            flat = Image.new("RGB", im.size, "white")
            rgba = im.convert("RGBA")
            flat.paste(rgba, mask=rgba.split()[3])
            im = flat
        im.convert("RGB").save(out_path, "JPEG", quality=88, optimize=True)
    return im.size


def collect_selection(
    selection: list[tuple[str, str]],
    out_dir,
    root,
    prefix: str,
    *,
    long_side: int = 1280,
    min_long_side: int = 0,
    alpha_series: frozenset[str] = frozenset(),
    cutout_series: frozenset[str] = frozenset(),
    allow_sa: bool = False,
    dry_run: bool = False,
    log=print,
) -> list[dict]:
    """Verify, download and record each ``(series, openverse_id)``; returns manifest rows."""
    import hashlib
    from pathlib import Path

    from peel.download import fetch_image_bytes

    out_dir, root = Path(out_dir), Path(root)
    rows: list[dict] = []
    counters: dict[str, int] = {}
    for series, item_id in selection:
        try:
            info = verify_item(item_id, allow_sa=allow_sa)
        except Exception as e:
            log(f"  SKIP {item_id}: {e}")
            continue
        counters[series] = counters.get(series, 0) + 1
        page_id = f"{prefix}-{series}-{counters[series]:02d}"
        keep_alpha = series in alpha_series or series in cutout_series
        local = out_dir / f"{page_id}.{'png' if keep_alpha else 'jpg'}"
        if dry_run:
            log(f"  would save {page_id} {info['license']:22s} {info['title'][:60]}")
            continue
        try:
            if not local.exists():
                raw = fetch_image_bytes(info["download_url"])
                w, h = save_image(raw, local, long_side=long_side, keep_alpha=keep_alpha, cutout=series in cutout_series)
                time.sleep(0.5)
            else:
                from PIL import Image

                with Image.open(local) as im:
                    w, h = im.size
            if max(w, h) < min_long_side:
                local.unlink(missing_ok=True)
                counters[series] -= 1
                log(f"  SKIP {item_id}: too small ({w}x{h})")
                continue
        except Exception as e:
            counters[series] -= 1
            log(f"  FAILED {item_id} {info['title'][:50]}: {e}")
            continue
        log(f"  saved {local.name} {w}x{h} {info['license']}")
        rows.append(
            {
                "page_id": page_id,
                "source": PROVIDER_NAMES.get(info["provider"], info["provider"]) + " via Openverse",
                "origin": info["provider"],
                "title": info["title"],
                "date": "",
                "creator": info["creator"],
                "license": info["license"],
                "license_basis": info["license_basis"],
                "source_url": info["source_url"],
                "download_url": info["download_url"],
                "local_path": str(local.relative_to(root)),
                "width": w,
                "height": h,
                "sha1": hashlib.sha1(local.read_bytes()).hexdigest(),
                "series": series,
                "notes": f"openverse_id={item_id}; license_url={info['license_url']}",
            }
        )
    return rows


def cutout_flat_background(im, tol: float = 28.0):
    """Turn a clip-art style image on a flat (or faint checker) background into an RGBA cut-out.

    Pixels close to the border colour and connected to the image border become transparent.
    Returns ``(rgba_image, transparent_fraction)`` or ``(None, 0.0)`` when the border is not
    a clean background (so the image would not make a usable sticker).
    """
    import cv2
    import numpy as np

    rgb = np.asarray(im.convert("RGB")).astype(np.int16)
    h, w, _ = rgb.shape
    border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    bg = np.median(border, axis=0)
    if np.mean(np.abs(border - bg).max(axis=1) > tol) > 0.05:  # border is not a flat colour
        return None, 0.0
    near = (np.abs(rgb - bg).max(axis=2) <= tol).astype(np.uint8)
    n, labels = cv2.connectedComponents(near, connectivity=4)
    edge = set(np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))) - {0}
    bg_mask = np.isin(labels, list(edge))
    alpha = np.where(bg_mask, 0, 255).astype(np.uint8)
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0)  # soften the edge a little
    frac = float((alpha < 128).mean())
    from PIL import Image

    out = Image.fromarray(np.dstack([rgb.astype(np.uint8), alpha]), "RGBA")
    return out, frac
