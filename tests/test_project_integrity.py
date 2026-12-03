#!/usr/bin/env python3
"""Static integrity checks; these do not replace importing/running the project in Godot."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def require(condition, message):
    if not condition:
        raise SystemExit("FAIL: " + message)
    print("PASS: " + message)

project = (ROOT / "project.godot").read_text(encoding="utf-8")
require('run/main_scene="res://scenes/main.tscn"' in project, "main scene configured")
require('GameCore="*res://scripts/systems/game_core.gd"' in project, "GameCore autoload configured")
scene = (ROOT / "scenes/main.tscn").read_text(encoding="utf-8")
require("res://scripts/main.gd" in scene, "main scene references main script")
for rel in ["scripts/main.gd", "scripts/player.gd", "scripts/vehicle.gd", "scripts/systems/game_core.gd", "scripts/systems/economy_transactions.gd", "scripts/systems/faction_rules.gd", "scripts/systems/vehicle_ownership.gd"]:
    require((ROOT / rel).is_file(), f"required file exists: {rel}")
world = json.loads((ROOT / "data/world_catalog.json").read_text(encoding="utf-8"))
require("factions" in world and "locations" in world and "vehicles" in world, "world catalog has core sections")
factions = {str(f.get("id")): f for f in world["factions"]}
require("police" in factions and "republican_guard" in factions, "Police and Republican Guard are catalogued")
require("civil_protection" not in factions, "Civil Protection faction is absent")
require("swat" in factions and factions["swat"].get("parent") == "police", "SWAT is subordinate to Police")
for asset in (ROOT / "assets/textures").glob("*.png"):
    require(asset.stat().st_size > 1000, f"texture asset non-empty: {asset.name}")
print("Static checks passed. Godot import/runtime and multiplayer tests remain required.")

for rel in [
    "scripts/systems/account_service.gd",
    "scripts/systems/phone_service.gd",
    "scripts/systems/vehicle_registry.gd",
    "scripts/systems/court_service.gd",
    "scripts/systems/admin_service.gd",
    "scripts/systems/chat_service.gd",
]:
    require((ROOT / rel).is_file(), f"V09 service exists: {rel}")
for autoload in ["AccountService", "PhoneService", "VehicleRegistry", "CourtService", "AdminService", "ChatService"]:
    require(f'{autoload}="*res://scripts/systems/' in project, f"{autoload} autoload configured")
vehicles = json.loads((ROOT / "data/vehicles_catalog.json").read_text(encoding="utf-8"))
require(len(vehicles.get("classes", [])) >= 15, "vehicle catalogue has 15+ classes")
print("V09 static checks passed. This still does not prove Godot parser/runtime correctness.")

require((ROOT / "scripts/systems/network_session.gd").is_file(), "ENet session scaffold exists")
require('NetworkSession="*res://scripts/systems/network_session.gd"' in project, "NetworkSession autoload configured")

require((ROOT / "scripts/systems/api_client.gd").is_file(), "Godot REST API client exists")
require('ApiClient="*res://scripts/systems/api_client.gd"' in project, "ApiClient autoload configured")
require((ROOT / "backend/app/main.py").is_file(), "backend API source exists")
require((ROOT / "backend/docker-compose.yml").is_file(), "PostgreSQL deployment compose exists")
for rel in ["backend/app/main.py", "backend/sql/schema_postgresql.sql", "backend/tests/smoke_test.py", "docs/IMPLEMENTATION_STATUS_V11_AR.md"]:
    require((ROOT / rel).is_file(), f"V11 file exists: {rel}")
backend_source = (ROOT / "backend/app/main.py").read_text(encoding="utf-8")
for route in ["/ws/world/{room}", "/jobs/complete", "/factions/apply", "/vehicles/buy", "/properties/buy", "/chat/messages", "/admin/tickets", "/support/tickets"]:
    require(route in backend_source, f"V11 backend route exists: {route}")
print("V11 static integrity checks passed; Godot runtime still requires device verification.")

# V12 server feature routes and content catalog checks
v12_routes = ["/friends/request", "/dispatch/calls", "/court/cases", "/auction/listings", "/business/collect", "/factions/salary", "/properties/{property_id}/access", "/character/appearance", "/vehicles/{vehicle_id}/service", "/inventory/use"]
for route in v12_routes:
    require(route in backend_source, f"V12 backend route exists: {route}")
roleplay = json.loads((ROOT / "data/roleplay_catalog_v12.json").read_text(encoding="utf-8"))
require(len(roleplay["world_regions"]) >= 10, "V12 world region content catalog exists")
require(any(f["id"] == "republican_guard" for f in roleplay["factions"]), "V12 Republican Guard ranks catalogued")
require(any(f["id"] == "swat" and f["parent"] == "police" for f in roleplay["factions"]), "V12 SWAT remains a Police unit")
require("civil_protection" not in [f["id"] for f in roleplay["factions"]], "V12 does not add Civil Protection")
require((ROOT / "docs/IMPLEMENTATION_STATUS_V12_AR.md").is_file(), "V12 implementation status document exists")
print("V12 static integrity checks passed; Godot runtime still requires device verification.")

require((ROOT / "backend/migrations/V12_SQLITE_FROM_V11.sql").is_file(), "V12 SQLite migration for existing V11 database exists")

# V13 backend/API bridge additions
for route in ["/licenses/request", "/admin/licenses", "/player-reports", "/admin/player-reports", "/gangs/territories", "/rewards/daily"]:
    require(route in backend_source, f"V13 backend route exists: {route}")
api_client = (ROOT / "scripts/systems/api_client.gd").read_text(encoding="utf-8")
for method in ["request_driving_license", "submit_player_report", "fetch_gang_territories", "claim_daily_reward", "review_license_request"]:
    require(f"func {method}" in api_client, f"Godot API bridge method exists: {method}")
for rel in ["backend/migrations/V13_SQLITE_FROM_V12.sql", "backend/migrations/V13_POSTGRES_FROM_V12.sql", "docs/IMPLEMENTATION_STATUS_V13_AR.md"]:
    require((ROOT / rel).is_file(), f"V13 delivery file exists: {rel}")
print("V13 static integrity checks passed; Godot runtime and Android export still require device testing.")

# V15: phone inbox, crafting, achievements and player-to-player item market.
v15_routes = [
    '/phone/messages', '/phone/messages/{message_id}/read',
    '/crafting/recipes', '/crafting/craft',
    '/progression/achievements', '/progression/achievements/{achievement_key}/claim',
    '/market/trades', '/market/trades/{listing_id}/buy', '/market/trades/{listing_id}/cancel',
    '/admin/players', '/admin/players/{target_account_id}', '/admin/players/teleport',
]
backend_source = (ROOT / 'backend/app/main.py').read_text(encoding='utf-8')
for route in v15_routes:
    assert route in backend_source, f'Missing V15 route: {route}'
    print(f'PASS: V15 backend route exists: {route}')
api_source = (ROOT / 'scripts/systems/api_client.gd').read_text(encoding='utf-8')
for method in ['send_phone_message', 'fetch_phone_messages', 'mark_phone_message_read', 'craft_item', 'fetch_achievements', 'claim_achievement', 'create_player_trade', 'buy_player_trade', 'cancel_player_trade', 'fetch_admin_players', 'fetch_admin_player_detail', 'admin_teleport_player']:
    assert f'func {method}(' in api_source, f'Missing V15 Godot API bridge method: {method}'
    print(f'PASS: V15 Godot API bridge method exists: {method}')
for path in ['backend/migrations/V15_SQLITE_FROM_V14.sql','backend/migrations/V15_POSTGRES_FROM_V14.sql','backend/tests/v15_test.py','docs/IMPLEMENTATION_STATUS_V15_AR.md','docs/CHANGELOG_V15_AR.md']:
    assert (ROOT / path).is_file(), f'Missing V15 delivery file: {path}'
    print(f'PASS: V15 delivery file exists: {path}')
print('V15 static integrity checks passed; Godot runtime and Android export still require device testing.')

# V17 delivery integrity checks
root = Path(__file__).resolve().parents[1]
for rel in [
    "backend/migrations/V17_SQLITE_FROM_V16.sql",
    "backend/migrations/V17_POSTGRES_FROM_V16.sql",
    "backend/tests/v17_test.py",
    "docs/IMPLEMENTATION_STATUS_V17_AR.md",
    "docs/CHANGELOG_V17_AR.md",
]:
    assert (root / rel).is_file(), f"Missing V17 delivery file: {rel}"
api = (root / "scripts/systems/api_client.gd").read_text(encoding="utf-8")
for method in ["fetch_faction_capabilities", "authorize_faction_action", "fetch_guard_headquarters_access", "grant_guard_vehicle_permit", "fetch_admin_faction_members", "assign_admin_faction_unit", "set_admin_faction_rank"]:
    assert f"func {method}(" in api, f"Missing Godot API method: {method}"
print("PASS: V17 delivery files and Godot API methods")

# V18: procedural rig, connected districts, zone-policy endpoints and migration files.
for rel in [
    "scripts/character_visual.gd",
    "backend/migrations/V18_SQLITE_FROM_V17.sql",
    "backend/migrations/V18_POSTGRES_FROM_V17.sql",
    "backend/tests/v18_test.py",
    "docs/IMPLEMENTATION_STATUS_V18_AR.md",
    "docs/CHANGELOG_V18_AR.md",
]:
    require((ROOT / rel).is_file(), f"V18 delivery file exists: {rel}")
character_source = (ROOT / "scripts/character_visual.gd").read_text(encoding="utf-8")
require("Skeleton3D" in character_source and '"LeftUpperLeg"' in character_source and '"RightUpperArm"' in character_source, "V18 articulated Skeleton3D rig and limb bones exist")
main_source = (ROOT / "scripts/main.gd").read_text(encoding="utf-8")
require("_build_v18_connected_regions" in main_source, "V18 connected outer districts builder exists")
require('"Winter Palace"' in main_source and '"Mountain Military"' in main_source, "V18 winter and mountain interiors are addressable")
for route in ["/admin/world-zones", "/world-zones", "/world-zones/me", "/combat/authorize"]:
    require(route in backend_source, f"V18 backend route exists: {route}")
for method in ["fetch_world_zones", "fetch_my_world_zone", "request_combat_authorization"]:
    require(f"func {method}(" in api_source, f"V18 Godot API bridge method exists: {method}")
require(any(x["id"] == "winter_palace" for x in world["locations"]), "V18 winter palace location catalogued")
require(any(x["id"] == "mountain_outpost" for x in world["locations"]), "V18 mountain outpost location catalogued")
print("V18 static integrity checks passed; Godot parser/runtime and Android export remain unverified.")

# V23 official factions: API enforcement, Godot bridge, migration, acceptance test and audit documents.
v23_module = (ROOT / "backend/app/factions_v23.py").read_text(encoding="utf-8")
for route in ["/v23/factions/catalog", "/v23/police/actions", "/v23/army/missions", "/v23/guard/headquarters", "/v23/ems/treat"]:
    require(route in v23_module, f"V23 backend route exists: {route}")
for method in ["fetch_v23_faction_catalog", "perform_v23_police_action", "issue_v23_police_fine", "create_v23_army_mission", "fetch_v23_guard_headquarters", "treat_v23_ems_patient"]:
    require(f"func {method}(" in api_source, f"V23 Godot API bridge method exists: {method}")
for rel in ["backend/tests/v23_test.py", "backend/migrations/V23_SQLITE_FROM_V22.sql", "backend/migrations/V23_POSTGRES_FROM_V22.sql", "docs/CHANGELOG_V23_AR.md", "docs/AUDIT_V23_AR.md", "docs/IMPLEMENTATION_STATUS_V23_AR.md"]:
    require((ROOT / rel).is_file(), f"V23 delivery file exists: {rel}")
print("V23 static integrity checks passed; visual world interaction and Android export remain unverified.")

# V26.2 integration: real admin/social bridges and world presentation wiring.
v26_source = (ROOT / "backend/app/v26_world.py").read_text(encoding="utf-8")
for route in ["/social/gifts", "/social/groups", "/social/groups/{group_id}/leave", "/social/groups/{group_id}/members/{member_id}"]:
    require(route in v26_source, f"V26.2 backend route exists: {route}")
for method in ["gift_history", "groups", "group_detail", "leave_group", "group_member_action"]:
    require(f"func {method}" in (ROOT / "scripts/systems/v26_world_service.gd").read_text(encoding="utf-8"), f"V26.2 Godot bridge method exists: {method}")
for rel in ["scripts/systems/admin_dashboard.gd", "scripts/systems/v26_social_dashboard.gd", "assets/asset_manifest.json", "docs/AUDIT_V26.2_AR.md", "README_AR.md"]:
    require((ROOT / rel).is_file(), f"V26.2 delivery file exists: {rel}")
main_v262 = (ROOT / "scripts/main.gd").read_text(encoding="utf-8")
require("_apply_world_state" in main_v262 and "world_sun.shadow_enabled" in main_v262, "V26.2 world presentation and graphics settings are wired")
print("V26.2 static integration checks passed; device/Android/audio-server tests remain external.")

# V27.1.2 original vehicle asset pack and runtime integration.
vehicle_assets = json.loads((ROOT / "assets/models/vehicles/vehicle_asset_manifest.json").read_text(encoding="utf-8"))
require(vehicle_assets.get("count") == 35 and len(vehicle_assets.get("vehicles", [])) == 35, "V27.1.2 includes 35 unique vehicle GLBs")
require((ROOT / "scripts/vehicle_visual_factory.gd").is_file(), "V27.1.2 vehicle visual factory exists")
main_source = (ROOT / "scripts/main.gd").read_text(encoding="utf-8")
require("VEHICLE_VISUAL_FACTORY.apply_model(vehicle, model_id" in main_source, "Owned vehicle spawn loads model-specific GLB")
require("VEHICLE_VISUAL_FACTORY.apply_model(vehicle, faction_model_id" in main_source, "Faction vehicle dispatch loads faction-specific GLB")
require((ROOT / "tools/generate_vehicle_fleet.py").is_file(), "V27.1.2 original vehicle generator included")
print("V27.1.2 vehicle asset integration static checks passed; Godot import/runtime remains unverified in this environment.")
require('معاينة شكل المركبة المحددة في العالم' in main_source, "V27.1.2 local civilian vehicle preview control exists")
require('معاينة مركبة الفصيل المحددة' in main_source, "V27.1.2 local faction vehicle preview control exists")

# V37 open-world expansion: connected driveable regions, collision surface and zone catalog.
world_expansion_source = (ROOT / "scripts/world_expansion.gd").read_text(encoding="utf-8")
require('WORLD_EXPANSION = preload("res://scripts/world_expansion.gd")' in main_source, "V37 world expansion script is integrated into the main scene")
require('"ConnectedDriveableRoadNetwork"' in world_expansion_source and 'shape.set_faces(_road_faces)' in world_expansion_source, "V37 connected roads have a collision mesh")
require('func is_slippery(position: Vector3)' in world_expansion_source, "V37 snowy route has a slippery-surface gameplay check")
require((ROOT / "tests/test_world_expansion_runtime.gd").is_file(), "V37 Godot runtime route test exists")
v37_location_ids = {str(item.get("id")) for item in world["locations"]}
for location_id in ["downtown_skyline", "old_town", "oasis_estates", "industrial_district", "international_port", "international_airport", "desert_raceway", "military_highlands", "north_ice_palace", "north_festival_square", "gang_harbor_yard", "gang_desert_relay", "gang_north_market"]:
    require(location_id in v37_location_ids, f"V37 world location catalogued: {location_id}")
print("V37 world-expansion static checks passed; Android device/export validation remains external.")

# V48 streamed city asset audit: verify both legacy and new detailed
# landmark packs are present and hydrated, not Git-LFS pointer stubs.
import re
world_source = (ROOT / "scripts/world_expansion.gd").read_text(encoding="utf-8")
user_landmark_start = world_source.index("func _create_user_asset_landmarks")
user_landmark_end = world_source.index("func _add_user_asset", user_landmark_start)
user_landmark_source = world_source[user_landmark_start:user_landmark_end]
new_material_start = world_source.index("func _create_new_material_landmarks")
new_material_end = world_source.index("func _add_user_asset", new_material_start)
new_material_source = world_source[new_material_start:new_material_end]
legacy_city_assets = set(re.findall(r'"([^"]+\.glb)"', user_landmark_source))
new_city_assets = {
    asset + ".glb"
    for asset in re.findall(r'"asset":\s*"([^"]+)"', new_material_source)
}
require(len(legacy_city_assets) >= 5, "streamed legacy districts reference 5+ detailed landmark GLBs")
rich_quarter_source = user_landmark_source[user_landmark_source.index('"rich_quarter":'):user_landmark_source.index('"old_town":')]
require("glass-hotel-tower.glb" in rich_quarter_source and "apartment-block-01.glb" in rich_quarter_source and "apartment-block-02 (1).glb" in rich_quarter_source, "V51 rich quarter uses multiple detailed residential landmark GLBs")
require(len(new_city_assets) >= 10, "streamed new districts reference 10+ detailed landmark GLBs")
for relative in sorted(legacy_city_assets):
    asset_path = ROOT / "assets/models/user_pack" / relative
    require(asset_path.is_file(), f"legacy city landmark exists: {relative}")
    require(asset_path.stat().st_size > 100_000, f"legacy city landmark is hydrated from Git LFS: {relative}")
for relative in sorted(new_city_assets):
    # New-city bundle models live under new_city_bundle; legacy landmark/road
    # references intentionally resolve from the shared user_pack root, matching
    # WorldExpansion._add_commercial_venue().
    asset_root = "assets/models/user_pack"
    # Only the legacy restaurant-row road is outside new_city_bundle.
    if not relative.startswith("landmarks/") and not relative.startswith("roads/صف المطاعم/"):
        asset_root += "/new_city_bundle"
    asset_path = ROOT / asset_root / relative
    require(asset_path.is_file(), f"new city landmark exists: {relative}")
    require(asset_path.stat().st_size > 100_000, f"new city landmark is hydrated from Git LFS: {relative}")
print("V48 streamed city GLB integrity checks passed; scene scale, visual quality and Android GPU performance still require runtime review.")

# V49 adaptive world ambience: server clock/weather controls the existing city sound bed.
world_audio_source = (ROOT / "scripts/systems/world_audio.gd").read_text(encoding="utf-8")
require('func set_world_state(hour: float, weather: String)' in world_audio_source, "V49 ambient audio accepts authoritative world time and weather")
require('DAY_VOLUME_DB' in world_audio_source and 'NIGHT_VOLUME_DB' in world_audio_source, "V49 ambient audio differentiates day and night")
require('"storm"' in world_audio_source and 'STORM_VOLUME_DB' in world_audio_source, "V49 storm ambience is reduced independently")
require('world_audio.call("set_world_state", hour, world_weather)' in main_source, "V49 main world state drives adaptive ambience")
require('WORLD_AUDIO_SCRIPT = preload("res://scripts/systems/world_audio.gd")' in main_source, "V49 world ambience service remains integrated")
ambience_asset = ROOT / "assets/audio/world/city_ambience_loop.wav"
require(ambience_asset.is_file(), "V49 city ambience WAV asset is present")
if ambience_asset.is_file():
    ambience_bytes = ambience_asset.read_bytes()
    require(len(ambience_bytes) > 10_000, "V49 ambience audio is hydrated from Git LFS, not a pointer stub")
    require(ambience_bytes[:4] == b"RIFF" and ambience_bytes[8:12] == b"WAVE", "V49 ambience asset has a valid WAV container header")
print("V49 adaptive ambient audio static checks passed; actual speaker mix and mobile performance still require device testing.")

# V50: streamed street lamps now emit warm light only after the authoritative
# day/night state switches the city to night mode.
world_lighting_source = (ROOT / "scripts/world_expansion.gd").read_text(encoding="utf-8")
require('func set_night_lighting(enabled: bool)' in world_lighting_source, "V50 streamed world exposes day/night lamp control")
require('OmniLight3D.new()' in world_lighting_source and 'glow.omni_range = 13.0' in world_lighting_source, "V50 street lamps use short-range real light sources")
require('glow.shadow_enabled = false' in world_lighting_source, "V50 mobile street lights avoid per-lamp shadow cost")
require('bulb_material.emission_enabled = true' in world_lighting_source and 'bulb_material.emission_energy_multiplier = 2.0' in world_lighting_source, "V50 street lamps have a warm emissive visible bulb")
require('glow.visible = _night_lighting_enabled' in world_lighting_source, "V50 newly streamed street lights inherit current night state")
require('world_expansion.call("set_night_lighting", on)' in main_source, "V50 authoritative day/night state controls streamed street lights")
print("V50 mobile street-light integration static checks passed; night exposure and frame rate still require device review.")

# CI must not invoke Blender for source-only .blend files. All runtime scenes use
# imported GLB equivalents; Godot's documented project setting disables .blend import.
project_config = (ROOT / "project.godot").read_text(encoding="utf-8")
require("import/blender/enabled=false" in project_config, "CI disables optional Blender source import without removing source files")


# V51: activate the existing CC0 coastal foliage pack instead of primitive tree crowns.
world_v51 = (ROOT / "scripts/world_expansion.gd").read_text(encoding="utf-8")
costa_catalog = json.loads((ROOT / "assets/models/user_pack/costa_vista_cc0/ASSET_CATALOG.json").read_text(encoding="utf-8"))
costa_license = (ROOT / "assets/models/user_pack/costa_vista_cc0/LICENSE.txt").read_text(encoding="utf-8")
require('models/nature/palm_tall.glb' in world_v51, "V51 detailed CC0 palm model is wired into streamed city trees")
require('models/nature/plant_agave.glb' in world_v51, "V51 CC0 agave models are wired into desert and mountain landscaping")
require('func _add_costa_vista_prop(' in world_v51 and 'bounds.size.y' in world_v51, "V51 imported foliage is fitted using measured model bounds")
require('roughness_texture = load(roughness_path)' in world_v51, "V51 ground PBR materials use the available roughness maps")
require('anchor.set_meta("asset_license", "CC0 1.0")' in world_v51, "V51 runtime foliage carries explicit CC0 provenance metadata")
require(costa_catalog.get("license") == "CC0 1.0 Universal" and "Creative Commons Zero" in costa_license, "V51 foliage pack has an explicit CC0 license")
for foliage in ["models/nature/palm_tall.glb", "models/nature/plant_agave.glb"]:
    foliage_path = ROOT / "assets/models/user_pack/costa_vista_cc0" / foliage
    require(foliage_path.is_file() and foliage_path.stat().st_size > 100_000, f"V51 CC0 foliage is hydrated: {foliage}")
print("V51 licensed foliage and PBR integration checks passed; imported appearance and Android frame time still require runtime review.")

# V51: prevent regression to primitive cylinder/sphere city trees.
tree_fn_start = world_v51.index("func _add_tree(")
tree_fn_end = world_v51.index("func _create_costa_vista_foliage(", tree_fn_start)
tree_fn = world_v51[tree_fn_start:tree_fn_end]
require('_add_costa_vista_prop("models/nature/palm_tall.glb"' in tree_fn, "V51 city tree placements instantiate the CC0 palm GLB")
require('_tree_crowns.append' not in tree_fn and '_tree_trunks.append' not in tree_fn, "V51 primitive spherical tree placeholders are no longer generated")
require('anchor.add_to_group("world_costa_vista_foliage")' in world_v51, "V51 foliage instances expose a runtime verification group")


# V53: the licensed civilian crowd pack must contain real hydrated GLBs,
# provenance, and the three embedded movement clips used by the live NPC visual.
crowd_root = ROOT / "assets/models/user_pack/vinish_casual_people"
crowd_manifest = json.loads((crowd_root / "manifest.json").read_text(encoding="utf-8"))
crowd_license = (crowd_root / "LICENSE.txt").read_text(encoding="utf-8")
crowd_visual_source = (ROOT / "scripts/crowd_npc_visual.gd").read_text(encoding="utf-8")
require(crowd_manifest.get("count") == 12 and len(crowd_manifest.get("models", [])) == 12, "V53 includes 12 licensed civilian NPC models")
require(crowd_manifest.get("license") == "CC BY 4.0" and "vinish.dev" in crowd_license, "V53 civilian NPC attribution and CC BY 4.0 notice are present")
require(crowd_manifest.get("embedded_animations") == ["Idle", "Walk", "Run"], "V53 civilian NPC pack documents its embedded movement clips")
require("CROWD_NPC_VISUAL_SCRIPT" in main_source and "set_script(CROWD_NPC_VISUAL_SCRIPT)" in main_source, "V53 pedestrian population uses the imported civilian NPC visual controller")
require("AnimationPlayer" in crowd_visual_source and "set_motion" in crowd_visual_source, "V53 civilian NPC visual controller drives embedded animations")
for record in crowd_manifest.get("models", []):
    model_path = crowd_root / str(record.get("file", ""))
    require(model_path.is_file(), f"V53 civilian model exists: {record.get('id')}")
    if model_path.is_file():
        model_bytes = model_path.read_bytes()
        require(len(model_bytes) > 100_000 and model_bytes[:4] == b"glTF", f"V53 civilian model is a hydrated GLB: {record.get('id')}")
        model_lower = model_bytes.lower()
        require(all(clip in model_lower for clip in (b"idle", b"walk", b"run")), f"V53 civilian model contains Idle/Walk/Run clips: {record.get('id')}")
print("V53 civilian NPC asset, attribution, hydration and integration checks passed; visual quality and Android frame time still require device review.")


# V53: interior furniture is a real hydrated licensed GLB pack and is used by interiors.
furniture_root = ROOT / "assets/models/user_pack/vinish_interior_furniture"
furniture_manifest = json.loads((furniture_root / "manifest.json").read_text(encoding="utf-8"))
furniture_license = (furniture_root / "LICENSE.txt").read_text(encoding="utf-8")
require(furniture_manifest.get("license") == "CC BY 4.0", "V53 interior furniture CC BY 4.0 provenance is recorded")
require("vinish.dev" in furniture_license, "V53 interior furniture attribution notice is present")
require(furniture_manifest.get("packs", {}).get("chairs", {}).get("count") == 14, "V53 includes 14 chair models")
require(furniture_manifest.get("packs", {}).get("sofas", {}).get("count") == 12, "V53 includes 12 sofa models")
require("_add_vinish_furniture" in main_source and "world_vinish_interior_furniture" in main_source, "V53 interior furniture helper is integrated into the game")
for category in ["chairs", "sofas"]:
    records = furniture_manifest.get("packs", {}).get(category, {}).get("models", [])
    for model_id in records:
        model_path = furniture_root / category / (str(model_id) + ".glb")
        require(model_path.is_file(), f"V53 furniture model exists: {category}/{model_id}")
        if model_path.is_file():
            model_bytes = model_path.read_bytes()
            require(len(model_bytes) > 100_000 and model_bytes[:4] == b"glTF", f"V53 furniture GLB is hydrated: {category}/{model_id}")
            require(b"vinish.dev" in model_bytes.lower(), f"V53 furniture attribution metadata is embedded: {category}/{model_id}")
print("V53 interior furniture asset, attribution, hydration and integration checks passed.")


# CC0 realistic humanoid body, modular garments and hair pack.
cc_root = ROOT / "assets/models/characters/charactercreator_cc0"
cc_clothing_root = ROOT / "assets/models/clothing/charactercreator_cc0"
cc_manifest = json.loads((cc_root / "import_manifest.json").read_text(encoding="utf-8"))
cc_clothing = json.loads((cc_clothing_root / "clothing.json").read_text(encoding="utf-8"))
cc_hair = json.loads((cc_root / "hair.json").read_text(encoding="utf-8"))
require(cc_manifest.get("license") == "CC0-1.0", "CharacterCreator generated outputs are explicitly CC0")
require(cc_manifest.get("asset_count") == 28 and cc_manifest.get("glb_count") == 23, "CharacterCreator import manifest contains 23 GLBs and 5 data files")
require(len(cc_clothing.get("items", [])) == 14, "CharacterCreator clothing catalog contains 14 modular garments")
require(len(cc_hair.get("styles", [])) == 8, "CharacterCreator hair catalog contains 8 styles")
body_model = cc_root / "base_body_anim.glb"
require(body_model.is_file() and body_model.stat().st_size > 8_000_000, "realistic CC0 base body with embedded animation is hydrated")
for record in cc_manifest.get("assets", []):
    rel = str(record.get("path", "")).replace("res://", "")
    payload = ROOT / rel
    require(payload.is_file(), f"CharacterCreator payload exists: {record.get('name')}")
    require(payload.stat().st_size == int(record.get("size", 0)), f"CharacterCreator payload is hydrated: {record.get('name')}")
    require(record.get("license") == "CC0-1.0", f"CharacterCreator license recorded: {record.get('name')}")
print("CharacterCreator CC0 body, clothing, hair and provenance checks passed; Godot rig compatibility is covered by a dedicated runtime test.")
