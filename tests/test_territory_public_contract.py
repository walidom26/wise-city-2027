"""Source-contract checks for gang-owned PvP territories."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORLD = (ROOT / "scripts" / "world_expansion.gd").read_text(encoding="utf-8")
RULES = (ROOT / "scripts" / "systems" / "territory_participation_rules.gd").read_text(encoding="utf-8")
RUNTIME_TEST = (ROOT / "tests" / "test_world_expansion_runtime.gd").read_text(encoding="utf-8")


class GangTerritoryContractTests(unittest.TestCase):
    def test_entry_and_combat_are_open_but_capture_is_gang_only(self):
        self.assertIn("static func can_enter(_faction_id: String) -> bool:", RULES)
        self.assertIn("static func combat_is_allowed() -> bool:", RULES)
        self.assertIn('const CAPTURE_ELIGIBLE_FACTION := "gang"', RULES)
        self.assertIn("return authenticated and faction_id.strip_edges().to_lower() == CAPTURE_ELIGIBLE_FACTION", RULES)

    def test_ownership_and_periodic_owner_rewards_are_defined(self):
        self.assertIn("const OWNER_PAYOUT_INTERVAL_SECONDS := 3600", RULES)
        self.assertIn("const OWNER_PAYOUT_CURRENCY := \"cash\"", RULES)
        self.assertIn("const OWNER_PAYOUT_CASH := 25000", RULES)
        self.assertIn('const OWNER_PAYOUT_GIFT_ID := "territory_supply_crate"', RULES)
        self.assertIn("static func can_receive_owner_payout", RULES)
        self.assertIn('area.set_meta("ownership_model", "gang_id")', WORLD)
        self.assertIn('area.set_meta("owner_payout", WiseTerritoryRules.owner_payout())', WORLD)

    def test_five_zones_keep_square_boundaries(self):
        self.assertIn('area.add_to_group("capture_territory")', WORLD)
        self.assertIn('area.set_meta("capture_mode", WiseTerritoryRules.CAPTURE_MODE)', WORLD)
        self.assertIn('_create_capture_territory_boundary(area, extent)', WORLD)
        self.assertIn('boundary.add_to_group("capture_territory_boundary")', WORLD)
        self.assertIn('capture_boundaries.size() == 5', RUNTIME_TEST)
        self.assertIn('capture_boundary.get_child_count() != 4', RUNTIME_TEST)

    def test_public_event_policy_is_not_left_in_world_source(self):
        self.assertNotIn('area.set_meta("participation_scope", "all_players")', WORLD)
        self.assertNotIn('area.set_meta("capture_mode", "shared_public_event")', WORLD)


if __name__ == "__main__":
    unittest.main(verbosity=2)
