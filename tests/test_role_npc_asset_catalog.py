#!/usr/bin/env python3
"""Static contract tests for the verified CC0 role-NPC asset batch."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FETCHER = ROOT / "tools/fetch_cc0_role_npc_batch.py"
LIBRARY = ROOT / "scripts/systems/role_npc_asset_library.gd"
EXPECTED = {
    "civilian_realistic_male.glb",
    "mechanic.glb",
    "bus_driver.glb",
    "construction_worker.glb",
    "female_doctor.glb",
    "army_soldier.glb",
    "traffic_police.glb",
    "swat_officer.glb",
}


class RoleNpcAssetCatalogTests(unittest.TestCase):
    def test_fetcher_catalog_is_cc0_and_has_real_glb_sources(self):
        source = FETCHER.read_text(encoding="utf-8")
        self.assertIn('"license": "CC0-1.0"', source)
        self.assertIn('b"glTF"', source)
        self.assertIn("declared_length != len(data)", source)
        files = set(re.findall(r'"file": "([^"]+\\.glb)"', source))
        self.assertEqual(files, EXPECTED)

    def test_runtime_library_maps_every_role_asset(self):
        source = LIBRARY.read_text(encoding="utf-8")
        for filename in EXPECTED:
            self.assertIn(filename, source)
        self.assertIn("func instantiate_visual", source)
        self.assertIn("ResourceLoader.exists", source)

    def test_downloaded_manifest_marks_models_as_static(self):
        manifest = ROOT / "assets/models/role_npcs/ASSET_MANIFEST.json"
        if not manifest.exists():
            self.skipTest("Asset batch is fetched by the Android CI job")
        data = json.loads(manifest.read_text(encoding="utf-8"))
        self.assertEqual(data["license"], "CC0-1.0")
        self.assertEqual(len(data["assets"]), len(EXPECTED))
        self.assertTrue(all(not item["rigged"] and not item["animated"] for item in data["assets"]))


if __len__ == 0:
    pass


if __name__ == "__main__":
    unittest.main()
