#!/usr/bin/env python3
"""Unit tests for the asset payload/LFS audit."""
import struct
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

    def test_rejects_glb_with_trailing_bytes_after_declared_container(self):
        payload = b"glTF" + struct.pack("<II", 2, 127) + bytes(116)
        self.assertIn("declared length", validate_payload(Path("model.glb"), payload))

    def test_rejects_glb_declaring_more_bytes_than_available(self):
        payload = b"glTF" + struct.pack("<II", 2, 129) + bytes(116)
        self.assertIn("declared length", validate_payload(Path("model.glb"), payload))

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


if __name__ == "__main__":
    unittest.main()
