"""WISE CITY RP V25 administration layer.
Server-authoritative admin levels, confirmation gates, durable audit and support workflow.
"""
import secrets, time
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text

LEVELS = {"helper": 1, "moderator": 2, "administrator": 3, "faction_supervisor": 4, "senior_admin": 4, "owner": 5}
PERMISSIONS = {
    # HELPER: support and basic moderation, deliberately no ban permission.
    "helper": {"players.read", "players.warn", "players.mute", "players.jail", "players.teleport", "players.bring", "vehicles.repair", "tickets.read", "tickets.reply", "tickets.assign_self", "reports.read", "appeals.read"},
    # MODERATOR: helper plus temporary bans (duration capped in action handler), vehicle and freecam controls.
    "moderator": {"players.read", "players.warn", "players.mute", "players.jail", "players.teleport", "players.bring", "players.freeze", "players.spectate", "players.kick", "players.ban", "players.pardon", "vehicles.repair", "vehicles.manage", "tickets.read", "tickets.reply", "tickets.assign", "reports.read", "admin.freecam", "factions.supervisors.read", "roles.read", "audit.read", "appeals.read", "appeals.review"},
    # ADMINISTRATOR: unrestricted ban duration and broader moderation.
    "administrator": {"players.read", "players.warn", "players.mute", "players.jail", "players.teleport", "players.bring", "players.freeze", "players.spectate", "players.kick", "players.ban", "players.pardon", "vehicles.repair", "vehicles.manage", "tickets.read", "tickets.reply", "tickets.assign", "reports.read", "admin.freecam", "factions.manage", "economy.manage", "announcements.create", "events.manage", "factions.supervisors.manage", "roles.read", "roles.manage", "audit.read", "appeals.read", "appeals.review"},
    "faction_supervisor": {"factions.supervise"},
    "senior_admin": {"players.read", "players.warn", "players.mute", "players.jail", "players.teleport", "players.bring", "players.freeze", "players.spectate", "players.kick", "players.ban", "players.pardon", "vehicles.repair", "vehicles.manage", "tickets.read", "tickets.reply", "tickets.assign", "reports.read", "admin.freecam", "factions.manage", "economy.manage", "announcements.create", "notifications.send", "events.manage", "roles.manage", "roles.read", "audit.read", "factions.supervisors.manage", "appeals.read", "appeals.review"},
    "owner": {"*"},
}
SENSITIVE = {"players.teleport", "players.bring", "players.kick", "players.jail", "players.ban", "players.pardon", "roles.manage", "economy.manage"}

def normalize_admin_role(value):
    """Return a recognized administrative role, never promote ordinary players to HELPER."""
    return value if value in LEVELS else None


def can_manage_admin_role(actor_level, target_level, requested_level, is_self=False):
    """Only a strictly higher-ranked admin may change a lower-ranked staff member."""
    return (not is_self and actor_level > target_level and actor_level > requested_level)

def can_target_admin_account(actor_role, target_role):
    """Staff-targeted moderation requires a strictly higher rank; OWNER is protected."""
    actor_level = LEVELS.get(actor_role, 0)
    target_level = LEVELS.get(target_role, 0)
    if target_role == "owner":
        return False
    if target_level == 0:
        return actor_level > 0
    return actor_level > target_level


def can_manage_assigned_ticket(actor_role, actor_id, assigned_admin_id):
    """Assigned tickets belong to their handler; only reassignment-capable ranks may override."""
    if assigned_admin_id is None or assigned_admin_id == actor_id:
        return True
    permissions = PERMISSIONS.get(actor_role, set())
    return "tickets.assign" in permissions or "*" in permissions


def can_assign_ticket(status, target_is_active_staff):
    """Closed tickets cannot be claimed or reassigned; assignees must be active staff."""
    return status != "closed" and bool(target_is_active_staff)


def install(engine):
    ddl = [
    "CREATE TABLE IF NOT EXISTS v25_admin_roles (account_id INTEGER PRIMARY KEY, level VARCHAR(24) NOT NULL, assigned_by INTEGER, reason VARCHAR(300) NOT NULL DEFAULT '', active INTEGER NOT NULL DEFAULT 1, updated_at INTEGER NOT NULL)",
    "CREATE TABLE IF NOT EXISTS v25_admin_state (account_id INTEGER PRIMARY KEY, frozen INTEGER NOT NULL DEFAULT 0, spectating_target INTEGER, muted_until INTEGER NOT NULL DEFAULT 0, updated_at INTEGER NOT NULL)",
    "CREATE TABLE IF NOT EXISTS v25_confirmations (token VARCHAR(96) PRIMARY KEY, admin_id INTEGER NOT NULL, action VARCHAR(64) NOT NULL, target_id INTEGER, expires_at INTEGER NOT NULL, used INTEGER NOT NULL DEFAULT 0, created_at INTEGER NOT NULL)",
    "CREATE TABLE IF NOT EXISTS v25_audit (id INTEGER PRIMARY KEY AUTOINCREMENT, admin_id INTEGER NOT NULL, target_id INTEGER, action VARCHAR(64) NOT NULL, reason VARCHAR(500) NOT NULL, before_json TEXT NOT NULL DEFAULT '{}', after_json TEXT NOT NULL DEFAULT '{}', created_at INTEGER NOT NULL)",
    "CREATE TABLE IF NOT EXISTS v25_tickets (id INTEGER PRIMARY KEY AUTOINCREMENT, requester_id INTEGER NOT NULL, category VARCHAR(32) NOT NULL, subject VARCHAR(120) NOT NULL, status VARCHAR(20) NOT NULL DEFAULT 'open', assigned_admin_id INTEGER, rating INTEGER, closed_by INTEGER, created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL)",
    "CREATE TABLE IF NOT EXISTS v25_ticket_messages (id INTEGER PRIMARY KEY AUTOINCREMENT, ticket_id INTEGER NOT NULL, author_id INTEGER NOT NULL, body VARCHAR(2000) NOT NULL, created_at INTEGER NOT NULL)",
    "CREATE TABLE IF NOT EXISTS v25_appeals (id INTEGER PRIMARY KEY AUTOINCREMENT, punishment_id INTEGER NOT NULL UNIQUE, requester_id INTEGER NOT NULL, reason VARCHAR(1000) NOT NULL, status VARCHAR(20) NOT NULL DEFAULT 'open', reviewer_id INTEGER, decision_reason VARCHAR(1000) NOT NULL DEFAULT '', created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL)",
    "CREATE TABLE IF NOT EXISTS v25_reports (id INTEGER PRIMARY KEY AUTOINCREMENT, reporter_id INTEGER NOT NULL, target_id INTEGER, category VARCHAR(32) NOT NULL, description VARCHAR(1000) NOT NULL, status VARCHAR(20) NOT NULL DEFAULT 'open', assigned_admin_id INTEGER, created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL)",
    "CREATE TABLE IF NOT EXISTS v25_announcements (id INTEGER PRIMARY KEY AUTOINCREMENT, admin_id INTEGER NOT NULL, title VARCHAR(120) NOT NULL, body VARCHAR(1000) NOT NULL, audience VARCHAR(24) NOT NULL DEFAULT 'all', active INTEGER NOT NULL DEFAULT 1, created_at INTEGER NOT NULL)",
    "CREATE TABLE IF NOT EXISTS v25_notifications (id INTEGER PRIMARY KEY AUTOINCREMENT, admin_id INTEGER NOT NULL, target_id INTEGER, title VARCHAR(120) NOT NULL, body VARCHAR(1000) NOT NULL, read_at INTEGER, created_at INTEGER NOT NULL)",
    "CREATE TABLE IF NOT EXISTS v25_events (id INTEGER PRIMARY KEY AUTOINCREMENT, admin_id INTEGER NOT NULL, title VARCHAR(120) NOT NULL, details VARCHAR(1000) NOT NULL, starts_at INTEGER NOT NULL, ends_at INTEGER NOT NULL, status VARCHAR(20) NOT NULL DEFAULT 'scheduled', created_at INTEGER NOT NULL)",
    "CREATE TABLE IF NOT EXISTS v25_economy_actions (id INTEGER PRIMARY KEY AUTOINCREMENT, admin_id INTEGER NOT NULL, target_id INTEGER, action VARCHAR(32) NOT NULL, amount INTEGER NOT NULL DEFAULT 0, reason VARCHAR(300) NOT NULL, created_at INTEGER NOT NULL)",
    ]
    auto_id = "INTEGER PRIMARY KEY AUTOINCREMENT" if engine.dialect.name == "sqlite" else "BIGSERIAL PRIMARY KEY"
    with engine.begin() as c:
        for q in ddl: c.execute(text(q.replace("INTEGER PRIMARY KEY AUTOINCREMENT", auto_id)))

def register_v25(app, engine, SessionLocal, Account, Profile, Punishment, PlayerState, OwnedVehicle, OwnedProperty, FactionMembership, FactionApplication, AuctionListing, current_account, db_dep, live_world):
    install(engine)
    router = APIRouter(prefix="/v25", tags=["V25 Administration"])
    now = lambda: int(time.time())
    def one(db, sql, **p): return db.execute(text(sql), p).mappings().first()
    def many(db, sql, **p): return db.execute(text(sql), p).mappings().all()
    def base_role(account): return normalize_admin_role(account.role)
    def role(db, aid):
        r=one(db,"SELECT level FROM v25_admin_roles WHERE account_id=:a AND active=1",a=aid)
        return r["level"] if r and r["level"] in LEVELS else None
    def level(db, account): return LEVELS.get(role(db,account.id) or base_role(account), 0)
    def require(db, account, permission):
        name=role(db,account.id) or base_role(account)
        if not name: raise HTTPException(403,"Administrative role required")
        # V27 staff suspensions are enforced centrally for every protected admin action.
        suspended = db.execute(text("""SELECT id FROM v27_admin_discipline
            WHERE target_account_id=:a AND action='suspension' AND status='active'
            AND (ends_at IS NULL OR ends_at>:t) ORDER BY id DESC LIMIT 1"""),
            {"a":account.id,"t":now()}).first()
        if suspended:
            raise HTTPException(403,"Administrative access is temporarily suspended")
        allowed=PERMISSIONS.get(name,set())
        if "*" not in allowed and permission not in allowed: raise HTTPException(403,"Insufficient V25 permission")
        return name
    def audit(db, admin_id, target_id, action, reason, before="{}", after="{}"):
        db.execute(text("INSERT INTO v25_audit(admin_id,target_id,action,reason,before_json,after_json,created_at) VALUES(:a,:t,:o,:r,:b,:f,:x)"), {"a":admin_id,"t":target_id,"o":action,"r":reason[:500],"b":before,"f":after,"x":now()})
    def account_or_404(db, aid):
        row=db.get(Account,aid)
        if not row: raise HTTPException(404,"Player not found")
        return row
    def confirm(db, account, action, target, token):
        if action not in SENSITIVE: return
        row=one(db,"SELECT * FROM v25_confirmations WHERE token=:k AND admin_id=:a AND action=:o AND (target_id=:t OR target_id IS NULL) AND used=0 AND expires_at>:x",k=token or "",a=account.id,o=action,t=target,x=now())
        if not row: raise HTTPException(409,"Confirmation token required or expired")
        db.execute(text("UPDATE v25_confirmations SET used=1 WHERE token=:k"), {"k":token})
    class RoleIn(BaseModel): account_id:int=Field(gt=0); level:str=Field(pattern="^(player|helper|moderator|administrator|faction_supervisor|senior_admin|owner)$"); reason:str=Field(min_length=5,max_length=300)
    class ConfirmIn(BaseModel): action:str=Field(min_length=3,max_length=64); target_id:int=Field(default=0,ge=0)
    class ActionIn(BaseModel): action:str=Field(pattern="^(warn|mute|unmute|freeze|unfreeze|spectate|unspectate|teleport|bring|eject_vehicle|repair_vehicle|jail|kick|ban|pardon)$"); reason:str=Field(min_length=5,max_length=500); duration_seconds:int=Field(default=0,ge=0,le=31536000); confirmation_token:str=Field(default="",max_length=96); x:float=Field(default=0,ge=-10000,le=10000); y:float=Field(default=0,ge=-1000,le=10000); z:float=Field(default=0,ge=-10000,le=10000)
    class TicketIn(BaseModel): category:str=Field(pattern="^(technical|gameplay|report|billing|appeal|other)$"); subject:str=Field(min_length=3,max_length=120); body:str=Field(min_length=5,max_length=2000)
    class AppealIn(BaseModel): punishment_id:int=Field(gt=0); reason:str=Field(min_length=10,max_length=1000)
    class AppealReviewIn(BaseModel): status:str=Field(pattern="^(approved|rejected)$"); reason:str=Field(min_length=5,max_length=1000)
    class MessageIn(BaseModel): body:str=Field(min_length=1,max_length=2000)
    class AssignIn(BaseModel): admin_id:int=Field(default=0,ge=0)
    class StatusIn(BaseModel): status:str=Field(pattern="^(open|in_progress|waiting_player|closed)$")
    class RatingIn(BaseModel): rating:int=Field(ge=1,le=5)
    class ReportIn(BaseModel): target_id:Optional[int]=Field(default=None,gt=0); category:str=Field(min_length=2,max_length=32); description:str=Field(min_length=5,max_length=1000)
    class AnnouncementIn(BaseModel): title:str=Field(min_length=3,max_length=120); body:str=Field(min_length=5,max_length=1000); audience:str=Field(default="all",pattern="^(all|online|faction|staff)$")
    class EventIn(BaseModel): title:str=Field(min_length=3,max_length=120); details:str=Field(min_length=5,max_length=1000); starts_at:int=Field(gt=0); ends_at:int=Field(gt=0)
    class EconomyIn(BaseModel): target_id:int=Field(gt=0); amount:int=Field(le=1000000,ge=-1000000); reason:str=Field(min_length=5,max_length=300)
    class ReviewIn(BaseModel): status:str=Field(pattern="^(approved|rejected|resolved|dismissed|closed)$"); reason:str=Field(default="",max_length=300)
    class NoticeIn(BaseModel): target_id:Optional[int]=Field(default=None,gt=0); title:str=Field(min_length=3,max_length=120); body:str=Field(min_length=3,max_length=1000)
    @router.get("/admin/permissions")
    def permissions(account=Depends(current_account),db=Depends(db_dep)):
        r=role(db,account.id) or base_role(account)
        if not r: raise HTTPException(403,"Administrative role required")
        return {"account_id":account.id,"level":r,"numeric_level":LEVELS[r],"permissions":sorted(PERMISSIONS[r]) if "*" not in PERMISSIONS[r] else ["*"]}
    @router.post("/admin/confirm")
    def prepare(data:ConfirmIn,account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,data.action); token=secrets.token_urlsafe(48); db.execute(text("INSERT INTO v25_confirmations(token,admin_id,action,target_id,expires_at,created_at) VALUES(:k,:a,:o,:t,:e,:x)"),{"k":token,"a":account.id,"o":data.action,"t":data.target_id or None,"e":now()+120,"x":now()}); db.commit(); return {"confirmation_token":token,"expires_in":120,"action":data.action,"target_id":data.target_id}
    @router.get("/admin/players")
    def players(search:str="",limit:int=50,account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"players.read"); lim=max(1,min(limit,200)); term="%"+search.strip().lower()[:64]+"%"; rows=many(db,"SELECT a.id,a.email,a.role,p.display_name,p.level,p.faction,p.job,p.wanted,p.jail_until,p.last_x,p.last_y,p.last_z FROM accounts a LEFT JOIN profiles p ON p.account_id=a.id WHERE (:s='' OR lower(p.display_name) LIKE :term OR lower(a.email) LIKE :term OR CAST(a.id AS TEXT) LIKE :term) ORDER BY a.id DESC LIMIT :lim",s=search.strip(),term=term,lim=lim)
        return [{**dict(x),"online":live_world.is_online(x["id"])} for x in rows]
    @router.get("/admin/players/{target_id}")
    def detail(target_id:int,account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"players.read"); target=account_or_404(db,target_id); p=db.scalar(__import__('app.main',fromlist=['Profile']).Profile.__table__.select().where(__import__('app.main',fromlist=['Profile']).Profile.account_id==target_id))
        profile=db.get(Profile,target_id); state=db.get(PlayerState,target_id); punish=many(db,"SELECT id,action,reason,expires_at,active,created_at FROM punishments WHERE target_account_id=:t ORDER BY id DESC LIMIT 100",t=target_id); admin_state=one(db,"SELECT * FROM v25_admin_state WHERE account_id=:a",a=target_id)
        return {"account":{"id":target.id,"email":target.email,"role":target.role},"profile": {"display_name":profile.display_name,"level":profile.level,"cash":profile.cash,"bank":profile.bank,"faction":profile.faction,"job":profile.job,"wanted":profile.wanted,"jail_until":profile.jail_until} if profile else None,"state":{"x":state.x,"y":state.y,"z":state.z,"heading":state.heading} if state else None,"online":live_world.is_online(target_id),"v25_state":dict(admin_state) if admin_state else None,"punishments":[dict(x) for x in punish]}
    @router.post("/admin/players/{target_id}/action")
    def action(target_id:int,data:ActionIn,account=Depends(current_account),db=Depends(db_dep)):
        perm={"warn":"players.warn","mute":"players.mute","unmute":"players.mute","freeze":"players.freeze","unfreeze":"players.freeze","spectate":"players.spectate","unspectate":"players.spectate","teleport":"players.teleport","bring":"players.bring","eject_vehicle":"vehicles.manage","repair_vehicle":"vehicles.repair","jail":"players.jail","kick":"players.kick","ban":"players.ban","pardon":"players.pardon"}[data.action]; admin_level = require(db,account,perm); target=account_or_404(db,target_id)
        if data.action == "ban" and admin_level == "moderator" and (data.duration_seconds <= 0 or data.duration_seconds > 7 * 86400):
            raise HTTPException(403, "MODERATOR ban limit is 7 days; permanent or longer bans require ADMINISTRATOR")
        if data.action == "ban" and admin_level in ("administrator", "senior_admin", "owner") and data.duration_seconds > 31536000:
            raise HTTPException(422, "Ban duration exceeds the supported maximum")
        if target_id==account.id and data.action not in ("spectate","unspectate"): raise HTTPException(400,"Cannot target yourself")
        target_admin_role = role(db,target_id) or base_role(target)
        if not can_target_admin_account(admin_level, target_admin_role):
            raise HTTPException(403,"You cannot moderate a staff member at an equal or higher rank; OWNER accounts are protected")
        confirm(db,account,perm,target_id,data.confirmation_token); before={}
        if data.action in ("freeze","unfreeze","spectate","unspectate"):
            current=one(db,"SELECT * FROM v25_admin_state WHERE account_id=:a",a=target_id) or {}; before=dict(current); frozen=1 if data.action=="freeze" else 0; spectate=target_id if data.action=="spectate" else None
            db.execute(text("INSERT INTO v25_admin_state(account_id,frozen,spectating_target,updated_at) VALUES(:a,:f,:s,:t) ON CONFLICT(account_id) DO UPDATE SET frozen=:f,spectating_target=:s,updated_at=:t"),{"a":target_id,"f":frozen,"s":spectate,"t":now()})
        elif data.action in ("warn","mute","unmute","jail","ban","pardon"):
            if data.action in ("unmute","pardon"):
                kind="mute" if data.action=="unmute" else "ban"; db.execute(text("UPDATE punishments SET active=0 WHERE target_account_id=:t AND action=:o AND active=1"),{"t":target_id,"o":kind})
            else:
                expires=0 if data.action=="ban" and data.duration_seconds==0 else now()+data.duration_seconds
                kind="ban" if data.action=="ban" else data.action; db.add(Punishment(target_account_id=target_id,actor_account_id=account.id,action=kind,reason=data.reason,expires_at=expires,active=True))
            if data.action=="jail":
                p=db.get(Profile,target_id); p.jail_until=max(p.jail_until,now()+max(data.duration_seconds,60))
        elif data.action in ("teleport","bring"):
            st=db.get(PlayerState,target_id) or PlayerState(account_id=target_id); st.x,st.y,st.z=data.x,data.y,data.z; db.add(st); p=db.get(Profile,target_id); p.last_x,p.last_y,p.last_z=data.x,data.y,data.z
        elif data.action=="eject_vehicle":
            db.execute(text("UPDATE owned_vehicles SET lease_token=NULL,lease_until=0,stored=1 WHERE owner_account_id=:a AND lease_until>:t"),{"a":target_id,"t":now()})
        elif data.action=="repair_vehicle":
            result = db.execute(text("UPDATE owned_vehicles SET health=100 WHERE owner_account_id=:a AND health<100"), {"a":target_id})
            if result.rowcount == 0:
                raise HTTPException(404, "No damaged owned vehicle found for this player")
        audit(db,account.id,target_id,"player."+data.action,data.reason,"{}",str(before)); db.commit()
        return {"success":True,"action":data.action,"target_id":target_id,"recorded":True,"online":live_world.is_online(target_id)}
    @router.get("/admin/players/{target_id}/history")
    def history(target_id:int,limit:int=100,account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"players.read"); account_or_404(db,target_id); return {"admin_actions":[dict(x) for x in many(db,"SELECT * FROM v25_audit WHERE target_id=:t ORDER BY id DESC LIMIT :l",t=target_id,l=max(1,min(limit,300)))],"punishments":[dict(x) for x in many(db,"SELECT * FROM punishments WHERE target_account_id=:t ORDER BY id DESC LIMIT :l",t=target_id,l=max(1,min(limit,300)))],"reports":[dict(x) for x in many(db,"SELECT * FROM v25_reports WHERE target_id=:t ORDER BY id DESC",t=target_id)]}
    @router.post("/tickets")
    def create_ticket(data:TicketIn,account=Depends(current_account),db=Depends(db_dep)):
        r=db.execute(text("INSERT INTO v25_tickets(requester_id,category,subject,created_at,updated_at) VALUES(:a,:c,:s,:t,:t) RETURNING id"),{"a":account.id,"c":data.category,"s":data.subject,"t":now()}).first(); tid=r[0] if r else 0; db.execute(text("INSERT INTO v25_ticket_messages(ticket_id,author_id,body,created_at) VALUES(:i,:a,:b,:t)"),{"i":tid,"a":account.id,"b":data.body,"t":now()}); audit(db,account.id,None,"ticket.create",data.subject); db.commit(); return {"ticket_id":tid,"status":"open"}
    @router.get("/tickets")
    def tickets(account=Depends(current_account),db=Depends(db_dep)):
        admin_role = role(db, account.id) or base_role(account)
        if admin_role in LEVELS:
            require(db, account, "tickets.read")
            return [dict(x) for x in many(db,"SELECT * FROM v25_tickets ORDER BY updated_at DESC")]
        return [dict(x) for x in many(db,"SELECT * FROM v25_tickets WHERE requester_id=:a ORDER BY updated_at DESC",a=account.id)]
    @router.get("/tickets/{ticket_id}")
    def ticket(ticket_id:int,account=Depends(current_account),db=Depends(db_dep)):
        row=one(db,"SELECT * FROM v25_tickets WHERE id=:i",i=ticket_id)
        if not row: raise HTTPException(404,"Ticket not found")
        if row["requester_id"] != account.id:
            require(db, account, "tickets.read")
        return {"ticket":dict(row),"messages":[dict(x) for x in many(db,"SELECT * FROM v25_ticket_messages WHERE ticket_id=:i ORDER BY id",i=ticket_id)]}
    @router.post("/tickets/{ticket_id}/messages")
    def ticket_message(ticket_id:int,data:MessageIn,account=Depends(current_account),db=Depends(db_dep)):
        row=one(db,"SELECT * FROM v25_tickets WHERE id=:i",i=ticket_id)
        if not row: raise HTTPException(404,"Ticket not found")
        is_admin_reply = row["requester_id"] != account.id
        if row["status"] == "closed":
            raise HTTPException(409, "Closed tickets must be reopened before another message")
        if is_admin_reply:
            require(db, account, "tickets.reply")
            actor_role = role(db, account.id) or base_role(account)
            if not can_manage_assigned_ticket(actor_role, account.id, row["assigned_admin_id"]):
                raise HTTPException(403, "This ticket is assigned to another administrator")
        db.execute(text("INSERT INTO v25_ticket_messages(ticket_id,author_id,body,created_at) VALUES(:i,:a,:b,:t)"),{"i":ticket_id,"a":account.id,"b":data.body,"t":now()})
        db.execute(text("UPDATE v25_tickets SET updated_at=:t,status=CASE WHEN :ad=1 THEN 'waiting_player' ELSE 'open' END WHERE id=:i"),{"t":now(),"ad":1 if is_admin_reply else 0,"i":ticket_id})
        audit(db,account.id,row["requester_id"],"ticket.message",data.body); db.commit(); return {"success":True}
    @router.patch("/tickets/{ticket_id}/assign")
    def assign(ticket_id:int,data:AssignIn,account=Depends(current_account),db=Depends(db_dep)):
        ticket_row = one(db,"SELECT * FROM v25_tickets WHERE id=:i",i=ticket_id)
        if not ticket_row: raise HTTPException(404,"Ticket not found")
        target_admin_id = data.admin_id or account.id
        if not can_assign_ticket(ticket_row["status"], role(db, target_admin_id) is not None):
            if ticket_row["status"] == "closed":
                raise HTTPException(409, "Closed tickets cannot be claimed or reassigned")
            raise HTTPException(400, "Target is not an active administrator")
        target_suspension = db.execute(text("""SELECT id FROM v27_admin_discipline
            WHERE target_account_id=:a AND action='suspension' AND status='active'
            AND (ends_at IS NULL OR ends_at>:t) LIMIT 1"""),
            {"a":target_admin_id,"t":now()}).first()
        if target_suspension:
            raise HTTPException(409, "Suspended administrators cannot receive support tickets")
        if target_admin_id == account.id:
            if not ({"tickets.assign_self", "tickets.assign"} & PERMISSIONS.get(role(db,account.id) or base_role(account), set()) or "*" in PERMISSIONS.get(role(db,account.id) or base_role(account), set())):
                raise HTTPException(403,"Insufficient V25 permission: tickets.assign_self")
            if ticket_row["assigned_admin_id"] not in (None, account.id):
                raise HTTPException(409,"Ticket is already assigned to another administrator")
        else:
            require(db,account,"tickets.assign")
            one(db,"SELECT account_id FROM v25_admin_roles WHERE account_id=:a AND active=1",a=target_admin_id) or (_ for _ in ()).throw(HTTPException(400,"Target is not a V25 admin"))
        db.execute(text("UPDATE v25_tickets SET assigned_admin_id=:a,status='in_progress',updated_at=:t WHERE id=:i"),{"a":target_admin_id,"t":now(),"i":ticket_id})
        audit(db,account.id,ticket_row["requester_id"],"ticket.assign",str(target_admin_id))
        db.commit()
        return {"success":True,"assigned_admin_id":target_admin_id,"claimed_by_self":target_admin_id == account.id}
    @router.patch("/tickets/{ticket_id}/status")
    def status(ticket_id:int,data:StatusIn,account=Depends(current_account),db=Depends(db_dep)):
        row=one(db,"SELECT * FROM v25_tickets WHERE id=:i",i=ticket_id)
        if not row: raise HTTPException(404,"Ticket not found")
        if row["requester_id"] != account.id:
            require(db,account,"tickets.reply")
            actor_role = role(db, account.id) or base_role(account)
            if not can_manage_assigned_ticket(actor_role, account.id, row["assigned_admin_id"]):
                raise HTTPException(403,"This ticket is assigned to another administrator")
        elif data.status != "closed":
            raise HTTPException(403,"Players may only close their own ticket")
        db.execute(text("UPDATE v25_tickets SET status=:s,closed_by=:c,updated_at=:t WHERE id=:i"),{"s":data.status,"c":account.id if data.status=="closed" else None,"t":now(),"i":ticket_id}); audit(db,account.id,row["requester_id"],"ticket.status",data.status); db.commit(); return {"success":True,"status":data.status}
    @router.post("/tickets/{ticket_id}/rating")
    def rating(ticket_id:int,data:RatingIn,account=Depends(current_account),db=Depends(db_dep)):
        row=one(db,"SELECT * FROM v25_tickets WHERE id=:i AND requester_id=:a",i=ticket_id,a=account.id)
        if not row or row["status"]!="closed": raise HTTPException(400,"Only requester can rate a closed ticket")
        db.execute(text("UPDATE v25_tickets SET rating=:r,updated_at=:t WHERE id=:i"),{"r":data.rating,"t":now(),"i":ticket_id}); audit(db,account.id,None,"ticket.rating",str(data.rating)); db.commit(); return {"success":True,"rating":data.rating}
    @router.get("/my/punishments")
    def my_punishments(account=Depends(current_account),db=Depends(db_dep)):
        rows=many(db,"""SELECT id,action,reason,expires_at,active,created_at
            FROM punishments WHERE target_account_id=:a AND active=1
            AND (expires_at IS NULL OR expires_at=0 OR expires_at>:n)
            ORDER BY id DESC LIMIT 100""",a=account.id,n=now())
        return {"punishments":[dict(x) for x in rows]}
    @router.post("/appeals")
    def create_appeal(data:AppealIn,account=Depends(current_account),db=Depends(db_dep)):
        punishment = one(db,"SELECT id,action,reason,expires_at,active FROM punishments WHERE id=:i AND target_account_id=:a",i=data.punishment_id,a=account.id)
        if not punishment:
            raise HTTPException(404,"Punishment not found for this account")
        if not punishment["active"] or (int(punishment["expires_at"] or 0) > 0 and int(punishment["expires_at"]) <= now()):
            raise HTTPException(409,"Only active, unexpired punishments can be appealed")
        existing = one(db,"SELECT id,status FROM v25_appeals WHERE punishment_id=:i",i=data.punishment_id)
        if existing:
            raise HTTPException(409,"An appeal for this punishment already exists")
        stamp=now()
        result=db.execute(text("""INSERT INTO v25_appeals(punishment_id,requester_id,reason,status,created_at,updated_at)
            VALUES(:p,:a,:r,'open',:t,:t) RETURNING id"""),{"p":data.punishment_id,"a":account.id,"r":data.reason.strip(),"t":stamp}).first()
        db.commit()
        return {"success":True,"appeal_id":result[0] if result else 0,"status":"open"}
    @router.get("/appeals")
    def list_appeals(account=Depends(current_account),db=Depends(db_dep)):
        admin_role=role(db,account.id) or base_role(account)
        if admin_role in LEVELS:
            require(db,account,"appeals.read")
            rows=many(db,"""SELECT e.*,p.action punishment_action,p.reason punishment_reason,p.expires_at,p.active
                FROM v25_appeals e JOIN punishments p ON p.id=e.punishment_id
                ORDER BY CASE WHEN e.status='open' THEN 0 ELSE 1 END,e.created_at DESC LIMIT 300""")
        else:
            rows=many(db,"""SELECT e.*,p.action punishment_action,p.reason punishment_reason,p.expires_at,p.active
                FROM v25_appeals e JOIN punishments p ON p.id=e.punishment_id
                WHERE e.requester_id=:a ORDER BY e.created_at DESC LIMIT 100""",a=account.id)
        return {"appeals":[dict(x) for x in rows]}
    @router.patch("/admin/appeals/{appeal_id}")
    def review_appeal(appeal_id:int,data:AppealReviewIn,account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"appeals.review")
        appeal=one(db,"SELECT * FROM v25_appeals WHERE id=:i",i=appeal_id)
        if not appeal:
            raise HTTPException(404,"Appeal not found")
        if appeal["status"]!="open":
            raise HTTPException(409,"This appeal has already been reviewed")
        punishment=one(db,"SELECT id,action,active FROM punishments WHERE id=:i AND target_account_id=:a",i=appeal["punishment_id"],a=appeal["requester_id"])
        if not punishment:
            raise HTTPException(409,"Linked punishment record is missing")
        if data.status=="approved" and not punishment["active"]:
            raise HTTPException(409,"This punishment is no longer active and cannot be revoked again")
        stamp=now()
        claimed=db.execute(text("""UPDATE v25_appeals SET status=:s,reviewer_id=:r,decision_reason=:d,updated_at=:t
            WHERE id=:i AND status='open'"""),{"s":data.status,"r":account.id,"d":data.reason.strip(),"t":stamp,"i":appeal_id})
        if claimed.rowcount != 1:
            db.rollback()
            raise HTTPException(409,"This appeal has already been reviewed")
        if data.status=="approved" and punishment["active"]:
            db.execute(text("UPDATE punishments SET active=0 WHERE id=:i AND active=1"),{"i":punishment["id"]})
            if punishment["action"]=="jail":
                profile=db.get(Profile,appeal["requester_id"])
                if profile:
                    profile.jail_until=now()
        audit(db,account.id,appeal["requester_id"],"appeal."+data.status,data.reason.strip(),str(punishment),str(appeal["punishment_id"]))
        db.commit()
        return {"success":True,"appeal_id":appeal_id,"status":data.status,"punishment_revoked":data.status=="approved" and bool(punishment["active"])}
    @router.post("/reports")
    def report(data:ReportIn,account=Depends(current_account),db=Depends(db_dep)):
        r=db.execute(text("INSERT INTO v25_reports(reporter_id,target_id,category,description,created_at,updated_at) VALUES(:a,:t,:c,:d,:x,:x) RETURNING id"),{"a":account.id,"t":data.target_id,"c":data.category,"d":data.description,"x":now()}).first(); audit(db,account.id,data.target_id,"report.create",data.description); db.commit(); return {"report_id":r[0] if r else 0,"status":"open"}
    @router.get("/admin/dashboard")
    def dashboard(account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"players.read"); return {"players_total":one(db,"SELECT COUNT(*) n FROM accounts")["n"],"online_players":sum(1 for x in many(db,"SELECT id FROM accounts") if live_world.is_online(x["id"])),"open_tickets":one(db,"SELECT COUNT(*) n FROM v25_tickets WHERE status!='closed'")["n"],"open_reports":one(db,"SELECT COUNT(*) n FROM v25_reports WHERE status='open'")["n"],"active_punishments":one(db,"SELECT COUNT(*) n FROM punishments WHERE active=1")["n"]}
    @router.post("/admin/roles")
    def set_role(data:RoleIn,account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"roles.manage"); target=account_or_404(db,data.account_id)
        if data.level == "faction_supervisor":
            raise HTTPException(400,"Faction supervisors must be appointed through the faction-scoped supervisor workflow")
        active_supervision = one(db,"SELECT account_id FROM v28_faction_supervisors WHERE account_id=:a AND active=1",a=target.id)
        if active_supervision:
            raise HTTPException(409,"Remove the active faction supervisor assignment before changing this administrator role")
        actor_role = role(db,account.id) or base_role(account)
        target_role = role(db,target.id) or base_role(target)
        if not can_manage_admin_role(LEVELS.get(actor_role,0), LEVELS.get(target_role,0), LEVELS.get(data.level,0), target.id == account.id):
            raise HTTPException(403,"Only a higher-ranking administrator can change a lower-ranking staff member; self-role changes are forbidden")
        if data.level == "player":
            db.execute(text("UPDATE v25_admin_roles SET active=0,assigned_by=:b,reason=:r,updated_at=:t WHERE account_id=:a"),{"b":account.id,"r":data.reason,"t":now(),"a":target.id})
            target.role = "player"
            audit(db,account.id,target.id,"role.remove",data.reason,target_role,"player")
            db.commit()
            return {"success":True,"account_id":target.id,"level":"player","staff_access_removed":True}
        db.execute(text("INSERT INTO v25_admin_roles(account_id,level,assigned_by,reason,updated_at) VALUES(:a,:l,:b,:r,:t) ON CONFLICT(account_id) DO UPDATE SET level=:l,assigned_by=:b,reason=:r,active=1,updated_at=:t"),{"a":target.id,"l":data.level,"b":account.id,"r":data.reason,"t":now()}); audit(db,account.id,target.id,"role.set",data.reason,"{}",data.level); db.commit(); return {"success":True,"account_id":target.id,"level":data.level}
    @router.get("/admin/audit")
    def admin_audit(limit:int=200,before_id:int=0,account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"audit.read")
        return [dict(x) for x in many(db,"SELECT * FROM v25_audit WHERE (:b=0 OR id<:b) ORDER BY id DESC LIMIT :l",b=max(0,before_id),l=max(1,min(limit,500)))]
    @router.get("/admin/roles")
    def admin_roles(account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"roles.read")
        rows=many(db,"""SELECT a.id account_id,COALESCE(p.display_name,'') display_name,
            COALESCE(r.level,a.role) level,COALESCE(r.assigned_by,0) assigned_by,
            COALESCE(r.reason,'') reason,COALESCE(r.updated_at,0) updated_at
            FROM accounts a LEFT JOIN v25_admin_roles r ON r.account_id=a.id AND r.active=1
            LEFT JOIN profiles p ON p.account_id=a.id
            WHERE COALESCE(r.level,a.role) IN ('helper','moderator','administrator','senior_admin','owner')
            ORDER BY CASE COALESCE(r.level,a.role) WHEN 'owner' THEN 0 WHEN 'senior_admin' THEN 1 WHEN 'administrator' THEN 2 WHEN 'moderator' THEN 3 ELSE 4 END,a.id""")
        return {"staff":[dict(x) for x in rows]}
    @router.post("/admin/announcements")
    def announcement(data:AnnouncementIn,account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"announcements.create"); r=db.execute(text("INSERT INTO v25_announcements(admin_id,title,body,audience,created_at) VALUES(:a,:t,:b,:u,:x) RETURNING id"),{"a":account.id,"t":data.title,"b":data.body,"u":data.audience,"x":now()}).first(); audit(db,account.id,None,"announcement.create",data.title); db.commit(); return {"announcement_id":r[0] if r else 0}
    @router.get("/announcements")
    def announcements(account=Depends(current_account),db=Depends(db_dep)): return [dict(x) for x in many(db,"SELECT * FROM v25_announcements WHERE active=1 ORDER BY id DESC LIMIT 100")]
    @router.post("/admin/events")
    def event(data:EventIn,account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"events.manage"); r=db.execute(text("INSERT INTO v25_events(admin_id,title,details,starts_at,ends_at,created_at) VALUES(:a,:t,:d,:s,:e,:x) RETURNING id"),{"a":account.id,"t":data.title,"d":data.details,"s":data.starts_at,"e":data.ends_at,"x":now()}).first(); audit(db,account.id,None,"event.create",data.title); db.commit(); return {"event_id":r[0] if r else 0}
    @router.get("/events")
    def events(account=Depends(current_account),db=Depends(db_dep)): return [dict(x) for x in many(db,"SELECT * FROM v25_events WHERE status='scheduled' ORDER BY starts_at")]
    @router.get("/admin/factions/applications")
    def faction_applications(account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"factions.manage"); return [dict(x) for x in many(db,"SELECT * FROM faction_applications ORDER BY id DESC LIMIT 300")]
    @router.patch("/admin/factions/applications/{application_id}")
    def faction_application(application_id:int,data:ReviewIn,account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"factions.manage"); row=db.get(FactionApplication,application_id)
        if not row: raise HTTPException(404,"Application not found")
        row.status=data.status; row.reviewed_by=account.id; audit(db,account.id,row.account_id,"faction.application."+data.status,data.reason); db.commit(); return {"success":True,"status":row.status}
    @router.get("/admin/reports")
    def admin_reports(account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"reports.read"); return [dict(x) for x in many(db,"SELECT * FROM v25_reports ORDER BY id DESC LIMIT 300")]
    @router.patch("/admin/reports/{report_id}")
    def review_report(report_id:int,data:ReviewIn,account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"reports.read"); row=one(db,"SELECT * FROM v25_reports WHERE id=:i",i=report_id)
        if not row: raise HTTPException(404,"Report not found")
        db.execute(text("UPDATE v25_reports SET status=:s,assigned_admin_id=:a,updated_at=:t WHERE id=:i"),{"s":data.status,"a":account.id,"t":now(),"i":report_id}); audit(db,account.id,row["target_id"],"report."+data.status,data.reason); db.commit(); return {"success":True,"status":data.status}
    @router.get("/admin/assets")
    def assets(account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"vehicles.manage"); return {"vehicles":[dict(x) for x in many(db,"SELECT id,owner_account_id,model_id,plate,health,stored,locked FROM owned_vehicles ORDER BY id DESC LIMIT 300")],"properties":[dict(x) for x in many(db,"SELECT id,owner_account_id,property_key,display_name FROM owned_properties ORDER BY id DESC LIMIT 300")],"auctions":[dict(x) for x in many(db,"SELECT id,seller_id,title,status,highest_bid,ends_at FROM auction_listings ORDER BY id DESC LIMIT 300")]}
    @router.get("/admin/auctions")
    def auctions(account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"auctions.review"); return [dict(x) for x in many(db,"SELECT * FROM auction_listings ORDER BY id DESC LIMIT 300")]
    @router.patch("/admin/auctions/{listing_id}")
    def review_auction(listing_id:int,data:ReviewIn,account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"auctions.review"); row=db.get(AuctionListing,listing_id)
        if not row: raise HTTPException(404,"Auction not found")
        row.status="cancelled" if data.status in ("rejected","closed","dismissed") else row.status; audit(db,account.id,row.seller_id,"auction.review",data.reason); db.commit(); return {"success":True,"status":row.status}
    @router.post("/admin/notifications")
    def notification(data:NoticeIn,account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"notifications.send"); r=db.execute(text("INSERT INTO v25_notifications(admin_id,target_id,title,body,created_at) VALUES(:a,:t,:h,:b,:x) RETURNING id"),{"a":account.id,"t":data.target_id,"h":data.title,"b":data.body,"x":now()}).first(); audit(db,account.id,data.target_id,"notification.send",data.title); db.commit(); return {"notification_id":r[0] if r else 0}
    @router.get("/notifications")
    def notifications(account=Depends(current_account),db=Depends(db_dep)): return [dict(x) for x in many(db,"SELECT * FROM v25_notifications WHERE target_id=:a OR target_id IS NULL ORDER BY id DESC LIMIT 100",a=account.id)]
    @router.post("/admin/economy/adjust")
    def economy(data:EconomyIn,account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"economy.manage"); p=db.get(Profile,data.target_id); account_or_404(db,data.target_id)
        before=p.bank; after=before+data.amount
        if after<0 or after>2000000000: raise HTTPException(400,"Balance outside safe bounds")
        p.bank=after; db.execute(text("INSERT INTO v25_economy_actions(admin_id,target_id,action,amount,reason,created_at) VALUES(:a,:t,'bank_adjust',:n,:r,:x)"),{"a":account.id,"t":data.target_id,"n":data.amount,"r":data.reason,"x":now()}); audit(db,account.id,data.target_id,"economy.adjust",data.reason,str(before),str(after)); db.commit(); return {"success":True,"before":before,"after":after}
    @router.get("/admin/tools/summary")
    def tools(account=Depends(current_account),db=Depends(db_dep)):
        require(db,account,"players.read"); return {"factions":many(db,"SELECT faction_id,COUNT(*) members FROM faction_memberships GROUP BY faction_id"),"applications":many(db,"SELECT id,account_id,faction_id,status FROM faction_applications WHERE status='pending' ORDER BY id DESC"),"auctions":many(db,"SELECT id,seller_id,title,status,highest_bid FROM auction_listings WHERE status='open' ORDER BY id DESC"),"vehicles":one(db,"SELECT COUNT(*) n FROM owned_vehicles")["n"],"properties":one(db,"SELECT COUNT(*) n FROM owned_properties")["n"],"reports":many(db,"SELECT * FROM v25_reports WHERE status='open' ORDER BY id DESC LIMIT 100")}
    app.include_router(router)
