    if account.id not in (row.caller_id, row.assigned_to) and account.role not in ("owner", "administrator", "senior_admin"):
        raise HTTPException(403, "Incident history is private")
    events = db.scalars(select(RpEmergencyEvent).where(RpEmergencyEvent.incident_id == incident_id).order_by(RpEmergencyEvent.id.asc())).all()
    care = db.scalars(select(RpMedicalCareLog).where(RpMedicalCareLog.incident_id == incident_id).order_by(RpMedicalCareLog.id.asc())).all()
    return {
        "incident": _rp_incident_payload(row),
        "events": [{"event": e.event, "details": e.details, "actor_id": e.actor_id, "created_at": e.created_at} for e in events],
        "medical_care": [{"treatment": c.treatment, "patient_id": c.patient_id, "medic_id": c.medic_id, "health_before": c.health_before, "health_after": c.health_after, "created_at": c.created_at} for c in care],
    }

# V28.5 additive civic identity, driver licensing, vehicle registration and police road checks.
from app.v28_civic import register_v28
register_v28(app, engine, current_account, db_dep, Profile, WalletTransaction, FactionMembership, OwnedVehicle)

# V39: playable mechanic workshop and taxi dispatch, billing and trip records.
from app.v39_services import register_v39
register_v39(app, engine, current_account, db_dep, Profile, WalletTransaction, FactionMembership, OwnedVehicle)

# V50: persistent city challenge event board (registration only; no unverified rewards).
from app.v50_challenge_league import register_v50
register_v50(app, engine, SessionLocal, current_account, admin_account)

# V50: server-side challenge run state, ordered checkpoints and provisional leaderboard.
from app.v50_challenge_runs import register_v50_runs
register_v50_runs(app, engine, SessionLocal, current_account, Profile)

# V51: unified activity board over the existing V26/V50 event systems.
from app.v51_activity_board import register_v51_activity_board
register_v51_activity_board(app, engine, current_account)

# V40: one authoritative command/uniform contract for the four main factions.
from app.faction_command_v40 import register_v40
register_v40(app, {"Base": Base, "engine": engine, "FactionMembership": FactionMembership,
                   "FactionMemberUnit": FactionMemberUnit, "CharacterAppearance": CharacterAppearance,
                   "FactionActionLog": FactionActionLog, "FactionLeave": FactionLeave,
                   "V23FactionRecord": V23FactionRecord, "V23_FACTIONS": V23_FACTIONS,
                   "FACTION_FLEET": FACTION_FLEET, "current_account": current_account,
                   "db_dep": db_dep, "official_uniform_payload": official_uniform_payload})

# V52: daily objectives use authoritative completed job runs and atomic one-time rewards.
from app.v52_daily_missions import register_v52_daily_missions
register_v52_daily_missions(app, Base, engine, current_account, db_dep, Profile, WalletTransaction, JobRun)

# V53: player-owned businesses, employee invitations and funded payroll.
from app.v53_player_businesses import register_v53_businesses
register_v53_businesses(app, Base, engine, current_account, db_dep, Profile, Account, WalletTransaction)


# V54: escrow-backed player-to-player service contracts.
from app.v54_service_contracts import register_v54_contracts
register_v54_contracts(app, Base, engine, current_account, db_dep, Profile, Account, WalletTransaction)

from app.v55_gang_mentorship import register_v55_mentorship
register_v55_mentorship(app, Base, engine, current_account, db_dep, Profile, WalletTransaction, JobRun)

# V56: faction-specific facilities, rank/unit room access and command-reviewed training certifications.
from app.v56_faction_professions import register_v56
register_v56(app, Base, engine, current_account, db_dep, FactionMembership, FactionMemberUnit, FactionActionLog)
