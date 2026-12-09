"""Faction-scoped supervisor and leader appointment controls.

Supervisors are deliberately not faction command staff: they can only appoint or
remove the single faction leader for their assigned faction. All operational
faction permissions remain with the faction's own in-game ranks.
"""
import json
import time
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text, inspect

FACTIONS = {"police", "army", "republican_guard", "ems"}
ADMIN_LEVEL = {"helper": 1, "moderator": 2, "administrator": 3,
               "faction_supervisor": 4, "senior_admin": 4, "owner": 5}
SUPERVISOR_APPOINTING_ROLES = {"administrator", "senior_admin", "owner"}
SUPERVISOR_READING_ROLES = {"moderator", "administrator", "senior_admin", "owner"}

def register_v28_faction_supervision(app, engine, Account, Profile, FactionMembership,
        CharacterAppearance, FactionMemberUnit, current_account, db_dep,
        official_uniform_payload, faction_catalog):
    with engine.begin() as conn:
        conn.execute(text("""CREATE TABLE IF NOT EXISTS v28_faction_supervisors (
            account_id INTEGER PRIMARY KEY, faction_id VARCHAR(32) NOT NULL,
            assigned_by INTEGER NOT NULL, assigned_at INTEGER NOT NULL, active INTEGER NOT NULL DEFAULT 1, previous_role VARCHAR(24) NOT NULL DEFAULT 'moderator')"""))
        conn.execute(text("""CREATE TABLE IF NOT EXISTS v28_faction_leaders (
            faction_id VARCHAR(32) PRIMARY KEY, account_id INTEGER NOT NULL,
            appointed_by INTEGER NOT NULL, appointed_at INTEGER NOT NULL, previous_rank INTEGER NOT NULL DEFAULT 1)"""))
    supervisor_columns = {col["name"] for col in inspect(engine).get_columns("v28_faction_supervisors")}
    if "previous_role" not in supervisor_columns:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE v28_faction_supervisors ADD COLUMN previous_role VARCHAR(24) NOT NULL DEFAULT 'moderator'"))
    if "previous_rank" not in {col["name"] for col in inspect(engine).get_columns("v28_faction_leaders")}:
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE v28_faction_leaders ADD COLUMN previous_rank INTEGER NOT NULL DEFAULT 1"))
    router = APIRouter(prefix="/v28/faction-supervision", tags=["Faction supervision"])
    def role(db, aid):
        row = db.execute(text("SELECT level FROM v25_admin_roles WHERE account_id=:a AND active=1"), {"a":aid}).mappings().first()
        if not row:
            return None
        suspended = db.execute(text("""SELECT id FROM v27_admin_discipline
            WHERE target_account_id=:a AND action='suspension' AND status='active'
            AND (ends_at IS NULL OR ends_at>:t) ORDER BY id DESC LIMIT 1"""),
            {"a":aid,"t":int(time.time())}).first()
        if suspended:
            raise HTTPException(403, "Administrative access is temporarily suspended")
        return row["level"]
    def supervisor_faction(db, account):
        if role(db, account.id) != "faction_supervisor":
            raise HTTPException(403, "Faction supervisor role required")
        row = db.execute(text("SELECT faction_id FROM v28_faction_supervisors WHERE account_id=:a AND active=1"), {"a":account.id}).mappings().first()
        if not row:
            raise HTTPException(403, "No active faction assignment")
        return row["faction_id"]
    def leader_uniform(db, member, faction_id):
        catalog = faction_catalog.get(faction_id, {})
        ranks = catalog.get("ranks", [])
        max_rank = max(1, len(ranks))
        unit_row = db.get(FactionMemberUnit, member.account_id)
        unit = unit_row.unit_id if unit_row else {
            "police":"patrol", "army":"infantry", "republican_guard":"ceremonial", "ems":"medical_center"
        }[faction_id]
        payload = official_uniform_payload(faction_id, max_rank, unit, "faction_commander", "standard", True, False)
        member.rank = max_rank
        # The regular character snapshot derives the official uniform from this
        # authoritative faction rank and on-duty state; client outfit is not trusted.
        return payload
    class SupervisorAssignment(BaseModel):
        account_id: int = Field(gt=0)
        faction_id: str = Field(pattern="^(police|army|republican_guard|ems)$")
        reason: str = Field(min_length=5, max_length=300)
    class LeaderChange(BaseModel):
        account_id: int = Field(gt=0)
        reason: str = Field(min_length=5, max_length=300)
    @router.post("/assign-supervisor")
    def assign_supervisor(data: SupervisorAssignment, actor=Depends(current_account), db=Depends(db_dep)):
        actor_role = role(db, actor.id) or actor.role
        if actor_role not in SUPERVISOR_APPOINTING_ROLES:
            raise HTTPException(403, "Only ADMINISTRATOR, SENIOR ADMIN or OWNER can appoint a faction supervisor")
        target = db.get(Account, data.account_id)
        if not target: raise HTTPException(404, "Account not found")
        target_role = role(db, target.id) or target.role
        current_assignment = db.execute(text("SELECT previous_role FROM v28_faction_supervisors WHERE account_id=:a AND active=1"), {"a":target.id}).mappings().first()
        if target_role not in ("moderator", "administrator") and not (target_role == "faction_supervisor" and current_assignment):
            raise HTTPException(400, "Supervisor must be selected from MODERATOR or ADMINISTRATOR")
        original_role = current_assignment["previous_role"] if current_assignment else target_role
        if ADMIN_LEVEL.get(actor_role, 0) <= ADMIN_LEVEL.get(original_role, 0):
            raise HTTPException(403, "A supervisor must be appointed by an administrator of a higher rank")
        # A supervisor receives only the isolated leader-appointment permission;
        # converting an administrator into this scoped role does not grant admin powers.
        prior_leader = db.execute(text("SELECT faction_id,previous_rank FROM v28_faction_leaders WHERE account_id=:a"), {"a":target.id}).mappings().first()
        if prior_leader:
            faction_member = db.get(FactionMembership, target.id)
            if faction_member:
                faction_member.rank = max(1, int(prior_leader["previous_rank"]))
            db.execute(text("DELETE FROM v28_faction_leaders WHERE faction_id=:f"), {"f":prior_leader["faction_id"]})
        db.execute(text("""INSERT INTO v25_admin_roles(account_id,level,assigned_by,reason,active,updated_at)
            VALUES(:a,'faction_supervisor',:by,:r,1,:t)
            ON CONFLICT(account_id) DO UPDATE SET level='faction_supervisor',assigned_by=:by,reason=:r,active=1,updated_at=:t"""),
            {"a":target.id,"by":actor.id,"r":data.reason,"t":int(time.time())})
        db.execute(text("""INSERT INTO v28_faction_supervisors(account_id,faction_id,assigned_by,assigned_at,active,previous_role)
            VALUES(:a,:f,:by,:t,1,:pr) ON CONFLICT(account_id) DO UPDATE SET faction_id=:f,assigned_by=:by,assigned_at=:t,active=1,previous_role=:pr"""),
            {"a":target.id,"f":data.faction_id,"by":actor.id,"t":int(time.time()),"pr":original_role})
        db.execute(text("INSERT INTO v25_audit(admin_id,target_id,action,reason,before_json,after_json,created_at) VALUES(:a,:t,'faction.supervisor.assign',:r,'{}',:f,:x)"),
                   {"a":actor.id,"t":target.id,"r":data.reason,"f":data.faction_id,"x":int(time.time())})
        db.commit()
        return {"success":True,"account_id":target.id,"role":"faction_supervisor","faction_id":data.faction_id,
                "scope":"leader_appointment_only"}
    @router.post("/remove-supervisor")
    def remove_supervisor(data: LeaderChange, actor=Depends(current_account), db=Depends(db_dep)):
        actor_role = role(db, actor.id) or actor.role
        if actor_role not in SUPERVISOR_APPOINTING_ROLES:
            raise HTTPException(403, "Only ADMINISTRATOR, SENIOR ADMIN or OWNER can remove a faction supervisor")
        assignment = db.execute(text("SELECT previous_role,faction_id FROM v28_faction_supervisors WHERE account_id=:a AND active=1"), {"a":data.account_id}).mappings().first()
        if not assignment:
            raise HTTPException(404, "No active supervisor assignment for this account")
        if ADMIN_LEVEL.get(actor_role, 0) <= ADMIN_LEVEL.get(assignment["previous_role"], 0):
            raise HTTPException(403, "Only a higher-ranking administrator can remove this supervisor")
        db.execute(text("UPDATE v25_admin_roles SET level=:l,assigned_by=:by,reason=:r,active=1,updated_at=:t WHERE account_id=:a"),
                   {"l":assignment["previous_role"],"by":actor.id,"r":data.reason,"t":int(time.time()),"a":data.account_id})
        prior_leader = db.execute(text("SELECT faction_id,previous_rank FROM v28_faction_leaders WHERE account_id=:a"), {"a":data.account_id}).mappings().first()
        if prior_leader:
            faction_member = db.get(FactionMembership, data.account_id)
            if faction_member:
                faction_member.rank = max(1, int(prior_leader["previous_rank"]))
            db.execute(text("DELETE FROM v28_faction_leaders WHERE faction_id=:f"), {"f":prior_leader["faction_id"]})
        db.execute(text("UPDATE v28_faction_supervisors SET active=0 WHERE account_id=:a"), {"a":data.account_id})
        db.execute(text("INSERT INTO v25_audit(admin_id,target_id,action,reason,before_json,after_json,created_at) VALUES(:a,:t,'faction.supervisor.remove',:r,:f,:l,:x)"),
                   {"a":actor.id,"t":data.account_id,"r":data.reason,"f":assignment["faction_id"],"l":assignment["previous_role"],"x":int(time.time())})
        db.commit()
        return {"success":True,"account_id":data.account_id,"restored_role":assignment["previous_role"],"faction_id":assignment["faction_id"]}
    @router.get("/supervisors")
    def supervisors(actor=Depends(current_account), db=Depends(db_dep)):
        actor_role = role(db, actor.id) or actor.role
        if actor_role not in SUPERVISOR_READING_ROLES:
            raise HTTPException(403, "Only MODERATOR or higher can view supervisor assignments")
        rows = db.execute(text("""SELECT s.account_id,COALESCE(p.display_name,'') display_name,
            s.faction_id,s.assigned_by,s.assigned_at,s.previous_role
            FROM v28_faction_supervisors s LEFT JOIN profiles p ON p.account_id=s.account_id
            WHERE s.active=1 ORDER BY s.faction_id,s.account_id""")).mappings().all()
        return {"supervisors":[dict(row) for row in rows]}
    @router.get("/my-faction")
    def my_faction(actor=Depends(current_account), db=Depends(db_dep)):
        faction = supervisor_faction(db, actor)
        leader = db.execute(text("SELECT l.account_id,p.display_name FROM v28_faction_leaders l LEFT JOIN profiles p ON p.account_id=l.account_id WHERE l.faction_id=:f"), {"f":faction}).mappings().first()
        return {"faction_id":faction,"leader":dict(leader) if leader else None,
                "allowed_actions":["appoint_leader","remove_leader"],
                "forbidden_actions":["rank_changes","member_discipline","unit_changes","recruitment","daily_operations"]}
    @router.post("/leader")
    def appoint_leader(data: LeaderChange, actor=Depends(current_account), db=Depends(db_dep)):
        faction = supervisor_faction(db, actor)
        if data.account_id == actor.id:
            raise HTTPException(403, "A faction supervisor cannot appoint themselves as faction leader")
        member = db.get(FactionMembership, data.account_id)
        if not member or member.faction_id != faction:
            raise HTTPException(400, "The selected player is not a member of your assigned faction")
        if role(db, data.account_id) == "faction_supervisor":
            raise HTTPException(400, "A faction supervisor cannot be appointed as the faction leader")
        existing = db.execute(text("SELECT account_id FROM v28_faction_leaders WHERE faction_id=:f"), {"f":faction}).mappings().first()
        if existing and existing["account_id"] == data.account_id:
            raise HTTPException(409, "This member is already the faction leader")
        previous = db.get(FactionMembership, existing["account_id"]) if existing else None
        incoming_previous_rank = int(member.rank)
        if previous and existing:
            saved = db.execute(text("SELECT previous_rank FROM v28_faction_leaders WHERE faction_id=:f"), {"f":faction}).mappings().first()
            previous.rank = max(1, min(int(saved["previous_rank"]) if saved else 1, len(faction_catalog.get(faction, {}).get("ranks", [])) - 1))
        uniform = leader_uniform(db, member, faction)
        db.execute(text("""INSERT INTO v28_faction_leaders(faction_id,account_id,appointed_by,appointed_at,previous_rank)
            VALUES(:f,:a,:by,:t,:pr) ON CONFLICT(faction_id) DO UPDATE SET account_id=:a,appointed_by=:by,appointed_at=:t,previous_rank=:pr"""),
            {"f":faction,"a":member.account_id,"by":actor.id,"t":int(time.time()),"pr":incoming_previous_rank})
        db.execute(text("INSERT INTO v25_audit(admin_id,target_id,action,reason,before_json,after_json,created_at) VALUES(:a,:t,'faction.leader.appoint',:r,'{}',:f,:x)"),
                   {"a":actor.id,"t":member.account_id,"r":data.reason,"f":faction,"x":int(time.time())})
        db.commit()
        return {"success":True,"faction_id":faction,"leader_account_id":member.account_id,
                "rank":member.rank,"uniform":uniform,"message":"Leader appointed; faction supervisor has no operational faction powers."}
    @router.delete("/leader")
    def remove_leader(data: LeaderChange, actor=Depends(current_account), db=Depends(db_dep)):
        faction = supervisor_faction(db, actor)
        row = db.execute(text("SELECT account_id FROM v28_faction_leaders WHERE faction_id=:f"), {"f":faction}).mappings().first()
        if not row or row["account_id"] != data.account_id:
            raise HTTPException(404, "This player is not the current leader of your assigned faction")
        member = db.get(FactionMembership, data.account_id)
        if member:
            saved = db.execute(text("SELECT previous_rank FROM v28_faction_leaders WHERE faction_id=:f"), {"f":faction}).mappings().first()
            member.rank = max(1, min(int(saved["previous_rank"]) if saved else 1, len(faction_catalog.get(faction, {}).get("ranks", [])) - 1))
        db.execute(text("DELETE FROM v28_faction_leaders WHERE faction_id=:f"), {"f":faction})
        db.execute(text("INSERT INTO v25_audit(admin_id,target_id,action,reason,before_json,after_json,created_at) VALUES(:a,:t,'faction.leader.remove',:r,:f,'{}',:x)"),
                   {"a":actor.id,"t":data.account_id,"r":data.reason,"f":faction,"x":int(time.time())})
        db.commit()
        return {"success":True,"faction_id":faction,"removed_leader_id":data.account_id,
                "message":"Leadership removed; member returned to the rank below commander."}
    app.include_router(router)
