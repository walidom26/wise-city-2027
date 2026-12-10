#!/usr/bin/env python3
"""Audit real asset payloads, Git-LFS hydration, and missing production categories."""
from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSET_ROOT = ROOT / "assets"
EXTENSIONS = {".glb", ".gltf", ".fbx", ".obj", ".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".exr", ".hdr", ".wav", ".ogg", ".mp3", ".ttf", ".otf"}
CATEGORY_PATHS = {
    "characters": ["assets/models/characters"],
    "role_npc_models": ["assets/models/role_npcs"],
    "clothing": ["assets/models/clothing"],
    "vehicles": ["assets/models/vehicles"],
    "buildings": ["assets/models/buildings", "assets/models/user_pack/new_city_bundle"],
    "props": ["assets/models/props", "assets/models/user_pack/costa_vista_cc0/models/props"],
    "animations": ["assets/animations"],
    "embedded_animations": ["assets/models/user_pack/vinish_casual_people"],
    "civilian_npc_outfits": ["assets/models/user_pack/vinish_casual_people"],
    "interior_furniture": [
        "assets/models/user_pack/vinish_interior_furniture/chairs",
        "assets/models/user_pack/vinish_interior_furniture/sofas",
    ],
    "pbr_textures": ["assets/textures/pbr"],
    "audio": ["assets/audio"],
    # New CC0 intake batches are counted separately from existing production assets.
    "mint_cc0_architecture_and_interiors": ["assets/models/external/mint_cc0"],
    "additional_vehicle_models": ["assets/models/external/mint_vehicle_towers/vehicles"],
    "premium_building_models": ["assets/models/external/mint_vehicle_towers/glass_towers_and_premium_buildings"],
    "world_detail_models": ["assets/models/external/mint_world_detail"],
    "polyhaven_models": ["assets/models/external/polyhaven"],
    "external_pbr_texture_maps": ["assets/textures/external/polyhaven"],
    "environment_surface_and_sky_maps": ["assets/environment/polyhaven"],
    "cc0_animation_pack": ["assets/animations/kinemiq_cc0"],
}


def is_lfs_pointer(data: bytes) -> bool:
    return data.startswith(b"version https://git-lfs.github.com/spec/v1")


def validate_payload(path: Path, data: bytes) -> str | None:
    if is_lfs_pointer(data):
        return "Git LFS pointer was not hydrated"
    suffix = path.suffix.lower()
    if suffix == ".glb":
        if len(data) < 20 or data[:4] != b"glTF":
            return "invalid GLB header"
        version, declared_length = struct.unpack("<II", data[4:12])
        if version != 2 or declared_length != len(data) or declared_length < 20:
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
    elif suffix in {".tif", ".tiff"} and not data.startswith((b"II*\\x00", b"MM\\x00*", b"II+\\x00", b"MM\\x00+")):
        return "invalid TIFF payload"
    elif suffix == ".exr" and not data.startswith(b"\\x76\\x2f\\x31\\x01"):
        return "invalid OpenEXR payload"
    elif suffix == ".hdr" and not data.startswith((b"#?RADIANCE", b"#?RGBE")):
        return "invalid Radiance HDR payload"
    # Tiny PNG/WebP/JPEG textures can be legitimate atlas/UI tiles. Their
    # format signatures are validated above, so do not reject them solely
    # because the compressed image is <= 100 bytes.
    if len(data) <= 100 and suffix not in {".png", ".jpg", ".jpeg", ".webp"}:
        return "suspiciously small asset payload"
    return None


def build_report(root: Path = ROOT) -> dict:
    asset_root = root / "assets"
    files = sorted(p for p in asset_root.rglob("*") if p.is_file() and p.suffix.lower() in EXTENSIONS)
    invalid = []
    asset_sizes = []
    extension_summary = {}
    for path in files:
        try:
            data = path.read_bytes()
        except OSError as exc:
            invalid.append({"path": str(path.relative_to(root)), "error": f"read failed: {exc}"})
            continue
        size_bytes = len(data)
        relative_path = path.relative_to(root).as_posix()
        asset_sizes.append({"path": relative_path, "size_bytes": size_bytes})
        extension = path.suffix.lower()
        summary = extension_summary.setdefault(extension, {"file_count": 0, "size_bytes": 0})
        summary["file_count"] += 1
        summary["size_bytes"] += size_bytes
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
    asset_integrity_passed = not invalid and not missing
    # This audit checks bytes and category presence only. It cannot verify that
    # assets look correct in-game, are wired into gameplay, are licensed,
    # retarget correctly, or run acceptably on a physical Android device.
    production_blockers = [
        "visual_quality_review",
        "runtime_scene_and_gameplay_integration",
        "license_and_provenance_review",
        "character_rig_and_animation_retarget_validation",
        "android_device_performance_and_installation_tests",
    ]
    source_archive = [item for item in asset_sizes if item["path"].startswith("assets/models/submitted_materials/")]
    return {
        "schema": "wise-city-asset-readiness-v1",
        "asset_file_count": len(files),
        "total_asset_bytes": sum(item["size_bytes"] for item in asset_sizes),
        "assets_outside_submitted_materials_bytes": sum(item["size_bytes"] for item in asset_sizes) - sum(item["size_bytes"] for item in source_archive),
        "submitted_materials_source_bytes": sum(item["size_bytes"] for item in source_archive),
        "submitted_materials_source_file_count": len(source_archive),
        "extension_summary": dict(sorted(extension_summary.items())),
        "largest_assets": sorted(asset_sizes, key=lambda item: item["size_bytes"], reverse=True)[:20],
        "invalid_or_unhydrated_count": len(invalid),
        "invalid_or_unhydrated": invalid,
        "categories": categories,
        "missing_categories": missing,
        "asset_integrity_passed": asset_integrity_passed,
        "production_ready": False,
        "production_blockers": production_blockers,
        "note": "This report validates payload integrity and category presence only. It never certifies production readiness; all listed production blockers require separate evidence.",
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
    print(f"Asset payload integrity: {'PASS' if report['asset_integrity_passed'] else 'FAIL'}")
    print("Production readiness: NOT CERTIFIED (requires separate visual, runtime, licensing, retargeting, and Android device validation)")
    if report["invalid_or_unhydrated"]:
        for item in report["invalid_or_unhydrated"][:30]:
            print(f"FAIL: {item['path']}: {item['error']}")
    # Missing categories are reported as an honest gap; malformed or unhydrated
    # files fail CI. Production readiness is deliberately never inferred here.
    return 1 if report["invalid_or_unhydrated_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
