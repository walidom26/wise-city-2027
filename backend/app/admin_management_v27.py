"""V27 monthly administrator duty time and service ratings."""
import calendar
import time
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text

RANK_MINUTES = {
    "helper": 600, "moderator": 900, "administrator": 1200,
    "faction_supervisor": 1200, "senior_admin": 1500, "owner": 0,
}
ACTIVE_HEARTBEAT_SECONDS = 90
MIN_TOP_RATED_SECONDS = 3600

def is_archivable_month(selected, current):
    """Only strictly past, canonical YYYY-MM periods may be archived."""
    try:
        parsed = datetime.strptime(selected, "%Y-%m")
        current_parsed = datetime.strptime(current, "%Y-%m")
    except (TypeError, ValueError):
        return False
    return parsed.strftime("%Y-%m") == selected and current_parsed.strftime("%Y-%m") == current and parsed < current_parsed


def can_discipline_staff(actor_rank, target_rank):
    order = {"helper":1,"moderator":2,"administrator":3,"faction_supervisor":4,"senior_admin":5,"owner":6}
    if actor_rank not in ("senior_admin", "owner") or target_rank not in order:
        return False
    if target_rank == "owner":
        return False
    return actor_rank == "owner" or order[target_rank] < order["senior_admin"]


def install(engine):
    ddl = [
        """CREATE TABLE IF NOT EXISTS v27_admin_duty (
            id INTEGER PRIMARY KEY AUTOINCREMENT, account_id INTEGER NOT NULL,
            month_key VARCHAR(7) NOT NULL, started_at INTEGER NOT NULL,
            last_seen INTEGER NOT NULL, ended_at INTEGER, active_seconds INTEGER NOT NULL DEFAULT 0,
            status VARCHAR(16) NOT NULL DEFAULT 'active')""",
        """CREATE INDEX IF NOT EXISTS ix_v27_duty_account_month
            ON v27_admin_duty(account_id, month_key, status)""",
        """CREATE TABLE IF NOT EXISTS v27_admin_ratings (
            id INTEGER PRIMARY KEY AUTOINCREMENT, admin_id INTEGER NOT NULL,
            rater_id INTEGER NOT NULL, ticket_id INTEGER, month_key VARCHAR(7) NOT NULL,
            service INTEGER NOT NULL, performance INTEGER NOT NULL, discipline INTEGER NOT NULL,
            note VARCHAR(500) NOT NULL DEFAULT '', created_at INTEGER NOT NULL,
            UNIQUE(ticket_id, rater_id))""",
        """CREATE INDEX IF NOT EXISTS ix_v27_rating_month_admin
            ON v27_admin_ratings(month_key, admin_id)""",
        """CREATE TABLE IF NOT EXISTS v27_admin_discipline (
            id INTEGER PRIMARY KEY AUTOINCREMENT, target_account_id INTEGER NOT NULL,
            issuer_account_id INTEGER NOT NULL, action VARCHAR(20) NOT NULL,
            reason VARCHAR(1000) NOT NULL, starts_at INTEGER NOT NULL,
            ends_at INTEGER, status VARCHAR(20) NOT NULL DEFAULT 'active',
            created_at INTEGER NOT NULL)""",
        """CREATE INDEX IF NOT EXISTS ix_v27_discipline_target
            ON v27_admin_discipline(target_account_id, status, ends_at)""",
        """CREATE TABLE IF NOT EXISTS v27_admin_discipline_appeals (
            id INTEGER PRIMARY KEY AUTOINCREMENT, case_id INTEGER NOT NULL UNIQUE,
            requester_id INTEGER NOT NULL, reason VARCHAR(1000) NOT NULL,
            status VARCHAR(20) NOT NULL DEFAULT 'open', reviewer_id INTEGER,
            decision_reason VARCHAR(1000) NOT NULL DEFAULT '',
            created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS v27_admin_month_archive (
            month_key VARCHAR(7) NOT NULL, account_id INTEGER NOT NULL,
            rank VARCHAR(32) NOT NULL, active_seconds INTEGER NOT NULL,
            rating_average REAL NOT NULL, rating_points REAL NOT NULL,
            archived_at INTEGER NOT NULL, PRIMARY KEY(month_key, account_id))""",
    ]
    auto_id = "INTEGER PRIMARY KEY AUTOINCREMENT" if engine.dialect.name == "sqlite" else "BIGSERIAL PRIMARY KEY"
    with engine.begin() as conn:
        for statement in ddl:
            conn.execute(text(statement.replace("INTEGER PRIMARY KEY AUTOINCREMENT", auto_id)))

def register_admin_v27(app, engine, current_account, db_dep):
    install(engine)
    router = APIRouter(prefix="/v27/admin", tags=["Admin monthly metrics"])
    def now(): return int(time.time())
    def month_key(ts=None):
        return datetime.fromtimestamp(ts or now(), timezone.utc).strftime("%Y-%m")
    def validate_month(value):
        try:
            parsed = datetime.strptime(value, "%Y-%m")
            if parsed.strftime("%Y-%m") != value:
                raise ValueError()
            return value
        except (TypeError, ValueError):
            raise HTTPException(422, "Month must use YYYY-MM")
    def previous_month_key():
        current = datetime.strptime(month_key(), "%Y-%m")
        previous = current.replace(day=1) - timedelta(days=1)
        return previous.strftime("%Y-%m")
    def role_for(db, account):
        row = db.execute(text("SELECT level FROM v25_admin_roles WHERE account_id=:id AND active=1"), {"id": account.id}).mappings().first()
        rank = row["level"] if row else account.role
        if rank not in RANK_MINUTES:
            raise HTTPException(403, "Administrator access required")
        suspended = db.execute(text("""SELECT id FROM v27_admin_discipline
            WHERE target_account_id=:a AND action='suspension' AND status='active'
            AND (ends_at IS NULL OR ends_at>:t) ORDER BY id DESC LIMIT 1"""),
            {"a":account.id,"t":now()}).first()
        if suspended:
            raise HTTPException(403, "Administrative access is temporarily suspended")
        return rank
    def metrics_role_for(db, account):
        rank = role_for(db, account)
        if rank == "faction_supervisor":
            raise HTTPException(403, "Faction supervisors cannot access general staff performance reports")
        return rank
    def seconds_for(db, aid, month):
        rows = db.execute(text("""SELECT started_at,last_seen,ended_at,active_seconds,status
            FROM v27_admin_duty WHERE account_id=:a AND month_key=:m"""), {"a": aid, "m": month}).mappings().all()
        total = 0
        current = now()
        for row in rows:
            total += int(row["active_seconds"] or 0)
            if row["status"] == "active" and row["ended_at"] is None:
                # Count only heartbeat-confirmed activity; stale AFK sessions stop at last_seen.
                gap = current - int(row["last_seen"])
                if 0 <= gap <= ACTIVE_HEARTBEAT_SECONDS:
                    total += gap
        return total
    class DisciplineAppealIn(BaseModel):
        case_id: int = Field(gt=0)
        reason: str = Field(min_length=10, max_length=1000)
    class DisciplineAppealReviewIn(BaseModel):
        status: str = Field(pattern="^(approved|rejected)$")
        reason: str = Field(min_length=10, max_length=1000)
    class DisciplineIn(BaseModel):
        target_account_id: int = Field(gt=0)
        action: str = Field(pattern="^(warning|suspension)$")
        reason: str = Field(min_length=10, max_length=1000)
        duration_seconds: int = Field(default=0, ge=0, le=2592000)
    def discipline_actor_rank(db, account):
        rank = role_for(db, account)
        if rank not in ("senior_admin", "owner"):
            raise HTTPException(403, "Only SENIOR_ADMIN or OWNER can manage staff discipline")
        return rank
    def active_discipline(db, target_id):
        return db.execute(text("""SELECT id,action,reason,ends_at FROM v27_admin_discipline
            WHERE target_account_id=:a AND action='suspension' AND status='active'
            AND (ends_at IS NULL OR ends_at>:t) ORDER BY id DESC LIMIT 1"""),
            {"a":target_id,"t":now()}).mappings().first()
\n    class RatingIn(BaseModel):
        admin_id: int = Field(gt=0)
        service: int = Field(ge=1, le=5)
        performance: int = Field(ge=1, le=5)
        discipline: int = Field(ge=1, le=5)
        ticket_id: int = Field(gt=0)
        note: str = Field(default="", max_length=500)
    @router.post("/discipline")
    def issue_discipline(data: DisciplineIn, account=Depends(current_account), db=Depends(db_dep)):
        actor_rank = discipline_actor_rank(db, account)
        if data.target_account_id == account.id:
            raise HTTPException(400, "Self-discipline records are not allowed")
        target = db.execute(text("""SELECT a.id,COALESCE(r.level,a.role) rank
            FROM accounts a LEFT JOIN v25_admin_roles r ON r.account_id=a.id AND r.active=1
            WHERE a.id=:id"""), {"id":data.target_account_id}).mappings().first()
        if not target:
            raise HTTPException(404, "Staff account not found")
        target_rank = target["rank"]
        if target_rank not in ("helper","moderator","administrator","faction_supervisor","senior_admin","owner"):
            raise HTTPException(409, "Target is not an active staff member")
        if not can_discipline_staff(actor_rank, target_rank):
            raise HTTPException(403, "Actor cannot discipline this staff rank")
        if data.action == "suspension" and data.duration_seconds < 300:
            raise HTTPException(422, "A suspension must last at least five minutes")
        if data.action == "warning" and data.duration_seconds != 0:
            raise HTTPException(422, "Warnings do not have a duration")
        if data.action == "suspension" and active_discipline(db, data.target_account_id):
            raise HTTPException(409, "Staff member already has an active suspension")
        stamp = now()
        ends = stamp + data.duration_seconds if data.action == "suspension" else None
        result = db.execute(text("""INSERT INTO v27_admin_discipline
            (target_account_id,issuer_account_id,action,reason,starts_at,ends_at,status,created_at)
            VALUES(:target,:issuer,:action,:reason,:start,:end,'active',:created) RETURNING id"""),
            {"target":data.target_account_id,"issuer":account.id,"action":data.action,
             "reason":data.reason.strip(),"start":stamp,"end":ends,"created":stamp}).first()
        db.execute(text("""INSERT INTO v25_audit(admin_id,target_id,action,reason,before_json,after_json,created_at)
            VALUES(:a,:t,:o,:r,:b,:f,:x)"""),
            {"a":account.id,"t":data.target_account_id,"o":"staff."+data.action,
             "r":data.reason.strip()[:500],"b":"{}",
             "f":'{"action":"'+data.action+'","ends_at":'+(str(ends) if ends is not None else "null")+'}',"x":stamp})
        db.commit()
        return {"success":True,"case_id":result[0],"action":data.action,"target_account_id":data.target_account_id,"ends_at":ends}
    @router.post("/discipline/appeals")
    def create_discipline_appeal(data: DisciplineAppealIn, account=Depends(current_account), db=Depends(db_dep)):
        case = db.execute(text("""SELECT id,target_account_id,issuer_account_id,created_at,status
            FROM v27_admin_discipline WHERE id=:id"""), {"id":data.case_id}).mappings().first()
        if not case:
            raise HTTPException(404, "Discipline case not found")
        if case["target_account_id"] != account.id:
            raise HTTPException(403, "Only the disciplined staff member may appeal this case")
        if now() - int(case["created_at"]) > 7 * 86400:
            raise HTTPException(409, "The seven-day appeal window has expired")
        result = db.execute(text("""INSERT INTO v27_admin_discipline_appeals
            (case_id,requester_id,reason,status,created_at,updated_at)
            VALUES(:case,:requester,:reason,'open',:stamp,:stamp) RETURNING id"""),
            {"case":data.case_id,"requester":account.id,"reason":data.reason.strip(),"stamp":now()})
        db.commit()
        return {"success":True,"appeal_id":result.scalar_one(),"status":"open"}
    @router.get("/discipline/appeals")
    def list_discipline_appeals(account=Depends(current_account), db=Depends(db_dep)):
        current_role = db.execute(text("SELECT level FROM v25_admin_roles WHERE account_id=:a AND active=1"), {"a":account.id}).scalar() or account.role
        if current_role not in ("senior_admin","owner"):
            rows = db.execute(text("""SELECT p.id appeal_id,p.case_id,p.reason,p.status,p.decision_reason,
                p.created_at,p.updated_at FROM v27_admin_discipline_appeals p
                WHERE p.requester_id=:a ORDER BY p.id DESC LIMIT 200"""), {"a":account.id}).mappings().all()
        else:
            rows = db.execute(text("""SELECT p.id appeal_id,p.case_id,p.requester_id,p.reason,p.status,
                p.reviewer_id,p.decision_reason,p.created_at,p.updated_at,
                d.target_account_id,d.issuer_account_id
                FROM v27_admin_discipline_appeals p JOIN v27_admin_discipline d ON d.id=p.case_id
                ORDER BY p.id DESC LIMIT 500""")).mappings().all()
        return {"appeals":[dict(row) for row in rows]}
    @router.patch("/discipline/appeals/{appeal_id}")
    def review_discipline_appeal(appeal_id: int, data: DisciplineAppealReviewIn, account=Depends(current_account), db=Depends(db_dep)):
        rank = role_for(db, account)
        if rank != "owner":
            raise HTTPException(403, "Only OWNER may decide staff discipline appeals")
        appeal = db.execute(text("""SELECT p.id,p.case_id,p.requester_id,p.status,d.issuer_account_id
            FROM v27_admin_discipline_appeals p JOIN v27_admin_discipline d ON d.id=p.case_id
            WHERE p.id=:id"""), {"id":appeal_id}).mappings().first()
        if not appeal:
            raise HTTPException(404, "Discipline appeal not found")
        if appeal["status"] != "open":
            raise HTTPException(409, "This appeal has already been decided")
        if appeal["issuer_account_id"] == account.id:
            raise HTTPException(403, "An issuer cannot review their own discipline decision")
        stamp = now()
        db.execute(text("""UPDATE v27_admin_discipline_appeals SET status=:status,
            reviewer_id=:reviewer,decision_reason=:reason,updated_at=:stamp WHERE id=:id"""),
            {"status":data.status,"reviewer":account.id,"reason":data.reason.strip(),"stamp":stamp,"id":appeal_id})
        if data.status == "approved":
            db.execute(text("UPDATE v27_admin_discipline SET status='revoked' WHERE id=:id"), {"id":appeal["case_id"]})
        db.execute(text("""INSERT INTO v25_audit(admin_id,target_id,action,reason,before_json,after_json,created_at)
            VALUES(:a,:t,'staff.discipline_appeal.'||:status,:reason,:before,:after,:stamp)"""),
            {"a":account.id,"t":appeal["requester_id"],"status":data.status,"reason":data.reason.strip()[:500],
             "before":'{"appeal_status":"open"}',"after":'{"appeal_status":"'+data.status+'"}',"stamp":stamp})
        db.commit()
        return {"success":True,"appeal_id":appeal_id,"status":data.status}
    @router.get("/discipline")
    def list_discipline(account=Depends(current_account), db=Depends(db_dep), target_account_id: int = 0):
        discipline_actor_rank(db, account)
        rows = db.execute(text("""SELECT d.id,d.target_account_id,d.issuer_account_id,d.action,d.reason,
            d.starts_at,d.ends_at,d.status,d.created_at,COALESCE(t.display_name,'') target_name,
            COALESCE(i.display_name,'') issuer_name
            FROM v27_admin_discipline d
            LEFT JOIN profiles t ON t.account_id=d.target_account_id
            LEFT JOIN profiles i ON i.account_id=d.issuer_account_id
            WHERE (:target=0 OR d.target_account_id=:target)
            ORDER BY d.id DESC LIMIT 500"""), {"target":target_account_id}).mappings().all()
        return {"cases":[dict(row) for row in rows]}
\n    @router.post("/duty/start")
    def duty_start(account=Depends(current_account), db=Depends(db_dep)):
        role_for(db, account)
        month = month_key()
        active = db.execute(text("SELECT id FROM v27_admin_duty WHERE account_id=:a AND status='active' AND ended_at IS NULL"), {"a":account.id}).mappings().first()
        if active:
            return {"success": True, "session_id": active["id"], "already_active": True}
        stamp = now()
        result = db.execute(text("""INSERT INTO v27_admin_duty(account_id,month_key,started_at,last_seen,status)
            VALUES(:a,:m,:t,:t,'active') RETURNING id"""), {"a":account.id,"m":month,"t":stamp}).first()
        db.commit()
        return {"success": True, "session_id": result[0], "month": month}
    @router.post("/duty/heartbeat")
    def duty_heartbeat(account=Depends(current_account), db=Depends(db_dep)):
        role_for(db, account)
        stamp = now()
        row = db.execute(text("""SELECT id,last_seen FROM v27_admin_duty
            WHERE account_id=:a AND status='active' AND ended_at IS NULL ORDER BY id DESC LIMIT 1"""), {"a":account.id}).mappings().first()
        if not row:
            raise HTTPException(409, "No active duty session")
        # Only accumulate intervals confirmed by recent activity heartbeats.
        gap = stamp - int(row["last_seen"])
        delta = gap if 0 <= gap <= ACTIVE_HEARTBEAT_SECONDS else 0
        db.execute(text("UPDATE v27_admin_duty SET active_seconds=active_seconds+:d,last_seen=:t WHERE id=:i"),
                   {"d":delta,"t":stamp,"i":row["id"]})
        db.commit()
        return {"success":True,"added_seconds":delta}
    @router.post("/duty/stop")
    def duty_stop(account=Depends(current_account), db=Depends(db_dep)):
        role_for(db, account)
        stamp = now()
        row = db.execute(text("""SELECT id,last_seen FROM v27_admin_duty
            WHERE account_id=:a AND status='active' AND ended_at IS NULL ORDER BY id DESC LIMIT 1"""), {"a":account.id}).mappings().first()
        if not row:
            return {"success":True,"already_stopped":True}
        gap = stamp - int(row["last_seen"])
        delta = gap if 0 <= gap <= ACTIVE_HEARTBEAT_SECONDS else 0
        db.execute(text("""UPDATE v27_admin_duty SET active_seconds=active_seconds+:d,
            ended_at=:t,last_seen=:t,status='closed' WHERE id=:i"""), {"d":delta,"t":stamp,"i":row["id"]})
        db.commit()
        return {"success":True,"session_seconds_added":delta}
    @router.post("/ratings")
    def add_rating(data: RatingIn, account=Depends(current_account), db=Depends(db_dep)):
        # Ratings are player feedback after service; never self-rate or rate an unassigned ticket.
        if data.admin_id == account.id:
            raise HTTPException(400, "Administrators cannot rate themselves")
        admin = db.execute(text("SELECT account_id FROM v25_admin_roles WHERE account_id=:a AND active=1"), {"a":data.admin_id}).first()
        if not admin:
            raise HTTPException(404, "Administrator not found")
        if data.ticket_id > 0:
            ticket = db.execute(text("""SELECT id,requester_id,assigned_admin_id,status FROM v25_tickets
                WHERE id=:i"""), {"i":data.ticket_id}).mappings().first()
            if not ticket or ticket["requester_id"] != account.id or ticket["assigned_admin_id"] != data.admin_id or ticket["status"] != "closed":
                raise HTTPException(403, "Only the requester may rate the assigned administrator after ticket closure")
        stamp = now()
        try:
            db.execute(text("""INSERT INTO v27_admin_ratings(admin_id,rater_id,ticket_id,month_key,service,performance,discipline,note,created_at)
                VALUES(:a,:r,:t,:m,:s,:p,:d,:n,:x)"""),
                {"a":data.admin_id,"r":account.id,"t":data.ticket_id,"m":month_key(),"s":data.service,"p":data.performance,"d":data.discipline,"n":data.note.strip(),"x":stamp})
            db.commit()
        except Exception:
            db.rollback()
            raise HTTPException(409, "This ticket has already been rated")
        return {"success":True,"average":round((data.service+data.performance+data.discipline)/3,2)}
    @router.get("/monthly")
    def monthly(account=Depends(current_account), db=Depends(db_dep), month: str = ""):
        metrics_role_for(db, account)
        selected = validate_month(month or month_key())
        admins = db.execute(text("""SELECT a.id,COALESCE(r.level,a.role) rank
            FROM accounts a LEFT JOIN v25_admin_roles r ON r.account_id=a.id AND r.active=1
            WHERE COALESCE(r.level,a.role) IN ('helper','moderator','administrator','faction_supervisor','senior_admin','owner')
            ORDER BY a.id""")).mappings().all()
        result = []
        for admin in admins:
            secs = seconds_for(db, admin["id"], selected)
            scores = db.execute(text("""SELECT AVG((service+performance+discipline)/3.0) avg,
                COUNT(*) n, SUM(service+performance+discipline) points
                FROM v27_admin_ratings WHERE admin_id=:a AND month_key=:m"""),
                {"a":admin["id"],"m":selected}).mappings().first()
            average = round(float(scores["avg"] or 0), 2)
            mins = RANK_MINUTES.get(admin["rank"], 0) * 60
            result.append({"account_id":admin["id"],"rank":admin["rank"],"active_seconds":secs,
                "hours_hhmm":f"{secs//3600:02d}:{(secs%3600)//60:02d}",
                "minimum_seconds":mins,"minimum_met":secs>=mins,
                "rating_average":average,"rating_count":int(scores["n"] or 0),
                "rating_points":int(scores["points"] or 0)})
        eligible = [x for x in result if x["rating_count"] > 0 and x["active_seconds"] >= MIN_TOP_RATED_SECONDS]
        top_rated = max(eligible, key=lambda x:(x["rating_average"],x["rating_count"],x["rating_points"]), default=None)
        highest = max(result, key=lambda x:({"helper":1,"moderator":2,"administrator":3,"faction_supervisor":4,"senior_admin":4,"owner":5}.get(x["rank"],0),x["active_seconds"]), default=None)
        return {"month":selected,"admins":result,"top_rated_admin":top_rated,"highest_rank_admin":highest,
            "minimum_activity_seconds_for_top_rated":MIN_TOP_RATED_SECONDS}
    @router.post("/archive-month")
    def archive_month(account=Depends(current_account), db=Depends(db_dep), month: str = ""):
        rank = metrics_role_for(db, account)
        if rank != "owner":
            raise HTTPException(403, "Only OWNER can archive a monthly cycle")
        selected = validate_month(month or previous_month_key())
        if not is_archivable_month(selected, month_key()):
            raise HTTPException(409, "The current or a future month cannot be archived")
        existing = db.execute(text("SELECT COUNT(*) FROM v27_admin_month_archive WHERE month_key=:m"), {"m":selected}).scalar() or 0
        if existing:
            raise HTTPException(409, "This month is already archived and is immutable")
        rows = monthly(account, db, selected)["admins"]
        stamp = now()
        for row in rows:
            db.execute(text("""INSERT INTO v27_admin_month_archive(month_key,account_id,rank,active_seconds,rating_average,rating_points,archived_at)
                VALUES(:m,:a,:r,:s,:v,:p,:t)"""),
                {"m":selected,"a":row["account_id"],"r":row["rank"],"s":row["active_seconds"],"v":row["rating_average"],"p":row["rating_points"],"t":stamp})
        db.commit()
        return {"success":True,"month":selected,"archived_admins":len(rows),"immutable":True}
    @router.get("/archive")
    def get_archive(account=Depends(current_account), db=Depends(db_dep), month: str = ""):
        metrics_role_for(db, account)
        selected = validate_month(month) if month else ""
        query = """SELECT month_key,account_id,rank,active_seconds,rating_average,rating_points,archived_at
            FROM v27_admin_month_archive WHERE (:m='' OR month_key=:m)
            ORDER BY month_key DESC,account_id ASC LIMIT 1000"""
        rows = db.execute(text(query), {"m":selected}).mappings().all()
        return {"month":selected or None,"archives":[dict(row) for row in rows]}
    app.include_router(router)
