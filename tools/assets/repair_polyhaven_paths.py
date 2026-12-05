#!/usr/bin/env python3
"""Repair flattened Poly Haven glTF texture/buffer paths in an intake folder.

The intake downloader currently saves all included files into one asset directory,
while glTF files may reference subdirectories such as textures/foo.jpg. This tool
finds an unambiguous matching basename inside the same asset folder and moves it
to the relative path requested by the glTF. It also updates manifest file paths.

Safe by default: preview only. Pass --apply to make changes.
Run from the repository root:
  python tools/assets/repair_polyhaven_paths.py
  python tools/assets/repair_polyhaven_paths.py --apply
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "assets/models/external/polyhaven/intake_manifest.json"


def resolve_uri(base: Path, uri: str) -> Path | None:
    if not uri or uri.startswith(("data:", "http://", "https://")):
        return None
    clean = unquote(uri.split("?", 1)[0].split("#", 1)[0])
    target = (base / clean).resolve()
    try:
        target.relative_to(ROOT.resolve())
    except ValueError:
        raise ValueError(f"URI escapes project root: {uri}")
    return target


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true",
                        help="perform moves and update the manifest (default is preview)")
    args = parser.parse_args()

    if not MANIFEST.is_file():
        print(f"ERROR: manifest not found: {MANIFEST}")
        return 2

    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    moves: list[tuple[Path, Path, str]] = []
    unresolved: list[str] = []
    ambiguous: list[str] = []
    updated_paths: dict[str, str] = {}

    for model in data.get("models", []):
        asset_id = str(model.get("id", "<unknown>"))
        listed = [ROOT / item["path"] for item in model.get("files", [])
                  if item.get("path")]
        gltfs = [p for p in listed if p.suffix.lower() == ".gltf" and p.is_file()]
        if not gltfs:
            unresolved.append(f"{asset_id}: no accessible glTF file")
            continue

        # Each Poly Haven model is stored in its own folder by the downloader.
        asset_dirs = {p.parent for p in listed}
        if len(asset_dirs) != 1:
            unresolved.append(f"{asset_id}: files span multiple folders; skipped")
            continue
        asset_dir = next(iter(asset_dirs))

        for gltf in gltfs:
            try:
                doc = json.loads(gltf.read_text(encoding="utf-8"))
            except Exception as exc:
                unresolved.append(f"{asset_id}: cannot parse {gltf.name}: {exc}")
                continue

            for kind in ("images", "buffers"):
                for entry in doc.get(kind, []):
                    uri = entry.get("uri")
                    if not uri:
                        continue
                    try:
                        target = resolve_uri(gltf.parent, uri)
                    except ValueError as exc:
                        unresolved.append(f"{asset_id}: {exc}")
                        continue
                    if target is None or target.is_file():
                        continue

                    basename = Path(unquote(uri.split("?", 1)[0].split("#", 1)[0])).name
                    candidates = [p for p in asset_dir.rglob(basename)
                                  if p.is_file() and p.resolve() != target]
                    if len(candidates) == 1:
                        source = candidates[0]
                        if target.exists():
                            unresolved.append(f"{asset_id}: destination already exists: {target}")
                            continue
                        moves.append((source, target, asset_id))
                        updated_paths[str(source.relative_to(ROOT))] = str(target.relative_to(ROOT))
                    elif len(candidates) > 1:
                        ambiguous.append(f"{asset_id}: {uri} has {len(candidates)} possible source files")
                    else:
                        unresolved.append(f"{asset_id}: no source file found for {uri}")

    print("===== POLY HAVEN PATH REPAIR =====")
    print(f"MOVES PLANNED: {len(moves)}")
    print(f"AMBIGUOUS: {len(ambiguous)}")
    print(f"UNRESOLVED: {len(unresolved)}")
    for source, target, asset_id in moves:
        print(f"{'MOVE' if args.apply else 'WOULD MOVE'} [{asset_id}] {source.relative_to(ROOT)} -> {target.relative_to(ROOT)}")
    for item in ambiguous:
        print("AMBIGUOUS:", item)
    for item in unresolved:
        print("UNRESOLVED:", item)

    if not args.apply:
        print("PREVIEW ONLY. Re-run with --apply to perform the moves.")
        return 0

    completed: dict[str, str] = {}
    for source, target, _asset_id in moves:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(target))
        completed[str(source.relative_to(ROOT))] = str(target.relative_to(ROOT))

    for model in data.get("models", []):
        for item in model.get("files", []):
            old = item.get("path")
            if old in completed:
                item["path"] = completed[old]

    MANIFEST.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    print(f"APPLIED: {len(completed)} file moves; manifest updated.")
    print("Run tools/assets/validate_polyhaven_gltf.py again.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
