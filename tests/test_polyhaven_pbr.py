#!/usr/bin/env python3
"""Validate fetched Poly Haven PBR maps, checksums and generated Godot resources."""
import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "assets/textures/pbr/polyhaven/manifest.json"
EXPECTED = {
    "sand_01", "snow_02", "rock_01", "concrete_floor_01",
    "brick_wall_001", "wood_floor", "metal_plate", "gravel_ground_01",
}


class PolyHavenPBRTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        cls.assets = {record["asset_id"]: record for record in cls.manifest["assets"]}

    def test_all_eight_cc0_materials_are_present(self):
        self.assertEqual(self.manifest["license"], "CC0")
        self.assertEqual(self.manifest["asset_count"], 8)
        self.assertEqual(set(self.assets), EXPECTED)

    def test_required_pbr_maps_are_hydrated_and_checksum_verified(self):
        for asset_id, record in self.assets.items():
            self.assertEqual(record["license"], "CC0", asset_id)
            self.assertTrue({"albedo", "normal", "roughness"}.issubset(record["maps"]), asset_id)
            for kind, map_record in record["maps"].items():
                path = ROOT / map_record["file"]
                self.assertTrue(path.is_file(), f"{asset_id}:{kind}")
                data = path.read_bytes()
                self.assertEqual(hashlib.md5(data).hexdigest(), map_record["md5"], f"{asset_id}:{kind}")
                self.assertEqual(hashlib.sha256(data).hexdigest(), map_record["sha256"], f"{asset_id}:{kind}")

    def test_godot_material_resources_reference_the_downloaded_maps(self):
        for asset_id, record in self.assets.items():
            material_path = ROOT / record["material"]
            self.assertTrue(material_path.is_file(), asset_id)
            source = material_path.read_text(encoding="utf-8")
            self.assertIn("uv1_triplanar = true", source, asset_id)
            for map_record in record["maps"].values():
                self.assertIn("res://" + map_record["file"], source, asset_id)


if __name__ == "__main__":
    unittest.main(verbosity=2)
