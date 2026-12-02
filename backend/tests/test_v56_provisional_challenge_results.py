"""V56 regression: client-submitted checkpoints never become leaderboard results."""
import os
import tempfile
from pathlib import Path

_tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(_tmp.name) / "v56_provisional.db")
os.environ["JWT_SECRET"] = "test-only-v56-provisional-secret-not-production"

from fastapi.testclient import TestClient
import app.v50_challenge_runs as challenge_runs
from app.main import app

client = TestClient(app)


def test_client_checkpoints_remain_provisional_and_hidden_from_leaderboard(monkeypatch):
    response = client.post("/auth/register", json={
        "email": "v56-racer@test.invalid",
        "password": "StrongPass!123",
        "display_name": "Racer"
    })
    assert response.status_code == 200, response.text
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}

    joined = client.post("/v50/challenges/city_sprint/join", headers=headers)
    assert joined.status_code == 200, joined.text

    clock = {"now": 2_000_000_000}
    monkeypatch.setattr(challenge_runs.time, "time", lambda: clock["now"])
    monkeypatch.setattr(challenge_runs, "weekly_race_schedule", lambda: {"event_window": True})
    started = client.post("/v50/challenges/city_sprint/start", headers=headers)
    assert started.status_code == 200, started.text
    run_id = started.json()["run_id"]

    for checkpoint in range(1, 6):
        clock["now"] += 12
        result = client.post(
            f"/v50/challenges/runs/{run_id}/checkpoint",
            json={"checkpoint_index": checkpoint},
            headers=headers,
        )
        assert result.status_code == 200, result.text

    assert result.json()["status"] == "provisional"
    leaderboard = client.get("/v50/challenges/city_sprint/leaderboard")
    assert leaderboard.status_code == 200
    assert leaderboard.json()["results"] == []
    assert "verified" in leaderboard.json()["notice"]



def test_city_sprint_start_is_closed_outside_the_weekly_window(monkeypatch):
    response = client.post("/auth/register", json={
        "email": "v56-schedule@test.invalid",
        "password": "StrongPass!123",
        "display_name": "Schedule"
    })
    assert response.status_code == 200, response.text
    headers = {"Authorization": "Bearer " + response.json()["access_token"]}
    joined = client.post("/v50/challenges/city_sprint/join", headers=headers)
    assert joined.status_code == 200, joined.text

    monkeypatch.setattr(challenge_runs, "weekly_race_schedule", lambda: {"event_window": False})
    closed = client.post("/v50/challenges/city_sprint/start", headers=headers)
    assert closed.status_code == 409
    assert "الجمعة" in closed.text

    monkeypatch.setattr(challenge_runs, "weekly_race_schedule", lambda: {"event_window": True})
    opened = client.post("/v50/challenges/city_sprint/start", headers=headers)
    assert opened.status_code == 200, opened.text
