#!/usr/bin/env python3
"""Download a curated batch of realistic CC0 Poly Haven models for WISE CITY RP.

Run from the repository root:
  python tools/assets/download_polyhaven_batch.py --limit 60
  python tools/assets/download_polyhaven_batch.py --limit 60 --dry-run

The script intentionally downloads source models into an intake folder. It does NOT
wire them into gameplay automatically; each model must pass visual/import review.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

API = "https://api.polyhaven.com"
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "models" / "external" / "polyhaven"
USER_AGENT = "WISE-CITY-RP-Asset-Intake/1.0 (Godot 4 project)"

# Search vocabulary favours realistic city, home, office, emergency-service and
# industrial props. Poly Haven focuses on props/materials, not a complete car fleet.
TERMS = {
    "interior": 15, "indoor": 14, "apartment": 13, "bedroom": 12, "living room": 12, "living_room": 12, "bathroom": 13, "kitchen": 12, "bedroom set": 12, "wardrobe": 12, "closet": 11, "shower": 11, "bathtub": 11, "toilet": 10, "sink": 10, "reception": 12, "waiting room": 12, "hospital room": 13, "ward": 11, "office interior": 12, "barracks": 12, "locker room": 12, "hotel room": 11, "restaurant interior": 12, "shop interior": 11, "corridor": 9, "stairwell": 9, "elevator": 9, "furniture": 10, "chair": 8, "sofa": 10, "desk": 9, "table": 8,
    "cabinet": 8, "shelf": 7, "bed": 7, "locker": 9, "bench": 7,
    "office": 9, "computer": 9, "monitor": 8, "keyboard": 7, "phone": 7,
    "television": 7, "lamp": 6, "light": 4, "door": 8, "window": 7,
    "building": 8, "architecture": 8, "urban": 6, "street": 5, "road": 5,
    "traffic": 10, "sign": 7, "barrier": 9, "fence": 6, "gate": 8,
    "industrial": 9, "factory": 8, "warehouse": 8, "tool": 7, "workshop": 8,
    "medical": 10, "hospital": 10, "clinic": 10, "hospitality": 3,
    "fridge": 9, "refrigerator": 9, "oven": 9, "stove": 9, "dishwasher": 8, "microwave": 8,
    "vending": 9, "trash": 7, "bin": 5, "container": 5, "crate": 5,
    "plant": 4, "tree": 3, "potted": 6, "vehicle": 4, "car": 4,
    "bicycle": 8, "motorcycle": 8, "fire": 7, "hydrant": 9,
    "security": 8, "camera": 8, "radio": 7, "server": 8, "rack": 5,
    "sports": 4, "gym": 7, "theatre": 8, "cinema": 8, "restaurant": 7,
}

def request_json(url: str) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=45) as response:
        return json.loads(response.read().decode("utf-8"))

def score_asset(asset_id: str, meta: dict[str, Any]) -> int:
    text = " ".join([
        asset_id, str(meta.get("name", "")), str(meta.get("description", "")),
        str(meta.get("category", "")), " ".join(meta.get("tags", []) or []),
    ]).lower()
    score = sum(weight for word, weight in TERMS.items() if word in text)
    polycount = int(meta.get("polycount") or 0)
    if polycount >= 20000:
        score += 5
    elif polycount >= 8000:
        score += 3
    elif 0 < polycount < 2500:
        score -= 8
    if meta.get("lods"):
        score += 2
    score += min(5, int((meta.get("download_count") or 0) / 100000))
    return score

def find_gltf_node(files: dict[str, Any]) -> tuple[dict[str, Any] | None, str]:
    model_files = files.get("gltf") or files.get("modelFiles", {}).get("gltf")
    if not isinstance(model_files, dict):
        return None, ""
    # Prefer 2K; use the highest available common game resolution otherwise.
    for resolution in ("2k", "1k", "4k", "8k"):
        branch = model_files.get(resolution)
        if isinstance(branch, dict):
            node = branch.get("gltf")
            if isinstance(node, dict) and node.get("url"):
                return node, resolution
    # Defensive fallback for API response variations.
    def walk(value: Any, path: str = ""):
        if isinstance(value, dict):
            if value.get("url") and (path.endswith("gltf") or path == ""):
                return value, path
            for key, child in value.items():
                found = walk(child, f"{path}/{key}")
                if found:
                    return found
        return None
    found = walk(model_files)
    return (found[0], found[1]) if found else (None, "")

def collect_downloads(node: dict[str, Any]) -> list[dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    def walk(value: Any, suggested_name: str = ""):
        if isinstance(value, dict):
            url = value.get("url")
            if isinstance(url, str) and url.startswith("https://"):
                name = suggested_name or url.rsplit("/", 1)[-1].split("?", 1)[0]
                found[url] = {"url": url, "name": name, "md5": value.get("md5")}
            for key, child in value.items():
                if key in {"include", "includes"}:
                    walk(child, "")
                elif isinstance(child, (dict, list)):
                    walk(child, key if isinstance(child, dict) and child.get("url") else "")
        elif isinstance(value, list):
            for child in value:
                walk(child)
    walk(node)
    return list(found.values())

def safe_name(name: str) -> str:
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._")
    return name or "asset_file"

def download_file(item: dict[str, Any], folder: Path) -> Path:
    raw_name = item.get("name") or item["url"].rsplit("/", 1)[-1]
    # Poly Haven include entries can encode the texture folder as a prefix:
    # textures_assetname_map.jpg. Restore the folder expected by the glTF URI.
    if raw_name.startswith("textures_"):
        relative_name = Path("textures") / safe_name(raw_name[len("textures_"):])
    else:
        relative_name = Path(safe_name(raw_name))
    destination = folder / relative_name
    destination.parent.mkdir(parents=True, exist_ok=True)
    filename = relative_name.as_posix()
    if destination.exists() and destination.stat().st_size > 0:
        return destination
    req = urllib.request.Request(item["url"], headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=90) as response, destination.open("wb") as stream:
        digest = hashlib.md5()
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            stream.write(chunk)
            digest.update(chunk)
    expected = item.get("md5")
    if expected and digest.hexdigest().lower() != str(expected).lower():
        destination.unlink(missing_ok=True)
        raise RuntimeError(f"MD5 mismatch for {filename}")
    return destination

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=60)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--min-score", type=int, default=5)
    args = parser.parse_args()
    if args.limit < 1 or args.limit > 250:
        parser.error("--limit must be between 1 and 250")

    print("Loading Poly Haven model catalogue…")
    catalogue = request_json(f"{API}/assets?type=models")
    candidates = []
    for asset_id, meta in catalogue.items():
        if not isinstance(meta, dict) or int(meta.get("type", 2)) != 2:
            continue
        score = score_asset(asset_id, meta)
        if score >= args.min_score:
            candidates.append((score, int(meta.get("download_count") or 0), asset_id, meta))
    candidates.sort(reverse=True, key=lambda row: (row[0], row[1], row[2]))
    chosen = candidates[:args.limit]
    print(f"Found {len(candidates)} relevant models; selected {len(chosen)}. Ranking prioritizes furnished indoor spaces and building interiors.")

    manifest = {
        "schema": "wise-city-polyhaven-intake-v1",
        "source": "Poly Haven public API",
        "asset_license": "CC0",
        "api_credit": "Powered by Poly Haven",
        "intake_only": True,
        "models": [],
    }
    for index, (score, _downloads, asset_id, meta) in enumerate(chosen, 1):
        record = {
            "id": asset_id,
            "name": meta.get("name", asset_id),
            "category": meta.get("category", ""),
            "tags": meta.get("tags", []),
            "polycount": meta.get("polycount"),
            "score": score,
            "license": "CC0",
            "authors": meta.get("authors", {}),
            "thumbnail_url": meta.get("thumbnail_url", ""),
            "source_url": f"https://polyhaven.com/a/{asset_id}",
            "files": [],
            "status": "pending_visual_review",
        }
        print(f"[{index:02d}/{len(chosen):02d}] {asset_id} — {record['name']}")
        if not args.dry_run:
            try:
                files = request_json(f"{API}/files/{asset_id}")
                node, resolution = find_gltf_node(files)
                if not node:
                    record["status"] = "no_gltf_download"
                else:
                    folder = OUT / asset_id
                    folder.mkdir(parents=True, exist_ok=True)
                    record["resolution"] = resolution
                    for item in collect_downloads(node):
                        path = download_file(item, folder)
                        record["files"].append({"path": str(path.relative_to(ROOT)).replace("\\", "/"), "source_url": item["url"], "md5": item.get("md5"), "bytes": path.stat().st_size})
                    record["status"] = "downloaded_for_review" if record["files"] else "no_files_found"
            except (urllib.error.URLError, TimeoutError, OSError, ValueError, RuntimeError) as exc:
                record["status"] = "download_error"
                record["error"] = str(exc)
                print(f"  WARNING: {exc}", file=sys.stderr)
            time.sleep(0.2)
        manifest["models"].append(record)

    if not args.dry_run:
        OUT.mkdir(parents=True, exist_ok=True)
        manifest_path = OUT / "intake_manifest.json"
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Manifest written: {manifest_path}")
        print("No asset has been wired into gameplay. Review/import them in Godot first.")
    else:
        print("Dry run only: no files downloaded.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
