#!/usr/bin/env python3
"""Fetch the pinned Godot-LiveKit v0.4.0 release and verify its Android arm64 payload."""
from __future__ import annotations

import hashlib
import re
import tempfile
from pathlib import Path
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
URL = "https://github.com/NodotProject/godot-livekit/releases/download/v0.4.0/godot-livekit-release.zip"
EXPECTED_SHA256 = "8e4bb075f151b4930444baaaa4f25fe8fad8a51cbcec50c4d8692a935e589bed"
PREFIX = "addons/godot-livekit/"
REQUIRED = (
    "godot-livekit.gdextension",
    "bin/libgodot-livekit.android.arm64.so",
    "bin/android-arm64/liblivekit.so",
    "bin/android-arm64/liblivekit_ffi.so",
    "bin/libwebrtc.jar",
)


def enforce_non_reloadable(extension_file: Path) -> None:
    """Disable hot reload for the pinned prebuilt extension binary."""
    lines = extension_file.read_text(encoding="utf-8").splitlines()
    config_sections = [i for i, line in enumerate(lines) if line.strip() == "[configuration]"]
    if len(config_sections) != 1:
        raise SystemExit("LiveKit GDExtension must contain exactly one [configuration] section")

    section_start = config_sections[0]
    section_end = next(
        (i for i in range(section_start + 1, len(lines)) if lines[i].strip().startswith("[")),
        len(lines),
    )
    setting_lines = [
        i for i in range(section_start + 1, section_end)
        if re.match(r"^\s*reloadable\s*=", lines[i])
    ]
    if len(setting_lines) > 1:
        raise SystemExit("LiveKit GDExtension contains duplicate reloadable settings")
    if setting_lines:
        lines[setting_lines[0]] = "reloadable = false"
    else:
        lines.insert(section_start + 1, "reloadable = false")
    extension_file.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    print("Downloading pinned Godot-LiveKit v0.4.0 (Android arm64)...", flush=True)
    request = urllib.request.Request(URL, headers={"User-Agent": "WISE-CITY-RP-build"})
    with tempfile.NamedTemporaryFile(prefix="wise-city-livekit-", suffix=".zip", delete=False) as temporary:
        archive_path = Path(temporary.name)
        digest = hashlib.sha256()
        with urllib.request.urlopen(request, timeout=180) as response:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                temporary.write(chunk)
                digest.update(chunk)
    actual = digest.hexdigest()
    if actual != EXPECTED_SHA256:
        archive_path.unlink(missing_ok=True)
        raise SystemExit(f"LiveKit release checksum mismatch: {actual}")

    target = ROOT / "addons" / "godot-livekit"
    target.mkdir(parents=True, exist_ok=True)
    try:
        archive = zipfile.ZipFile(archive_path)
        names = set(archive.namelist())
        for relative in REQUIRED:
            if PREFIX + relative not in names:
                raise SystemExit(f"LiveKit release is missing required Android file: {relative}")
        for info in archive.infolist():
            if not info.filename.startswith(PREFIX) or info.is_dir():
                continue
            relative = info.filename[len(PREFIX):]
            destination = (target / relative).resolve()
            if target.resolve() not in destination.parents:
                raise SystemExit("Unsafe path in LiveKit release archive")
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(archive.read(info))
        archive.close()
    finally:
        archive_path.unlink(missing_ok=True)

    for relative in REQUIRED:
        if not (target / relative).is_file() or (target / relative).stat().st_size == 0:
            raise SystemExit(f"LiveKit Android payload did not extract correctly: {relative}")
    enforce_non_reloadable(target / "godot-livekit.gdextension")
    print("PASS: LiveKit v0.4.0 checksum, Android arm64 libraries, and non-reloadable config verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
