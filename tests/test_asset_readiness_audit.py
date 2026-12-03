#!/usr/bin/env python3
"""Unit tests for the asset payload/LFS audit."""
import struct
import zlib
import tempfile
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.asset_readiness_audit import build_report, is_lfs_pointer, validate_payload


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

    def test_accepts_small_valid_png_atlas_tiles_only_in_tiles_directories(self):
        def chunk(kind, payload):
            checksum = zlib.crc32(kind + payload) & 0xFFFFFFFF
            return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", checksum)

        png = (
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\x00\xff\xff\xff\xff"))
            + chunk(b"IEND", b"")
        )
        self.assertLessEqual(len(png), 100)
        self.assertIsNone(validate_payload(Path("pack/Tiles/tile_0001.png"), png))
        self.assertIn("suspiciously small", validate_payload(Path("pack/ui_icon.png"), png))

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
            self.assertIn("modular_player_clothing", report["missing_categories"])
            self.assertIn("vehicle_interiors", report["missing_categories"])
            self.assertIn("animations", report["missing_categories"])
            self.assertFalse(report["production_ready"])


if __name__ == "__main__":
    unittest.main()
