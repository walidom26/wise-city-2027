#!/usr/bin/env python3
"""Audit real asset payloads, Git-LFS hydration, and missing production categories."""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSET_ROOT = ROOT / "assets"
EXTENSIONS = {".glb", ".gltf", ".fbx", ".obj", ".png", ".jpg", ".jpeg", ".webp", ".wav", ".ogg", ".mp3", ".ttf", ".otf"}
CATEGORY_PATHS = {
    # Keep modular player clothing separate from fully dressed civilian NPCs.
    "characters": [
        "assets/models/characters", "assets/models/user_pack/characters",
        "assets/models/user_pack/vinish_casual_people",
        "assets/models/user_pack/vinish_assets/soldiers",
        "assets/models/user_pack/vinish_assets/workers_and_jobs",
    ],
    # Full-body outfit GLBs cover current civilian, worker, army/guard and supplied faction roles.
    # Modular mix-and-match garment pieces are not part of this asset batch.
    "clothing": [
        "assets/models/clothing", "assets/models/user_pack/clothing",
        "assets/models/user_pack/vinish_casual_people",
        "assets/models/user_pack/vinish_assets/soldiers",
        "assets/models/user_pack/vinish_assets/workers_and_jobs",
        "assets/models/submitted_materials/source_archive/222",
    ],
    # Full-body NPC outfits are not interchangeable player wardrobe pieces.
    "modular_player_clothing": [
        "assets/models/clothing", "assets/models/user_pack/clothing",
        "assets/models/user_pack/garments", "assets/models/user_pack/modular_clothing",
    ],
    # Vehicle body GLBs do not prove that cockpit/dashboard/seat interiors are authored.
    "vehicle_interiors": [
        "assets/models/vehicle_interiors", "assets/models/user_pack/vehicle_interiors",
        "assets/models/user_pack/car_interiors",
    ],
    "vehicles": [
        "assets/models/vehicles", "assets/models/external/cc0_vehicles", "assets/models/user_pack/vehicles",
        "assets/models/user_pack/luxury_vehicles", "assets/models/user_pack/motorcycles",
        "assets/models/user_pack/police_vehicles", "assets/models/user_pack/taxi",
    ],
    "buildings": [
        "assets/models/buildings", "assets/models/user_pack/buildings",
        "assets/models/user_pack/landmarks", "assets/models/user_pack/faction_buildings",
        "assets/models/user_pack/new_city_bundle/buildings",
        "assets/models/external/cc0_buildings",
    ],
    "props": [
        "assets/models/props", "assets/models/user_pack/costa_vista_cc0/models/props",
    ],
    "roads": ["assets/models/roads", "assets/models/user_pack/roads", "assets/models/user_pack/new_city_bundle/roads"],
    "animations": ["assets/animations"],
    "embedded_animations": [
        "assets/models/user_pack/vinish_casual_people",
        "assets/models/user_pack/vinish_assets/soldiers",
        "assets/models/user_pack/vinish_assets/workers_and_jobs",
    ],
    "civilian_npc_outfits": ["assets/models/user_pack/vinish_casual_people"],
    "job_npc_models": ["assets/models/user_pack/vinish_assets/workers_and_jobs"],
    "faction_uniform_models": ["assets/models/user_pack/vinish_assets/soldiers"],
    "hospital_equipment": [
        "assets/models/user_pack/vinish_assets/hospital_room",
        "assets/models/user_pack/vinish_assets/medical_equipment",
    ],
    "interior_furniture": [
        "assets/models/user_pack/vinish_interior_furniture/chairs",
        "assets/models/user_pack/vinish_interior_furniture/sofas",
        "assets/models/user_pack/hospital_interior",
        "assets/models/user_pack/hotel_interior",
        "assets/models/user_pack/vinish_assets/hospital_room",
        "assets/models/user_pack/vinish_assets/medical_equipment",
    ],
    "pbr_textures": ["assets/textures/pbr"],
    "audio": ["assets/audio"],
    "prototype_assets": [
        "assets/models/generated/buildings", "assets/models/generated/vehicles",
        "assets/models/generated/urban", "assets/models/generated/interiors",
    ],
}


def is_lfs_pointer(data: bytes) -> bool:
    return data.startswith(b"version https://git-lfs.github.com/spec/v1")


def is_valid_small_atlas_tile(path: Path, data: bytes) -> bool:
    """Accept tiny, valid PNG tiles inside licensed atlas/Tiles directories."""
    if path.suffix.lower() != ".png":
        return False
    if "tiles" not in {part.lower() for part in path.parts}:
        return False
    if len(data) < 24 or not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return False
    width, height = struct.unpack(">II", data[16:24])
    return 0 < width <= 512 and 0 < height <= 512


def validate_payload(path: Path, data: bytes) -> str | None:
    if is_lfs_pointer(data):
        return "Git LFS pointer was not hydrated"
    suffix = path.suffix.lower()
    if suffix == ".glb":
        if len(data) < 20 or data[:4] != b"glTF":
            return "invalid GLB header"
        version, declared_length = struct.unpack("<II", data[4:12])
        if version != 2 or declared_length > len(data) or declared_length < 20:
            return "invalid GLB version or declared length"
    elif suffix == ".wav" and (len(data) < 44 or data[:4] != b"RIFF" or data[8:12] != b"WAVE"):
        return "invalid or placeholder WAV payload"
    elif suffix == ".ogg" and not data.startswith(b"OggS"):
        return "invalid OGG payload"
    elif suffix == ".png" and not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "invalid PNG payload"
    elif suffix in {".jpg", ".jpeg"} and not data.startswith(b"\xff\xd8"):
        return "invalid JPEG payload"
    elif suffix == ".webp" and not (data.startswith(b"RIFF") and data[8:12] == b"WEBP"):
        return "invalid WebP payload"
    if len(data) <= 100 and not is_valid_small_atlas_tile(path, data):
        return "suspiciously small asset payload"
    return None


def build_report(root: Path = ROOT) -> dict:
    asset_root = root / "assets"
    files = sorted(p for p in asset_root.rglob("*") if p.is_file() and p.suffix.lower() in EXTENSIONS)
    invalid = []
    for path in files:
        try:
            data = path.read_bytes()
        except OSError as exc:
            invalid.append({"path": str(path.relative_to(root)), "error": f"read failed: {exc}"})
            continue
        problem = validate_payload(path, data)
        if problem:
            invalid.append({"path": str(path.relative_to(root)), "error": problem})

    categories = {}
    for name, rel_paths in CATEGORY_PATHS.items():
        found = []
        for rel in rel_paths:
            folder = root / rel
            if folder.exists():
                found.extend(p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in EXTENSIONS)
        categories[name] = {
            "file_count": len(found),
            "status": "present" if found else "missing",
            "paths": rel_paths,
        }

    missing = [name for name, item in categories.items() if item["status"] == "missing"]
    return {
        "schema": "wise-city-asset-readiness-v1",
        "asset_file_count": len(files),
        "invalid_or_unhydrated_count": len(invalid),
        "invalid_or_unhydrated": invalid,
        "categories": categories,
        "missing_categories": missing,
        "production_ready": not invalid and not missing,
        "note": "The clothing category counts complete full-body outfit models; interchangeable modular garment pieces are not included. Presence and file-format validation do not prove visual quality, runtime integration, licensing, animation retargeting, or Android performance.",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="build/asset_readiness_report.json")
    args = parser.parse_args()
    report = build_report()
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Asset files scanned: {report['asset_file_count']}")
    print(f"Invalid/unhydrated files: {report['invalid_or_unhydrated_count']}")
    print(f"Missing asset categories: {', '.join(report['missing_categories']) or 'none'}")
    print(f"Production asset readiness: {'READY' if report['production_ready'] else 'INCOMPLETE'}")
    if report["invalid_or_unhydrated"]:
        for item in report["invalid_or_unhydrated"][:30]:
            print(f"FAIL: {item['path']}: {item['error']}")
    # Missing categories are reported as an honest production gap; malformed or
    # unhydrated files fail CI immediately so pointer stubs cannot pass as assets.
    return 1 if report["invalid_or_unhydrated_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
