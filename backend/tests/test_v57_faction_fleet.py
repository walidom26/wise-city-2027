"""V57 faction fleet inspection and accountability tests."""
import os, tempfile
from pathlib import Path
_tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(_tmp.name) / "v57.db")
os.environ["JWT_SECRET"] = "test-only-v57-fleet-secret-000000000000000000"
from fastapi.testclient import TestClient
from sqlalchemy import select
from app.main import app, Account, FactionMembership, FactionVehicleLease, SessionLocal

client = TestClient(app)

def register(email):
    r = client.post("/auth/register", json={"email":email,"password":"StrongPass!123","display_name":"Fleet Tester"})
    assert r.status_code == 200, r.text
    return r.json()["account_id"], {"Authorization":"Bearer "+r.json()["access_token"]}

def test_fleet_inspection_requires_owned_active_lease_and_records_condition():
    account_id, headers = register("v57-owner@test.invalid")
    other_id, other_headers = register("v57-other@test.invalid")
    with SessionLocal() as db:
        db.add(FactionMembership(account_id=account_id, faction_id="police", rank=3, on_duty=True))
        db.add(FactionMembership(account_id=other_id, faction_id="police", rank=3, on_duty=True))
        lease = FactionVehicleLease(account_id=account_id, faction_id="police", model_id="police_sedan",
                                    lease_token="v57-test-lease-token-01234567890123456789",
                                    active=True, expires_at=9999999999)
        db.add(lease); db.commit()
        token = lease.lease_token
        lease_id = lease.id
    missing = client.get("/v57/fleet/active", headers=other_headers)
    assert missing.status_code == 200 and missing.json()["active"] is False
    forbidden = client.post("/v57/fleet/inspection", headers=other_headers, json={
        "lease_token":token,"fuel_percent":70,"condition":"good","damage_note":""
    })
    assert forbidden.status_code == 404
    invalid_note = client.post("/v57/fleet/inspection", headers=headers, json={
        "lease_token":token,"fuel_percent":42,"condition":"minor_damage","damage_note":"dent"
    })
    assert invalid_note.status_code == 422
    inspected = client.post("/v57/fleet/inspection", headers=headers, json={
        "lease_token":token,"fuel_percent":42,"condition":"minor_damage","damage_note":"خدش في الباب الأيمن"
    })
    assert inspected.status_code == 200, inspected.text
    assert inspected.json()["lease_id"] == lease_id and inspected.json()["fuel_percent"] == 42
    active = client.get("/v57/fleet/active", headers=headers)
    assert active.json()["vehicle"]["inspection"]["condition"] == "minor_damage"
    duplicate = client.post("/v57/fleet/inspection", headers=headers, json={
        "lease_token":token,"fuel_percent":40,"condition":"good","damage_note":""
    })
    assert duplicate.status_code == 409
