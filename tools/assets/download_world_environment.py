#!/usr/bin/env python3
"""Download focused CC0 PBR surfaces and 2K sky/sea HDRIs for WISE CITY RP.

This is an intake pack: assets are verified and catalogued, not silently applied
to production materials. Mobile-friendly 1K/2K sources are preferred.
"""
from __future__ import annotations
import hashlib, json, re, time, urllib.request
from pathlib import Path
from typing import Any

API = "https://api.polyhaven.com"
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "environment" / "polyhaven"
UA = "WISE-CITY-RP-Environment-Intake/1.0"

SURFACE_TERMS = {
    "asphalt": 18, "road": 16, "tarmac": 16, "pavement": 15, "sidewalk": 16,
    "concrete": 13, "curb": 15, "paving": 15, "cobblestone": 12, "brick": 8,
    "gravel": 10, "ground": 8, "dirt": 7, "soil": 7, "sand": 7, "grass": 7,
    "stone": 9, "rock": 8, "marble": 8, "granite": 8, "tile": 9, "floor": 8,
    "metal": 6, "steel": 7, "paint": 6, "roof": 7, "water": 12, "ocean": 18,
    "sea": 15, "beach": 10, "wet": 8, "mud": 8, "snow": 7, "ice": 7,
    "wood": 5, "urban": 6, "industrial": 7, "runway": 18,
}
SKY_TERMS = {
    "clear": 8, "sunset": 10, "sunrise": 10, "overcast": 9, "cloudy": 9,
    "cloud": 7, "sky": 10, "coast": 12, "sea": 12, "ocean": 12,
    "city": 10, "urban": 8, "night": 7, "sun": 6, "storm": 7,
}

def request_json(url: str) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))

def score(asset_id: str, meta: dict[str, Any], terms: dict[str, int]) -> int:
    hay = " ".join([asset_id, str(meta.get("name", "")), str(meta.get("description", "")),
                    str(meta.get("category", "")), " ".join(meta.get("tags", []) or [])]).lower()
    return sum(weight for word, weight in terms.items() if word in hay)

def safe(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("._") or "asset"

def collect_files(data: Any, allowed: tuple[str, ...], preferred: tuple[str, ...]) -> list[dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    def walk(value: Any, path: tuple[str, ...] = ()) -> None:
        if isinstance(value, dict):
            url = value.get("url")
            if isinstance(url, str) and url.startswith("https://"):
                clean = url.split("?", 1)[0].lower()
                if clean.endswith(allowed):
                    found[url] = {"url": url, "md5": value.get("md5"),
                                  "name": "_".join(x for x in path if x)[-100:]}
            for key, child in value.items():
                if isinstance(child, (dict, list)):
                    walk(child, path + (str(key),))
        elif isinstance(value, list):
            for index, child in enumerate(value):
                walk(child, path + (str(index),))
    walk(data)
    files = list(found.values())
    best = [x for x in files if any(mark in x["url"].lower() for mark in preferred)]
    return best or files

def download(item: dict[str, Any], folder: Path) -> dict[str, Any]:
    url = item["url"]
    name = safe(item.get("name") or url.rsplit("/", 1)[-1].split("?", 1)[0])
    ext = Path(url.split("?", 1)[0]).suffix.lower()
    if ext and not name.lower().endswith(ext):
        name += ext
    dest = folder / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists() or dest.stat().st_size == 0:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        md5 = hashlib.md5()
        with urllib.request.urlopen(req, timeout=120) as response, dest.open("wb") as stream:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk: break
                stream.write(chunk); md5.update(chunk)
        expected = item.get("md5")
        if expected and md5.hexdigest().lower() != str(expected).lower():
            dest.unlink(missing_ok=True)
            raise RuntimeError("MD5 checksum mismatch: " + str(dest))
    return {"file": str(dest.relative_to(ROOT)).replace("\\", "/"),
            "bytes": dest.stat().st_size, "md5": item.get("md5"), "url": url}

def collect_type(asset_type: str, terms: dict[str, int], limit: int,
                 folder: Path, allowed: tuple[str, ...], preferred: tuple[str, ...]) -> list[dict[str, Any]]:
    catalogue = request_json(f"{API}/assets?type={asset_type}")
    candidates = []
    for asset_id, meta in catalogue.items():
        if not isinstance(meta, dict): continue
        rank = score(asset_id, meta, terms)
        if rank > 0:
            candidates.append((rank, int(meta.get("download_count") or 0), asset_id, meta))
    candidates.sort(reverse=True, key=lambda row: (row[0], row[1], row[2]))
    records = []
    for index, (rank, _downloads, asset_id, meta) in enumerate(candidates[:limit], 1):
        record = {"id": asset_id, "name": meta.get("name", asset_id),
                  "tags": meta.get("tags", []), "score": rank, "license": "CC0",
                  "source_url": f"https://polyhaven.com/a/{asset_id}", "files": [], "status": "pending"}
        try:
            data = request_json(f"{API}/files/{asset_id}")
            files = collect_files(data, allowed, preferred)
            for item in files:
                record["files"].append(download(item, folder / asset_id))
            record["status"] = "downloaded" if record["files"] else "no_mobile_resolution_found"
        except Exception as exc:
            record["status"] = "download_error"; record["error"] = str(exc)
        records.append(record)
        print(f"{asset_type} [{index}/{min(limit, len(candidates))}] {asset_id}: {len(record['files'])} files / {record['status']}", flush=True)
        time.sleep(0.12)
    return records

def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    surfaces = collect_type("textures", SURFACE_TERMS, 90, OUT / "surfaces",
                            (".jpg", ".jpeg", ".png", ".tif", ".tiff"),
                            ("/2k/", "_2k.", "/1k/", "_1k."))
    skies = collect_type("hdris", SKY_TERMS, 18, OUT / "skies",
                         (".exr", ".hdr"), ("2k", "1k"))
    report = {
        "schema": "wise-city-environment-cc0-intake-v1",
        "source": "Poly Haven public API", "license": "CC0",
        "mobile_resolution_preference": "2K then 1K",
        "surface_materials": surfaces, "sky_and_coastal_hdris": skies,
        "surface_map_files": sum(len(x["files"]) for x in surfaces),
        "sky_hdri_files": sum(len(x["files"]) for x in skies),
        "focus": ["asphalt and tarmac", "sidewalk and curb", "concrete and paving",
                  "road markings and industrial ground", "soil, grass, rock and sand",
                  "ocean, sea and wet surfaces", "clear, cloudy, sunset, coastal and night skies"],
        "integration_status": "verified_intake_only_pending_godot_material_and_world_environment_binding",
        "limitations": ["HDRIs provide sky lighting/background sources; a separate animated ocean shader is still required.",
                        "Textures are not yet assigned to all generated road, sidewalk, bridge, tunnel or terrain meshes.",
                        "Bridge and tunnel geometry must be built/placed and collision-tested separately."]
    }
    (OUT / "environment_manifest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("surface_map_files", "sky_hdri_files")}, indent=2))
    if report["surface_map_files"] < 100:
        raise SystemExit(f"Only {report['surface_map_files']} surface maps; minimum 100.")
    if report["sky_hdri_files"] < 6:
        raise SystemExit(f"Only {report['sky_hdri_files']} sky HDRIs; minimum 6.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
