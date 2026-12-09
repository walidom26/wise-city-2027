from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from tools.build_content_manifest import build_manifest


def test_manifest_contains_exact_size_hash_and_runtime_destination(tmp_path: Path):
    package = tmp_path / "wise-city-content.pck"
    package.write_bytes(b"WISE CITY test package bytes")

    manifest = build_manifest(
        package,
        "city-world",
        "https://cdn.example.invalid/wise-city/content",
        "0.63.0",
    )

    entry = manifest["packages"][0]
    assert manifest["schema_version"] == 1
    assert manifest["game_version"] == "0.63.0"
    assert entry["id"] == "city-world"
    assert entry["url"] == "https://cdn.example.invalid/wise-city/content/wise-city-content.pck"
    assert entry["path"] == "user://game_data/city-world.pck"
    assert entry["size"] == package.stat().st_size
    assert entry["sha256"] == hashlib.sha256(package.read_bytes()).hexdigest()


@pytest.mark.parametrize("package_id", ["../city", "city/world", "bad id", ""])
def test_manifest_rejects_unsafe_package_ids(tmp_path: Path, package_id: str):
    package = tmp_path / "content.pck"
    package.write_bytes(b"pck")
    with pytest.raises(ValueError, match="Package id"):
        build_manifest(package, package_id, "https://cdn.example.invalid/game", "0.63.0")


@pytest.mark.parametrize(
    "url",
    [
        "http://cdn.example.invalid/game",
        "https://user:password@cdn.example.invalid/game",
        "https://cdn.example.invalid/game?token=secret",
        "https://cdn.example.invalid/game#fragment",
        "not-a-url",
    ],
)
def test_manifest_rejects_non_public_or_unsafe_cdn_urls(tmp_path: Path, url: str):
    package = tmp_path / "content.pck"
    package.write_bytes(b"pck")
    with pytest.raises(ValueError, match="HTTPS"):
        build_manifest(package, "city-world", url, "0.63.0")


def test_manifest_rejects_missing_or_wrong_extension_package(tmp_path: Path):
    with pytest.raises(ValueError, match="existing .pck"):
        build_manifest(tmp_path / "missing.pck", "city-world", "https://cdn.example.invalid", "0.63.0")
    wrong = tmp_path / "content.zip"
    wrong.write_bytes(b"not a pck")
    with pytest.raises(ValueError, match="existing .pck"):
        build_manifest(wrong, "city-world", "https://cdn.example.invalid", "0.63.0")


def test_manifest_rejects_blank_game_version(tmp_path: Path):
    package = tmp_path / "content.pck"
    package.write_bytes(b"pck")
    with pytest.raises(ValueError, match="Game version"):
        build_manifest(package, "city-world", "https://cdn.example.invalid", "  ")
