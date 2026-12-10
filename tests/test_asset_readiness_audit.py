#!/usr/bin/env python3
"""Unit tests for the asset payload/LFS audit."""
import binascii
import struct
import tempfile
import unittest
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.asset_readiness_audit import CATEGORY_PATHS, build_report, is_lfs_pointer, validate_payload


def png_chunk(kind: bytes, payload: bytes) -> bytes:
    body = kind + payload
    return struct.pack(">I", len(payload)) + body + struct.pack(">I", binascii.crc32(body) & 0xFFFFFFFF)


class AssetReadinessAuditTests(unittest.TestCase):
    def test_detects_git_lfs_pointer(self):
        pointer = (
            b"version https://git-lfs.github.com/spec/v1"
            + bytes([10])
            + b"oid sha256:abc"
            + bytes([10])
            + b"size 1000"
            + bytes([10])
        )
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

    def test_accepts_compact_png_texture_with_valid_signature(self):
        tiny_png = (
            bytes.fromhex("89504e470d0a1a0a")
            + png_chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
            + png_chunk(b"IDAT", zlib.compress(bytes.fromhex("0000")))
            + png_chunk(b"IEND", b"")
        )
        self.assertLessEqual(len(tiny_png), 100)
        self.assertIsNone(validate_payload(Path("tile.png"), tiny_png))

    def test_validates_tiff_openexr_and_radiance_hdr_signatures(self):
        self.assertIsNone(validate_payload(Path("surface.tif"), b"II*\\x00" + bytes(120)))
        self.assertIsNone(validate_payload(Path("sky.exr"), b"\\x76\\x2f\\x31\\x01" + bytes(120)))
        self.assertIsNone(validate_payload(Path("sky.hdr"), b"#?RADIANCE\\n" + bytes(120)))
        self.assertIn("invalid TIFF", validate_payload(Path("surface.tif"), bytes(128)))
        self.assertIn("invalid OpenEXR", validate_payload(Path("sky.exr"), bytes(128)))
        self.assertIn("invalid Radiance HDR", validate_payload(Path("sky.hdr"), bytes(128)))

    def test_report_counts_new_external_intake_categories_separately(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            glb = b"glTF" + struct.pack("<II", 2, 128) + bytes(116)
            category_files = {
                "mint_cc0_architecture_and_interiors": "building.glb",
                "additional_vehicle_models": "vehicle.glb",
                "premium_building_models": "tower.glb",
                "world_detail_models": "tree.glb",
                "polyhaven_models": "prop.glb",
                "cc0_animation_pack": "walk.glb",
            }
            for category, filename in category_files.items():
                folder = root / CATEGORY_PATHS[category][0]
                folder.mkdir(parents=True, exist_ok=True)
                (folder / filename).write_bytes(glb)
            texture_folder = root / CATEGORY_PATHS["external_pbr_texture_maps"][0]
            texture_folder.mkdir(parents=True, exist_ok=True)
            (texture_folder / "asphalt.png").write_bytes(b"\\x89PNG\\r\\n\\x1a\\n" + bytes(120))
            environment_folder = root / CATEGORY_PATHS["environment_surface_and_sky_maps"][0]
            environment_folder.mkdir(parents=True, exist_ok=True)
            (environment_folder / "sky.hdr").write_bytes(b"#?RADIANCE\\n" + bytes(120))

            report = build_report(root)

            for category in category_files:
                self.assertEqual(report["categories"][category]["file_count"], 1)
            self.assertEqual(report["categories"]["external_pbr_texture_maps"]["file_count"], 1)
            self.assertEqual(report["categories"]["environment_surface_and_sky_maps"]["file_count"], 1)
            self.assertFalse(report["production_ready"])

    def test_present_and_valid_files_do_not_certify_production_readiness(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = b"glTF" + struct.pack("<II", 2, 128) + bytes(116)
            for rel_paths in CATEGORY_PATHS.values():
                for rel in rel_paths:
                    folder = root / rel
                    folder.mkdir(parents=True, exist_ok=True)
                    (folder / "audit_probe.glb").write_bytes(payload)

            report = build_report(root)

            self.assertEqual(report["missing_categories"], [])
            self.assertEqual(report["invalid_or_unhydrated_count"], 0)
            self.assertTrue(report["asset_integrity_passed"])
            self.assertFalse(report["production_ready"])
            self.assertIn("visual_quality_review", report["production_blockers"])
            self.assertIn("android_device_performance_and_installation_tests", report["production_blockers"])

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
            self.assertEqual(report["total_asset_bytes"], 128)
            self.assertEqual(report["extension_summary"][".glb"]["file_count"], 1)
            self.assertEqual(report["extension_summary"][".glb"]["size_bytes"], 128)
            self.assertEqual(report["invalid_or_unhydrated_count"], 0)
            self.assertIn("clothing", report["missing_categories"])
            self.assertIn("role_npc_models", report["missing_categories"])
            self.assertIn("animations", report["missing_categories"])
            self.assertFalse(report["production_ready"])


if __name__ == "__main__":
    unittest.main()
