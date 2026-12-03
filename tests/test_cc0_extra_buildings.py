#!/usr/bin/env python3
"""Provenance, uniqueness and world-use checks for the 17 additional CC0 buildings."""
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
EXTRA_DIR = ROOT / "assets/models/external/cc0_buildings"
MANIFEST_PATH = EXTRA_DIR / "asset_manifest.json"
EXPECTED_IDS = {
    "airport-control-tower", "baseball-stadium", "brick-train-station",
    "concrete-parking-garage", "corner-cafe-building", "corner-grocery-store",
    "domed-government-capitol", "downtown-storefront-row", "football-stadium",
    "glass-skyscraper-tower", "industrial-factory-building",
    "industrial-metal-warehouse", "mid-rise-office-building",
    "modern-school-building", "movie-theater-building",
    "public-library-building", "supermarket-building",
}
REMOVED_DUPLICATE_FILES = {
    "airport_terminal_building.glb", "apartment_tower_block.glb",
    "art_deco_skyscraper.glb", "city_block_corner_building.glb",
    "hospital_building.glb", "hotel_building.glb", "large_city_hospital.glb",
    "modern_office_skyscraper.glb", "neoclassical_bank_building.glb",
    "police_station.glb", "restaurant_building.glb", "shopping_mall_building.glb",
}


class CC0ExtraBuildingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        cls.records = cls.manifest["assets"]

    def test_manifest_has_exactly_seventeen_unique_cc0_assets(self):
        self.assertEqual(self.manifest["asset_count"], 17)
        self.assertEqual({item["id"] for item in self.records}, EXPECTED_IDS)
        self.assertTrue(all(item["category"] == "buildings" for item in self.records))
        self.assertTrue(all(item["license"] == "CC0-1.0" for item in self.records))
        self.assertTrue(all(item["source_url"].startswith("https://mint.gg/free-3d-models/") for item in self.records))
        self.assertEqual(len({item["path"] for item in self.records}), 17)

    def test_every_payload_matches_its_lfs_sha256_and_size(self):
        digests = set()
        for item in self.records:
            path = ROOT / item["path"].replace("res://", "")
            self.assertTrue(path.is_file(), item["id"])
            self.assertEqual(path.stat().st_size, item["file_size"], item["id"])
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(digest, item["sha256"], item["id"])
            self.assertNotIn(digest, digests, item["id"])
            digests.add(digest)
            self.assertGreater(path.stat().st_size, 500_000, item["id"])

    def test_no_payload_duplicates_the_canonical_cc0_mint_building_pack(self):
        canonical = json.loads(
            (ROOT / "assets/models/external/cc0_mint/asset_manifest.json").read_text(encoding="utf-8")
        )
        canonical_hashes = {
            item["sha256"] for item in canonical["assets"]
            if item.get("category") == "buildings"
        }
        extra_hashes = {item["sha256"] for item in self.records}
        self.assertFalse(canonical_hashes.intersection(extra_hashes))

    def test_license_document_lists_all_seventeen_unique_sources(self):
        license_text = (EXTRA_DIR / "CC0_LICENSES.md").read_text(encoding="utf-8")
        self.assertEqual(license_text.count("https://mint.gg/free-3d-models/"), 17)

    def test_removed_duplicate_copies_and_generated_runtime_clones_are_absent(self):
        for filename in REMOVED_DUPLICATE_FILES:
            self.assertFalse((EXTRA_DIR / filename).exists(), filename)
        self.assertFalse((ROOT / "assets/models/generated/buildings").exists())

    def test_all_seventeen_assets_are_used_by_fixed_world_landmarks(self):
        source = (ROOT / "scripts/world_expansion.gd").read_text(encoding="utf-8")
        for item in self.records:
            self.assertIn(f'"id": "{item["id"]}"', source, item["id"])

    def test_factory_has_a_safe_fallback_to_the_additional_building_folder(self):
        source = (ROOT / "scripts/cc0_asset_factory.gd").read_text(encoding="utf-8")
        self.assertIn('EXTRA_BUILDINGS_ROOT := "res://assets/models/external/cc0_buildings/"', source)
        self.assertIn('safe_id.replace("-", "_") + ".glb"', source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
