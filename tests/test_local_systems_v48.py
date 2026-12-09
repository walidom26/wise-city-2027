from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME_CORE = (ROOT / "scripts/systems/game_core.gd").read_text(encoding="utf-8")
MAIN = (ROOT / "scripts/main.gd").read_text(encoding="utf-8")

required_core = [
    'preload("res://scripts/systems/property_system.gd")',
    'preload("res://scripts/systems/inventory_system.gd")',
    'preload("res://scripts/systems/dispatch_system.gd")',
    'func purchase_property(',
    'func add_inventory_item(',
    'func use_inventory_item(',
    'DISPATCH_SYSTEM.create_call',
    'DISPATCH_SYSTEM.accept_call',
    'DISPATCH_SYSTEM.close_call',
    '"dispatch_calls":dispatch_calls',
]
required_ui = [
    '"dispatch_accept"',
    '"dispatch_close"',
    'GameCore.purchase_property("APT-001"',
    'GameCore.add_inventory_item("water"',
    'GameCore.use_inventory_item("water"',
]

for needle in required_core:
    assert needle in GAME_CORE, f"missing GameCore integration: {needle}"
for needle in required_ui:
    assert needle in MAIN, f"missing UI integration: {needle}"

print("PASS: V48 local property, inventory, dispatch and persistence wiring")
