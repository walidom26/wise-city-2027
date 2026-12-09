#!/usr/bin/env python3
"""Import a large, curated CC0 audio batch for WISE CITY RP."""
from __future__ import annotations
import hashlib, json, pathlib, shutil, subprocess, urllib.request

ROOT = pathlib.Path("assets/audio/library")
AUDIO_EXTS = {".ogg", ".wav", ".mp3", ".flac", ".aiff", ".aif"}

def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "WISE-CITY-RP-Audio-Importer/1.0"})
    with urllib.request.urlopen(req, timeout=90) as r:
        if r.status != 200:
            raise RuntimeError(f"HTTP {r.status}: {url}")
        data = r.read()
    if len(data) < 256:
        raise RuntimeError(f"Downloaded file is unexpectedly small: {url}")
    return data

def digest(path: pathlib.Path) -> dict:
    raw = path.read_bytes()
    return {"path": path.as_posix(), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

ROOT.mkdir(parents=True, exist_ok=True)
records = []
# GitHub mirror contains the original Kenney UI Audio + Interface Sounds packs (152 CC0 files).
mirror = pathlib.Path("/tmp/wise-city-audio-mirror")
if mirror.exists():
    shutil.rmtree(mirror)
subprocess.run(["git", "clone", "--depth", "1", "https://github.com/GeorgeQLe/assets-sfx-ui.git", str(mirror)], check=True)
src_assets = mirror / "assets" / "kenney"
dst_assets = ROOT / "kenney"
if not src_assets.exists():
    raise RuntimeError("Expected Kenney audio directory is missing from the public mirror.")
for source in src_assets.rglob("*"):
    if not source.is_file() or source.suffix.lower() not in AUDIO_EXTS:
        continue
    rel = source.relative_to(src_assets)
    target = dst_assets / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    item = digest(target)
    item.update({"source": "Kenney", "source_pack": rel.parts[0] if len(rel.parts) > 1 else "kenney-ui", "license": "CC0-1.0"})
    records.append(item)
# Preserve original upstream license files.
license_src = mirror / "LICENSES"
if license_src.exists():
    license_dst = ROOT / "kenney" / "LICENSES"
    shutil.copytree(license_src, license_dst, dirs_exist_ok=True)
(ROOT / "kenney" / "SOURCE.txt").write_text(
    "Source mirror: https://github.com/GeorgeQLe/assets-sfx-ui\n"
    "Original creator: Kenney (kenney.nl)\n"
    "Source packs: Kenney Interface Sounds (100) and UI Audio (50/52 listed)\n"
    "License: CC0-1.0. Keep the upstream license files in LICENSES/.\n",
    encoding="utf-8")


manifest = {
    "schema": "wise-city-audio-library-v56",
    "status": "imported_by_github_actions",
    "downloaded_file_count": len(records),
    "source_packs": [
        {"name": "Kenney Interface Sounds", "source": "https://kenney.nl/assets/interface-sounds", "mirror": "https://github.com/GeorgeQLe/assets-sfx-ui", "license": "CC0-1.0"},
        {"name": "Kenney UI Audio", "source": "https://kenney.nl/assets/ui-audio", "mirror": "https://github.com/GeorgeQLe/assets-sfx-ui", "license": "CC0-1.0"},
    ],
    "files": records,
}
(ROOT / "audio_manifest_v56.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Imported {len(records)} audio files.")
if len(records) < 100:
    raise SystemExit("Audio batch unexpectedly small; refusing to report success.")
