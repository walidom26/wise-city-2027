"""V50 City Challenge League registration board.

This module intentionally handles event discovery and seat reservations only.
It does not award prizes or accept client-submitted race times; those require
server-validated checkpoint telemetry and are a later production gate.
"""
from __future__ import annotations

import time
from sqlalchemy import Boolean, Integer, String, UniqueConstraint, select, update
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from fastapi import Depends, HTTPException


class LeagueBase(DeclarativeBase):
    pass


class ChallengeEvent(LeagueBase):
    __tablename__ = "v50_challenge_events"
    event_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name_ar: Mapped[str] = mapped_column(String(80))
    category: Mapped[str] = mapped_column(String(24), index=True)
    description_ar: Mapped[str] = mapped_column(String(300))
    capacity: Mapped[int] = mapped_column(Integer, default=32)
    registered_count: Mapped[int] = mapped_column(Integer, default=0)
    active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    updated_at: Mapped[int] = mapped_column(Integer, default=0)


class ChallengeRegistration(LeagueBase):
    __tablename__ = "v50_challenge_registrations"
    __table_args__ = (UniqueConstraint("account_id", "event_id", name="uq_v50_challenge_account_event"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[int] = mapped_column(Integer, index=True)
    event_id: Mapped[str] = mapped_column(String(32), index=True)
    status: Mapped[str] = mapped_column(String(16), default="registered", index=True)
    joined_at: Mapped[int] = mapped_column(Integer, default=0)
    cancelled_at: Mapped[int] = mapped_column(Integer, default=0)


SEED_EVENTS = (
    ("city_sprint", "سباق شوارع المدينة", "race", "سباق نقاط تفتيش على طرق مغلقة ومركبات ضمن فئات متوازنة."),
    ("desert_drift", "تحدي الدريفت الصحراوي", "drift", "قياس التحكم والانجراف داخل حلبة مخصصة بعيداً عن حركة المرور."),
    ("precision_park", "تحدي القيادة الدقيقة", "precision", "مواقف دقيقة ومسارات Slalom وتفادي عوائق."),
    ("rooftop_parkour", "مسار الباركور الحضري", "parkour", "مسار جري وقفز بنقاط تحقق ومناطق آمنة مخصصة."),
    ("team_relay", "سباق التتابع الجماعي", "team", "تحدي فرق بمراحل متعاقبة وتبديل الأدوار."),
    ("stunt_arena", "ساحة الاستعراض", "stunt", "قفزات ومناورات محسوبة في ساحة مغلقة ومجهزة."),
)


CITY_SPRINT_PRIZES = {
    1: {"cash": 1_000_000, "gold": 15},
    2: {"cash": 700_000, "gold": 10},
    3: {"cash": 400_000, "gold": 5},
    4: {"cash": 200_000, "gold": 0},
    5: {"cash": 100_000, "gold": 0},
    6: {"cash": 50_000, "gold": 0},
    7: {"cash": 28_000, "gold": 0},
    8: {"cash": 14_000, "gold": 0},
    9: {"cash": 7_000, "gold": 0},
    10: {"cash": 5_000, "gold": 0},
}


def _event_payload(row: ChallengeEvent) -> dict:
    return {
        "id": row.event_id, "name": row.name_ar, "category": row.category,
        "description": row.description_ar, "capacity": row.capacity,
        "registered": row.registered_count, "seats_left": max(0, row.capacity - row.registered_count),
        "active": row.active,
        "max_participants": 100 if row.event_id == "city_sprint" else row.capacity,
        "prizes": [{"rank": rank, **prize} for rank, prize in CITY_SPRINT_PRIZES.items()] if row.event_id == "city_sprint" else [],
    }


def register_v50(app, engine, SessionLocal, current_account, admin_account):
    LeagueBase.metadata.create_all(engine)
    with SessionLocal() as db:
        for event_id, name, category, description in SEED_EVENTS:
            existing_event = db.get(ChallengeEvent, event_id)
            if existing_event is None:
                db.add(ChallengeEvent(event_id=event_id, name_ar=name, category=category,
                                      description_ar=description, capacity=100 if event_id == "city_sprint" else 32,
                                      registered_count=0, active=True, updated_at=int(time.time())))
            elif event_id == "city_sprint":
                # Upgrade existing installations without resetting current registrations.
                existing_event.capacity = 100
                existing_event.updated_at = int(time.time())
        db.commit()

    @app.get("/v50/challenges")
    def v50_challenge_catalog():
        with SessionLocal() as db:
            rows = db.scalars(select(ChallengeEvent).order_by(ChallengeEvent.category, ChallengeEvent.event_id)).all()
            return {"events": [_event_payload(row) for row in rows],
                    "scope": "registration_board",
                    "notice": "التسجيل فقط؛ النتائج والجوائز لا تُحتسب قبل ربط نقاط التحقق والتحقق الخادمي."}

    @app.post("/v50/challenges/{event_id}/join")
    def v50_challenge_join(event_id: str, account=Depends(current_account)):
        with SessionLocal() as db:
            event = db.get(ChallengeEvent, event_id)
            if not event:
                raise HTTPException(404, "الفعالية غير موجودة")
            if not event.active:
                raise HTTPException(409, "التسجيل مغلق لهذه الفعالية")
            existing = db.scalar(select(ChallengeRegistration).where(
                ChallengeRegistration.account_id == account.id,
                ChallengeRegistration.event_id == event_id))
            if existing and existing.status == "registered":
                raise HTTPException(409, "أنت مسجل بالفعل")
            reserved = db.execute(update(ChallengeEvent).where(
                ChallengeEvent.event_id == event_id,
                ChallengeEvent.active.is_(True),
                ChallengeEvent.registered_count < ChallengeEvent.capacity
            ).values(registered_count=ChallengeEvent.registered_count + 1))
            if reserved.rowcount != 1:
                db.rollback()
                raise HTTPException(409, "اكتمل عدد المشاركين أو أُغلق التسجيل")
            now = int(time.time())
            if existing:
                existing.status = "registered"
                existing.joined_at = now
                existing.cancelled_at = 0
                registration = existing
            else:
                registration = ChallengeRegistration(account_id=account.id, event_id=event_id,
                                                       status="registered", joined_at=now)
                db.add(registration)
            db.commit()
            return {"success": True, "registration_id": registration.id, "event_id": event_id,
                    "status": "registered"}

    @app.post("/v50/challenges/{event_id}/leave")
    def v50_challenge_leave(event_id: str, account=Depends(current_account)):
        with SessionLocal() as db:
            registration = db.scalar(select(ChallengeRegistration).where(
                ChallengeRegistration.account_id == account.id,
                ChallengeRegistration.event_id == event_id))
            if not registration or registration.status != "registered":
                raise HTTPException(409, "لا يوجد تسجيل نشط لهذه الفعالية")
            changed = db.execute(update(ChallengeRegistration).where(
                ChallengeRegistration.id == registration.id,
                ChallengeRegistration.status == "registered"
            ).values(status="cancelled", cancelled_at=int(time.time())))
            if changed.rowcount != 1:
                db.rollback()
                raise HTTPException(409, "تعذر إلغاء التسجيل؛ حاول مجدداً")
            db.execute(update(ChallengeEvent).where(
                ChallengeEvent.event_id == event_id,
                ChallengeEvent.registered_count > 0
            ).values(registered_count=ChallengeEvent.registered_count - 1))
            db.commit()
            return {"success": True, "event_id": event_id, "status": "cancelled"}

    @app.get("/v50/challenges/me")
    def v50_my_challenges(account=Depends(current_account)):
        with SessionLocal() as db:
            rows = db.scalars(select(ChallengeRegistration).where(
                ChallengeRegistration.account_id == account.id
            ).order_by(ChallengeRegistration.joined_at.desc()).limit(50)).all()
            return {"registrations": [
                {"id": row.id, "event_id": row.event_id, "status": row.status,
                 "joined_at": row.joined_at, "cancelled_at": row.cancelled_at}
                for row in rows
            ]}

    @app.patch("/v50/admin/challenges/{event_id}/active")
    def v50_admin_set_challenge_active(event_id: str, active: bool, actor=Depends(admin_account)):
        with SessionLocal() as db:
            event = db.get(ChallengeEvent, event_id)
            if not event:
                raise HTTPException(404, "الفعالية غير موجودة")
            event.active = active
            event.updated_at = int(time.time())
            db.commit()
            return {"success": True, "event": _event_payload(event)}
