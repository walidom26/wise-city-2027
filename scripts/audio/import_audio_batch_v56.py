#!/usr/bin/env python3
"""Import a curated CC0 audio library batch for WISE CITY RP."""
from __future__ import annotations
import hashlib, io, json, pathlib, shutil, subprocess, urllib.request, zipfile

ROOT = pathlib.Path("assets/audio/library")
AUDIO_EXTS = {".ogg", ".wav", ".mp3", ".flac", ".aiff", ".aif"}

def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "WISE-CITY-RP-Audio-Importer/1.0"})
    with urllib.request.urlopen(req, timeout=90) as r:
        if r.status != 200:
            raise RuntimeError("HTTP " + str(r.status) + ": " + url)
        data = r.read()
    if len(data) < 256:
        raise RuntimeError("Downloaded file is unexpectedly small: " + url)
    return data

def digest(path: pathlib.Path) -> dict:
    raw = path.read_bytes()
    return {"path": path.as_posix(), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

ROOT.mkdir(parents=True, exist_ok=True)
records = []
# Public mirror of Kenney Interface Sounds + UI Audio, CC0-1.0.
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
license_src = mirror / "LICENSES"
if license_src.exists():
    shutil.copytree(license_src, ROOT / "kenney" / "LICENSES", dirs_exist_ok=True)
(ROOT / "kenney" / "SOURCE.txt").write_text(
    "Source mirror: https://github.com/GeorgeQLe/assets-sfx-ui\n"
    "Original creator: Kenney (kenney.nl)\n"
    "Source packs: Interface Sounds and UI Audio\nLicense: CC0-1.0\n",
    encoding="utf-8")

# Additional soundbanks with CC0 labels on each bank page.
BANKS = [
    ("foley-weather-environment", "https://www.instrictlogic.com/soundbank/pack.php?bank=2dbd2ff076b2fc2313d680b1", 100),
    ("everyday-foley-mechanical", "https://www.instrictlogic.com/soundbank/pack.php?bank=03d5f8b05977d92717018de6", 100),
    ("interface-clicks-notifications", "https://www.instrictlogic.com/soundbank/pack.php?bank=26bde112da8be128d936170f", 100),
    ("material-impacts-footsteps", "https://www.instrictlogic.com/soundbank/pack.php?bank=2362a2f7a55426bf0677c3ff", 128),
    ("rpg-foley-equipment-doors", "https://www.instrictlogic.com/soundbank/pack.php?bank=35e3d0a12f79738734322ecb", 49),
]
bank_results = []
for bank_name, bank_url, expected_count in BANKS:
    bank_dir = ROOT / "instrictlogic" / bank_name
    bank_dir.mkdir(parents=True, exist_ok=True)
    try:
        archive = fetch(bank_url)
        with zipfile.ZipFile(io.BytesIO(archive)) as zf:
            imported = 0
            for info in zf.infolist():
                if info.is_dir():
                    continue
                rel = pathlib.PurePosixPath(info.filename)
                if rel.is_absolute() or ".." in rel.parts:
                    continue
                if rel.suffix.lower() not in AUDIO_EXTS:
                    if rel.suffix.lower() in {".txt", ".md", ".license"}:
                        out = bank_dir.joinpath(*rel.parts)
                        out.parent.mkdir(parents=True, exist_ok=True)
                        out.write_bytes(zf.read(info))
                    continue
                out = bank_dir.joinpath(*rel.parts)
                out.parent.mkdir(parents=True, exist_ok=True)
                raw = zf.read(info)
                if len(raw) < 128:
                    continue
                out.write_bytes(raw)
                item = digest(out)
                item.update({"source": "InstrictLogic soundbank", "source_pack": bank_name, "source_url": bank_url, "license": "CC0-1.0"})
                records.append(item)
                imported += 1
        (bank_dir / "SOURCE_LICENSE.txt").write_text(
            "Soundbank: " + bank_name + "\nSource: " + bank_url + "\nLicense: CC0-1.0 as stated on the source bank page.\n",
            encoding="utf-8")
        bank_results.append({"name": bank_name, "expected_audio_files": expected_count, "downloaded_audio_files": imported, "status": "downloaded"})
    except Exception as exc:
        bank_results.append({"name": bank_name, "expected_audio_files": expected_count, "status": "failed", "error": str(exc)[:500]})
        print("WARNING: " + bank_name + " could not be imported: " + str(exc))

manifest = {
    "schema": "wise-city-audio-library-v56",
    "status": "imported_by_github_actions",
    "downloaded_file_count": len(records),
    "additional_soundbanks": bank_results,
    "source_packs": [
        {"name": "Kenney Interface Sounds", "source": "https://kenney.nl/assets/interface-sounds", "mirror": "https://github.com/GeorgeQLe/assets-sfx-ui", "license": "CC0-1.0"},
        {"name": "Kenney UI Audio", "source": "https://kenney.nl/assets/ui-audio", "mirror": "https://github.com/GeorgeQLe/assets-sfx-ui", "license": "CC0-1.0"},
        *[{"name": n, "source": u, "expected_audio_files": c, "license": "CC0-1.0"} for n, u, c in BANKS],
    ],
    "files": records,
}
(ROOT / "audio_manifest_v56.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("Imported " + str(len(records)) + " audio files.")
if len(records) < 250:
    raise SystemExit("Audio batch unexpectedly small; refusing to report success.")
