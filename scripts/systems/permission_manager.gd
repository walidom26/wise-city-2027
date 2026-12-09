extends Node
## UI-side permission hints only. Every gameplay action must still be validated by the API.

signal permission_denied(message: String)
signal profile_changed(profile: PlayerData)

const PLAYER_DATA_SCRIPT = preload("res://scripts/factions/player_data.gd")
var profile: PlayerData
var debug_override_active := false

func _ready() -> void:
    profile = PLAYER_DATA_SCRIPT.new()
    if OS.is_debug_build() and ResourceLoader.exists("res://resources/dev_test_player_data.tres"):
        var test_profile := load("res://resources/dev_test_player_data.tres") as PlayerData
        if test_profile != null:
            apply_debug_profile(test_profile)

func apply_server_profile(snapshot: Dictionary) -> void:
    if debug_override_active:
        return
    if profile == null:
        profile = PLAYER_DATA_SCRIPT.new()
    profile.apply_server_snapshot(snapshot)
    profile_changed.emit(profile)

func can_access_zone(required_faction: String, minimum_rank: int = 1, permission_key: String = "") -> bool:
    if required_faction.is_empty():
        return true
    if profile == null or profile.faction_id != required_faction:
        return false
    var required := maxi(minimum_rank, FactionData.minimum_rank(permission_key))
    return profile.rank >= clampi(required, 1, FactionData.MAX_RANK)

func explain_denial(required_faction: String, minimum_rank: int, permission_key: String = "") -> String:
    var faction_label := FactionData.faction_name(required_faction)
    var needed := maxi(minimum_rank, FactionData.minimum_rank(permission_key))
    var current := profile.rank if profile != null else 1
    if profile == null or profile.faction_id != required_faction:
        return "هذه المنطقة مخصصة لفصيل %s فقط." % faction_label
    return "رتبتك الحالية %d؛ يلزمك رتبة %d على الأقل في %s." % [current, needed, faction_label]

func notify_denied(required_faction: String, minimum_rank: int, permission_key: String = "") -> void:
    permission_denied.emit(explain_denial(required_faction, minimum_rank, permission_key))

func apply_debug_profile(test_profile: PlayerData) -> bool:
    if test_profile == null or not test_profile.debug_profile_enabled:
        return false
    if not OS.is_debug_build():
        return false
    profile = test_profile.duplicate(true) as PlayerData
    debug_override_active = true
    profile_changed.emit(profile)
    return true

func set_debug_faction_rank(faction_id: String, rank: int) -> bool:
    if profile == null or not profile.debug_profile_enabled:
        return false
    profile.set_faction_rank(faction_id, rank)
    profile_changed.emit(profile)
    return true
