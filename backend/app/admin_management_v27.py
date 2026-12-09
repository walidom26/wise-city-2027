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


def can_review_staff_complaint(reviewer_rank, reviewer_id, subject_id, reporter_id=None):
    """Only an uninvolved owner may decide a staff complaint."""
    return (reviewer_rank == "owner" and reviewer_id != subject_id
            and (reporter_id is None or reviewer_id != reporter_id))

def can_review_discipline_appeal(reviewer_rank, reviewer_id, requester_id, issuer_id):
    """Only an owner unrelated to the appeal may decide it."""
    return (reviewer_rank == "owner" and reviewer_id != requester_id
            and reviewer_id != issuer_id)

def can_submit_discipline_appeal(case_status, target_id, account_id, created_at, ends_at, stamp):
    """Appeals are limited to the disciplined account and a live seven-day case."""
    age = stamp - int(created_at)
    return (case_status == "active" and target_id == account_id
            and 0 <= age <= 7 * 86400
            and (ends_at is None or int(ends_at) > stamp))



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
        """CREATE TABLE IF NOT EXISTS v27_admin_complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT, reporter_id INTEGER NOT NULL,
            subject_id INTEGER NOT NULL, category VARCHAR(32) NOT NULL,
            description VARCHAR(1500) NOT NULL, status VARCHAR(20) NOT NULL DEFAULT 'open',
            reviewer_id INTEGER, decision_reason VARCHAR(1000) NOT NULL DEFAULT '',
            created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL)""",
        """CREATE INDEX IF NOT EXISTS ix_v27_admin_complaints_status
            ON v27_admin_complaints(status, subject_id, created_at)""",
        """CREATE INDEX IF NOT EXISTS ix_v27_admin_complaints_reporter
            ON v27_admin_complaints(reporter_id, status, created_at)""",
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
                # Preserve confirmed time before last_seen and cap the unconfirmed tail.
                last_seen = int(row["last_seen"])
                started_at = int(row["started_at"])
                gap = current - last_seen
                total += max(0, last_seen - started_at)
                if 0 <= gap <= ACTIVE_HEARTBEAT_SECONDS:
                    total += gap
        return total
    class StaffComplaintIn(BaseModel):
        subject_account_id: int = Field(gt=0)
        category: str = Field(pattern="^(abuse|unprofessional|power_misuse|neglect|other)$")
        description: str = Field(min_length=20, max_length=1500)
    class StaffComplaintDecisionIn(BaseModel):
        status: str = Field(pattern="^(upheld|dismissed)$")
        reason: str = Field(min_length=10, max_length=1000)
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
    class RatingIn(BaseModel):
        admin_id: int = Field(gt=0)
        service: int = Field(ge=1, le=5)
        performance: int = Field(ge=1, le=5)
        discipline: int = Field(ge=1, le=5)
        ticket_id: int = Field(gt=0)
        note: str = Field(default="", max_length=500)
    @router.post("/complaints")
    def create_staff_complaint(data: StaffComplaintIn, account=Depends(current_account), db=Depends(db_dep)):
        if data.subject_account_id == account.id:
            raise HTTPException(400, "A staff complaint cannot target your own account")
        subject = db.execute(text("""SELECT a.id,COALESCE(r.level,a.role) rank
            FROM accounts a LEFT JOIN v25_admin_roles r ON r.account_id=a.id AND r.active=1
            WHERE a.id=:id"""), {"id":data.subject_account_id}).mappings().first()
        if not subject:
            raise HTTPException(404, "Complaint subject not found")
        if subject["rank"] not in RANK_MINUTES:
            raise HTTPException(409, "Complaints in this workflow must target an active staff member")
        stamp = now()
        recent_count = db.execute(text("""SELECT COUNT(*) FROM v27_admin_complaints
            WHERE reporter_id=:reporter AND created_at>=:cutoff"""),
            {"reporter":account.id,"cutoff":stamp-86400}).scalar() or 0
        if int(recent_count) >= 3:
            raise HTTPException(429, "Complaint limit reached; try again later")
        duplicate = db.execute(text("""SELECT id FROM v27_admin_complaints
            WHERE reporter_id=:reporter AND subject_id=:subject AND status='open'
            LIMIT 1"""), {"reporter":account.id,"subject":data.subject_account_id}).first()
        if duplicate:
            raise HTTPException(409, "You already have an open complaint about this staff member")
        result = db.execute(text("""INSERT INTO v27_admin_complaints
            (reporter_id,subject_id,category,description,status,created_at,updated_at)
            VALUES(:reporter,:subject,:category,:description,'open',:stamp,:stamp) RETURNING id"""),
            {"reporter":account.id,"subject":data.subject_account_id,"category":data.category,
             "description":data.description.strip(),"stamp":stamp}).first()
        db.commit()
        return {"success":True,"complaint_id":result[0],"status":"open"}

    @router.get("/complaints")
    def list_staff_complaints(account=Depends(current_account), db=Depends(db_dep)):
        rank = db.execute(text("SELECT level FROM v25_admin_roles WHERE account_id=:a AND active=1"),
            {"a":account.id}).scalar() or account.role
        if rank in ("senior_admin","owner"):
            # Reuse the suspension-aware authorization gate before exposing the global queue.
            role_for(db, account)
            rows = db.execute(text("""SELECT c.id,c.reporter_id,c.subject_id,c.category,c.description,
                c.status,c.reviewer_id,c.decision_reason,c.created_at,c.updated_at
                FROM v27_admin_complaints c ORDER BY c.id DESC LIMIT 500""")).mappings().all()
        else:
            rows = db.execute(text("""SELECT id,reporter_id,subject_id,category,description,
                status,reviewer_id,decision_reason,created_at,updated_at
                FROM v27_admin_complaints WHERE reporter_id=:a ORDER BY id DESC LIMIT 200"""),
                {"a":account.id}).mappings().all()
        return {"complaints":[dict(row) for row in rows]}

    @router.patch("/complaints/{complaint_id}")
    def decide_staff_complaint(complaint_id: int, data: StaffComplaintDecisionIn,
        account=Depends(current_account), db=Depends(db_dep)):
        reviewer_rank = role_for(db, account)
        complaint = db.execute(text("SELECT id,reporter_id,subject_id,status FROM v27_admin_complaints WHERE id=:id"),
            {"id":complaint_id}).mappings().first()
        if not complaint:
            raise HTTPException(404, "Staff complaint not found")
        if not can_review_staff_complaint(
            reviewer_rank, account.id, complaint["subject_id"], complaint["reporter_id"]
        ):
            raise HTTPException(403, "Only OWNER, other than the complaint subject, may decide staff complaints")
        if complaint["status"] != "open":
            raise HTTPException(409, "This complaint has already been decided")
        stamp = now()
        updated = db.execute(text("""UPDATE v27_admin_complaints SET status=:status,reviewer_id=:reviewer,
            decision_reason=:reason,updated_at=:stamp WHERE id=:id AND status='open'"""),
            {"status":data.status,"reviewer":account.id,"reason":data.reason.strip(),
             "stamp":stamp,"id":complaint_id})
        if updated.rowcount != 1:
            db.rollback()
            raise HTTPException(409, "This complaint has already been decided")
        db.execute(text("""INSERT INTO v25_audit(admin_id,target_id,action,reason,before_json,after_json,created_at)
            VALUES(:a,:t,'staff.complaint.'||:status,:reason,:before,:after,:stamp)"""),
            {"a":account.id,"t":complaint["subject_id"],"status":data.status,
             "reason":data.reason.strip()[:500],"before":'{"complaint_status":"open"}',
             "after":'{"complaint_status":"'+data.status+'"}',"stamp":stamp})
        db.commit()
        return {"success":True,"complaint_id":complaint_id,"status":data.status}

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
        stamp = now()
        if case["target_account_id"] != account.id:
            raise HTTPException(403, "Only the disciplined staff member may appeal this case")
        if not can_submit_discipline_appeal(
            case["status"], case["target_account_id"], account.id,
            case["created_at"], case["ends_at"], stamp
        ):
            raise HTTPException(409, "Only an active decision within its seven-day appeal window may be appealed")
        existing = db.execute(text("""SELECT id FROM v27_admin_discipline_appeals
            WHERE case_id=:case LIMIT 1"""), {"case":data.case_id}).first()
        if existing:
            raise HTTPException(409, "An appeal has already been submitted for this case")
        try:
            result = db.execute(text("""INSERT INTO v27_admin_discipline_appeals
                (case_id,requester_id,reason,status,created_at,updated_at)
                VALUES(:case,:requester,:reason,'open',:stamp,:stamp) RETURNING id"""),
                {"case":data.case_id,"requester":account.id,"reason":data.reason.strip(),"stamp":stamp})
            db.commit()
        except Exception:
            db.rollback()
            raise HTTPException(409, "An appeal already exists or could not be submitted")
        return {"success":True,"appeal_id":result.scalar_one(),"status":"open"}
    @router.get("/discipline/appeals")
    def list_discipline_appeals(account=Depends(current_account), db=Depends(db_dep)):
        current_role = db.execute(text("SELECT level FROM v25_admin_roles WHERE account_id=:a AND active=1"), {"a":account.id}).scalar() or account.role
        if current_role in ("senior_admin","owner"):
            role_for(db, account)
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
        if not can_review_discipline_appeal(
            rank, account.id, appeal["requester_id"], appeal["issuer_account_id"]
        ):
            raise HTTPException(403, "An appeal requester or issuer cannot review this appeal")
        stamp = now()
        updated = db.execute(text("""UPDATE v27_admin_discipline_appeals SET status=:status,
            reviewer_id=:reviewer,decision_reason=:reason,updated_at=:stamp
            WHERE id=:id AND status='open'"""),
            {"status":data.status,"reviewer":account.id,"reason":data.reason.strip(),"stamp":stamp,"id":appeal_id})
        if updated.rowcount != 1:
            db.rollback()
            raise HTTPException(409, "This appeal has already been decided")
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
        current_role = db.execute(text("SELECT level FROM v25_admin_roles WHERE account_id=:a AND active=1"), {"a":account.id}).scalar() or account.role
        if current_role in ("senior_admin","owner"):
            role_for(db, account)
            selected_target = target_account_id
        else:
            selected_target = account.id
        rows = db.execute(text("""SELECT d.id,d.target_account_id,d.issuer_account_id,d.action,d.reason,
            d.starts_at,d.ends_at,
            CASE WHEN d.action='suspension' AND d.ends_at IS NOT NULL AND d.ends_at<=:stamp THEN 'expired' ELSE d.status END status,
            d.created_at,COALESCE(t.display_name,'') target_name,COALESCE(i.display_name,'') issuer_name
            FROM v27_admin_discipline d
            LEFT JOIN profiles t ON t.account_id=d.target_account_id
            LEFT JOIN profiles i ON i.account_id=d.issuer_account_id
            WHERE (:target=0 OR d.target_account_id=:target)
            ORDER BY d.id DESC LIMIT 500"""), {"target":selected_target,"stamp":now()}).mappings().all()
        return {"cases":[dict(row) for row in rows]}
    @router.post("/duty/start")
    def duty_start(account=Depends(current_account), db=Depends(db_dep)):
        rank = role_for(db, account)
        stamp = now()
        active = db.execute(text("""SELECT id,last_seen,started_at FROM v27_admin_duty
            WHERE account_id=:a AND status='active' AND ended_at IS NULL
            ORDER BY id DESC LIMIT 1"""), {"a":account.id}).mappings().first()
        if active:
            if stamp - int(active["last_seen"]) <= ACTIVE_HEARTBEAT_SECONDS:
                raise HTTPException(409, "Admin duty is already active")
            db.execute(text("""UPDATE v27_admin_duty SET status='expired',ended_at=last_seen,
                active_seconds=active_seconds+CASE WHEN last_seen>started_at THEN last_seen-started_at ELSE 0 END
                WHERE id=:id"""), {"id":active["id"]})
        result = db.execute(text("""INSERT INTO v27_admin_duty
            (account_id,month_key,started_at,last_seen,active_seconds,status)
            VALUES(:a,:m,:t,:t,0,'active') RETURNING id"""),
            {"a":account.id,"m":month_key(stamp),"t":stamp}).first()
        db.commit()
        return {"success":True,"duty_id":result[0],"started_at":stamp,"status":"active"}

    @router.post("/duty/heartbeat")
    def duty_heartbeat(account=Depends(current_account), db=Depends(db_dep)):
        role_for(db, account)
        stamp = now()
        active = db.execute(text("""SELECT id,last_seen FROM v27_admin_duty
            WHERE account_id=:a AND status='active' AND ended_at IS NULL
            ORDER BY id DESC LIMIT 1"""), {"a":account.id}).mappings().first()
        if not active:
            raise HTTPException(409, "Admin duty is not active")
        if stamp - int(active["last_seen"]) > ACTIVE_HEARTBEAT_SECONDS:
            db.execute(text("""UPDATE v27_admin_duty SET status='expired',ended_at=last_seen,
                active_seconds=active_seconds+CASE WHEN last_seen>started_at THEN last_seen-started_at ELSE 0 END
                WHERE id=:id"""), {"id":active["id"]})
            db.commit()
            raise HTTPException(409, "Admin duty expired after a missed heartbeat")
        db.execute(text("UPDATE v27_admin_duty SET last_seen=:t WHERE id=:id"),
                   {"t":stamp,"id":active["id"]})
        db.commit()
        return {"success":True,"last_seen":stamp}

    @router.post("/duty/stop")
    def duty_stop(account=Depends(current_account), db=Depends(db_dep)):
        role_for(db, account)
        stamp = now()
        active = db.execute(text("""SELECT id,started_at,last_seen,active_seconds FROM v27_admin_duty
            WHERE account_id=:a AND status='active' AND ended_at IS NULL
            ORDER BY id DESC LIMIT 1"""), {"a":account.id}).mappings().first()
        if not active:
            raise HTTPException(409, "Admin duty is not active")
        last_seen = int(active["last_seen"])
        elapsed = max(0, last_seen - int(active["started_at"])) + min(max(0, stamp-last_seen), ACTIVE_HEARTBEAT_SECONDS)
        total = int(active["active_seconds"] or 0) + elapsed
        db.execute(text("""UPDATE v27_admin_duty SET status='stopped',ended_at=:t,
            active_seconds=:seconds WHERE id=:id"""),
            {"t":stamp,"seconds":total,"id":active["id"]})
        db.commit()
        return {"success":True,"ended_at":stamp,"active_seconds":total}

    @router.get("/rating-eligible")
    def rating_eligible_tickets(account=Depends(current_account), db=Depends(db_dep)):
        rows = db.execute(text("""SELECT t.id ticket_id,t.subject,t.assigned_admin_id,
            COALESCE(p.display_name,'') admin_name,t.updated_at
            FROM v25_tickets t
            JOIN accounts a ON a.id=t.assigned_admin_id
            LEFT JOIN v25_admin_roles ar ON ar.account_id=a.id AND ar.active=1
            LEFT JOIN profiles p ON p.account_id=t.assigned_admin_id
            WHERE t.requester_id=:requester AND t.status='closed'
            AND t.assigned_admin_id IS NOT NULL
            AND COALESCE(ar.level,a.role) IN
                ('helper','moderator','administrator','faction_supervisor','senior_admin','owner')
            AND NOT EXISTS (SELECT 1 FROM v27_admin_ratings r
                WHERE r.ticket_id=t.id AND r.rater_id=:requester)
            ORDER BY t.updated_at DESC LIMIT 100"""), {"requester":account.id}).mappings().all()
        return {"tickets":[dict(row) for row in rows]}

    @router.post("/ratings")
    def rate_admin(data: RatingIn, account=Depends(current_account), db=Depends(db_dep)):
        ticket = db.execute(text("""SELECT id,requester_id,assigned_admin_id,status
            FROM v25_tickets WHERE id=:id"""), {"id":data.ticket_id}).mappings().first()
        if not ticket:
            raise HTTPException(404, "Support ticket not found")
        if ticket["requester_id"] != account.id:
            raise HTTPException(403, "Only the ticket requester may rate the support")
        if ticket["status"] != "closed":
            raise HTTPException(409, "Only closed tickets can be rated")
        if ticket["assigned_admin_id"] != data.admin_id:
            raise HTTPException(409, "The selected administrator was not assigned to this ticket")
        staff = db.execute(text("""SELECT a.id,COALESCE(r.level,a.role) rank
            FROM accounts a LEFT JOIN v25_admin_roles r ON r.account_id=a.id AND r.active=1
            WHERE a.id=:id"""), {"id":data.admin_id}).mappings().first()
        if not staff or staff["rank"] not in RANK_MINUTES:
            raise HTTPException(409, "Assigned account is not an active administrator")
        if data.admin_id == account.id:
            raise HTTPException(400, "Self-rating is not allowed")
        stamp = now()
        try:
            db.execute(text("""INSERT INTO v27_admin_ratings
                (admin_id,rater_id,ticket_id,month_key,service,performance,discipline,note,created_at)
                VALUES(:admin,:rater,:ticket,:month,:service,:performance,:discipline,:note,:stamp)"""),
                {"admin":data.admin_id,"rater":account.id,"ticket":data.ticket_id,
                 "month":month_key(stamp),"service":data.service,"performance":data.performance,
                 "discipline":data.discipline,"note":data.note.strip(),"stamp":stamp})
            db.commit()
        except Exception:
            db.rollback()
            raise HTTPException(409, "This ticket has already been rated")
        return {"success":True,"admin_id":data.admin_id,"ticket_id":data.ticket_id}

    @router.get("/monthly")
    def monthly_metrics(month: str = "", account=Depends(current_account), db=Depends(db_dep)):
        metrics_role_for(db, account)
        selected = validate_month(month) if month else month_key()
        staff = db.execute(text("""SELECT a.id account_id,COALESCE(p.display_name,'') display_name,
            COALESCE(r.level,a.role) rank
            FROM accounts a LEFT JOIN v25_admin_roles r ON r.account_id=a.id AND r.active=1
            LEFT JOIN profiles p ON p.account_id=a.id
            WHERE COALESCE(r.level,a.role) IN ('helper','moderator','administrator',
                'faction_supervisor','senior_admin','owner')
            ORDER BY a.id""")).mappings().all()
        result = []
        for member in staff:
            seconds = seconds_for(db, member["account_id"], selected)
            ratings = db.execute(text("""SELECT COUNT(*) count,AVG((service+performance+discipline)/3.0) average,
                AVG(service) service_average,AVG(performance) performance_average,
                AVG(discipline) discipline_average FROM v27_admin_ratings
                WHERE admin_id=:a AND month_key=:m"""),
                {"a":member["account_id"],"m":selected}).mappings().first()
            result.append({"account_id":member["account_id"],"display_name":member["display_name"],
                "rank":member["rank"],"active_seconds":seconds,
                "required_seconds":RANK_MINUTES.get(member["rank"],0)*60,
                "rating_count":int(ratings["count"] or 0),"rating_average":round(float(ratings["average"] or 0),2),
                "service_average":round(float(ratings["service_average"] or 0),2),
                "performance_average":round(float(ratings["performance_average"] or 0),2),
                "discipline_average":round(float(ratings["discipline_average"] or 0),2)})
        return {"month":selected,"staff":result}

    @router.post("/archive-month")
    def archive_month(month: str = "", account=Depends(current_account), db=Depends(db_dep)):
        rank = role_for(db, account)
        if rank != "owner":
            raise HTTPException(403, "Only OWNER may archive monthly staff metrics")
        selected = validate_month(month) if month else previous_month_key()
        if not is_archivable_month(selected, month_key()):
            raise HTTPException(422, "Only a completed past month can be archived")
        staff = db.execute(text("""SELECT a.id account_id,COALESCE(r.level,a.role) rank
            FROM accounts a LEFT JOIN v25_admin_roles r ON r.account_id=a.id AND r.active=1
            WHERE COALESCE(r.level,a.role) IN ('helper','moderator','administrator',
                'faction_supervisor','senior_admin','owner')""")).mappings().all()
        stamp = now()
        for member in staff:
            seconds = seconds_for(db, member["account_id"], selected)
            avg = db.execute(text("""SELECT AVG((service+performance+discipline)/3.0) FROM v27_admin_ratings
                WHERE admin_id=:a AND month_key=:m"""), {"a":member["account_id"],"m":selected}).scalar() or 0
            points = round((float(avg)*0.7) + (min(seconds/(RANK_MINUTES.get(member["rank"],0)*60),1.0)*5*0.3),2) if RANK_MINUTES.get(member["rank"],0)>0 else round(float(avg),2)
            db.execute(text("""INSERT INTO v27_admin_month_archive
                (month_key,account_id,rank,active_seconds,rating_average,rating_points,archived_at)
                VALUES(:m,:a,:r,:s,:v,:p,:t)
                ON CONFLICT(month_key,account_id) DO UPDATE SET rank=:r,active_seconds=:s,
                rating_average=:v,rating_points=:p,archived_at=:t"""),
                {"m":selected,"a":member["account_id"],"r":member["rank"],"s":seconds,
                 "v":float(avg),"p":points,"t":stamp})
        db.execute(text("""INSERT INTO v25_audit(admin_id,target_id,action,reason,before_json,after_json,created_at)
            VALUES(:a,NULL,'staff.month.archive',:reason,'{}',:after,:t)"""),
            {"a":account.id,"reason":"Archived staff metrics for "+selected,
             "after":'{"month":"'+selected+'","staff_count":'+str(len(staff))+'}',"t":stamp})
        db.commit()
        return {"success":True,"month":selected,"staff_count":len(staff)}

    @router.get("/archive")
    def archived_months(month: str = "", account=Depends(current_account), db=Depends(db_dep)):
        rank = metrics_role_for(db, account)
        selected = validate_month(month) if month else ""
        if rank not in ("senior_admin","owner"):
            raise HTTPException(403, "Senior Admin or Owner access required")
        rows = db.execute(text("""SELECT month_key,account_id,rank,active_seconds,
            rating_average,rating_points,archived_at FROM v27_admin_month_archive
            WHERE (:m='' OR month_key=:m) ORDER BY month_key DESC,rating_points DESC LIMIT 1000"""),
            {"m":selected}).mappings().all()
        return {"archives":[dict(row) for row in rows]}

    app.include_router(router)
