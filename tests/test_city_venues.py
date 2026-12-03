#!/usr/bin/env python3
"""Structural checks for the Medéa-inspired commercial district and dealerships."""
import ast
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class CityVenueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads((ROOT / "data/city_venues_catalog.json").read_text(encoding="utf-8"))
        cls.vehicle_catalog = json.loads((ROOT / "data/vehicles_catalog.json").read_text(encoding="utf-8"))
        cls.asset_manifest = json.loads((ROOT / "assets/models/vehicles/vehicle_asset_manifest.json").read_text(encoding="utf-8"))
        cls.main = (ROOT / "scripts/main.gd").read_text(encoding="utf-8")
        cls.world = (ROOT / "scripts/world_expansion.gd").read_text(encoding="utf-8")
        cls.backend = (ROOT / "backend/app/main.py").read_text(encoding="utf-8")

    def test_venue_ids_and_entrances_are_unique(self):
        venues = self.catalog["venues"]
        ids = [v["id"] for v in venues]
        entries = [tuple(v["entry_position"]) for v in venues]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(entries), len(set(entries)))
        self.assertTrue(all(len(v["entry_position"]) == 3 for v in venues))
        self.assertTrue(all(len(v["building_position"]) == 3 for v in venues))

    def test_building_positions_match_streamed_world_assets(self):
        expected = {
            "city_car_market": "Vector3(-14,0,-14)",
            "standard_dealership": "Vector3(112,0,30)",
            "city_theatre": "Vector3(62,0,14)",
            "vehicle_auction": "Vector3(-120,0,-20)",
            "investment_exchange": "Vector3(62,0,-14)",
            "restaurant_row": "Vector3(150,0,-100)",
            "luxury_dealership": "Vector3(300,0,88)",
            "legendary_dealership": "Vector3(300,0,190)",
            "motorcycle_dealership": "Vector3(-268,0,172)",
            "night_lounge": "Vector3(-150,0,190)",
            "gang_headquarters": "Vector3(-260,0,225)",
            "sports_dealership": "Vector3(412,0,342)",
        }
        venues = {v["id"]: v for v in self.catalog["venues"]}
        for venue_id, vector_literal in expected.items():
            self.assertEqual(venues[venue_id]["building_position"][0], int(vector_literal.split("(")[1].split(",")[0]))
            self.assertIn(vector_literal, self.world, venue_id)

    def test_commercial_venues_use_distinct_real_cc0_buildings(self):
        import re
        mappings = re.findall(r'"id":"([^"]+)".*?"asset":"cc0_buildings/([^"]+)"', self.world)
        self.assertGreaterEqual(len(mappings), 10)
        venue_ids = [venue_id for venue_id, _ in mappings]
        model_files = [model_file for _, model_file in mappings]
        self.assertEqual(len(venue_ids), len(set(venue_ids)))
        self.assertEqual(len(model_files), len(set(model_files)))
        for model_file in model_files:
            asset = ROOT / "assets/models/external/cc0_buildings" / f"{model_file}.glb"
            self.assertTrue(asset.is_file(), model_file)
            self.assertGreater(asset.stat().st_size, 100_000, model_file)
            self.assertEqual(asset.read_bytes()[:4], b"glTF", model_file)
        self.assertIn('relative_asset.begins_with("cc0_buildings/")', self.world)
        self.assertIn('res://assets/models/external/', self.world)

    def test_cc0_city_buildings_are_distinct_hydrated_and_licensed(self):
        import re
        world = self.world
        self.assertIn("_create_cc0_city_landmarks(sector_id)", world)
        section = world.split("func _create_cc0_city_landmarks", 1)[1].split("func _create_commercial_venues", 1)[0]
        civic_assets = re.findall(r'"asset":"([^"]+)"', section)
        venue_assets = re.findall(r'"asset":"cc0_buildings/([^"]+)"', world)
        self.assertGreaterEqual(len(civic_assets), 9)
        self.assertEqual(len(civic_assets), len(set(civic_assets)))
        license_text = (ROOT / "assets/models/external/cc0_buildings/CC0_LICENSES.md").read_text(encoding="utf-8")
        for asset in set(civic_assets + venue_assets):
            path = ROOT / "assets/models/external/cc0_buildings" / f"{asset}.glb"
            self.assertTrue(path.is_file(), asset)
            payload = path.read_bytes()
            self.assertGreater(len(payload), 100_000, asset)
            self.assertEqual(payload[:4], b"glTF", asset)
            self.assertIn(f"https://mint.gg/free-3d-models/{asset.replace('_', '-')}", license_text, asset)

    def test_entire_cc0_building_pack_has_provenance_and_real_glb_payloads(self):
        folder = ROOT / "assets/models/external/cc0_buildings"
        license_text = (folder / "CC0_LICENSES.md").read_text(encoding="utf-8")
        slug_overrides = {"police_station": "police-station-building"}
        files = sorted(folder.glob("*.glb"))
        self.assertEqual(len(files), 29)
        for path in files:
            slug = slug_overrides.get(path.stem, path.stem.replace("_", "-"))
            self.assertIn(f"https://mint.gg/free-3d-models/{slug}", license_text, path.name)
            payload = path.read_bytes()
            self.assertGreater(len(payload), 100_000, path.name)
            self.assertEqual(payload[:4], b"glTF", path.name)

    def test_all_five_vehicle_showrooms_are_separate(self):
        venues = {v["id"]: v for v in self.catalog["venues"]}
        expected = {
            "standard_dealership", "luxury_dealership", "motorcycle_dealership",
            "sports_dealership", "legendary_dealership",
        }
        self.assertTrue(expected.issubset(venues))
        self.assertEqual(len({venues[key]["district"] for key in expected if key != "legendary_dealership"}), 4)
        self.assertTrue(all(venues[key]["models"] for key in expected))

    def test_every_showroom_model_is_sellable_by_backend(self):
        tree = ast.parse(self.backend)
        backend_catalog = {}
        for node in tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "VEHICLE_CATALOG":
                backend_catalog = ast.literal_eval(node.value)
        client_ids = {m["id"] for m in self.vehicle_catalog["models"]}
        manifest_ids = {m["id"] for m in self.asset_manifest["vehicles"]}
        for venue in self.catalog["venues"]:
            if venue["category"] == "vehicle_dealership":
                for model_id in venue["models"]:
                    self.assertIn(model_id, backend_catalog, model_id)
                    self.assertIn(model_id, client_ids, model_id)
                    self.assertIn(model_id, manifest_ids, model_id)

    def test_new_premium_models_keep_cc_by_attribution(self):
        records = {r["id"]: r for r in self.asset_manifest["vehicles"]}
        ids = {
            "chopper_motorcycle", "scooter_motorcycle", "moped_motorcycle", "enduro_motorcycle",
            "luxury_limousine", "grand_tourer", "drag_coupe", "track_day_coupe",
            "rear_engine_sports_coupe", "hypercar",
        }
        for model_id in ids:
            record = records[model_id]
            asset = ROOT / record["path"].replace("res://", "")
            license_path = ROOT / record["source_license"].replace("res://", "")
            self.assertTrue(asset.is_file(), model_id)
            self.assertGreater(asset.stat().st_size, 100_000, model_id)
            self.assertEqual(asset.read_bytes()[:4], b"glTF", model_id)
            self.assertTrue(license_path.is_file(), model_id)
            notice = license_path.read_text(encoding="utf-8")
            self.assertIn("vinish.dev", notice)
            self.assertIn("CC BY 4.0", notice)

    def test_social_and_business_venues_are_catalogued(self):
        venues = {v["id"]: v for v in self.catalog["venues"]}
        for venue_id in ["restaurant_row", "night_lounge", "city_theatre", "investment_exchange",
                         "vehicle_auction", "gang_headquarters", "city_car_market"]:
            self.assertIn(venue_id, venues)
        self.assertEqual(venues["gang_headquarters"]["role"], "Gang HQ")
        self.assertEqual(venues["investment_exchange"]["role"], "Trading Center")

    def test_gameplay_uses_catalog_and_authoritative_apis(self):
        for marker in [
            "_load_city_venue_landmarks()", "_build_dealership_interior",
            "_build_auction_interior", "_render_auction_list",
            "ApiClient.buy_vehicle(model_id)", "ApiClient.create_auction",
            "ApiClient.bid_auction", "ApiClient.buy_auction_now",
            "ApiClient.capture_gang_territory", "ApiClient.fetch_v22_businesses()",
            "ApiClient.create_vehicle_sale_offer", "ApiClient.confirm_vehicle_sale_offer",
            '"Gang HQ": return {"faction_id":"gang"',
        ]:
            self.assertIn(marker, self.main, marker)
        self.assertIn("_create_commercial_venues(sector_id)", self.world)
        self.assertIn("func _add_commercial_venue", self.world)
        self.assertIn("USER_MATERIAL_FITTER.create_fitted", self.world)
        for placeholder in ['_make_landmark("CAR MARKET"', '_make_landmark("WISE THEATRE"',
                            '_make_landmark("CAR AUCTION HALL"', '_make_landmark("TRADING CENTER"']:
            self.assertNotIn(placeholder, self.main)
        self.assertIn('existing={row.territory_key for row in rows}', self.backend)
        self.assertIn('missing=[GangTerritory(', self.backend)
        self.assertIn('@app.post("/gangs/territories/{territory_key}/capture")', self.backend)
        self.assertIn("live_world.by_account.get(account.id)", self.backend)
        self.assertIn("math.hypot", self.backend)
        self.assertIn("rank < 3", self.backend)
        for territory_key in ["harbor_yard", "desert_relay", "north_market"]:
            self.assertIn(territory_key, self.backend)
            self.assertIn(territory_key, (ROOT / "scripts/systems/api_client.gd").read_text(encoding="utf-8"))
            self.assertIn(territory_key, self.main)


if __name__ == "__main__":
    unittest.main(verbosity=2)
