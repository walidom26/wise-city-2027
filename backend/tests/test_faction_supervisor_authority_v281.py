from app.faction_supervision_v28 import SUPERVISOR_APPOINTING_ROLES
from app.v25_admin import PERMISSIONS


def test_moderator_and_above_can_manage_faction_supervisor_assignments():
    assert SUPERVISOR_APPOINTING_ROLES == {
        "administrator", "senior_admin", "owner"
    }


def test_helper_and_supervisor_cannot_manage_supervisor_assignments():
    assert "moderator" not in SUPERVISOR_APPOINTING_ROLES
    assert "helper" not in SUPERVISOR_APPOINTING_ROLES
    assert "faction_supervisor" not in SUPERVISOR_APPOINTING_ROLES


def test_faction_supervisor_has_only_leader_appointment_permission():
    assert PERMISSIONS["faction_supervisor"] == {"factions.supervise"}


def test_only_authorized_admin_ranks_get_supervisor_management_ui_permission():
    permission = "factions.supervisors.manage"
    for role in ("administrator", "senior_admin", "owner"):
        assert "*" in PERMISSIONS[role] or permission in PERMISSIONS[role]
    for role in ("helper", "moderator", "faction_supervisor"):
        assert "*" not in PERMISSIONS[role]
        assert permission not in PERMISSIONS[role]
    assert "factions.supervisors.read" in PERMISSIONS["moderator"]


def test_moderator_can_read_roster_but_cannot_appoint_supervisors():
    from app.faction_supervision_v28 import SUPERVISOR_READING_ROLES
    assert "moderator" in SUPERVISOR_READING_ROLES
    assert "moderator" not in SUPERVISOR_APPOINTING_ROLES
