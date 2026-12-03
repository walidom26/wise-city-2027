#!/usr/bin/env python3
"""Fetch and verify the CC-BY civilian NPC and interior seating packs from Vinish."""
from __future__ import annotations

import hashlib
import json
import re
import struct
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
USER_AGENT = "WISE-CITY-RP-asset-import/1.0"
CASUAL_URL = "https://vinish-models.pages.dev/casual-people/casual-people.zip"
CHAIRS_URL = "https://vinish-models.pages.dev/chairs/chairs.zip"
SOFAS_URL = "https://vinish-models.pages.dev/sofas/sofas.zip"
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
ATTRIBUTION = "Models by vinish.dev (https://vinish.dev/free-3d-models/), CC BY 4.0"

CASUAL_IDS = {
    "man-in-hoodie", "woman-in-summer-dress", "man-in-shorts-and-cap",
    "woman-in-denim-jacket", "man-in-flannel-shirt",
    "woman-in-oversized-sweater", "older-man-in-cardigan",
    "woman-in-puffer-jacket", "man-with-backpack", "woman-in-dungarees",
    "man-in-polo-shirt", "woman-in-tracksuit",
}
CHAIR_IDS = {
    "rocking-chair", "wingback-chair", "folding-chair", "bentwood-chair",
    "windsor-chair", "ladder-back-chair", "adirondack-chair", "director-chair",
    "stacking-chair", "counter-stool", "deck-chair", "papasan-chair",
    "high-chair", "gaming-chair",
}
SOFA_IDS = {
    "two-seat-sofa", "corner-sofa", "tufted-leather-sofa", "sofa-bed",
    "recliner-sofa", "mid-century-sofa", "curved-velvet-sofa",
    "camelback-sofa", "chaise-longue", "futon-sofa", "modular-sofa",
    "rattan-outdoor-sofa",
}


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def download(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    last_error = None
    for _attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                data = response.read(80 * 1024 * 1024 + 1)
            if len(data) > 80 * 1024 * 1024:
                raise ValueError(f"Archive exceeds 80 MiB safety limit: {url}")
            return data
        except Exception as exc:
            last_error = exc
    raise RuntimeError(f"Could not download {url}: {last_error}")


def validate_glb(data: bytes, label: str, *, animated: bool = False, attributed: bool = False) -> str:
    if len(data) < 100_000 or data[:4] != b"glTF":
        raise ValueError(f"Invalid or incomplete GLB payload: {label}")
    version, declared_length = struct.unpack("<II", data[4:12])
    if version != 2 or declared_length != len(data):
        raise ValueError(f"Invalid GLB 2.0 version/length: {label}")
    lower = data.lower()
    if animated and not all(clip in lower for clip in (b"idle", b"walk", b"run")):
        raise ValueError(f"Missing embedded Idle/Walk/Run clips: {label}")
    if attributed and b"vinish.dev" not in lower:
        raise ValueError(f"Missing embedded vinish.dev attribution: {label}")
    return hashlib.sha256(data).hexdigest()


def extract_pack(archive_bytes: bytes, expected: set[str], destination: Path,
                 *, animated: bool = False, attributed: bool = False) -> list[dict]:
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".zip") as temporary:
        temporary.write(archive_bytes)
        temporary.flush()
        with zipfile.ZipFile(temporary.name) as archive:
            candidates = {}
            for info in archive.infolist():
                if info.is_dir() or not info.filename.lower().endswith(".glb"):
                    continue
                key = slug(Path(info.filename).stem)
                if key in expected:
                    if key in candidates:
                        raise ValueError(f"Duplicate GLB in source archive: {key}")
                    candidates[key] = info
            missing = sorted(expected - set(candidates))
            if missing:
                raise ValueError("Source archive missing models: " + ", ".join(missing))
            records = []
            for key in sorted(expected):
                data = archive.read(candidates[key])
                digest = validate_glb(data, key, animated=animated, attributed=attributed)
                target = destination / f"{key}.glb"
                target.write_bytes(data)
                records.append({"id": key, "file": target.name, "bytes": len(data), "sha256": digest})
            return records


def write_license(folder: Path, title: str) -> None:
    (folder / "LICENSE.txt").write_text(
        f"{title}\n\nCreative Commons Attribution 4.0 International (CC BY 4.0).\n"
        "Creator: vinish.dev\n"
        "Source: https://vinish.dev/free-3d-models/\n"
        f"License: {LICENSE_URL}\n"
        f"Attribution: {ATTRIBUTION}\n"
        "Original GLB copyright metadata is preserved. Modifications, if any, must be noted.\n",
        encoding="utf-8",
    )


def install_casual_people() -> dict:
    folder = ROOT / "assets/models/user_pack/vinish_casual_people"
    records = extract_pack(download(CASUAL_URL), CASUAL_IDS, folder, animated=True)
    manifest = {
        "schema": "wise-city-casual-npc-pack-v1",
        "provider": "vinish.dev",
        "source_url": "https://vinish.dev/free-3d-models/casual-people",
        "download_url": CASUAL_URL,
        "license": "CC BY 4.0",
        "license_url": LICENSE_URL,
        "attribution": ATTRIBUTION,
        "rig": "Shared 17-bone humanoid rig",
        "embedded_animations": ["Idle", "Walk", "Run"],
        "usage": "Full-body civilian crowd/NPC models with clothing included; not modular wearable clothing for the player avatar.",
        "count": len(records),
        "models": records,
    }
    (folder / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_license(folder, "Vinish civilian NPC models")
    (folder / "README_AR.md").write_text(
        "# شخصيات مدنية جاهزة للـNPC\n\n"
        "تحتوي الحزمة على 12 شخصية كاملة بملابس مدنية مختلفة، وهي نماذج أجسام كاملة وليست قطع ملابس قابلة للتركيب على شخصية اللاعب. "
        "تشترك في هيكل عظمي بشري من 17 عظمة وتتضمن حركات Idle وWalk وRun. "
        "الترخيص CC BY 4.0 ويتطلب نسبة العمل إلى vinish.dev؛ راجع LICENSE.txt وmanifest.json.\n",
        encoding="utf-8",
    )
    return manifest


def install_furniture_pack(category: str, url: str, expected: set[str]) -> dict:
    folder = ROOT / "assets/models/user_pack/vinish_interior_furniture" / category
    records = extract_pack(download(url), expected, folder, attributed=True)
    return {
        "count": len(records),
        "source_url": f"https://vinish.dev/free-3d-models/{category}",
        "license": "CC BY 4.0",
        "models": [record["id"] for record in records],
        "sha256": {record["id"]: record["sha256"] for record in records},
        "bytes": {record["id"]: record["bytes"] for record in records},
    }


def install_furniture() -> dict:
    root = ROOT / "assets/models/user_pack/vinish_interior_furniture"
    packs = {
        "chairs": install_furniture_pack("chairs", CHAIRS_URL, CHAIR_IDS),
        "sofas": install_furniture_pack("sofas", SOFAS_URL, SOFA_IDS),
    }
    manifest = {
        "schema": "wise-city-interior-furniture-v1",
        "provider": "vinish.dev",
        "license": "CC BY 4.0",
        "license_url": LICENSE_URL,
        "attribution": ATTRIBUTION,
        "packs": packs,
        "usage": "Real-scale indoor and outdoor seating props; preserve credit and note modifications.",
    }
    (root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_license(root, "Vinish interior furniture models")
    (root / "README_AR.md").write_text(
        "# أثاث داخلي وخارجي واقعي\n\n"
        "تضم الحزمة 14 كرسياً و12 أريكة/كنبة بأحجام حقيقية وخامات خشب وقماش ومعدن وجلد ومخمل. "
        "تم فحص ترويسة GLB 2.0 ونسبة المصدر داخل كل ملف. "
        "الترخيص CC BY 4.0 ويتطلب نسبة vinish.dev؛ راجع LICENSE.txt وmanifest.json.\n",
        encoding="utf-8",
    )
    return manifest


def main() -> None:
    casual = install_casual_people()
    furniture = install_furniture()
    casual_bytes = sum(record["bytes"] for record in casual["models"])
    furniture_bytes = sum(
        int(size)
        for pack in furniture["packs"].values()
        for size in pack["bytes"].values()
    )
    print(
        f"Vinish CC-BY pack verified: {casual['count']} animated civilians + "
        f"{furniture['packs']['chairs']['count']} chairs + {furniture['packs']['sofas']['count']} sofas; "
        f"{(casual_bytes + furniture_bytes) / (1024 * 1024):.1f} MiB"
    )


if __name__ == "__main__":
    main()
