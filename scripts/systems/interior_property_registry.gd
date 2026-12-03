extends Node
## Loads generated interior floor packages and applies building access rules.
## GLB packages are imported by Godot as PackedScene resources.

signal interior_access_granted(player_id: String, building_id: String, floor: int)
signal interior_access_denied(player_id: String, building_id: String, reason: String)

const MANIFEST_PATH := "res://assets/models/interiors/property_interiors_01/interior_manifest.json"
const PUBLIC_BUILDINGS := ["theatre", "bar", "dealership", "trading"]
const FACTION_BUILDINGS := {
    "police": "police",
    "army": "army",
    "guard": "republican_guard",
    "hospital": "medical"
}
const FACTION_FLOOR_RANKS := {\n    "police": {1: 0, 2: 2, 3: 4},\n    "army": {1: 0, 2: 2, 3: 4},\n    "guard": {1: 0, 2: 3, 3: 5},\n    "hospital": {1: 0, 2: 2, 3: 4}\n}\nconst PROPERTY_BUILDINGS := [
    "starter_apartment", "luxury_apartment", "penthouse",
    "luxury_villa", "estate_mansion"
]

var _floor_paths: Dictionary = {}
var _manifest_loaded := false

func _ready() -> void:
    load_manifest()

func load_manifest() -> bool:
    _floor_paths.clear()
    if not FileAccess.file_exists(MANIFEST_PATH):
        _manifest_loaded = false
        return false
    var file := FileAccess.open(MANIFEST_PATH, FileAccess.READ)
    if file == null:
        _manifest_loaded = false
        return false
    var parsed: Variant = JSON.parse_string(file.get_as_text())
    if not parsed is Dictionary or not parsed.get("assets", []) is Array:
        _manifest_loaded = false
        return false
    for entry in parsed["assets"]:
        if not entry is Dictionary:
            continue
        var building_id := str(entry.get("building", ""))
        var floor := int(entry.get("floor", 0))
        var path := str(entry.get("path", ""))
        if building_id.is_empty() or floor < 1 or not path.begins_with("res://"):
            continue
        if not _floor_paths.has(building_id):
            _floor_paths[building_id] = {}
        _floor_paths[building_id][floor] = path
    _manifest_loaded = not _floor_paths.is_empty()
    return _manifest_loaded

func get_floor_scene(building_id: String, floor: int) -> PackedScene:
    if not _manifest_loaded and not load_manifest():
        return null
    var floors: Dictionary = _floor_paths.get(building_id, {})
    var path := str(floors.get(floor, ""))
    if path.is_empty() or not ResourceLoader.exists(path):
        return null
    return load(path) as PackedScene

func can_access(building_id: String, player: Dictionary, floor: int = 1) -> bool:
    if building_id in PUBLIC_BUILDINGS:
        return true
    var player_id := str(player.get("player_id", ""))
    if player_id.is_empty():
        return false
    if FACTION_BUILDINGS.has(building_id):
        if str(player.get("faction_id", "")) != FACTION_BUILDINGS[building_id]:\n            return false\n        var minimum_rank := int(FACTION_FLOOR_RANKS.get(building_id, {}).get(floor, 99))\n        return int(player.get("faction_rank", -1)) >= minimum_rank
    if building_id == "gang":
        return bool(player.get("gang_member", false)) and bool(player.get("gang_access_granted", false))
    if building_id in PROPERTY_BUILDINGS:
        var property: Dictionary = player.get("property_access", {})
        return bool(property.get(building_id, false))
    return false

func request_floor_access(building_id: String, floor: int, player: Dictionary) -> Dictionary:
    var player_id := str(player.get("player_id", ""))
    if not can_access(building_id, player, floor):
        interior_access_denied.emit(player_id, building_id, "access_denied")
        return {"ok": false, "reason": "access_denied"}
    var scene := get_floor_scene(building_id, floor)
    if scene == null:
        interior_access_denied.emit(player_id, building_id, "floor_unavailable")
        return {"ok": false, "reason": "floor_unavailable"}
    interior_access_granted.emit(player_id, building_id, floor)
    return {"ok": true, "scene": scene, "building_id": building_id, "floor": floor}

func get_available_floors(building_id: String) -> Array[int]:
    if not _manifest_loaded and not load_manifest():
        return []
    var floors: Array[int] = []
    for key in _floor_paths.get(building_id, {}).keys():
        floors.append(int(key))
    floors.sort()
    return floors
