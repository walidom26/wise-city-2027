#!/usr/bin/env python3
"""Download a curated 1,000-model CC0 GLB batch for WISE CITY RP.

Source: mintdotgg/free-3d-models category catalogue (CC0-1.0).
The intake is grouped by interiors, architecture, medical, office, home,
construction, street, vehicle, clothing and character assets. It remains an
asset intake: scenes still need visual review and in-game placement.
"""
from __future__ import annotations

import concurrent.futures
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "models" / "external" / "mint_cc0"
RAW = "https://raw.githubusercontent.com/mintdotgg/free-3d-models/main/categories/{}.md"
UA = "WISE-CITY-RP-CC0-Asset-Intake/1.0 (+https://github.com/walidom26/wise-city-2027)"

# Category quotas sum to 1,000. Interiors and building-related assets lead.
CATEGORIES = [
    ("buildings", 260),
    ("medical-science", 100),
    ("furniture", 100),
    ("bathroom-home", 70),
    ("kitchen", 70),
    ("office-school", 80),
    ("electronics", 50),
    ("construction", 50),
    ("street-props", 60),
    ("cars", 60),
    ("clothing", 40),
    ("characters", 60),
]
EXCLUDE = re.compile(r"cartoon|low[- ]?poly|stylized|anime|chibi|toy|voxel|blocky|pixel|fantasy|sci[- ]?fi|diorama", re.I)
MIN_TRIANGLES = 2500
MAX_TRIANGLES = 180000


def get_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=45) as response:
        return response.read().decode("utf-8", errors="replace")


def parse_category(category: str) -> list[dict[str, Any]]:
    markdown = get_text(RAW.format(category))
    rows: list[dict[str, Any]] = []
    for line in markdown.splitlines():
        if not line.startswith("|") or "[GLB](" not in line:
            continue
        cols = [part.strip() for part in line.strip().strip("|").split("|")]
        if len(cols) < 5:
            continue
        model = re.search(r"\[([^\]]+)\]\((https://mint\.gg/[^)]+)\)", cols[1])
        glb = re.search(r"\[GLB\]\((https://cdn\.mint\.gg/[^)]+)\)", cols[4])
        triangles_match = re.search(r"[0-9,]+", cols[2])
        if not model or not glb or not triangles_match:
            continue
        name, page_url = model.group(1).strip(), model.group(2)
        triangles = int(triangles_match.group(0).replace(",", ""))
        if EXCLUDE.search(name) or not MIN_TRIANGLES <= triangles <= MAX_TRIANGLES:
            continue
        slug = page_url.rstrip("/").rsplit("/", 1)[-1]
        rows.append({
            "category": category, "name": name, "slug": slug,
            "page_url": page_url, "glb_url": glb.group(1),
            "triangles": triangles, "license": "CC0-1.0",
        })
    return rows


def download_one(item: dict[str, Any]) -> dict[str, Any]:
    folder = OUT / item["category"]
    folder.mkdir(parents=True, exist_ok=True)
    destination = folder / (item["slug"] + ".glb")
    if destination.exists() and destination.stat().st_size > 1024:
        data = destination.read_bytes()[:4]
        if data == b"glTF":
            item["path"] = str(destination.relative_to(ROOT)).replace("\\", "/")
            item["bytes"] = destination.stat().st_size
            item["status"] = "already_downloaded"
            return item
        destination.unlink(missing_ok=True)

    last_error = ""
    for attempt in range(3):
        temp = destination.with_suffix(".glb.part")
        try:
            req = urllib.request.Request(item["glb_url"], headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=90) as response, temp.open("wb") as stream:
                first = response.read(4)
                if first != b"glTF":
                    raise RuntimeError("download is not a binary glTF (GLB)")
                stream.write(first)
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    stream.write(chunk)
            if temp.stat().st_size <= 1024:
                raise RuntimeError("GLB is unexpectedly small")
            temp.replace(destination)
            item["path"] = str(destination.relative_to(ROOT)).replace("\\", "/")
            item["bytes"] = destination.stat().st_size
            item["status"] = "downloaded"
            return item
        except Exception as exc:
            last_error = str(exc)
            temp.unlink(missing_ok=True)
            time.sleep(1.5 * (attempt + 1))
    item["status"] = "download_error"
    item["error"] = last_error
    return item


def main() -> int:
    candidates_by_category: dict[str, list[dict[str, Any]]] = {}
    for category, _quota in CATEGORIES:
        try:
            candidates_by_category[category] = parse_category(category)
            print(f"{category}: {len(candidates_by_category[category])} quality-filtered CC0 models", flush=True)
        except Exception as exc:
            print(f"WARNING catalogue {category}: {exc}", flush=True)
            candidates_by_category[category] = []

    selected: list[dict[str, Any]] = []
    seen: set[str] = set()
    for category, quota in CATEGORIES:
        for item in candidates_by_category[category][:quota]:
            if item["glb_url"] not in seen:
                seen.add(item["glb_url"])
                selected.append(item)

    # Backfill missed category quotas from remaining eligible interior/city catalogues.
    if len(selected) < 1000:
        for category, _quota in CATEGORIES:
            for item in candidates_by_category[category]:
                if item["glb_url"] not in seen:
                    seen.add(item["glb_url"])
                    selected.append(item)
                    if len(selected) >= 1000:
                        break
            if len(selected) >= 1000:
                break

    print(f"Selected {len(selected)} unique CC0 GLB models for intake.", flush=True)
    if len(selected) < 900:
        raise SystemExit(f"Only {len(selected)} quality-filtered models available; need at least 900.")

    results: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(download_one, dict(item)) for item in selected[:1000]]
        for index, future in enumerate(concurrent.futures.as_completed(futures), 1):
            result = future.result()
            results.append(result)
            if index % 25 == 0 or index == len(futures):
                good = sum(x.get("status") in {"downloaded", "already_downloaded"} for x in results)
                print(f"Downloaded {good}/{index} GLBs", flush=True)

    results.sort(key=lambda x: (x["category"], x["slug"]))
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema": "wise-city-mint-cc0-intake-v1",
        "source_catalog": "https://github.com/mintdotgg/free-3d-models",
        "license": "CC0-1.0",
        "quality_filter": {"minimum_triangles": MIN_TRIANGLES, "maximum_triangles": MAX_TRIANGLES, "excluded_name_terms": EXCLUDE.pattern},
        "selected_models": len(selected[:1000]),
        "downloaded_models": sum(x.get("status") in {"downloaded", "already_downloaded"} for x in results),
        "failed_models": sum(x.get("status") == "download_error" for x in results),
        "models": results,
        "limitations": [
            "Static GLB props and architecture are not rigged or animated characters.",
            "The intake does not automatically furnish or place every building scene.",
            "Every model requires visual, scale, collision, import and Android performance review before production placement."
        ]
    }
    (OUT / "intake_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    good = manifest["downloaded_models"]
    print(json.dumps({k: manifest[k] for k in ("selected_models", "downloaded_models", "failed_models")}, indent=2), flush=True)
    if good < 900:
        raise SystemExit(f"Only {good} GLB models downloaded; minimum 900.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
