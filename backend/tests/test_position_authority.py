"""Regression tests for server-owned player position persistence."""
import os
import tempfile
from pathlib import Path

_tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(_tmp.name) / "position_authority.db")
os.environ["JWT_SECRET"] = "test-only-position-authority-secret-123456"

from fastapi.testclient import TestClient
from sqlalchemy import select
from app.main import app, Account, PlayerState, SessionLocal, live_world

client = TestClient(app)


def test_http_position_save_uses_only_world_gateway_state():
    registered = client.post("/auth/register", json={
        "email": "position-authority@test.invalid",
        "password": "StrongPass!123",
        "display_name": "PositionTest",
    })
    assert registered.status_code == 200, registered.text
    headers = {"Authorization": "Bearer " + registered.json()["access_token"]}
    with SessionLocal() as db:
        account = db.scalar(select(Account).where(Account.email == "position-authority@test.invalid"))
        assert account is not None
        account_id = account.id

    # An offline client cannot create or overwrite its durable position.
    denied = client.put("/player/position", headers=headers, json={
        "x": 999.0, "y": 0.15, "z": 999.0, "heading": 0.0,
    })
    assert denied.status_code == 409

    # When connected, only the gateway-accepted pose is persisted, not HTTP coordinates.
    fake_socket = object()
    live_world.by_account[account_id] = ("test-room", fake_socket)
    live_world.rooms.setdefault("test-room", {})[account_id] = {
        "ws": fake_socket,
        "state": {"x": 12.5, "y": 0.15, "z": -8.25, "heading": 90.0},
    }
    try:
        saved = client.put("/player/position", headers=headers, json={
            "x": 999.0, "y": 0.15, "z": 999.0, "heading": 0.0,
        })
        assert saved.status_code == 200, saved.text
        assert saved.json()["position"] == [12.5, 0.15, -8.25]
        assert saved.json()["source"] == "world_gateway"
        with SessionLocal() as db:
            row = db.get(PlayerState, account_id)
            assert row is not None
            assert (row.x, row.y, row.z, row.heading) == (12.5, 0.15, -8.25, 90.0)
    finally:
        live_world.rooms.get("test-room", {}).pop(account_id, None)
        live_world.by_account.pop(account_id, None)


if __name__ == "__main__":
    test_http_position_save_uses_only_world_gateway_state()
    print("POSITION_AUTHORITY_TESTS_PASSED")
