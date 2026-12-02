"""V53 player-owned businesses and employee contracts (server-authoritative)."""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Optional

from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import Integer, String, DateTime, ForeignKey, UniqueConstraint, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, mapped_column


BUSINESS_CATALOG = {
    "corner_cafe": {"name_ar": "مقهى الحي", "price": 28000, "max_employees": 3, "payroll": 450},
    "auto_detail": {"name_ar": "مركز العناية بالسيارات", "price": 42000, "max_employees": 4, "payroll": 650},
    "market_store": {"name_ar": "متجر التموين", "price": 55000, "max_employees": 5, "payroll": 800},
}


class BusinessInviteIn(BaseModel):
    employee_account_id: int = Field(gt=0)


def register_v53_businesses(app, Base, engine, current_account, db_dep, Profile, Account, WalletTransaction):
    class PlayerBusiness(Base):
        __tablename__ = "v53_player_businesses"
        __table_args__ = (UniqueConstraint(
            "owner_account_id", "business_key", name="uq_v53_owner_business_type"
        ),)
        id: Mapped[int] = mapped_column(Integer, primary_key=True)
        business_key: Mapped[str] = mapped_column(String(32), index=True)
        owner_account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
        name_ar: Mapped[str] = mapped_column(String(80))
        balance: Mapped[int] = mapped_column(Integer, default=0)
        created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    class BusinessEmployee(Base):
        __tablename__ = "v53_business_employees"
        __table_args__ = (UniqueConstraint("employee_account_id", name="uq_v53_employee_account"),)
        id: Mapped[int] = mapped_column(Integer, primary_key=True)
        business_id: Mapped[int] = mapped_column(ForeignKey("v53_player_businesses.id"), index=True)
        employee_account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
        status: Mapped[str] = mapped_column(String(16), default="pending")
        invited_at: Mapped[int] = mapped_column(Integer, default=0)
        accepted_at: Mapped[int] = mapped_column(Integer, default=0)

    class BusinessLedger(Base):
        __tablename__ = "v53_business_ledger"
        id: Mapped[int] = mapped_column(Integer, primary_key=True)
        business_id: Mapped[int] = mapped_column(ForeignKey("v53_player_businesses.id"), index=True)
        actor_account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
        entry_type: Mapped[str] = mapped_column(String(20))
        amount: Mapped[int] = mapped_column(Integer)
        note: Mapped[str] = mapped_column(String(180), default="")
        created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    Base.metadata.create_all(engine, tables=[
        PlayerBusiness.__table__, BusinessEmployee.__table__, BusinessLedger.__table__
    ])

    def business_payload(row, db):
        staff = db.scalars(select(BusinessEmployee).where(
            BusinessEmployee.business_id == row.id,
            BusinessEmployee.status == "active"
        )).all()
        return {
            "id": row.id, "business_key": row.business_key, "name_ar": row.name_ar,
            "balance": row.balance, "owner_account_id": row.owner_account_id,
            "employees": [{"account_id": x.employee_account_id, "status": x.status} for x in staff],
            "max_employees": BUSINESS_CATALOG[row.business_key]["max_employees"],
            "payroll_per_employee": BUSINESS_CATALOG[row.business_key]["payroll"]
        }

    @app.get("/v53/businesses/catalog")
    def v53_business_catalog():
        return [{"id": key, **value} for key, value in BUSINESS_CATALOG.items()]

    @app.get("/v53/businesses/mine")
    def v53_my_business(account=Depends(current_account), db=Depends(db_dep)):
        rows = db.scalars(select(PlayerBusiness).where(PlayerBusiness.owner_account_id == account.id)).all()
        employed = db.scalars(select(BusinessEmployee).where(
            BusinessEmployee.employee_account_id == account.id,
            BusinessEmployee.status.in_(["pending", "active"])
        )).all()
        return {
            "owned": [business_payload(row, db) for row in rows],
            "employment": [{"business_id": x.business_id, "status": x.status} for x in employed]
        }

    @app.post("/v53/businesses/buy")
    def v53_buy_business(data: dict, account=Depends(current_account), db=Depends(db_dep)):
        key = str(data.get("business_key", ""))
        item = BUSINESS_CATALOG.get(key)
        if not item:
            raise HTTPException(404, "Business type not found")
        if db.scalar(select(PlayerBusiness).where(
            PlayerBusiness.owner_account_id == account.id,
            PlayerBusiness.business_key == key
        )):
            raise HTTPException(409, "This business location is already owned")
        profile = db.scalar(select(Profile).where(Profile.account_id == account.id).with_for_update())
        if not profile:
            raise HTTPException(404, "Profile missing")
        if profile.bank < item["price"]:
            raise HTTPException(400, "Insufficient bank balance")
        profile.bank -= item["price"]
        row = PlayerBusiness(business_key=key, owner_account_id=account.id, name_ar=item["name_ar"], balance=0)
        db.add(row)
        db.add(WalletTransaction(account_id=account.id, amount=-item["price"],
                                 kind="business_buy", reason="V53:" + key))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(409, "Business was purchased by another player")
        db.refresh(row)
        return {"success": True, "business": business_payload(row, db), "bank": profile.bank}

    @app.post("/v53/businesses/{business_id}/employees/invite")
    def v53_invite_employee(business_id: int, data: BusinessInviteIn,
                            account=Depends(current_account), db=Depends(db_dep)):
        business = db.get(PlayerBusiness, business_id)
        if not business:
            raise HTTPException(404, "Business not found")
        if business.owner_account_id != account.id:
            raise HTTPException(403, "Only the business owner can invite staff")
        if data.employee_account_id == account.id:
            raise HTTPException(400, "Owner cannot hire themselves")
        if not db.get(Account, data.employee_account_id):
            raise HTTPException(404, "Player account not found")
        cap = BUSINESS_CATALOG[business.business_key]["max_employees"]
        active_count = len(db.scalars(select(BusinessEmployee.id).where(
            BusinessEmployee.business_id == business_id,
            BusinessEmployee.status.in_(["pending", "active"])
        )).all())
        if active_count >= cap:
            raise HTTPException(409, "Business employee capacity reached")
        if db.scalar(select(BusinessEmployee).where(
            BusinessEmployee.employee_account_id == data.employee_account_id,
            BusinessEmployee.status.in_(["pending", "active"])
        )):
            raise HTTPException(409, "Player already has a pending or active employment")
        # The employee account has a unique row for its employment history.
        # Reuse a previously ended row when the player is rehired.
        invite = db.scalar(select(BusinessEmployee).where(
            BusinessEmployee.employee_account_id == data.employee_account_id
        ).with_for_update())
        if invite:
            if invite.status in ("pending", "active"):
                raise HTTPException(409, "Player already has a pending or active employment")
            invite.business_id = business_id
            invite.status = "pending"
            invite.invited_at = int(time.time())
            invite.accepted_at = 0
        else:
            invite = BusinessEmployee(business_id=business_id,
                                      employee_account_id=data.employee_account_id,
                                      status="pending", invited_at=int(time.time()))
            db.add(invite)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(409, "Employment invitation already exists")
        db.refresh(invite)
        return {"success": True, "invitation_id": invite.id, "status": invite.status}

    @app.post("/v53/businesses/invitations/{invitation_id}/accept")
    def v53_accept_invite(invitation_id: int, account=Depends(current_account), db=Depends(db_dep)):
        invite = db.get(BusinessEmployee, invitation_id)
        if not invite or invite.employee_account_id != account.id:
            raise HTTPException(404, "Invitation not found")
        if invite.status != "pending":
            raise HTTPException(409, "Invitation is no longer pending")
        invite.status = "active"
        invite.accepted_at = int(time.time())
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(409, "Player already has another employment")
        return {"success": True, "business_id": invite.business_id, "status": "active"}

    @app.delete("/v53/businesses/{business_id}/employees/{employee_account_id}")
    def v53_remove_employee(business_id: int, employee_account_id: int,
                            account=Depends(current_account), db=Depends(db_dep)):
        business = db.get(PlayerBusiness, business_id)
        if not business:
            raise HTTPException(404, "Business not found")
        if business.owner_account_id != account.id:
            raise HTTPException(403, "Only the owner can manage staff")
        employee = db.scalar(select(BusinessEmployee).where(
            BusinessEmployee.business_id == business_id,
            BusinessEmployee.employee_account_id == employee_account_id,
            BusinessEmployee.status.in_(["pending", "active"])
        ))
        if not employee:
            raise HTTPException(404, "Employee not found")
        employee.status = "ended"
        db.commit()
        return {"success": True, "status": "ended"}

    @app.post("/v53/businesses/{business_id}/deposit")
    def v53_deposit(business_id: int, data: dict, account=Depends(current_account), db=Depends(db_dep)):
        amount = data.get("amount")
        if not isinstance(amount, int) or amount <= 0 or amount > 1000000:
            raise HTTPException(400, "Invalid deposit amount")
        business = db.get(PlayerBusiness, business_id)
        if not business:
            raise HTTPException(404, "Business not found")
        if business.owner_account_id != account.id:
            raise HTTPException(403, "Only the owner can fund the business")
        profile = db.scalar(select(Profile).where(Profile.account_id == account.id).with_for_update())
        if profile.bank < amount:
            raise HTTPException(400, "Insufficient bank balance")
        profile.bank -= amount
        business.balance += amount
        db.add(WalletTransaction(account_id=account.id, amount=-amount,
                                 kind="business_deposit", reason=f"V53:business:{business_id}"))
        db.add(BusinessLedger(business_id=business_id, actor_account_id=account.id,
                              entry_type="deposit", amount=amount, note="Owner bank deposit"))
        db.commit()
        return {"success": True, "business_balance": business.balance, "bank": profile.bank}

    @app.post("/v53/businesses/{business_id}/payroll")
    def v53_payroll(business_id: int, account=Depends(current_account), db=Depends(db_dep)):
        business = db.get(PlayerBusiness, business_id)
        if not business:
            raise HTTPException(404, "Business not found")
        if business.owner_account_id != account.id:
            raise HTTPException(403, "Only the owner can run payroll")
        employees = db.scalars(select(BusinessEmployee).where(
            BusinessEmployee.business_id == business_id,
            BusinessEmployee.status == "active"
        ).with_for_update()).all()
        if not employees:
            raise HTTPException(409, "No active employees")
        rate = BUSINESS_CATALOG[business.business_key]["payroll"]
        total = rate * len(employees)
        if business.balance < total:
            raise HTTPException(400, "Insufficient business funds for payroll")
        now = int(time.time())
        # Each active employee may receive payroll at most once per 20 hours.
        recent = db.scalars(select(BusinessLedger).where(
            BusinessLedger.business_id == business_id,
            BusinessLedger.entry_type == "payroll",
            BusinessLedger.created_at >= datetime.fromtimestamp(now - 20 * 3600, timezone.utc)
        )).all()
        if recent:
            raise HTTPException(409, "Payroll was already processed recently")
        # Resolve and lock every employee wallet before mutating any balance.
        # Missing profiles abort the whole payroll; never charge the business and skip a worker.
        employee_profiles = []
        for employee in employees:
            profile = db.scalar(select(Profile).where(
                Profile.account_id == employee.employee_account_id
            ).with_for_update())
            if not profile:
                raise HTTPException(409, "An active employee profile is missing")
            employee_profiles.append((employee, profile))
        business.balance -= total
        for employee, profile in employee_profiles:
            profile.cash += rate
            db.add(WalletTransaction(account_id=employee.employee_account_id, amount=rate,
                                     kind="business_payroll", reason=f"V53:business:{business_id}"))
        db.add(BusinessLedger(business_id=business_id, actor_account_id=account.id,
                              entry_type="payroll", amount=total, note=f"{len(employees)} employees"))
        db.commit()
        return {"success": True, "paid_employees": len(employees), "total_paid": total,
                "business_balance": business.balance}
