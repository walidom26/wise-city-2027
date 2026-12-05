#!/usr/bin/env python3
"""Verify every pinned CharacterCreator CC0 payload after Git LFS checkout."""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "assets/models/characters/charactercreator_cc0/import_manifest.json"


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest.get("license") != "CC0-1.0":
        raise SystemExit("CharacterCreator manifest is not CC0-1.0")
    assets = manifest.get("assets", [])
    if len(assets) != int(manifest.get("asset_count", -1)):
        raise SystemExit("CharacterCreator asset_count does not match manifest entries")

    glb_count = 0
    for asset in assets:
        if asset.get("license") != "CC0-1.0":
            raise SystemExit(f"Non-CC0 asset rejected: {asset.get('name')}")
        relative = str(asset["path"]).removeprefix("res://")
        path = ROOT / relative
        if not path.is_file():
            raise SystemExit(f"Missing asset payload (LFS object not materialized): {relative}")
        payload = path.read_bytes()
        if len(payload) != int(asset["size"]):
            raise SystemExit(f"Size mismatch: {relative}")
        digest = hashlib.sha256(payload).hexdigest()
        if digest != str(asset["sha256"]):
            raise SystemExit(f"SHA-256 mismatch: {relative}")
        if relative.lower().endswith(".glb"):
            glb_count += 1
            if len(payload) < 20 or payload[:4] != b"glTF":
                raise SystemExit(f"Invalid GLB header: {relative}")
            version, declared_length = struct.unpack("<II", payload[4:12])
            if version != 2 or declared_length != len(payload):
                raise SystemExit(f"Invalid GLB v2 length: {relative}")
        print(f"PASS {relative}")

    if glb_count != int(manifest.get("glb_count", -1)):
        raise SystemExit(f"Expected {manifest.get('glb_count')} GLBs, checked {glb_count}")
    print(f"PASS: {len(assets)} CC0 payloads verified ({glb_count} GLBs)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
