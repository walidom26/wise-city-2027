from app.admin_management_v27 import RANK_MINUTES, ACTIVE_HEARTBEAT_SECONDS, MIN_TOP_RATED_SECONDS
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
