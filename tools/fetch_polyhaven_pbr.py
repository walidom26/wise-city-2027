#!/usr/bin/env python3
"""Fetch mobile-friendly CC0 PBR maps from Poly Haven and build Godot materials.

This is a build/import-time downloader only. The game never calls the Poly Haven
API at runtime; downloaded maps are self-hosted in the project and MD5-checked
against the API file manifest.
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
DEST_ROOT = ROOT / "assets" / "textures" / "pbr" / "polyhaven"
API_ROOT = "https://api.polyhaven.com"
USER_AGENT = "WISE-CITY-RP-PBR-Asset-Importer/1.0 (offline build-time asset fetcher)"
ASSETS = {
    "sand_01": "رمال الصحراء والطرق الترابية",
    "snow_02": "ثلوج المناطق الشتوية والمرتفعات",
    "rock_01": "الصخور والواجهات الجبلية",
    "concrete_floor_01": "أرضيات الأرصفة والساحات الخرسانية",
    "brick_wall_001": "جدران الطوب للأحياء القديمة والمناطق الصناعية",
    "wood_floor": "أرضيات الخشب للديكورات الداخلية",
    "metal_plate": "ألواح معدنية للميناء والمنشآت العسكرية",
    "gravel_ground_01": "الحصى ومواقف الطرق الريفية",
}
MAP_SUFFIXES = {
    "albedo": ("diff", "diffuse", "albedo", "color"),
    "normal": ("nor_gl", "normal_gl", "normal"),
    "roughness": ("rough", "roughness"),
    "ao": ("ao", "ambient_occlusion"),
    "metallic": ("metal", "metallic"),
}


def _request(url: str, max_bytes: int = 25_000_000) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=90) as response:
        length = response.headers.get("Content-Length")
        if length and int(length) > max_bytes:
            raise RuntimeError(f"Download exceeds size limit: {url}")
        data = response.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise RuntimeError(f"Download exceeds size limit: {url}")
    return data


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _walk_file_objects(value):
    if isinstance(value, dict):
        if isinstance(value.get("url"), str) and value.get("md5") and value.get("size") is not None:
            yield value
        else:
            for child in value.values():
                yield from _walk_file_objects(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_file_objects(child)


def _map_kind(url: str) -> str | None:
    filename = Path(urlparse(url).path).name.lower()
    for kind, suffixes in MAP_SUFFIXES.items():
        if any(f"_{suffix}_" in filename or filename.startswith(suffix + "_") for suffix in suffixes):
            return kind
    return None


def _quality(url: str) -> tuple[int, int]:
    lower = url.lower()
    resolution = 2 if "/2k/" in lower else 1 if "/1k/" in lower else 0
    extension = 2 if lower.endswith((".jpg", ".jpeg")) else 1 if lower.endswith(".png") else 0
    return resolution, extension


def _select_maps(files: dict) -> dict[str, dict]:
    candidates: dict[str, list[dict]] = {}
    for item in _walk_file_objects(files):
        url = item["url"]
        kind = _map_kind(url)
        if kind is None or not url.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        candidates.setdefault(kind, []).append(item)
    selected = {
        kind: max(options, key=lambda item: _quality(item["url"]))
        for kind, options in candidates.items()
    }
    missing = {"albedo", "normal", "roughness"} - set(selected)
    if missing:
        raise RuntimeError("Poly Haven pack lacks required PBR maps: " + ", ".join(sorted(missing)))
    return selected


def _download_map(item: dict, destination: Path) -> dict:
    url = item["url"]
    data = _request(url)
    expected_md5 = str(item["md5"]).lower()
    actual_md5 = hashlib.md5(data).hexdigest()
    if actual_md5 != expected_md5:
        raise RuntimeError(f"Poly Haven MD5 mismatch: {url}")
    filename = Path(urlparse(url).path).name
    destination.mkdir(parents=True, exist_ok=True)
    target = destination / filename
    target.write_bytes(data)
    return {
        "file": str(target.relative_to(ROOT)).replace("\\", "/"),
        "url": url,
        "bytes": len(data),
        "md5": actual_md5,
        "sha256": _sha256(data),
        "resolution": "2k" if "/2k/" in url.lower() else "1k" if "/1k/" in url.lower() else "other",
    }


def _write_tres(asset_id: str, folder: Path, maps: dict[str, dict]) -> str:
    ext_lines = []
    assignments = []
    resource_id = 1
    properties = {
        "albedo": "albedo_texture",
        "normal": "normal_texture",
        "roughness": "roughness_texture",
        "ao": "ao_texture",
        "metallic": "metallic_texture",
    }
    for kind in ("albedo", "normal", "roughness", "ao", "metallic"):
        if kind not in maps:
            continue
        resource_path = "res://" + maps[kind]["file"]
        ext_lines.append(
            f'[ext_resource type="Texture2D" path="{resource_path}" id="{resource_id}"]'
        )
        assignments.append(f'{properties[kind]} = ExtResource("{resource_id}")')
        if kind == "normal":
            assignments.append("normal_enabled = true")
        elif kind == "ao":
            assignments.append("ao_enabled = true")
        resource_id += 1
    assignments.extend([
        "uv1_triplanar = true",
        "uv1_scale = Vector3(1, 1, 1)",
        "uv1_triplanar_sharpness = 0.6",
        'resource_name = "Poly Haven ' + asset_id + '"',
    ])
    text = (
        f'[gd_resource type="StandardMaterial3D" load_steps={resource_id} format=3]\n\n'
        + "\n".join(ext_lines)
        + "\n\n[resource]\n"
        + "\n".join(assignments)
        + "\n"
    )
    target = folder / f"{asset_id}.tres"
    target.write_text(text, encoding="utf-8")
    return str(target.relative_to(ROOT)).replace("\\", "/")


def install_asset(asset_id: str, arabic_role: str) -> dict:
    api_url = f"{API_ROOT}/files/{asset_id}"
    payload = json.loads(_request(api_url, max_bytes=8_000_000).decode("utf-8"))
    selected = _select_maps(payload)
    folder = DEST_ROOT / asset_id
    maps = {}
    for kind, item in selected.items():
        maps[kind] = _download_map(item, folder)
        time.sleep(0.05)
    material_path = _write_tres(asset_id, folder, maps)
    record = {
        "asset_id": asset_id,
        "role_ar": arabic_role,
        "source_url": f"https://polyhaven.com/a/{asset_id}",
        "api_url": api_url,
        "license": "CC0",
        "resolution": "2K preferred; 1K fallback",
        "material": material_path,
        "maps": maps,
    }
    (folder / "manifest.json").write_text(
        json.dumps(record, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"[PolyHavenPBR] PASS {asset_id}: {', '.join(sorted(maps))}")
    return record


def main() -> int:
    records = [install_asset(asset_id, role) for asset_id, role in ASSETS.items()]
    DEST_ROOT.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema": "wise-city-polyhaven-pbr-v1",
        "license": "CC0",
        "creator": "Poly Haven contributors",
        "asset_count": len(records),
        "map_count": sum(len(record["maps"]) for record in records),
        "assets": records,
    }
    (DEST_ROOT / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (DEST_ROOT / "README_AR.md").write_text(
        "# مكتبة خامات PBR من Poly Haven\n\n"
        "تم تنزيل هذه الخرائط أثناء بناء المشروع، ولا يوجد اتصال API داخل اللعبة. "
        "كل الأصول في هذه الحزمة مرخصة CC0 ويمكن استخدامها تجارياً.\n\n"
        + "\n".join(f"- **{r['asset_id']}** — {r['role_ar']}" for r in records)
        + "\n\nالدقة المستهدفة 2K مع الرجوع إلى 1K عند عدم توفرها. "
        "تم التحقق من MD5 لكل ملف وفق بيان Poly Haven.\n",
        encoding="utf-8",
    )
    (DEST_ROOT / "LICENSE_CC0.txt").write_text(
        "Poly Haven texture assets are dedicated to the public domain under CC0 1.0.\n"
        "Source pages and per-file hashes are recorded in manifest.json.\n",
        encoding="utf-8",
    )
    print(f"[PolyHavenPBR] PASS total: {manifest['asset_count']} materials / {manifest['map_count']} maps")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
