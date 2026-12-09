#!/usr/bin/env python3
"""Download a curated, license-checked audio batch for WISE CITY RP."""
from __future__ import annotations
import hashlib, json, os, pathlib, shutil, urllib.request, zipfile, io

ROOT = pathlib.Path("assets/audio/library")
AUDIO_EXTS = {".ogg", ".wav", ".mp3", ".flac", ".aiff", ".aif"}
KENNEY = [
    ("ui-audio", "https://kenney.nl/media/pages/assets/ui-audio/490d233f68-1677590494/kenney_ui-audio.zip", 50),
    ("interface-sounds", "https://kenney.nl/media/pages/assets/interface-sounds/fa43c1dd4d-1677589452/kenney_interface-sounds.zip", 100),
    ("impact-sounds", "https://kenney.nl/media/pages/assets/impact-sounds/87b4ddecda-1677589768/kenney_impact-sounds.zip", 130),
    ("sci-fi-sounds", "https://kenney.nl/media/pages/assets/sci-fi-sounds/6b296f9ecf-1677589334/kenney_sci-fi-sounds.zip", 70),
    ("digital-audio", "https://kenney.nl/media/pages/assets/digital-audio/216eac4753-1677590265/kenney_digital-audio.zip", 60),
]
RACING = {
    "countdown": "https://sfxmint.com/dl/ui-countdown-04.mp3",
    "race-start": "https://sfxmint.com/dl/feedback-start-04.mp3",
    "engine-ignition": "https://sfxmint.com/dl/car-engine-start-01.mp3",
    "engine-rev": "https://sfxmint.com/dl/car-revving-01.mp3",
    "full-throttle": "https://sfxmint.com/dl/race-car-01.mp3",
    "acceleration": "https://sfxmint.com/dl/car-acceleration-01.mp3",
    "turbo": "https://sfxmint.com/dl/turbo-blow-off-01.mp3",
    "tire-drift": "https://sfxmint.com/dl/mechanical-tire-screech-02.mp3",
    "car-pass-by": "https://sfxmint.com/dl/car-pass-by-01.mp3",
    "hard-brake": "https://sfxmint.com/dl/car-slowing-to-a-stop-01.mp3",
    "car-crash": "https://sfxmint.com/dl/car-crash-01.mp3",
    "car-horn": "https://sfxmint.com/dl/mechanical-horn-04.mp3",
    "police-siren": "https://sfxmint.com/dl/mechanical-siren-02.mp3",
    "crowd-applause": "https://sfxmint.com/dl/crowd-applause-01.mp3",
    "podium-fanfare": "https://sfxmint.com/dl/trumpet-fanfare-04.mp3",
}

def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "WISE-CITY-RP-Audio-Importer/1.0"})
    with urllib.request.urlopen(req, timeout=90) as r:
        if r.status != 200:
            raise RuntimeError(f"HTTP {r.status}: {url}")
        data = r.read()
    if len(data) < 256:
        raise RuntimeError(f"Downloaded file is unexpectedly small: {url}")
    return data

def safe_name(s: str) -> str:
    return pathlib.PurePosixPath(s).name

ROOT.mkdir(parents=True, exist_ok=True)
records = []
for pack, url, expected in KENNEY:
    dest = ROOT / "kenney" / pack
    dest.mkdir(parents=True, exist_ok=True)
    payload = fetch(url)
    with zipfile.ZipFile(io.BytesIO(payload)) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            ext = pathlib.PurePosixPath(info.filename).suffix.lower()
            if ext not in AUDIO_EXTS:
                continue
            # Keep the original folder layout, but reject traversal.
            rel = pathlib.PurePosixPath(info.filename)
            if rel.is_absolute() or ".." in rel.parts:
                continue
            out = dest.joinpath(*rel.parts)
            out.parent.mkdir(parents=True, exist_ok=True)
            raw = zf.read(info)
            if len(raw) < 128:
                continue
            out.write_bytes(raw)
            records.append({"path": out.as_posix(), "source_pack": pack, "source": "Kenney", "license": "CC0-1.0", "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
    (dest / "LICENSE_CC0.txt").write_text(
        "Kenney asset pack: " + pack + "\nLicense: Creative Commons CC0 1.0 Universal.\n"
        "Source: https://kenney.nl/assets/" + pack + "\n"
        "The upstream pack page identifies this pack as CC0. Verify the live source terms before release.\n",
        encoding="utf-8")

race_dir = ROOT / "sfxmint" / "racing"
race_dir.mkdir(parents=True, exist_ok=True)
for name, url in RACING.items():
    raw = fetch(url)
    out = race_dir / (name + ".mp3")
    out.write_bytes(raw)
    records.append({"path": out.as_posix(), "source_pack": "racing-game", "source": "SFXMint", "source_url": url, "license": "CC0-1.0", "note": "AI-generated/procedurally synthesized source sound; retain as a separate stylized layer, not a substitute for recorded engine loops.", "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
(race_dir / "LICENSE_CC0.txt").write_text(
    "SFXMint Racing Game Sound Effects Pack\nLicense: CC0 1.0 Universal; free for commercial use, no attribution required.\n"
    "Source: https://sfxmint.com/sets/racing-game\n"
    "These selected sounds are AI-generated or procedurally synthesized according to the source site.\n",
    encoding="utf-8")

manifest = {
    "schema": "wise-city-audio-library-v56",
    "status": "downloaded_by_github_actions_when_workflow_succeeds",
    "format_policy": "Keep source audio files; prefer OGG for in-game short SFX after Godot import verification. Do not convert originals in this batch.",
    "source_packs": [{"name": n, "url": "https://kenney.nl/assets/" + n, "license": "CC0-1.0", "upstream_audio_count": c} for n, _, c in KENNEY] + [{"name": "SFXMint Racing Game", "url": "https://sfxmint.com/sets/racing-game", "license": "CC0-1.0", "selected_files": len(RACING), "note": "AI-generated/procedurally synthesized"}],
    "downloaded_file_count": len(records),
    "files": records,
}
(ROOT / "audio_manifest_v56.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Imported {len(records)} audio files.")
if len(records) < 100:
    raise SystemExit("Audio batch unexpectedly small; refusing to report success.")
