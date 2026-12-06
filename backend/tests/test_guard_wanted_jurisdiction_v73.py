"""V73 integration checks for authoritative Republican Guard wanted jurisdiction."""
import os
import tempfile
from pathlib import Path

_tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(_tmp.name) / "guard_wanted_jurisdiction.db")
os.environ["JWT_SECRET"] = "test-only-guard-wanted-jurisdiction-secret-000000000000"

from fastapi.testclient import TestClient
from app.main import app, SessionLocal, FactionMembership, Profile

client = TestClient(app)


def register(email: str, name: str) -> tuple[dict, int]:
    response = client.post("/auth/register", json={
        "email": email,
        "password": "GuardWanted!123",
        "display_name": name,
    })
    assert response.status_code == 200, response.text
    payload = response.json()
    return payload, int(payload["account_id"])


guard, guard_id = register("wanted-guard@test.invalid", "WantedGuard")
police, police_id = register("wanted-police@test.invalid", "WantedPolice")
civilian, civilian_id = register("wanted-civilian@test.invalid", "WantedCivilian")

with SessionLocal() as db:
    db.add(FactionMembership(
        account_id=guard_id, faction_id="republican_guard", rank=16, on_duty=True
    ))
    # Deliberately leave the profile's legacy faction value as Civilian.
    db.add(FactionMembership(
        account_id=police_id, faction_id="police", rank=2, on_duty=True
    ))
    db.commit()

headers = {"Authorization": "Bearer " + guard["access_token"]}

# Membership is authoritative even when the legacy profile faction is stale.
protected = client.post("/police/wanted", headers=headers, json={
    "target_account_id": police_id,
    "level": 1,
    "reason": "Jurisdiction regression test",
})
assert protected.status_code == 403, protected.text

# A civilian can still receive an ordinary low-level wanted status.
civilian_result = client.post("/police/wanted", headers=headers, json={
    "target_account_id": civilian_id,
    "level": 1,
    "reason": "Civilian jurisdiction regression test",
})
assert civilian_result.status_code == 200, civilian_result.text
assert civilian_result.json()["wanted_level"] == 1

# Custody actions must be performed by the on-duty Guard member, never by
# the civilian target. Rank 5+ is the documented Guard custody threshold.
civilian_actor_headers = {"Authorization": "Bearer " + civilian["access_token"]}
unauthorized_cuff = client.post("/police/restraints", headers=civilian_actor_headers, json={
    "target_account_id": police_id, "action": "cuff", "reason": "Unauthorized civilian custody attempt",
})
assert unauthorized_cuff.status_code == 403, unauthorized_cuff.text

# Verify the authorized Guard account can exercise custody authority on a
# civilian target after recording the serious wanted level and restraints.
serious_wanted = client.post("/police/wanted", headers=headers, json={
    "target_account_id": civilian_id, "level": 3, "reason": "Serious civilian offense for custody test",
})
assert serious_wanted.status_code == 200, serious_wanted.text
cuffed = client.post("/police/restraints", headers=headers, json={
    "target_account_id": civilian_id, "action": "cuff", "reason": "Custody authority integration test",
})
assert cuffed.status_code == 200, cuffed.text
custody = client.post("/police/custody", headers=headers, json={
    "target_account_id": civilian_id, "prison_type": "civilian",
    "reason": "Guard custody authority integration test", "duration_minutes": 120,
})
assert custody.status_code == 200, custody.text
custody_status = client.get("/police/custody/status", headers=civilian_actor_headers)
assert custody_status.status_code == 200, custody_status.text
assert custody_status.json()["facility"] == "guard_civilian", custody_status.text

with SessionLocal() as db:
    police_profile = db.query(Profile).filter(Profile.account_id == police_id).one()
    civilian_profile = db.query(Profile).filter(Profile.account_id == civilian_id).one()
    assert police_profile.wanted == 0
    assert civilian_profile.wanted == 0
    assert civilian_profile.jail_until > 0

print("PASS: Guard wanted jurisdiction uses faction membership, not stale legacy profile faction")
