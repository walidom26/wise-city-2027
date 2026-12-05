"""V86 source contract for actor-relative civilian job GPS guidance."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "scripts" / "main.gd"


def test_job_waypoint_hud_shows_stage_and_direction():
    source = MAIN.read_text(encoding="utf-8")
    assert "func _update_job_waypoint_hud()" in source
    assert "ApiClient.active_v22_job_stage" in source
    assert "func _job_waypoint_direction(actor: Node3D" in source
    assert "_job_waypoint_direction(moving_actor, target_position, distance)" in source


def test_waypoint_bearing_uses_godot_forward_axis_and_world_yaw():
    source = MAIN.read_text(encoding="utf-8")
    assert "atan2(offset.x, -offset.y)" in source
    assert "actor.global_rotation.y" in source
    assert "wrapf(world_bearing + actor.global_rotation.y, -PI, PI)" in source


def test_waypoint_guidance_handles_arrival_and_all_relative_directions():
    source = MAIN.read_text(encoding="utf-8")
    assert "if distance <= 3.0:" in source
    for glyph in ["✓", "↑", "↓", "↗", "→", "↖", "←"]:
        assert glyph in source


def test_waypoint_guidance_uses_next_uncompleted_stage_number():
    source = MAIN.read_text(encoding="utf-8")
    assert 'ApiClient.active_v22_job_stage + 1' in source
