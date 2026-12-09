"""Regression checks for the server/client private-radio microphone contract."""
import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _radio_token_response():
    source = (ROOT / "app" / "faction_radio_v1.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    radio_token = next(
        node for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == "radio_token"
    )
    response = next(
        node.value for node in ast.walk(radio_token)
        if isinstance(node, ast.Return) and isinstance(node.value, ast.Dict)
    )
    return {
        key.value: value.value
        for key, value in zip(response.keys, response.values)
        if isinstance(key, ast.Constant) and isinstance(value, ast.Constant)
    }


def test_radio_token_declares_push_to_talk_not_open_microphone():
    response = _radio_token_response()
    assert response["microphone_mode"] == "push_to_talk"


def test_radio_access_and_token_use_same_push_to_talk_contract():
    source = (ROOT / "app" / "faction_radio_v1.py").read_text(encoding="utf-8")
    assert '"microphone_mode": "push_to_talk"' in source
    assert '"radio_open": True' in source


def test_client_transmits_radio_only_while_press_to_talk_state_is_enabled():
    client = (ROOT.parent / "scripts" / "systems" / "faction_radio_system.gd").read_text(encoding="utf-8")
    assert "if microphone_open and connected" in client
    assert "func set_microphone_open(enabled: bool)" in client
    assert "اضغط مطولاً على زر التحدث" in client
