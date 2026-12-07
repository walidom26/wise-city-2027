"""Verify the V52 racing API is wired into the main FastAPI app source."""
from pathlib import Path
import unittest

BACKEND = Path(__file__).resolve().parents[1]
MAIN = (BACKEND / "app" / "main.py").read_text(encoding="utf-8")
MODULE = (BACKEND / "app" / "v52_racing.py").read_text(encoding="utf-8")


class V52RacingIntegrationTests(unittest.TestCase):
    def test_registers_racing_module_with_existing_authoritative_models(self):
        self.assertIn("from app.v52_racing import register_v52", MAIN)
        self.assertIn('register_v52(app, {', MAIN)
        for dependency in ("Base", "engine", "Account", "Profile", "WalletTransaction", "OwnedVehicle", "PlayerState", "current_account", "admin_account", "db_dep"):
            self.assertIn(f'"{dependency}": {dependency}', MAIN)

    def test_all_player_and_admin_race_routes_are_registered(self):
        for route in (
            "/v52/wallet/gold",
            "/v52/wallet/gold/ledger",
            "/v52/races",
            "/v52/races/{race_id}/join",
            "/v52/races/{race_id}/start",
            "/v52/races/{race_id}/checkpoint",
            "/v52/races/{race_id}/leaderboard",
            "/v52/races/{race_id}/settle",
        ):
            self.assertIn(route, MODULE)

    def test_race_api_uses_shared_account_vehicle_and_player_state_models(self):
        for key in ("Account", "OwnedVehicle", "PlayerState", "Profile", "WalletTransaction"):
            self.assertIn(f'context["{key}"]', MODULE)


if __name__ == "__main__":
    unittest.main(verbosity=2)
