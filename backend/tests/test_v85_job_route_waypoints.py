"""V85 contracts for server-enforced civilian job route checkpoints."""
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend" / "app" / "main.py"
WORLD = ROOT / "scripts" / "world_expansion.gd"


def assignments():
    tree = ast.parse(BACKEND.read_text(encoding="utf-8"))
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in {
                    "JOB_CATALOG_V22", "JOB_STAGE_WAYPOINTS_V22"
                }:
                    found[target.id] = ast.literal_eval(node.value)
    return found


def functions():
    tree = ast.parse(BACKEND.read_text(encoding="utf-8"))
    return {
        node.name: node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def test_every_civilian_job_has_one_world_waypoint_per_stage():
    values = assignments()
    catalog = values["JOB_CATALOG_V22"]
    routes = values["JOB_STAGE_WAYPOINTS_V22"]
    assert set(routes) == set(catalog)
    for job_id, job in catalog.items():
        assert len(routes[job_id]) == len(job[6]), job_id
        for waypoint in routes[job_id]:
            assert waypoint["name"]
            assert isinstance(waypoint["x"], (int, float))
            assert isinstance(waypoint["z"], (int, float))


def test_route_waypoints_are_grounded_in_world_expansion_coordinates():
    world = WORLD.read_text(encoding="utf-8")
    routes = assignments()["JOB_STAGE_WAYPOINTS_V22"]
    for job_id, route in routes.items():
        for point in route:
            x = str(int(point["x"])) if float(point["x"]).is_integer() else str(point["x"])
            z = str(int(point["z"])) if float(point["z"]).is_integer() else str(point["z"])
            pattern = rf"Vector3\(\s*{re.escape(x)}(?:\.0)?\s*,\s*[^,]+,\s*{re.escape(z)}(?:\.0)?\s*\)"
            if re.search(pattern, world):
                continue
            if job_id == "trucker" and point["name"] == "مستودعات الميناء":
                assert "var x := -330.0 + float(i % 4) * 26.0" in world
                assert "var z := -140.0 + float(i / 4) * 38.0" in world
            elif job_id == "trucker" and point["name"] == "ساحة الحاويات":
                assert "Vector3(-383.0 + float(col) * 13.0" in world
                assert "-20.0 + float(row / 2) * 17.0" in world
            else:
                raise AssertionError(f"{job_id}: {point['name']} ({x}, {z}) not found in world scene")


def test_job_progress_rejects_players_outside_current_stage_waypoint():
    source = ast.unparse(functions()["v22_job_progress"])
    assert "_v22_current_world_position(account.id)" in source
    assert "math.hypot" in source
    assert "JOB_STAGE_WAYPOINT_RADIUS_V22" in source
    assert 'raise HTTPException(409' in source


def test_job_position_must_be_a_fresh_authenticated_world_pose():
    source = ast.unparse(functions()["_v22_current_world_position"])
    assert "live_world.by_account" in source
    assert "live_world.last_pose" in source
    assert "JOB_STAGE_POSE_MAX_AGE_SECONDS_V22" in source
    assert ("entry.get('ws') is not ws" in source
            or 'entry.get("ws") is not ws' in source)
