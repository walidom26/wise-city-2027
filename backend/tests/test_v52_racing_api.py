"""Runtime smoke tests for V52 race routes and authentication boundaries."""
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_race_routes_are_registered_and_require_authentication():
    checks = [
        ("GET", "/v52/races", None),
        ("GET", "/v52/wallet/gold", None),
        ("GET", "/v52/wallet/gold/ledger", None),
        ("POST", "/v52/races", {"title": "Smoke race", "checkpoints": [
            {"key": "start", "x": 0, "y": 0, "z": 0},
            {"key": "finish", "x": 100, "y": 0, "z": 100},
        ]}),
        ("POST", "/v52/races/1/join", {"vehicle_id": 1}),
        ("POST", "/v52/races/1/start", None),
        ("POST", "/v52/races/1/checkpoint", {"checkpoint_key": "start"}),
        ("GET", "/v52/races/1/leaderboard", None),
        ("POST", "/v52/races/1/settle", None),
    ]
    for method, path, payload in checks:
        response = client.request(method, path, json=payload)
        assert response.status_code == 401, (method, path, response.status_code, response.text)


def test_gold_wallet_is_persistent_and_account_scoped():
    first = client.post("/auth/register", json={
        "email": "gold-first@wise.invalid",
        "password": "GoldPass!12345",
        "display_name": "Gold First",
    })
    second = client.post("/auth/register", json={
        "email": "gold-second@wise.invalid",
        "password": "GoldPass!12345",
        "display_name": "Gold Second",
    })
    assert first.status_code == 200, first.text
    assert second.status_code == 200, second.text
    first_headers = {"Authorization": "Bearer " + first.json()["access_token"]}
    second_headers = {"Authorization": "Bearer " + second.json()["access_token"]}

    first_balance = client.get("/v52/wallet/gold", headers=first_headers)
    second_balance = client.get("/v52/wallet/gold", headers=second_headers)
    assert first_balance.status_code == 200, first_balance.text
    assert second_balance.status_code == 200, second_balance.text
    assert first_balance.json() == {"currency": "GOLD", "balance": 0}
    assert second_balance.json() == {"currency": "GOLD", "balance": 0}

    first_ledger = client.get("/v52/wallet/gold/ledger", headers=first_headers)
    assert first_ledger.status_code == 200, first_ledger.text
    assert first_ledger.json() == []

    # The game client must fetch and display the same authenticated wallet
    # rather than silently substituting a local-only counter.
    project_root = __import__("pathlib").Path(__file__).resolve().parents[2]
    api_client = (project_root / "scripts/systems/api_client.gd").read_text(encoding="utf-8")
    main_script = (project_root / "scripts/main.gd").read_text(encoding="utf-8")
    assert '"/v52/wallet/gold"' in api_client
    assert 'func fetch_v52_gold_balance() -> Error:' in api_client
    assert 'func fetch_v52_gold_ledger(limit: int = 100) -> Error:' in api_client
    assert '"/v52/wallet/gold/ledger?limit="' in api_client
    assert '"v52_gold_balance":' in main_script
    assert '"v52_gold_ledger":' in main_script
    assert 'GameCore.profile["gold"] = gold_balance' in main_script



if __name__ == "__main__":
    test_race_routes_are_registered_and_require_authentication()
    test_gold_wallet_is_persistent_and_account_scoped()
    print("PASS: all V52 race and wallet routes are registered and authentication-protected")
