from app.v25_admin import LEVELS, PERMISSIONS, can_manage_admin_role, can_target_admin_account


def test_staff_cannot_change_their_own_role():
    assert not can_manage_admin_role(LEVELS["owner"], LEVELS["owner"], LEVELS["helper"], True)
    assert not can_manage_admin_role(LEVELS["senior_admin"], LEVELS["senior_admin"], LEVELS["owner"], True)


def test_only_higher_rank_can_change_lower_rank_staff():
    assert can_manage_admin_role(LEVELS["owner"], LEVELS["senior_admin"], LEVELS["administrator"])
    assert can_manage_admin_role(LEVELS["senior_admin"], LEVELS["moderator"], LEVELS["helper"])
    assert not can_manage_admin_role(LEVELS["administrator"], LEVELS["senior_admin"], LEVELS["helper"])
    assert not can_manage_admin_role(LEVELS["moderator"], LEVELS["moderator"], LEVELS["helper"])


def test_staff_roster_and_audit_are_not_available_to_helpers_or_faction_supervisors():
    for role in ("helper", "faction_supervisor"):
        assert "roles.read" not in PERMISSIONS[role]
        assert "audit.read" not in PERMISSIONS[role]


def test_moderators_can_read_but_not_manage_staff_roles():
    assert "roles.read" in PERMISSIONS["moderator"]
    assert "roles.manage" not in PERMISSIONS["moderator"]
    assert "audit.read" in PERMISSIONS["moderator"]


def test_administrator_can_manage_only_staff_below_administrator_rank():
    assert "roles.manage" in PERMISSIONS["administrator"]
    assert can_manage_admin_role(LEVELS["administrator"], LEVELS["moderator"], LEVELS["helper"])
    assert not can_manage_admin_role(LEVELS["administrator"], LEVELS["administrator"], LEVELS["helper"])
    assert not can_manage_admin_role(LEVELS["administrator"], LEVELS["helper"], LEVELS["administrator"])
    assert "roles.manage" not in PERMISSIONS["moderator"]


def test_administrator_cannot_promote_staff_to_equal_or_higher_roles():
    actor = LEVELS["administrator"]
    for requested in ("administrator", "faction_supervisor", "senior_admin", "owner"):
        assert not can_manage_admin_role(actor, LEVELS["moderator"], LEVELS[requested])


def test_faction_supervisor_is_not_a_general_administration_rank():
    assert PERMISSIONS["faction_supervisor"] == {"factions.supervise"}
    assert "roles.manage" not in PERMISSIONS["faction_supervisor"]
    assert "players.ban" not in PERMISSIONS["faction_supervisor"]
    assert "economy.manage" not in PERMISSIONS["faction_supervisor"]


def test_senior_admin_can_manage_roles_but_not_promote_to_owner():
    assert "roles.manage" in PERMISSIONS["senior_admin"]
    assert not can_manage_admin_role(LEVELS["senior_admin"], LEVELS["helper"], LEVELS["owner"])


def test_higher_rank_can_remove_lower_rank_staff_access():
    assert can_manage_admin_role(LEVELS["owner"], LEVELS["senior_admin"], 0)
    assert can_manage_admin_role(LEVELS["senior_admin"], LEVELS["moderator"], 0)
    assert not can_manage_admin_role(LEVELS["moderator"], LEVELS["administrator"], 0)


def test_moderation_of_staff_requires_strictly_higher_rank_and_protects_owner():
    assert can_target_admin_account("administrator", "moderator")
    assert not can_target_admin_account("administrator", "administrator")
    assert not can_target_admin_account("moderator", "senior_admin")
    assert can_target_admin_account("owner", "senior_admin")
    assert not can_target_admin_account("owner", "owner")
    assert not can_target_admin_account("senior_admin", "owner")


def test_staff_rank_does_not_block_moderation_of_regular_players():
    assert can_target_admin_account("helper", "player")
    assert can_target_admin_account("moderator", "civilian")
    assert not can_target_admin_account("player", "civilian")

from app.v25_admin import can_assign_ticket


def test_closed_tickets_cannot_be_assigned_or_claimed():
    assert not can_assign_ticket("closed", True)
    assert not can_assign_ticket("closed", False)


def test_only_active_staff_can_receive_open_ticket_assignments():
    assert can_assign_ticket("open", True)
    assert can_assign_ticket("in_progress", True)
    assert can_assign_ticket("waiting_player", True)
    assert not can_assign_ticket("open", False)
