from app.admin_management_v27 import RANK_MINUTES, ACTIVE_HEARTBEAT_SECONDS, MIN_TOP_RATED_SECONDS, can_review_staff_complaint
from app.v25_admin import LEVELS, PERMISSIONS

def test_helper_has_no_ban_permission():
    assert "players.ban" not in PERMISSIONS["helper"]
    assert "players.pardon" not in PERMISSIONS["helper"]

def test_moderator_can_ban_but_is_not_admin():
    assert "players.ban" in PERMISSIONS["moderator"]
    assert LEVELS["moderator"] < LEVELS["administrator"]

def test_administrator_and_owner_have_higher_ban_authority():
    assert "players.ban" in PERMISSIONS["administrator"]
    assert "*" in PERMISSIONS["owner"]

def test_monthly_activity_thresholds_are_rank_specific():
    assert RANK_MINUTES["helper"] > 0
    assert RANK_MINUTES["moderator"] > RANK_MINUTES["helper"]
    assert RANK_MINUTES["administrator"] > RANK_MINUTES["moderator"]

def test_afk_heartbeat_is_bounded_and_top_rated_requires_activity():
    assert ACTIVE_HEARTBEAT_SECONDS == 90
    assert MIN_TOP_RATED_SECONDS >= 3600

from app.v25_admin import normalize_admin_role

def test_regular_player_is_never_implicitly_promoted_to_helper():
    assert normalize_admin_role("player") is None
    assert normalize_admin_role("civilian") is None
    assert normalize_admin_role("helper") == "helper"

def test_faction_supervisor_is_leader_appointment_only():
    allowed = PERMISSIONS["faction_supervisor"]
    assert allowed == {"factions.supervise"}
    assert "players.ban" not in allowed
    assert "players.jail" not in allowed
    assert "tickets.read" not in allowed
    assert "factions.manage" not in allowed
    assert "roles.manage" not in allowed

def test_helper_can_claim_but_not_reassign_support_tickets():
    assert "tickets.assign_self" in PERMISSIONS["helper"]
    assert "tickets.assign" not in PERMISSIONS["helper"]
    assert "tickets.assign" in PERMISSIONS["moderator"]

def test_moderation_controls_are_explicitly_rank_gated():
    assert "players.freeze" not in PERMISSIONS["helper"]
    assert "players.spectate" not in PERMISSIONS["helper"]
    assert "players.freeze" in PERMISSIONS["moderator"]
    assert "players.spectate" in PERMISSIONS["administrator"]


from app.admin_management_v27 import is_archivable_month


def test_only_completed_months_can_be_archived():
    assert is_archivable_month("2026-11", "2026-12")
    assert is_archivable_month("2025-12", "2026-01")
    assert not is_archivable_month("2026-12", "2026-12")
    assert not is_archivable_month("2027-01", "2026-12")
    assert not is_archivable_month("2026-9", "2026-12")
    assert not is_archivable_month("abcd-ef", "2026-12")
    assert not is_archivable_month("2026-13", "2026-12")


def test_owner_is_the_only_rank_allowed_to_archive_months():
    assert LEVELS["owner"] > LEVELS["senior_admin"]
    assert LEVELS["senior_admin"] > LEVELS["administrator"]


from app.admin_management_v27 import can_discipline_staff
from app.admin_management_v27 import can_review_discipline_appeal
from app.admin_management_v27 import can_submit_discipline_appeal


def test_senior_admin_can_discipline_only_lower_staff_ranks():
    assert can_discipline_staff("senior_admin", "helper")
    assert can_discipline_staff("senior_admin", "moderator")
    assert can_discipline_staff("senior_admin", "administrator")
    assert can_discipline_staff("senior_admin", "faction_supervisor")
    assert not can_discipline_staff("senior_admin", "senior_admin")
    assert not can_discipline_staff("senior_admin", "owner")


def test_owner_can_discipline_staff_but_never_owner_account():
    assert can_discipline_staff("owner", "senior_admin")
    assert can_discipline_staff("owner", "administrator")
    assert not can_discipline_staff("owner", "owner")


def test_lower_staff_and_faction_supervisors_cannot_discipline_staff():
    for rank in ("helper", "moderator", "administrator", "faction_supervisor", "player"):
        assert not can_discipline_staff(rank, "helper")


def test_staff_complaints_are_decided_only_by_a_different_owner():
    assert can_review_staff_complaint("owner", 1, 2, 3)
    assert not can_review_staff_complaint("owner", 2, 2, 3)
    assert not can_review_staff_complaint("owner", 3, 2, 3)
    assert not can_review_staff_complaint("senior_admin", 1, 2)
    assert not can_review_staff_complaint("moderator", 1, 2)

def test_discipline_appeals_require_an_uninvolved_owner():
    assert can_review_discipline_appeal("owner", 10, 20, 30)
    assert not can_review_discipline_appeal("owner", 20, 20, 30)
    assert not can_review_discipline_appeal("owner", 30, 20, 30)
    assert not can_review_discipline_appeal("senior_admin", 10, 20, 30)


def test_discipline_appeal_requires_own_active_case_within_seven_days():
    now = 2_000_000
    assert can_submit_discipline_appeal("active", 7, 7, now - 100, now + 500, now)
    assert not can_submit_discipline_appeal("active", 8, 7, now - 100, now + 500, now)
    assert not can_submit_discipline_appeal("revoked", 7, 7, now - 100, None, now)
    assert not can_submit_discipline_appeal("active", 7, 7, now - 8 * 86400, None, now)
    assert not can_submit_discipline_appeal("active", 7, 7, now - 100, now, now)
    assert not can_submit_discipline_appeal("active", 7, 7, now + 100, None, now)


from app.v25_admin import can_manage_assigned_ticket


def test_ticket_assignment_is_exclusive_for_helpers_and_claimed_admins():
    assert can_manage_assigned_ticket("helper", 10, None)
    assert can_manage_assigned_ticket("helper", 10, 10)
    assert not can_manage_assigned_ticket("helper", 10, 20)
    assert can_manage_assigned_ticket("moderator", 10, 20)
    assert can_manage_assigned_ticket("administrator", 10, 20)
    assert can_manage_assigned_ticket("owner", 10, 20)


def test_faction_supervisor_cannot_override_ticket_assignment():
    assert not can_manage_assigned_ticket("faction_supervisor", 10, 20)
