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


if __name__ == "__main__":
    test_race_routes_are_registered_and_require_authentication()
    print("PASS: all V52 race and wallet routes are registered and authentication-protected")
