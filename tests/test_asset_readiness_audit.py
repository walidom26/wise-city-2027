#!/usr/bin/env python3
"""Unit tests for the asset payload/LFS audit."""
import base64
import struct
import zlib
import tempfile
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.asset_readiness_audit import build_report, is_lfs_pointer, is_tiny_png_swatch, validate_payload


class AssetReadinessAuditTests(unittest.TestCase):
    def test_detects_git_lfs_pointer(self):
        pointer = b"version https://git-lfs.github.com/spec/v1\noid sha256:abc\nsize 1000\n"
        self.assertTrue(is_lfs_pointer(pointer))
        self.assertIn("Git LFS pointer", validate_payload(Path("model.glb"), pointer))

    def test_accepts_well_formed_glb_container(self):
        payload = b"glTF" + struct.pack("<II", 2, 128) + bytes(116)
        self.assertIsNone(validate_payload(Path("model.glb"), payload))

    def test_rejects_invalid_glb_header(self):
        self.assertIn("invalid GLB", validate_payload(Path("model.glb"), bytes(128)))

    def test_generated_primitive_batches_are_separated_from_production_props(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for category in ["urban", "interiors", "buildings", "vehicles"]:
                prototype_dir = root / "assets/models/generated" / category
                prototype_dir.mkdir(parents=True)
                (prototype_dir / f"{category}_prototype.glb").write_bytes(
                    b"glTF" + struct.pack("<II", 2, 128) + bytes(116)
                )
            report = build_report(root)
            self.assertEqual(report["categories"]["prototype_assets"]["file_count"], 4)
            self.assertEqual(report["categories"]["props"]["file_count"], 0)
            self.assertEqual(report["categories"]["buildings"]["file_count"], 0)
            self.assertEqual(report["categories"]["vehicles"]["file_count"], 0)
            self.assertEqual(report["categories"]["interior_furniture"]["file_count"], 0)

    def test_report_exposes_missing_clothing_and_animation_categories(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vehicle_dir = root / "assets/models/vehicles"
            vehicle_dir.mkdir(parents=True)
            (vehicle_dir / "test.glb").write_bytes(
                b"glTF" + struct.pack("<II", 2, 128) + bytes(116)
            )
            report = build_report(root)
            self.assertEqual(report["asset_file_count"], 1)
            self.assertEqual(report["invalid_or_unhydrated_count"], 0)
            self.assertIn("clothing", report["missing_categories"])
            self.assertIn("animations", report["missing_categories"])
            self.assertFalse(report["production_ready"])


    def test_classifies_valid_one_pixel_png_as_palette_swatch_not_broken_asset(self):
        png = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/fQ0AAAAASUVORK5CYII="
        )
        self.assertTrue(is_tiny_png_swatch(Path("tile.png"), png))
        self.assertIsNone(validate_payload(Path("tile.png"), png))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "assets/models/props/tile.png"
            target.parent.mkdir(parents=True)
            target.write_bytes(png)
            report = build_report(root)
            self.assertEqual(report["invalid_or_unhydrated_count"], 0)
            self.assertEqual(report["tiny_texture_swatch_count"], 1)
            self.assertEqual(report["tiny_texture_swatches"][0]["width"], 1)
            self.assertEqual(report["tiny_texture_swatches"][0]["height"], 1)

    def test_does_not_allow_small_non_png_files_as_palette_swatches(self):
        self.assertIn("suspiciously small", validate_payload(Path("small.jpg"), b"\xff\xd8" + bytes(20)))


    def test_classifies_valid_16px_tile_as_auxiliary_not_production_pbr(self):
        def chunk(kind: bytes, payload: bytes) -> bytes:
            return (
                struct.pack(">I", len(payload))
                + kind
                + payload
                + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)
            )

        width = height = 16
        scanlines = b"".join(b"\\x00" + bytes((120, 120, 120, 255)) * width for _ in range(height))
        png = (
            b"\\x89PNG\\r\\n\\x1a\\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(scanlines))
            + chunk(b"IEND", b"")
        )
        self.assertLessEqual(len(png), 100)
        self.assertTrue(is_tiny_png_swatch(Path("tile16.png"), png))
        self.assertIsNone(validate_payload(Path("tile16.png"), png))

    def test_rejects_corrupt_tiny_png_even_if_dimensions_look_small(self):
        png = bytearray(base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/fQ0AAAAASUVORK5CYII="
        ))
        png[-5] ^= 0x01
        self.assertFalse(is_tiny_png_swatch(Path("broken.png"), bytes(png)))
        self.assertIn("suspiciously small", validate_payload(Path("broken.png"), bytes(png)))


if __name__ == "__main__":
    unittest.main()
