from app.v25_admin import LEVELS, PERMISSIONS


def test_only_staff_with_review_permission_can_review_appeals():
    for role in ("moderator", "administrator", "senior_admin", "owner"):
        assert "*" in PERMISSIONS[role] or "appeals.read" in PERMISSIONS[role]
        assert "*" in PERMISSIONS[role] or "appeals.review" in PERMISSIONS[role]


def test_helper_can_read_player_support_but_cannot_review_appeals():
    assert "tickets.read" in PERMISSIONS["helper"]
    assert "appeals.read" in PERMISSIONS["helper"]
    assert "appeals.review" not in PERMISSIONS["helper"]


def test_faction_supervisor_has_no_general_appeal_authority():
    assert "appeals.read" not in PERMISSIONS["faction_supervisor"]
    assert "appeals.review" not in PERMISSIONS["faction_supervisor"]


def test_appeal_review_authority_is_ranked_above_helper():
    assert LEVELS["moderator"] > LEVELS["helper"]
    assert LEVELS["administrator"] > LEVELS["moderator"]
