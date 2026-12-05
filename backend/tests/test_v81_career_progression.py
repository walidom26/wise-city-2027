import os, tempfile, time
from pathlib import Path

_tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(_tmp.name) / "career.db")
os.environ["JWT_SECRET"] = "test-only-career-secret-000000000000000000000000"

from fastapi.testclient import TestClient
from sqlalchemy import select
from app.main import app, SessionLocal, Account, Profile, JobRun, V22JobProgress

client = TestClient(app)

def register(email, name):
    response = client.post("/auth/register", json={
        "email": email, "password": "CareerPass!12345", "display_name": name
    })
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}

headers = register("career@wise.invalid", "Career Player")

# Career overview reports a daily paid-shift quota and rank progress.
state = client.get("/v22/jobs/me", headers=headers)
assert state.status_code == 200, state.text
assert state.json()["daily_limit"] == 8
assert state.json()["daily_remaining"] == 8
assert state.json()["career_rank"] == 1

# A player can safely abandon an active shift; it is not paid or left stuck.
accepted = client.post("/v22/jobs/accept", headers=headers, json={"job_id": "delivery_driver"})
assert accepted.status_code == 200, accepted.text
started = client.post("/v22/jobs/start", headers=headers)
assert started.status_code == 200, started.text
run_id = started.json()["run_id"]
abandoned = client.post(f"/v22/jobs/abandon/{run_id}", headers=headers)
assert abandoned.status_code == 200 and abandoned.json()["status"] == "cancelled", abandoned.text
state = client.get("/v22/jobs/me", headers=headers)
assert state.json()["active_run"] is None

# Complete one valid server-tracked shift and verify that career earnings persist.
started = client.post("/v22/jobs/start", headers=headers)
assert started.status_code == 200, started.text
run_id = started.json()["run_id"]
with SessionLocal() as db:
    run = db.get(JobRun, run_id)
    run.started_at = int(time.time()) - 45
    for index in range(2):
        db.add(V22JobProgress(run_id=run_id, stage=str(index + 1), reference=f"V81-STAGE-{run_id}-{index}"))
    db.commit()
completed = client.post(f"/v22/jobs/complete/{run_id}", headers=headers)
assert completed.status_code == 200, completed.text
assert completed.json()["reward"] > 0
state = client.get("/v22/jobs/me", headers=headers)
assert state.status_code == 200 and state.json()["daily_completed"] == 1, state.text
assert state.json()["daily_earnings"] == completed.json()["reward"]

# Eight paid shifts per UTC day is enforced by the server, not the client.
with SessionLocal() as db:
    account = db.scalar(select(Account).where(Account.email == "career@wise.invalid"))
    now = int(time.time())
    day_start = now - (now % 86400)
    for index in range(7):
        db.add(JobRun(account_id=account.id, job_id="delivery_driver", started_at=day_start,
                      completed_at=day_start + index + 1, reward=100, status="completed"))
    db.commit()
started = client.post("/v22/jobs/start", headers=headers)
assert started.status_code == 200, started.text
run_id = started.json()["run_id"]
with SessionLocal() as db:
    run = db.get(JobRun, run_id)
    run.started_at = int(time.time()) - 45
    for index in range(2):
        db.add(V22JobProgress(run_id=run_id, stage=str(index + 1), reference=f"V81-CAP-{run_id}-{index}"))
    db.commit()
blocked = client.post(f"/v22/jobs/complete/{run_id}", headers=headers)
assert blocked.status_code == 429, blocked.text
state = client.get("/v22/jobs/me", headers=headers)
assert state.status_code == 200 and state.json()["daily_completed"] == 8, state.text

print("PASS: career dashboard, shift abandonment, paid shift persistence, and eight-shift UTC daily cap")
