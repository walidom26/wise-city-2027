#!/usr/bin/env python3
"""Read-only structural validation for the WISE CITY RP Poly Haven glTF intake.

Run from the repository root:
  python tools/assets/validate_polyhaven_gltf.py

This checks manifest paths, glTF JSON structure, external buffer/image references,
buffer byte lengths, and basic mesh/material/texture presence. It does not replace
Godot import or visual/mobile performance testing.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "assets/models/external/polyhaven/intake_manifest.json"


def safe_resolve(base: Path, uri: str) -> Path | None:
    if not uri or uri.startswith(("data:", "http://", "https://")):
        return None
    candidate = (base / unquote(uri.split("?", 1)[0].split("#", 1)[0])).resolve()
    try:
        candidate.relative_to(ROOT.resolve())
    except ValueError:
        raise ValueError(f"URI escapes project root: {uri}")
    return candidate


def main() -> int:
    if not MANIFEST.is_file():
        print(f"ERROR: manifest not found: {MANIFEST}")
        return 2

    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    models = data.get("models", [])
    totals = Counter()
    issues: list[str] = []
    warnings: list[str] = []
    seen_gltf: set[Path] = set()

    for model in models:
        asset_id = str(model.get("id", "<unknown>"))
        listed = [ROOT / item["path"] for item in model.get("files", []) if item.get("path")]
        gltfs = [p for p in listed if p.suffix.lower() == ".gltf"]
        totals["models"] += 1
        totals["listed_files"] += len(listed)

        for path in listed:
            if not path.is_file():
                issues.append(f"{asset_id}: manifest file missing: {path}")
            elif path.stat().st_size == 0:
                issues.append(f"{asset_id}: empty file: {path}")

        if not gltfs:
            issues.append(f"{asset_id}: no .gltf file listed")
            continue

        for gltf_path in gltfs:
            if gltf_path in seen_gltf:
                warnings.append(f"{asset_id}: duplicate glTF path listed: {gltf_path}")
                continue
            seen_gltf.add(gltf_path)
            totals["gltf"] += 1

            try:
                doc = json.loads(gltf_path.read_text(encoding="utf-8"))
            except Exception as exc:
                issues.append(f"{asset_id}: invalid glTF JSON ({gltf_path.name}): {exc}")
                continue

            version = str(doc.get("asset", {}).get("version", ""))
            if not version.startswith("2."):
                issues.append(f"{asset_id}: expected glTF 2.x, got {version or 'missing'}")

            meshes = doc.get("meshes", [])
            materials = doc.get("materials", [])
            textures = doc.get("textures", [])
            images = doc.get("images", [])
            buffers = doc.get("buffers", [])
            totals["meshes"] += len(meshes)
            totals["materials"] += len(materials)
            totals["textures"] += len(textures)
            totals["images"] += len(images)
            totals["buffers"] += len(buffers)

            if not meshes:
                warnings.append(f"{asset_id}: glTF contains no meshes")
            if not materials:
                warnings.append(f"{asset_id}: glTF contains no materials")
            if textures and not images:
                issues.append(f"{asset_id}: textures exist but images array is empty")

            for kind, entries in (("buffer", buffers), ("image", images)):
                for index, entry in enumerate(entries):
                    uri = entry.get("uri")
                    if not uri:
                        if kind == "buffer" and "byteLength" not in entry:
                            issues.append(f"{asset_id}: buffer[{index}] has no uri or byteLength")
                        continue
                    try:
                        target = safe_resolve(gltf_path.parent, uri)
                    except ValueError as exc:
                        issues.append(f"{asset_id}: {exc}")
                        continue
                    if target is None:
                        continue
                    if not target.is_file():
                        issues.append(f"{asset_id}: missing {kind} reference: {uri}")
                        continue
                    totals["referenced_files_found"] += 1
                    if kind == "buffer":
                        expected = int(entry.get("byteLength", 0))
                        actual = target.stat().st_size
                        if expected and actual < expected:
                            issues.append(
                                f"{asset_id}: buffer too short ({actual} < {expected}): {uri}"
                            )

            for mesh_index, mesh in enumerate(meshes):
                for primitive_index, primitive in enumerate(mesh.get("primitives", [])):
                    material_index = primitive.get("material")
                    if material_index is not None and not (0 <= material_index < len(materials)):
                        issues.append(
                            f"{asset_id}: mesh[{mesh_index}] primitive[{primitive_index}] "
                            f"has invalid material index {material_index}"
                        )

    print("===== WISE CITY POLY HAVEN GLTF VALIDATION =====")
    for key in (
        "models", "listed_files", "gltf", "meshes", "materials",
        "textures", "images", "buffers", "referenced_files_found",
    ):
        print(f"{key}: {totals[key]}")
    print(f"ERRORS: {len(issues)}")
    print(f"WARNINGS: {len(warnings)}")

    for item in issues:
        print("ERROR:", item)
    for item in warnings:
        print("WARNING:", item)

    print("===== END VALIDATION =====")
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
