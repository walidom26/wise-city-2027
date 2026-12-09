#!/usr/bin/env python3
"""Fetch a curated, verified CC0 GLB batch for WISE CITY RP.

The source models are static NPC display meshes (not rigged player characters).
Each file is checked against its published byte size and the GLB 2.0 container
header before it is placed in the Godot project.
"""
from __future__ import annotations

import json
import struct
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "assets" / "models" / "role_npcs"
ASSETS = [
    {
        "id": "civilian_realistic_male",
        "file": "civilian_realistic_male.glb",
        "role": "civilian",
        "source_name": "Realistic Human",
        "source_page": "https://mint.gg/free-3d-models/realistic-human",
        "url": "https://cdn.mint.gg/owned-artifacts/66a66d41a30b6a5bd779dc4ee29fdd227531e837ae01ad8a8e3ba9b9f8fb3c6b",
        "bytes": 1327104,
        "triangles": 19602,
    },
    {
        "id": "mechanic",
        "file": "mechanic.glb",
        "role": "mechanic",
        "source_name": "Auto Mechanic Character",
        "source_page": "https://mint.gg/free-3d-models/auto-mechanic-character",
        "url": "https://cdn.mint.gg/owned-artifacts/7c51d29f645306b2ca4e3b736fb069bd54c650873c0419fb5510ba631ecf1237",
        "bytes": 1300344,
        "triangles": 19144,
    },
    {
        "id": "bus_driver",
        "file": "bus_driver.glb",
        "role": "transport",
        "source_name": "Bus Driver Character",
        "source_page": "https://mint.gg/free-3d-models/bus-driver-character",
        "url": "https://cdn.mint.gg/owned-artifacts/85e56a61892f83236879d6a7f4ae7987fc717bde3c36ede7c6796bb03d358536",
        "bytes": 1282356,
        "triangles": 19794,
    },
    {
        "id": "construction_worker",
        "file": "construction_worker.glb",
        "role": "construction",
        "source_name": "Construction Worker Character",
        "source_page": "https://mint.gg/free-3d-models/construction-worker-character",
        "url": "https://cdn.mint.gg/owned-artifacts/c84328c69e23540cc8821f44fba8da12a90570484d992736dbd5d259fdf574e6",
        "bytes": 2231244,
        "triangles": 18942,
    },
    {
        "id": "female_doctor",
        "file": "female_doctor.glb",
        "role": "ems",
        "source_name": "Female Doctor Character",
        "source_page": "https://mint.gg/free-3d-models/female-doctor-character",
        "url": "https://cdn.mint.gg/owned-artifacts/934d5ba93ebb1a94207e4f3a4f52276a7b2d0a74fc3ba0f1542c9e8ce3ccbed5",
        "bytes": 1527308,
        "triangles": 19650,
    },
    {
        "id": "army_soldier",
        "file": "army_soldier.glb",
        "role": "army",
        "source_name": "Soldier in Camouflage Uniform",
        "source_page": "https://mint.gg/free-3d-models/soldier-in-camouflage-uniform",
        "url": "https://cdn.mint.gg/owned-artifacts/1afe19cacd0a333a388fd45e1f1b75c1416935eeb98c1f1ec3a2ce1e836c2b7b",
        "bytes": 2129528,
        "triangles": 19654,
    },
    {
        "id": "traffic_police",
        "file": "traffic_police.glb",
        "role": "police",
        "source_name": "Traffic Police Officer",
        "source_page": "https://mint.gg/free-3d-models/traffic-police-officer",
        "url": "https://cdn.mint.gg/owned-artifacts/44e566fc31346642b6e381babcd63acfb05c7a50704660449991ff13076f739a",
        "bytes": 1497340,
        "triangles": 19320,
    },
    {
        "id": "swat_officer",
        "file": "swat_officer.glb",
        "role": "swat",
        "source_name": "SWAT Police Officer",
        "source_page": "https://mint.gg/free-3d-models/swat-police-officer",
        "url": "https://cdn.mint.gg/owned-artifacts/2b48e7a26f2fd90542a1c007d9a2e4749cd6029af47c6495d68caa8bee3fc79b",
        "bytes": 1202600,
        "triangles": 19984,
    },
]


def validate_glb(data: bytes, expected_size: int, label: str) -> None:
    if len(data) != expected_size:
        raise ValueError(f"{label}: expected {expected_size} bytes, received {len(data)}")
    if len(data) < 20 or data[:4] != b"glTF":
        raise ValueError(f"{label}: invalid GLB magic/header")
    version, declared_length = struct.unpack("<II", data[4:12])
    if version != 2 or declared_length != len(data):
        raise ValueError(f"{label}: invalid GLB 2.0 version or declared length")


def fetch_asset(asset: dict) -> dict:
    target = DEST / asset["file"]
    if target.is_file():
        data = target.read_bytes()
        try:
            validate_glb(data, asset["bytes"], asset["file"])
            return {**asset, "status": "already-present"}
        except ValueError:
            target.unlink()

    request = urllib.request.Request(
        asset["url"],
        headers={"User-Agent": "WISE-CITY-RP-CC0-AssetFetcher/1.0"},
    )
    last_error = None
    for attempt in range(1, 4):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                data = response.read()
            validate_glb(data, asset["bytes"], asset["file"])
            target.write_bytes(data)
            print(f"PASS {asset['file']}: {len(data)} bytes, {asset['triangles']} triangles")
            return {**asset, "status": "downloaded"}
        except (OSError, urllib.error.URLError, ValueError) as exc:
            last_error = exc
            if attempt < 3:
                time.sleep(attempt * 2)
    raise RuntimeError(f"Could not fetch {asset['source_name']}: {last_error}")


def main() -> int:
    DEST.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema": "wise-city-role-npc-assets-v1",
        "license": "CC0-1.0",
        "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
        "notice": (
            "These are static, posed NPC display models. They do not contain "
            "skeletons, skin weights, or animation clips and must not replace "
            "the rigged player/crowd character pipeline."
        ),
        "assets": [],
    }
    try:
        for asset in ASSETS:
            result = fetch_asset(asset)
            result.pop("url", None)
            result["license"] = "CC0-1.0"
            result["rigged"] = False
            result["animated"] = False
            manifest["assets"].append(result)
    except Exception as exc:
        print(f"ASSET BATCH FAILED: {exc}", file=sys.stderr)
        return 1

    manifest_path = DEST / "ASSET_MANIFEST.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    total_bytes = sum(item["bytes"] for item in ASSETS)
    print(
        f"PASS: {len(ASSETS)} verified CC0 GLB NPC models, "
        f"{sum(item['triangles'] for item in ASSETS):,} triangles, "
        f"{total_bytes:,} bytes total"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
