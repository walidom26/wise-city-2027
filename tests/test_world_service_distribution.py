import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class WorldServiceDistributionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "data/world_services_catalog.json").read_text(encoding="utf-8"))
        cls.rows = cls.data["venues"]
        cls.world = (ROOT / "scripts/world_expansion.gd").read_text(encoding="utf-8")

    def test_requested_service_counts_and_unique_ids(self):
        ids = [r["id"] for r in self.rows]
        self.assertEqual(len(ids), len(set(ids)))
        counts = {}
        for row in self.rows:
            counts[row["type"]] = counts.get(row["type"], 0) + 1
        self.assertEqual(counts, {"pharmacy":4, "clothing":4, "ammunition":4, "fuel":10, "vehicle_repair":5, "vehicle_customization":5})

    def test_garages_are_adjacent_pairs_with_reciprocal_links(self):
        by_id = {r["id"]: r for r in self.rows}
        for i in range(1, 6):
            repair = by_id[f"repair_garage_{i:02d}"]
            custom = by_id[f"custom_garage_{i:02d}"]
            self.assertEqual(repair["service_pair"], custom["id"])
            self.assertEqual(custom["service_pair"], repair["id"])
            self.assertEqual(repair["district"], custom["district"])
            self.assertEqual(abs(repair["position"][0] - custom["position"][0]), 26)

    def test_world_builder_places_catalog_landmarks_by_district(self):
        self.assertIn("_create_service_landmarks(sector_id)", self.world)
        self.assertIn("func _create_service_landmarks(sector_id: String)", self.world)
        self.assertIn("res://data/world_services_catalog.json", self.world)
        self.assertIn('marker.set_meta("catalog_only", true)', self.world)

    def test_catalog_coordinates_are_unique(self):
        points = [tuple(r["position"]) for r in self.rows]
        self.assertEqual(len(points), len(set(points)))
        self.assertTrue(all(len(p) == 3 for p in points))

if __name__ == "__main__":
    unittest.main(verbosity=2)
