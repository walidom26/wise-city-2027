"""V50 server-side challenge run lifecycle and anti-abuse timing.

This validates registration, run ownership, ordered checkpoints, minimum segment
spacing and minimum total duration. It deliberately does NOT claim authoritative
world-position validation: that requires trusted server movement/physics telemetry.
No cash or item rewards are issued by this module.
"""
from __future__ import annotations

import time
from sqlalchemy import Integer, String, select, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.exc import IntegrityError
from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field
from app.v50_challenge_league import ChallengeRegistration, ChallengeEvent
from app.v56_weekly_race_schedule import weekly_race_schedule


class ChallengeRunBase(DeclarativeBase):
    pass


class ChallengeRun(ChallengeRunBase):
    __tablename__ = "v50_challenge_runs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[int] = mapped_column(Integer, index=True)
    event_id: Mapped[str] = mapped_column(String(32), index=True)
    player_name: Mapped[str] = mapped_column(String(80), default="Player")
    status: Mapped[str] = mapped_column(String(16), default="running", index=True)
    checkpoint_index: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[int] = mapped_column(Integer, default=0)
    last_checkpoint_at: Mapped[int] = mapped_column(Integer, default=0)
    finished_at: Mapped[int] = mapped_column(Integer, default=0)
    elapsed_ms: Mapped[int] = mapped_column(Integer, default=0)


Index(
    "uq_v50_challenge_runs_one_active_per_account",
    ChallengeRun.account_id,
    unique=True,
    sqlite_where=(ChallengeRun.status == "running"),
    postgresql_where=(ChallengeRun.status == "running"),
)


class CheckpointInput(BaseModel):
    checkpoint_index: int = Field(ge=1, le=5)


# Five ordered gates for the first playable checkpoint courses. Position is
# intentionally not accepted from the client as proof of location.
EVENT_RULES = {
    "city_sprint": {"checkpoints": 5, "minimum_seconds": 55, "maximum_seconds": 600},
    "desert_drift": {"checkpoints": 5, "minimum_seconds": 45, "maximum_seconds": 600},
    "precision_park": {"checkpoints": 5, "minimum_seconds": 38, "maximum_seconds": 600},
    "rooftop_parkour": {"checkpoints": 5, "minimum_seconds": 65, "maximum_seconds": 900},
    "team_relay": {"checkpoints": 5, "minimum_seconds": 80, "maximum_seconds": 900},
    "stunt_arena": {"checkpoints": 5, "minimum_seconds": 42, "maximum_seconds": 600},
}
MIN_CHECKPOINT_GAP_SECONDS = 1


def _run_payload(run: ChallengeRun) -> dict:
    return {
        "run_id": run.id, "event_id": run.event_id, "status": run.status,
        "checkpoint": run.checkpoint_index, "total_checkpoints": 5,
        "started_at": run.started_at, "elapsed_ms": run.elapsed_ms,
    }


def register_v50_runs(app, engine, SessionLocal, current_account, Profile):
    ChallengeRunBase.metadata.create_all(engine)
    Index("uq_v50_challenge_runs_one_active_per_account", ChallengeRun.account_id, unique=True,
          sqlite_where=(ChallengeRun.status == "running"),
          postgresql_where=(ChallengeRun.status == "running")).create(engine, checkfirst=True)

    @app.post("/v50/challenges/{event_id}/start")
    def v50_challenge_start(event_id: str, account=Depends(current_account)):
        if event_id not in EVENT_RULES:
            raise HTTPException(404, "الفعالية غير موجودة")
        if event_id == "city_sprint" and not weekly_race_schedule()["event_window"]:
            raise HTTPException(409, "سباق المدينة الأسبوعي يبدأ تلقائياً يوم الجمعة الساعة 20:00 حسب ساعة اللعبة")
        with SessionLocal() as db:
            event = db.get(ChallengeEvent, event_id)
            if not event or not event.active:
                raise HTTPException(409, "التسجيل في هذه الفعالية مغلق")
            registration = db.scalar(select(ChallengeRegistration).where(
                ChallengeRegistration.account_id == account.id,
                ChallengeRegistration.event_id == event_id,
                ChallengeRegistration.status == "registered",
            ))
            if not registration:
                raise HTTPException(403, "سجّل في الفعالية أولاً")
            now = int(time.time())
            active = db.scalar(select(ChallengeRun).where(
                ChallengeRun.account_id == account.id, ChallengeRun.status == "running"
            ))
            if active and now - active.started_at <= EVENT_RULES[active.event_id]["maximum_seconds"]:
                raise HTTPException(409, "لديك محاولة أخرى قيد التنفيذ")
            if active:
                active.status = "expired"
                active.finished_at = now
                db.commit()
            run = ChallengeRun(
                account_id=account.id, event_id=event_id,
                player_name=(getattr(db.scalar(select(Profile).where(Profile.account_id == account.id)), "display_name", None) or f"Player {account.id}")[:80],
                status="running", checkpoint_index=0, started_at=now,
                last_checkpoint_at=now,
            )
            db.add(run)
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
                raise HTTPException(409, "لديك محاولة أخرى قيد التنفيذ")
            db.refresh(run)
            return _run_payload(run)

    @app.post("/v50/challenges/runs/{run_id}/checkpoint")
    def v50_challenge_checkpoint(run_id: int, payload: CheckpointInput,
                                 account=Depends(current_account)):
        with SessionLocal() as db:
            run = db.get(ChallengeRun, run_id)
            if not run:
                raise HTTPException(404, "المحاولة غير موجودة")
            if run.account_id != account.id:
                raise HTTPException(403, "هذه المحاولة لا تخص حسابك")
            if run.status != "running":
                raise HTTPException(409, "المحاولة ليست قيد التنفيذ")
            registration = db.scalar(select(ChallengeRegistration).where(
                ChallengeRegistration.account_id == account.id,
                ChallengeRegistration.event_id == run.event_id,
                ChallengeRegistration.status == "registered",
            ))
            if not registration:
                run.status = "invalid"
                db.commit()
                raise HTTPException(403, "تم إلغاء تسجيلك؛ أُبطلت المحاولة")
            expected = run.checkpoint_index + 1
            if payload.checkpoint_index != expected:
                raise HTTPException(409, "نقطة التحقق غير صحيحة أو تم تجاوز ترتيبها")
            now = int(time.time())
            rules = EVENT_RULES[run.event_id]
            if now - run.started_at > rules["maximum_seconds"]:
                run.status = "expired"
                run.finished_at = now
                db.commit()
                raise HTTPException(410, "انتهت مهلة المحاولة؛ ابدأ محاولة جديدة")
            if now - run.last_checkpoint_at < MIN_CHECKPOINT_GAP_SECONDS:
                raise HTTPException(429, "الوصول بين نقاط التحقق أسرع من الحد المسموح")
            run.checkpoint_index = payload.checkpoint_index
            run.last_checkpoint_at = now
            if run.checkpoint_index >= rules["checkpoints"]:
                elapsed = now - run.started_at
                if elapsed < rules["minimum_seconds"]:
                    run.status = "invalid"
                    db.commit()
                    raise HTTPException(422, "زمن المحاولة أقل من الحد الواقعي المسموح")
                run.status = "provisional"
                run.finished_at = now
                run.elapsed_ms = elapsed * 1000
            db.commit()
            return _run_payload(run)

    @app.get("/v50/challenges/{event_id}/leaderboard")
    def v50_challenge_leaderboard(event_id: str):
        if event_id not in EVENT_RULES:
            raise HTTPException(404, "الفعالية غير موجودة")
        with SessionLocal() as db:
            rows = db.scalars(select(ChallengeRun).where(
                ChallengeRun.event_id == event_id,
                ChallengeRun.status == "verified",
            ).order_by(ChallengeRun.elapsed_ms.asc(), ChallengeRun.finished_at.asc()).limit(20)).all()
            return {"event_id": event_id, "results": [
                {"rank": index + 1, "player": row.player_name,
                 "elapsed_ms": row.elapsed_ms, "finished_at": row.finished_at}
                for index, row in enumerate(rows)
            ], "notice": "لا تظهر في الترتيب إلا النتائج المعتمدة بحالة verified؛ إكمال نقاط العميل وحده يسجل provisional ولا يثبت موقع المركبة."}
