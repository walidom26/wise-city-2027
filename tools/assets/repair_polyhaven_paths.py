#!/usr/bin/env python3
"""Repair flattened Poly Haven glTF paths. Preview by default; --apply moves files."""
from __future__ import annotations
import argparse, json, shutil
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "assets/models/external/polyhaven/intake_manifest.json"

def clean_uri(uri: str) -> str:
    return unquote(uri.split("?", 1)[0].split("#", 1)[0])

def resolve_uri(base: Path, uri: str) -> Path | None:
    if not uri or uri.startswith(("data:", "http://", "https://")):
        return None
    target = (base / clean_uri(uri)).resolve()
    try:
        target.relative_to(ROOT.resolve())
    except ValueError:
        raise ValueError(f"URI escapes project root: {uri}")
    return target

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="perform moves and update manifest")
    args = parser.parse_args()
    if not MANIFEST.is_file():
        print(f"ERROR: manifest not found: {MANIFEST}")
        return 2
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    moves, unresolved, ambiguous = [], [], []
    planned_sources, planned_targets = set(), set()

    for model in data.get("models", []):
        asset_id = str(model.get("id", "<unknown>"))
        listed = [ROOT / item["path"] for item in model.get("files", []) if item.get("path")]
        gltfs = [p for p in listed if p.suffix.lower() == ".gltf" and p.is_file()]
        if not gltfs:
            unresolved.append(f"{asset_id}: no accessible glTF file")
            continue
        dirs = {p.parent for p in listed}
        if len(dirs) != 1:
            unresolved.append(f"{asset_id}: files span multiple folders; skipped")
            continue
        asset_dir = next(iter(dirs))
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
                    relative = clean_uri(uri)
                    basename = Path(relative).name
                    # Downloader flattened "textures/name.jpg" to "textures_name.jpg".
                    candidate_names = {basename, relative.replace("/", "_")}
                    candidates = []
                    for name in candidate_names:
                        candidates.extend(p for p in asset_dir.rglob(name)
                                          if p.is_file() and p.resolve() != target)
                    candidates = sorted(set(p.resolve() for p in candidates))
                    candidates = [p for p in candidates if p not in planned_sources]
                    if len(candidates) == 1:
                        source = candidates[0]
                        if target.exists() or target in planned_targets:
                            unresolved.append(f"{asset_id}: destination collision: {target}")
                            continue
                        moves.append((source, target, asset_id))
                        planned_sources.add(source)
                        planned_targets.add(target)
                    elif len(candidates) > 1:
                        ambiguous.append(f"{asset_id}: {uri} matches " +
                                         ", ".join(str(p.relative_to(asset_dir)) for p in candidates))
                    else:
                        unresolved.append(f"{asset_id}: no flattened or basename source for {uri}")

    print("===== POLY HAVEN PATH REPAIR =====")
    print(f"MOVES PLANNED: {len(moves)}")
    print(f"AMBIGUOUS: {len(ambiguous)}")
    print(f"UNRESOLVED: {len(unresolved)}")
    for source, target, asset_id in moves:
        print(f"{'MOVE' if args.apply else 'WOULD MOVE'} [{asset_id}] "
              f"{source.relative_to(ROOT)} -> {target.relative_to(ROOT)}")
    for item in ambiguous: print("AMBIGUOUS:", item)
    for item in unresolved: print("UNRESOLVED:", item)
    if not args.apply:
        print("PREVIEW ONLY. Re-run with --apply to perform the moves.")
        return 0

    completed = {}
    for source, target, _ in moves:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(target))
        completed[str(source.relative_to(ROOT))] = str(target.relative_to(ROOT))
    for model in data.get("models", []):
        for item in model.get("files", []):
            if item.get("path") in completed:
                item["path"] = completed[item["path"]]
    MANIFEST.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"APPLIED: {len(completed)} file moves; manifest updated.")
    print("Run tools/assets/validate_polyhaven_gltf.py again.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
