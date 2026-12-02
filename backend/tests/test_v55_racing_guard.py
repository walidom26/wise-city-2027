"""V55 regression tests: racing must not use generic job-stage rewards.

Race checkpoints are provisional until trusted server movement telemetry is wired.
"""
import os
import tempfile
import time
from pathlib import Path

_tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(_tmp.name) / "v55_racing_guard.db")
os.environ["JWT_SECRET"] = "test-only-v55-racing-guard-secret-not-production"

from fastapi.testclient import TestClient
from app.main import app, Account, SessionLocal, JobRun

client = TestClient(app)


def register_player():
    response = client.post("/auth/register", json={
        "email": "v55-racer@test.invalid",
        "password": "StrongPass!123",
        "display_name": "Racer"
    })
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_street_racing_cannot_be_completed_through_generic_job_api():
    headers = register_player()
    accepted = client.post("/v22/jobs/accept", json={"job_id": "street_racer"}, headers=headers)
    assert accepted.status_code == 200, accepted.text
    started = client.post("/v22/jobs/start", headers=headers)
    assert started.status_code == 409
    assert "V50" in started.text

    with SessionLocal() as db:
        account = db.query(Account).filter(Account.email == "v55-racer@test.invalid").one()
        legacy_run = JobRun(
            account_id=account.id,
            job_id="street_racer",
            started_at=int(time.time()) - 180,
            status="active",
        )
        db.add(legacy_run)
        db.commit()
        db.refresh(legacy_run)
        run_id = legacy_run.id

    progress = client.post("/v22/jobs/progress", json={
        "run_id": run_id,
        "stage": "1",
        "idempotency_key": "v55-racing-stage-0001"
    }, headers=headers)
    assert progress.status_code == 409

    complete = client.post(f"/v22/jobs/complete/{run_id}", headers=headers)
    assert complete.status_code == 409

    with SessionLocal() as db:
        persisted = db.get(JobRun, run_id)
        assert persisted.status == "active"
        assert persisted.reward == 0
