from app.faction_supervision_v28 import SUPERVISOR_APPOINTING_ROLES
from app.v25_admin import PERMISSIONS


def test_moderator_and_above_can_manage_faction_supervisor_assignments():
    assert SUPERVISOR_APPOINTING_ROLES == {
        "moderator", "administrator", "senior_admin", "owner"
    }


def test_helper_and_supervisor_cannot_manage_supervisor_assignments():
    assert "helper" not in SUPERVISOR_APPOINTING_ROLES
    assert "faction_supervisor" not in SUPERVISOR_APPOINTING_ROLES


def test_faction_supervisor_has_only_leader_appointment_permission():
    assert PERMISSIONS["faction_supervisor"] == {"factions.supervise"}


def test_only_authorized_admin_ranks_get_supervisor_management_ui_permission():
    permission = "factions.supervisors.manage"
    for role in ("moderator", "administrator", "senior_admin", "owner"):
        assert permission in PERMISSIONS[role]
    for role in ("helper", "faction_supervisor"):
        assert permission not in PERMISSIONS[role]
