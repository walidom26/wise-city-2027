"""Source-contract checks for the public territory event implementation."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORLD = (ROOT / "scripts" / "world_expansion.gd").read_text(encoding="utf-8")
RULES = (ROOT / "scripts" / "systems" / "territory_participation_rules.gd").read_text(encoding="utf-8")
RUNTIME_TEST = (ROOT / "tests" / "test_world_expansion_runtime.gd").read_text(encoding="utf-8")


class PublicTerritoryContractTests(unittest.TestCase):
    def test_all_player_roles_are_eligible(self):
        for role in ("civilian", "police", "army", "republican_guard", "ems",
                     "mechanic", "taxi", "media", "government", "gang"):
            with self.subTest(role=role):
                self.assertIn(f'"{role}"', RULES)
        self.assertIn('return 1.0 if can_participate(_faction_id) else 0.0', RULES)

    def test_gang_identity_is_not_merged_into_one_shared_team(self):
        self.assertIn('"gang:" + gang_id.strip_edges().to_lower()', RULES)
        self.assertIn('if normalized == "gang"', RULES)

    def test_all_capture_areas_get_public_event_metadata_and_square_boundaries(self):
        self.assertIn('area.add_to_group("capture_territory")', WORLD)
        self.assertIn('area.set_meta("participation_scope", "all_players")', WORLD)
        self.assertIn('area.set_meta("capture_mode", "shared_public_event")', WORLD)
        self.assertIn('_create_capture_territory_boundary(area, extent)', WORLD)
        self.assertIn('boundary.add_to_group("capture_territory_boundary")', WORLD)
        self.assertIn('{"name": "North"', WORLD)
        self.assertIn('{"name": "South"', WORLD)
        self.assertIn('{"name": "East"', WORLD)
        self.assertIn('{"name": "West"', WORLD)

    def test_runtime_test_requires_five_complete_boundaries(self):
        self.assertIn('get_nodes_in_group("capture_territory_boundary")', RUNTIME_TEST)
        self.assertIn('capture_boundaries.size() == 5', RUNTIME_TEST)
        self.assertIn('capture_boundary.get_child_count() != 4', RUNTIME_TEST)


if __name__ == "__main__":
    unittest.main(verbosity=2)
