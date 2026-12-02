#!/usr/bin/env python3
"""Audit WISE CITY RP 3D assets without requiring Blender or Godot.

Checks GLB headers, glTF external dependencies, Git LFS pointer leaks,
manifest paths, and declared license evidence. Uses only Python stdlib.
"""
from __future__ import annotations
import json
import struct
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
ASSET_ROOT = ROOT / "assets"
MODEL_EXTS = {".glb", ".gltf", ".fbx", ".obj"}
LFS_MAGIC = b"version https://git-lfs.github.com/spec/v1"
GLB_MAGIC = b"glTF"
errors: list[str] = []
warnings: list[str] = []
stats = {"glb": 0, "gltf": 0, "fbx": 0, "obj": 0, "lfs_pointers": 0,
         "valid_glb": 0, "manifest_refs": 0, "missing_refs": 0}

def report_error(msg: str) -> None:
    errors.append(msg)

def report_warning(msg: str) -> None:
    warnings.append(msg)

def resolve_res_path(value: str) -> Path | None:
    if not value.startswith("res://"):
        return None
    return ROOT / unquote(value[6:])

def is_license_evidence(path_value: str) -> bool:
    p = resolve_res_path(path_value)
    if p is None or not p.exists():
        return False
    if p.is_file():
        return p.stat().st_size > 0
    try:
        return any(x.is_file() and ("license" in x.name.lower() or "رخص" in x.name)
                   for x in p.iterdir())
    except OSError:
        return False

def inspect_glb(path: Path) -> None:
    try:
        with path.open("rb") as f:
            header = f.read(20)
    except OSError as exc:
        report_error(f"تعذر قراءة {path.relative_to(ROOT)}: {exc}")
        return
    if header.startswith(LFS_MAGIC):
        stats["lfs_pointers"] += 1
        report_error(f"ملف Git LFS pointer وليس GLB فعلياً: {path.relative_to(ROOT)}")
        return
    if len(header) < 12 or header[:4] != GLB_MAGIC:
        report_error(f"ترويسة GLB غير صحيحة: {path.relative_to(ROOT)}")
        return
    version, declared_length = struct.unpack("<II", header[4:12])
    actual_length = path.stat().st_size
    if version != 2:
        report_error(f"إصدار GLB غير مدعوم ({version}): {path.relative_to(ROOT)}")
    elif declared_length != actual_length:
        report_error(f"حجم GLB المعلن لا يطابق الملف: {path.relative_to(ROOT)}")
    else:
        stats["valid_glb"] += 1

def inspect_gltf(path: Path) -> None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        report_error(f"ملف glTF JSON غير صالح {path.relative_to(ROOT)}: {exc}")
        return
    for item in data.get("buffers", []):
        uri = item.get("uri", "")
        if not uri or uri.startswith("data:"):
            continue
        dep = (path.parent / unquote(uri.split("?", 1)[0])).resolve()
        if not dep.exists():
            report_error(f"ملف buffer مفقود: {path.relative_to(ROOT)} -> {uri}")
    for item in data.get("images", []):
        uri = item.get("uri", "")
        if not uri or uri.startswith("data:"):
            continue
        dep = (path.parent / unquote(uri.split("?", 1)[0])).resolve()
        if not dep.exists():
            report_error(f"صورة خامة مفقودة: {path.relative_to(ROOT)} -> {uri}")

def scan_models() -> None:
    for path in ASSET_ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in MODEL_EXTS:
            continue
        ext = path.suffix.lower()
        stats[ext[1:]] += 1
        if ext == ".glb":
            inspect_glb(path)
        elif ext == ".gltf":
            inspect_gltf(path)
        elif path.stat().st_size == 0:
            report_error(f"ملف أصل فارغ: {path.relative_to(ROOT)}")

def scan_manifests() -> None:
    for manifest in ASSET_ROOT.rglob("*.json"):
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        records = []
        for key in ("vehicles", "assets", "models", "additions", "included_assets"):
            value = data.get(key)
            if isinstance(value, list):
                records.extend(x for x in value if isinstance(x, dict))
        for record in records:
            model_path = record.get("path")
            if not model_path:
                for candidate in record.get("model_paths", []) if isinstance(record.get("model_paths"), list) else []:
                    stats["manifest_refs"] += 1
                    p = resolve_res_path(candidate)
                    if p is not None and not p.exists():
                        stats["missing_refs"] += 1
                        report_error(f"مسار نموذج غير موجود في {manifest.relative_to(ROOT)}: {candidate}")
            else:
                stats["manifest_refs"] += 1
                p = resolve_res_path(str(model_path))
                if p is not None and not p.exists():
                    stats["missing_refs"] += 1
                    report_error(f"مسار نموذج غير موجود في {manifest.relative_to(ROOT)}: {model_path}")
            license_value = record.get("license") or record.get("source_license")
            if license_value and str(license_value).startswith("res://"):
                if not is_license_evidence(str(license_value)):
                    report_warning(f"تحقق من دليل الترخيص في {manifest.relative_to(ROOT)}: {license_value}")

def main() -> int:
    if not ASSET_ROOT.exists():
        print("ERROR: assets/ directory is missing")
        return 2
    scan_models()
    scan_manifests()
    print("WISE CITY RP — 3D ASSET AUDIT")
    for key, value in stats.items():
        print(f"{key}: {value}")
    for item in warnings:
        print("WARNING:", item)
    for item in errors:
        print("ERROR:", item)
    print(f"RESULT: {'PASS' if not errors else 'FAIL'} ({len(errors)} errors, {len(warnings)} warnings)")
    return 0 if not errors else 1

if __name__ == "__main__":
    raise SystemExit(main())
