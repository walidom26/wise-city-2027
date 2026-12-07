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
        account_id=guard_id, faction_id="republican_guard", rank=18, on_duty=True
    ))
    # Deliberately leave the profile's legacy faction value as Civilian.
    db.add(FactionMembership(
        account_id=police_id, faction_id="police", rank=2, on_duty=True
    ))
    db.commit()

headers = {"Authorization": "Bearer " + guard["access_token"]}

# Confirm the fixture has the server capability required for this law-enforcement endpoint.
with SessionLocal() as db:
    member = db.get(FactionMembership, guard_id)
    assert member is not None and member.faction_id == "republican_guard" and member.on_duty
    assert "guard.detain" in __import__("app.main", fromlist=["faction_capabilities"]).faction_capabilities(member)
capabilities = client.get("/factions/capabilities", headers=headers)
assert capabilities.status_code == 200 and capabilities.json()["member"] is True, capabilities.text
assert "guard.detain" in capabilities.json()["capabilities"], capabilities.text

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

with SessionLocal() as db:
    police_profile = db.query(Profile).filter(Profile.account_id == police_id).one()
    civilian_profile = db.query(Profile).filter(Profile.account_id == civilian_id).one()
    assert police_profile.wanted == 0
    assert civilian_profile.wanted == 1

print("PASS: Guard wanted jurisdiction uses faction membership, not stale legacy profile faction")
