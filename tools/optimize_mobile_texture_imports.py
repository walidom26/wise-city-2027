#!/usr/bin/env python3
"""Apply mobile-friendly VRAM compression to imported 3D model textures.

Only texture importer settings under assets/models are changed. UI textures and
source image files remain untouched. Godot's Android GLES3 export uses ETC2
when textures/vram_compression/import_etc2_astc is enabled.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path


TEXTURE_IMPORTER = re.compile(r'^importer="texture"$', re.MULTILINE)
MODE_LINE = re.compile(r"^compress/mode=\d+$", re.MULTILINE)
MIPMAP_LINE = re.compile(r"^mipmaps/generate=(?:true|false)$", re.MULTILINE)
HIGH_QUALITY_LINE = re.compile(r"^compress/high_quality=(?:true|false)$", re.MULTILINE)


def optimize_import_text(source: str) -> tuple[str, bool]:
    if not TEXTURE_IMPORTER.search(source):
        return source, False
    if not re.search(r"^\[params\]$", source, re.MULTILINE):
        raise ValueError("Texture import file is missing its [params] section")
    if not MODE_LINE.search(source):
        raise ValueError("Texture import file is missing compress/mode")
    updated = MODE_LINE.sub("compress/mode=2", source, count=1)
    if MIPMAP_LINE.search(updated):
        updated = MIPMAP_LINE.sub("mipmaps/generate=true", updated, count=1)
    else:
        updated = updated.replace("[params]\n", "[params]\nmipmaps/generate=true\n", 1)
    if HIGH_QUALITY_LINE.search(updated):
        # Compatibility renderer uses ETC2 on mobile; ASTC high-quality mode
        # is unavailable there, so keep the supported ETC2 path deterministic.
        updated = HIGH_QUALITY_LINE.sub("compress/high_quality=false", updated, count=1)
    return updated, updated != source


def optimize_tree(root: Path) -> tuple[int, int]:
    if not root.is_dir():
        raise FileNotFoundError(f"Texture import root does not exist: {root}")
    scanned = changed = 0
    for path in sorted(root.rglob("*.import")):
        source = path.read_text(encoding="utf-8")
        if not TEXTURE_IMPORTER.search(source):
            continue
        scanned += 1
        optimized, did_change = optimize_import_text(source)
        if did_change:
            path.write_text(optimized, encoding="utf-8", newline="\n")
            changed += 1
    if scanned == 0:
        raise RuntimeError(f"No imported 3D textures found under {root}")
    return scanned, changed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("assets/models"))
    args = parser.parse_args()
    scanned, changed = optimize_tree(args.root)
    print(f"Texture import settings scanned: {scanned}")
    print(f"Texture imports switched to VRAM compression: {changed}")
    print("Android GLES3 uses ETC2; 2D/UI assets outside assets/models are unchanged.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
