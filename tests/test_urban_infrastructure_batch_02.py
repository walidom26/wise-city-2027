#!/usr/bin/env python3
"""Static acceptance checks for WISE CITY urban infrastructure batch 02."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "tools/blender/produce_urban_infrastructure_02.py"

BATCH_01_IDS = {
    "wise_civic_led_street_lamp", "wise_premium_glazed_bus_shelter",
    "wise_three_aspect_traffic_signal", "wise_cast_iron_fire_hydrant",
    "wise_modern_park_bench", "wise_stainless_litter_bin",
    "wise_smart_parking_meter", "wise_stainless_safety_bollard",
    "wise_architectural_planter", "wise_illuminated_wayfinding_pylon",
    "wise_weatherproof_utility_cabinet", "wise_municipal_mailbox",
    "wise_civic_vending_machine", "wise_enamel_street_name_sign",
    "wise_public_emergency_call_point",
}

class InfrastructureBatch02Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SOURCE.read_text(encoding="utf-8")
        cls.ids = re.findall(r'assets\.append\(export\("([^"]+)"', cls.source)

    def test_exactly_ten_distinct_assets(self):
        self.assertEqual(len(self.ids), 10)
        self.assertEqual(len(set(self.ids)), 10)

    def test_no_reuse_of_batch_01_asset_ids(self):
        self.assertTrue(set(self.ids).isdisjoint(BATCH_01_IDS))

    def test_all_assets_are_exported_as_glb(self):
        self.assertIn('export_format="GLB"', self.source)
        self.assertIn('"format":"glb"', self.source)

    def test_manifest_is_marked_pending_real_validation(self):
        self.assertIn('"status":"generated_pending_visual_review_Godot_import_collision_and_mobile_profiling"', self.source)

    def test_original_license_is_explicit(self):
        self.assertIn("Original WISE CITY RP procedural geometry and materials", self.source)
        self.assertIn("no third-party mesh data", self.source.lower())
        self.assertNotIn("OneState assets", self.source.split("license")[0])

if __name__ == "__main__":
    unittest.main()
