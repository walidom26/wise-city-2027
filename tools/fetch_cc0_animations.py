#!/usr/bin/env python3
"""Fetch and verify the small CC0 GLB humanoid animation pack for Godot.

The archive is pinned to a release URL and SHA-256 digest. Only GLB/GLTF payloads
are extracted; archive paths are validated to prevent zip-slip. Source licence
and provenance are written beside the imported assets.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import tempfile
import struct
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
URL = "https://github.com/Kinemiq/free-game-animations/releases/download/v1.0/KinemIQ_Free_Animations_CC0_GLB.zip"
SHA256 = "64ca5ab4a92c9da079c5e88ca509391b0a58a24ccf2a1307b16e2f0fc6b23ffc"
DEST = ROOT / "assets" / "animations" / "kinemiq_cc0"
LICENSE = """KinemIQ Free Game Animations — 35 humanoid clips + mannequin
Source: https://github.com/Kinemiq/free-game-animations
Release: v1.0
Archive SHA-256: 64ca5ab4a92c9da079c5e88ca509391b0a58a24ccf2a1307b16e2f0fc6b23ffc
License: CC0 1.0 (public domain); commercial use and modification permitted.
The motion source is Quaternius Universal Animation Library (CC0 1.0).
KinemIQ retargeted, cleaned and exported the pack. Attribution is appreciated
but not required. This project does not claim authorship of these files.
"""


def safe_member(name: str) -> bool:
    path = PurePosixPath(name)
    return not path.is_absolute() and ".." not in path.parts and bool(path.parts)


def fetch_archive() -> bytes:
    request = urllib.request.Request(URL, headers={"User-Agent": "WISE-CITY-RP-asset-import/1.0"})
    with urllib.request.urlopen(request, timeout=90) as response:
        payload = response.read(20 * 1024 * 1024 + 1)
    if len(payload) > 20 * 1024 * 1024:
        raise RuntimeError("Animation archive exceeds the 20 MiB safety limit")
    digest = hashlib.sha256(payload).hexdigest()
    if digest != SHA256:
        raise RuntimeError(f"Animation archive checksum mismatch: {digest}")
    return payload


def install() -> dict:
    archive = fetch_archive()
    DEST.mkdir(parents=True, exist_ok=True)
    extracted = []
    seen_paths = set()
    with tempfile.TemporaryDirectory(prefix="wise-city-animations-") as temp:
        archive_path = Path(temp) / "animations.zip"
        archive_path.write_bytes(archive)
        with zipfile.ZipFile(archive_path) as bundle:
            for member in bundle.infolist():
                if member.is_dir():
                    continue
                if not safe_member(member.filename):
                    raise RuntimeError(f"Unsafe archive path rejected: {member.filename}")
                suffix = Path(member.filename).suffix.lower()
                if suffix not in {".glb", ".gltf"}:
                    continue
                member_path = PurePosixPath(member.filename)
                relative_parts = member_path.parts[1:] if len(member_path.parts) > 1 else member_path.parts
                if not relative_parts:
                    continue
                relative_path = Path(*relative_parts)
                relative_key = relative_path.as_posix()
                if relative_key in seen_paths:
                    raise RuntimeError(f"Duplicate animation path in archive: {relative_key}")
                seen_paths.add(relative_key)
                target = DEST / relative_path
                data = bundle.read(member)
                if len(data) < 20:
                    raise RuntimeError(f"Invalid animation payload: {member.filename}")
                if suffix == ".glb":
                    version, declared_length = struct.unpack("<II", data[4:12])
                    if data[:4] != b"glTF" or version != 2 or declared_length != len(data):
                        raise RuntimeError(f"Invalid GLB header/length: {member.filename}")
                digest = hashlib.sha256(data).hexdigest()
                if target.exists():
                    existing_data = target.read_bytes()
                    # A no-LFS checkout contains pointer text, not the GLB payload.
                    if existing_data.startswith(b"version https://git-lfs.github.com/spec/v1"):
                        target.write_bytes(data)
                    else:
                        existing_digest = hashlib.sha256(existing_data).hexdigest()
                        if existing_digest != digest:
                            raise RuntimeError(f"Existing animation differs from pinned archive: {relative_key}")
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
                extracted.append({
                    "file": target.relative_to(ROOT).as_posix(),
                    "source_member": member.filename,
                    "size_bytes": len(data),
                    "sha256": digest,
                })
    if not extracted:
        raise RuntimeError("No GLB/GLTF animation files were found in the pinned archive")
    extracted.sort(key=lambda item: item["file"])
    (DEST / "LICENSE_CC0.txt").write_text(LICENSE, encoding="utf-8")
    manifest = {
        "schema": "wise-city-animation-pack-v1",
        "source": "KinemIQ/free-game-animations",
        "release": "v1.0",
        "license": "CC0-1.0",
        "archive_sha256": SHA256,
        "asset_count": len(extracted),
        "assets": extracted,
        "integration_status": "imported_files_pending_rig_compatibility_and_gameplay_binding",
        "note": "Files are downloaded and checksum-verified; do not mark character animation gameplay complete until Godot confirms rig compatibility and clips are bound to the player/NPC animation state machines.",
    }
    (DEST / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Imported {len(extracted)} checksum-verified CC0 animation files into {DEST.relative_to(ROOT)}")
    return manifest


if __name__ == "__main__":
    install()
