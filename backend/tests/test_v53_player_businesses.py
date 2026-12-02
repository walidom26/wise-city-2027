"""V53 player-owned business lifecycle and server-authoritative payroll tests.

Run: PYTHONPATH=backend python -m pytest backend/tests/test_v53_player_businesses.py -q
"""
import os
import tempfile
from pathlib import Path

_tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + str(Path(_tmp.name) / "v53_businesses.db")
os.environ["JWT_SECRET"] = "test-only-v53-business-secret-not-for-production"

from fastapi.testclient import TestClient
from sqlalchemy import select, text
from app.main import app, Account, Profile, SessionLocal

client = TestClient(app)


def register(email: str, name: str):
    response = client.post("/auth/register", json={
        "email": email, "password": "StrongPass!123", "display_name": name
    })
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def test_player_business_purchase_staff_deposit_payroll_and_persistence():
    owner_headers = register("owner-v53@test.invalid", "BusinessOwner")
    employee_headers = register("employee-v53@test.invalid", "BusinessEmployee")
    with SessionLocal() as db:
        owner = db.scalar(select(Account).where(Account.email == "owner-v53@test.invalid"))
        employee = db.scalar(select(Account).where(Account.email == "employee-v53@test.invalid"))
        owner_profile = db.scalar(select(Profile).where(Profile.account_id == owner.id))
        employee_profile = db.scalar(select(Profile).where(Profile.account_id == employee.id))
        owner_profile.bank = 50000
        employee_start_cash = employee_profile.cash
        owner_id, employee_id = owner.id, employee.id
        db.commit()

    catalog = client.get("/v53/businesses/catalog")
    assert catalog.status_code == 200
    assert {item["id"] for item in catalog.json()} == {"corner_cafe", "auto_detail", "market_store"}

    bought = client.post("/v53/businesses/buy", headers=owner_headers,
                         json={"business_key": "corner_cafe"})
    assert bought.status_code == 200, bought.text
    business_id = bought.json()["business"]["id"]
    assert bought.json()["bank"] == 22000

    # A second player cannot buy an already-owned business location.
    duplicate = client.post("/v53/businesses/buy", headers=employee_headers,
                            json={"business_key": "corner_cafe"})
    assert duplicate.status_code == 409

    # Only the owner can invite staff; the employee must explicitly accept.
    forbidden = client.post(f"/v53/businesses/{business_id}/employees/invite",
                            headers=employee_headers, json={"employee_account_id": employee_id})
    assert forbidden.status_code == 403
    invited = client.post(f"/v53/businesses/{business_id}/employees/invite",
                          headers=owner_headers, json={"employee_account_id": employee_id})
    assert invited.status_code == 200, invited.text
    invitation_id = invited.json()["invitation_id"]
    assert invited.json()["status"] == "pending"
    accepted = client.post(f"/v53/businesses/invitations/{invitation_id}/accept",
                           headers=employee_headers)
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["status"] == "active"

    # Payroll cannot run until the owner funds the business account.
    assert client.post(f"/v53/businesses/{business_id}/payroll",
                       headers=owner_headers).status_code == 400
    deposit = client.post(f"/v53/businesses/{business_id}/deposit",
                          headers=owner_headers, json={"amount": 1000})
    assert deposit.status_code == 200, deposit.text
    assert deposit.json()["business_balance"] == 1000

    payroll = client.post(f"/v53/businesses/{business_id}/payroll", headers=owner_headers)
    assert payroll.status_code == 200, payroll.text
    assert payroll.json()["paid_employees"] == 1
    assert payroll.json()["total_paid"] == 450
    assert payroll.json()["business_balance"] == 550

    # Repeated payroll is blocked by the server-side cooldown.
    assert client.post(f"/v53/businesses/{business_id}/payroll",
                       headers=owner_headers).status_code == 409

    # Employment termination is owner-only and persisted.
    assert client.delete(f"/v53/businesses/{business_id}/employees/{employee_id}",
                         headers=employee_headers).status_code == 403
    ended = client.delete(f"/v53/businesses/{business_id}/employees/{employee_id}",
                          headers=owner_headers)
    assert ended.status_code == 200 and ended.json()["status"] == "ended"

    mine = client.get("/v53/businesses/mine", headers=owner_headers)
    assert mine.status_code == 200
    assert len(mine.json()["owned"]) == 1
    assert mine.json()["owned"][0]["balance"] == 550

    with SessionLocal() as db:
        employee_profile = db.scalar(select(Profile).where(Profile.account_id == employee_id))
        business = db.execute(text(
            "SELECT balance FROM v53_player_businesses WHERE id = :id"
        ), {"id": business_id}).one()
        staff = db.execute(text(
            "SELECT status FROM v53_business_employees WHERE business_id = :business_id AND employee_account_id = :employee_id"
        ), {"business_id": business_id, "employee_id": employee_id}).one()
        ledger = db.execute(text(
            "SELECT entry_type FROM v53_business_ledger WHERE business_id = :id ORDER BY id"
        ), {"id": business_id}).all()
        assert employee_profile.cash == employee_start_cash + 450
        assert business.balance == 550
        assert staff.status == "ended"
        assert [row.entry_type for row in ledger] == ["deposit", "payroll"]


if __name__ == "__main__":
    test_player_business_purchase_staff_deposit_payroll_and_persistence()
    print("V53_PLAYER_BUSINESS_TESTS_PASSED")
