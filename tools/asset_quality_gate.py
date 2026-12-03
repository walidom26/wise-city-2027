#!/usr/bin/env python3
"""WISE CITY RP asset quality gate.

This is a conservative inventory gate, not a visual realism detector.
It prevents low-density procedural placeholders from being marked production-ready.
Usage: python tools/asset_quality_gate.py [project_root]
"""
from __future__ import annotations
import json, sys
from pathlib import Path

try:
    import trimesh
except ImportError:
    trimesh = None

ROOT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
MODEL_ROOT = ROOT / "assets" / "models"
CATEGORY_PATHS = {
    "characters": [
        "characters", "characters/base_meshes", "user_pack/characters",
        "user_pack/vinish_casual_people", "user_pack/vinish_assets/soldiers",
        "user_pack/vinish_assets/workers_and_jobs",
    ],
    "clothing": [
        "clothing", "user_pack/clothing", "user_pack/vinish_casual_people",
        "user_pack/vinish_assets/soldiers", "user_pack/vinish_assets/workers_and_jobs",
        "submitted_materials/source_archive/222",
    ],
    "vehicles": [
        "vehicles", "vehicles/external/cc0_vehicles", "external/cc0_vehicles",
        "user_pack/vehicles", "user_pack/luxury_vehicles", "user_pack/motorcycles",
        "user_pack/police_vehicles", "user_pack/taxi",
    ],
    "buildings": [
        "buildings", "external/cc0_buildings", "user_pack/buildings",
        "user_pack/landmarks", "user_pack/faction_buildings",
        "user_pack/new_city_bundle/buildings",
    ],
    "props": ["props", "user_pack/costa_vista_cc0/models/props"],
    "vegetation": ["vegetation", "user_pack/costa_vista_cc0/models/nature"],
    "interiors": [
        "interiors", "user_pack/vinish_interior_furniture",
        "user_pack/hotel_interior", "user_pack/hospital_interior",
        "user_pack/new_city_bundle/hospital",
        "user_pack/vinish_assets/hospital_room",
        "user_pack/vinish_assets/medical_equipment",
    ],
    "roads": ["roads", "user_pack/roads", "user_pack/new_city_bundle/roads"],
    "prototype_assets": ["generated/buildings", "generated/vehicles", "generated/urban", "generated/interiors"],
}
CATEGORIES = tuple(CATEGORY_PATHS)
PROTOTYPE_TRIANGLES = 5_000
PRODUCTION_CANDIDATE_TRIANGLES = 20_000

def mesh_stats(path: Path):
    if trimesh is None:
        return None, "trimesh_not_installed"
    try:
        scene = trimesh.load(str(path), force="scene", process=False)
        meshes = [g for g in scene.geometry.values() if hasattr(g, "faces")]
        tris = sum(len(g.faces) for g in meshes)
        materials = sum(1 for g in meshes if getattr(g.visual, "material", None) is not None)
        return {"triangles": tris, "mesh_count": len(meshes), "material_meshes": materials}, None
    except Exception as exc:
        return None, f"parse_error:{type(exc).__name__}:{exc}"

def main():
    rows = []
    missing = []
    for category in CATEGORIES:
        folders = [MODEL_ROOT / rel for rel in CATEGORY_PATHS[category]]
        glbs = sorted({path for folder in folders if folder.exists() for path in folder.rglob("*.glb")})
        if not glbs:
            missing.append(category)
        for path in glbs:
            stats, error = mesh_stats(path)
            status = "UNVERIFIED"
            if error:
                status = "ERROR"
            elif stats:
                if stats["triangles"] < PROTOTYPE_TRIANGLES:
                    status = "PROTOTYPE_ONLY"
                elif stats["triangles"] < PRODUCTION_CANDIDATE_TRIANGLES:
                    status = "REVIEW_REQUIRED"
                else:
                    status = "PRODUCTION_CANDIDATE_NOT_APPROVED"
            rows.append({
                "category": category,
                "path": str(path.relative_to(ROOT)),
                "bytes": path.stat().st_size,
                "status": status,
                **(stats or {}),
                **({"error": error} if error else {})
            })

    by_status = {}
    for row in rows:
        by_status[row["status"]] = by_status.get(row["status"], 0) + 1

    result = {
        "schema": "wise-city-asset-quality-gate-v1",
        "project": ROOT.name,
        "note": "Triangle count is only a coarse screening metric. It cannot prove realism, topology quality, UV quality, animation, or in-engine appearance.",
        "thresholds": {
            "prototype_only_below_triangles": PROTOTYPE_TRIANGLES,
            "review_required_below_triangles": PRODUCTION_CANDIDATE_TRIANGLES,
            "production_candidate_still_requires": [
                "human visual review from multiple angles",
                "UV and PBR texture inspection",
                "collision and scale validation",
                "Godot import and in-engine lighting test",
                "mobile performance test",
                "license/provenance verification"
            ]
        },
        "missing_categories": missing,
        "status_counts": by_status,
        "assets": rows
    }
    out = ROOT / "test-results" / "asset_quality_gate.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Assets scanned: {len(rows)}")
    print("Status counts:", json.dumps(by_status, ensure_ascii=False))
    print("Missing model categories:", ", ".join(missing) if missing else "none")
    print(f"Report: {out}")
    # Prototype-only archives are reported, but do not block the production gate
    # because they are deliberately excluded from player-facing runtime content.
    production_rows = [row for row in rows if row["category"] != "prototype_assets"]
    production_prototypes = sum(1 for row in production_rows if row["status"] == "PROTOTYPE_ONLY")
    production_errors = sum(1 for row in production_rows if row["status"] == "ERROR")
    if missing or production_prototypes or production_errors:
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
