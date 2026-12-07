#!/usr/bin/env python3
"""Import only the CC0 generated GLB/data outputs from CharacterCreator.

The upstream generator code is GPL-3.0-or-later and is deliberately NOT copied.
Each downloaded file is pinned to an upstream Git commit, Git blob SHA-1 and
exact byte size. GLBs are checked as valid glTF 2.0 payloads.
"""
from __future__ import annotations

import hashlib
import json
import struct
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tools" / "charactercreator_assets.json"
MANIFEST_OUT = ROOT / "assets" / "models" / "characters" / "charactercreator_cc0" / "import_manifest.json"


def git_blob_sha1(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def fetch(record: dict) -> bytes:
    request = urllib.request.Request(
        str(record["url"]),
        headers={"User-Agent": "WISE-CITY-RP-CC0-Character-Asset-Importer/1.0"},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        data = response.read(int(record["size"]) + 1)
    if len(data) != int(record["size"]):
        raise ValueError(f"{record['name']}: byte count mismatch ({len(data)})")
    actual_git_sha = git_blob_sha1(data)
    if actual_git_sha != str(record["git_blob_sha"]):
        raise ValueError(f"{record['name']}: upstream Git blob SHA-1 mismatch")
    if str(record["license"]) != "CC0-1.0":
        raise ValueError(f"{record['name']}: non-CC0 asset rejected")
    if str(record["name"]).endswith(".glb"):
        if len(data) < 20 or data[:4] != b"glTF":
            raise ValueError(f"{record['name']}: invalid GLB header")
        version, declared_length = struct.unpack("<II", data[4:12])
        if version != 2 or declared_length != len(data):
            raise ValueError(f"{record['name']}: invalid GLB v2 length")
    elif str(record["name"]).endswith(".json"):
        json.loads(data.decode("utf-8"))
    return data


def main() -> int:
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    if source.get("source_repo") != "kblood/CharacterCreator":
        raise ValueError("Unexpected upstream repository")
    if not str(source.get("source_commit", "")):
        raise ValueError("Missing pinned upstream commit")
    if not source.get("files"):
        raise ValueError("No files in source manifest")

    imported = []
    seen_hashes = set()
    for record in source["files"]:
        data = fetch(record)
        digest = hashlib.sha256(data).hexdigest()
        if digest in seen_hashes:
            raise ValueError(f"Duplicate payload in character asset batch: {record['name']}")
        seen_hashes.add(digest)
        destination = ROOT / str(record["target_path"])
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            current = destination.read_bytes()
            pointer = current.startswith(b"version https://git-lfs.github.com/spec/v1")
            if hashlib.sha256(current).hexdigest() == digest:
                pass
            elif pointer:
                destination.write_bytes(data)
            else:
                raise ValueError(f"Refusing to overwrite a different existing file: {destination}")
        else:
            destination.write_bytes(data)
        imported.append({
            "name": record["name"],
            "path": "res://" + str(record["target_path"]),
            "size": len(data),
            "git_blob_sha": record["git_blob_sha"],
            "sha256": digest,
            "license": "CC0-1.0",
            "source_url": record["url"],
        })
        print(f"PASS {record['name']}: {len(data)} bytes, SHA-256 {digest}")

    body_root = ROOT / "assets" / "models" / "characters" / "charactercreator_cc0"
    body_root.mkdir(parents=True, exist_ok=True)
    (body_root / "LICENSE_CC0.txt").write_text(
        "The imported CharacterCreator output assets in this folder and the paired "
        "clothing folder are CC0-1.0 Universal.\n"
        "Only generated output assets and JSON data are included. The upstream "
        "CharacterCreator generator code (GPL-3.0-or-later) is NOT copied into WISE CITY RP.\n"
        "Source repository: https://github.com/kblood/CharacterCreator\n"
        f"Pinned source commit: {source['source_commit']}\n"
        "See import_manifest.json for exact file hashes and source URLs.\n",
        encoding="utf-8",
    )
    report = {
        "schema": "wise-city-charactercreator-imported-assets-v1",
        "source_repo": source["source_repo"],
        "source_commit": source["source_commit"],
        "license": "CC0-1.0",
        "asset_count": len(imported),
        "glb_count": sum(1 for item in imported if item["name"].endswith(".glb")),
        "assets": imported,
    }
    MANIFEST_OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Imported and verified {len(imported)} CC0 character assets.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
