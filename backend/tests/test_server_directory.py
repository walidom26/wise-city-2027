import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.server_directory import configured_servers, public_directory


def test_default_directory_has_four_slots_and_only_main_online(monkeypatch):
    monkeypatch.delenv("GAME_SERVERS_JSON", raising=False)
    monkeypatch.setenv("GAME_SERVER_ID", "main")
    monkeypatch.delenv("GAME_SERVER_STATUS", raising=False)
    data = public_directory(local_online=12)
    servers = data["servers"]
    assert [s["server_id"] for s in servers] == ["main", "elite", "royal", "prime"]
    assert [s["capacity"] for s in servers] == [1000, 1000, 1000, 1000]
    assert servers[0]["status"] == "online"
    assert servers[0]["online"] == 12
    assert servers[0]["measured_capacity"] is False
    assert all(s["status"] == "configured" for s in servers[1:])
    assert {s["world"] for s in servers} == {"wise-city"}
    assert {s["region"] for s in servers} == {"WISE CITY"}
    assert all(s["online"] is None and s["ws_url"] is None for s in servers[1:])


def test_environment_directory_override_and_duplicate_filter(monkeypatch):
    monkeypatch.setenv("GAME_SERVERS_JSON", json.dumps([
        {"server_id": "main", "name": "Main", "capacity": 1000, "status": "online"},
        {"server_id": "city-2", "name": "City 2", "capacity": 1000, "ws_url": "wss://city-2.example/ws"},
        {"server_id": "city-2", "name": "duplicate"},
    ]))
    data = public_directory(local_online=10, local_server_id="main")
    assert [s["server_id"] for s in data["servers"]] == ["main", "city-2"]
    assert data["servers"][1]["online"] is None
    assert data["servers"][1]["ws_url"] == "wss://city-2.example/ws"


def test_invalid_ws_configuration_falls_back_to_four_slots(monkeypatch):
    monkeypatch.setenv("GAME_SERVERS_JSON", "not-json")
    monkeypatch.setenv("GAME_SERVER_WS_URL", "https://not-a-websocket")
    data = public_directory()
    assert len(data["servers"]) == 4
    assert data["servers"][0]["ws_url"] is None
def test_server_directory_emblems_are_distinct_and_wired_into_ui():
    root = Path(__file__).resolve().parents[2]
    names = ["legacy", "elite", "royal", "prime"]
    for name in names:
        emblem = root / "assets" / "ui" / "servers" / f"{name}.svg"
        assert emblem.is_file(), f"missing server emblem: {emblem}"
        source = emblem.read_text(encoding="utf-8")
        assert "<svg" in source and "</svg>" in source
    ui = (root / "scripts" / "systems" / "player_experience_ui.gd").read_text(encoding="utf-8")
    for name in names:
        assert f"servers/{name}.svg" in ui
    assert ui.index('"multiplayer_servers":') > ui.index('"register", "login":')
    assert "servers/legacy.svg" in ui and "servers/elite.svg" in ui
    assert "servers/royal.svg" in ui and "servers/prime.svg" in ui
    api = (root / "scripts" / "systems" / "api_client.gd").read_text(encoding="utf-8")
    assert "func select_multiplayer_server(server_id: String, ws_url: String = \"\", world_id: String = \"main\")" in api
    assert '_world_room = clean_world' in api
    assert 'cfg.set_value("server", "world", _world_room)' in api
    assert 'str(server.get("world", "main"))' in ui
