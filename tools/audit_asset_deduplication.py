#!/usr/bin/env python3
"""WISE CITY RP asset duplicate guard.

Checks exact duplicate GLB content, duplicate manifest IDs/paths, and validates
the curated semantic-overlap registry. It never deletes or silently replaces assets.
"""
from __future__ import annotations
import hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "data/asset_deduplication_registry.json"

def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))

def main() -> int:
    errors: list[str] = []
    registry = load_json(REGISTRY)
    seen_ids: dict[str, str] = {}
    seen_paths: dict[str, str] = {}
    for manifest_path in sorted((ROOT / "assets").rglob("*manifest*.json")):
        try:
            doc = load_json(manifest_path)
        except Exception as exc:
            errors.append(f"Unreadable manifest {manifest_path.relative_to(ROOT)}: {exc}")
            continue
        assets = doc.get("assets", [])
        if not isinstance(assets, list):
            continue
        for item in assets:
            if not isinstance(item, dict):
                continue
            asset_id = item.get("id")
            asset_path = item.get("path")
            if asset_id:
                if asset_id in seen_ids:
                    errors.append(f"Duplicate asset ID {asset_id}: {seen_ids[asset_id]} and {manifest_path.relative_to(ROOT)}")
                else:
                    seen_ids[asset_id] = str(manifest_path.relative_to(ROOT))
            if asset_path:
                if asset_path in seen_paths:
                    errors.append(f"Duplicate manifest path {asset_path}: {seen_paths[asset_path]} and {manifest_path.relative_to(ROOT)}")
                else:
                    seen_paths[asset_path] = str(manifest_path.relative_to(ROOT))
    for group in registry.get("groups", []):
        paths = [group.get("preferred_for_review", ""), *group.get("existing", [])]
        missing = [p for p in paths if p and not (ROOT / p).is_file()]
        if missing:
            errors.append(f"Registry group {group.get('role')} references missing files: {', '.join(missing)}")
        if group.get("decision") != "alternatives_do_not_place_together":
            errors.append(f"Unreviewed duplicate policy for role {group.get('role')}")
    for path in registry.get("unique_additions_in_batch_01", []) + registry.get("hospital_reuse_only", []):
        if not (ROOT / path).is_file():
            errors.append(f"Registry asset missing: {path}")
    # Exact binary duplicate scan. LFS checkout is required for full hash coverage.
    hashes: dict[str, str] = {}
    checked = 0
    for model in sorted((ROOT / "assets/models").rglob("*.glb")):
        try:
            digest = hashlib.sha256(model.read_bytes()).hexdigest()
        except OSError as exc:
            errors.append(f"Cannot read {model.relative_to(ROOT)}: {exc}")
            continue
        checked += 1
        if digest in hashes:
            errors.append(f"Byte-identical GLB files: {hashes[digest]} and {model.relative_to(ROOT)}")
        else:
            hashes[digest] = str(model.relative_to(ROOT))
    print(f"Scanned {checked} GLB files; {len(seen_ids)} manifest IDs; {len(registry.get('groups', []))} semantic overlap groups.")
    if errors:
        print("\n".join("ERROR: " + e for e in errors))
        return 1
    print("PASS: no duplicate manifest IDs/paths or byte-identical GLBs; semantic overlaps are explicitly registered.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
