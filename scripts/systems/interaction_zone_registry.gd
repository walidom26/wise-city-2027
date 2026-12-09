extends Node
## One contextual action button shared by all nearby world interaction zones.

signal zone_activated(zone_id: StringName, action_key: StringName, payload: Dictionary)
signal zone_denied(message: String)

var _nearby: Array[Area3D] = []
var _active_zone: Area3D
var _layer: CanvasLayer
var _button: Button
var _hint: Label
var _selection_elapsed := 0.0

func _process(delta: float) -> void:
    _selection_elapsed += delta
    if _selection_elapsed < 0.12:
        return
    _selection_elapsed = 0.0
    _select_active_zone()

func _ready() -> void:
    _build_hud()
    if not PermissionManager.permission_denied.is_connected(_on_permission_denied):
        PermissionManager.permission_denied.connect(_on_permission_denied)
    if not PermissionManager.profile_changed.is_connected(_on_permission_profile_changed):
        PermissionManager.profile_changed.connect(_on_permission_profile_changed)

func _build_hud() -> void:
    _layer = CanvasLayer.new()
    _layer.layer = 35
    add_child(_layer)
    var root := Control.new()
    root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    root.mouse_filter = Control.MOUSE_FILTER_IGNORE
    _layer.add_child(root)
    _button = Button.new()
    _button.text = "تفاعل"
    _button.visible = false
    _button.custom_minimum_size = Vector2(240, 54)
    _button.anchor_left = 0.5
    _button.anchor_right = 0.5
    _button.anchor_top = 1.0
    _button.anchor_bottom = 1.0
    _button.offset_left = -120
    _button.offset_right = 120
    _button.offset_top = -116
    _button.offset_bottom = -62
    _button.pressed.connect(_activate_current)
    root.add_child(_button)
    _hint = Label.new()
    _hint.visible = false
    _hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    _hint.anchor_left = 0.5
    _hint.anchor_right = 0.5
    _hint.anchor_top = 1.0
    _hint.anchor_bottom = 1.0
    _hint.offset_left = -180
    _hint.offset_right = 180
    _hint.offset_top = -148
    _hint.offset_bottom = -120
    root.add_child(_hint)

func zone_entered(zone: Area3D) -> void:
    if not is_instance_valid(zone):
        return
    if not _nearby.has(zone):
        _nearby.append(zone)
    _select_active_zone()

func zone_exited(zone: Area3D) -> void:
    _nearby.erase(zone)
    if _active_zone == zone:
        _active_zone = null
    _select_active_zone()

func unregister_zone(zone: Area3D) -> void:
    zone_exited(zone)


func _select_active_zone() -> void:
    var player_node := get_tree().get_first_node_in_group("local_player") as Node3D
    var best_zone: Area3D = null
    var best_distance := INF
    for index in range(_nearby.size() - 1, -1, -1):
        var candidate := _nearby[index]
        if not is_instance_valid(candidate) or candidate.is_queued_for_deletion():
            _nearby.remove_at(index)
            continue
        var distance := candidate.global_position.distance_squared_to(player_node.global_position) if is_instance_valid(player_node) else 0.0
        if distance < best_distance:
            best_distance = distance
            best_zone = candidate
    if _active_zone != best_zone:
        _active_zone = best_zone
        _refresh_hud()

func activate_zone(zone: Area3D) -> void:
    if not is_instance_valid(zone):
        return
    var required := str(zone.get("required_faction"))
    var min_rank := int(zone.get("minimum_rank"))
    var key := str(zone.get("permission_key"))
    if not PermissionManager.can_access_zone(required, min_rank, key):
        PermissionManager.notify_denied(required, min_rank, key)
        return
    var payload: Dictionary = zone.get("activation_payload")
    zone_activated.emit(StringName(str(zone.get("zone_id"))), StringName(str(zone.get("action_key"))), payload.duplicate(true))

func show_denied(message: String) -> void:
    zone_denied.emit(message)
    if is_instance_valid(_hint):
        _hint.text = message
        _hint.visible = true

func _activate_current() -> void:
    if is_instance_valid(_active_zone):
        activate_zone(_active_zone)

func _refresh_hud() -> void:
    if not is_instance_valid(_button):
        return
    if not is_instance_valid(_active_zone):
        _button.visible = false
        _hint.visible = false
        return
    var title := str(_active_zone.get("zone_title"))
    var faction := str(_active_zone.get("required_faction"))
    var rank := int(_active_zone.get("minimum_rank"))
    var key := str(_active_zone.get("permission_key"))
    var allowed := PermissionManager.can_access_zone(faction, rank, key)
    _button.text = ("تفاعل • " if allowed else "غير مصرح • ") + title
    _button.disabled = not allowed
    _button.visible = true
    _hint.text = "اقترب واضغط للتفاعل" if allowed else PermissionManager.explain_denial(faction, rank, key)
    _hint.visible = true


func _on_permission_profile_changed(_profile: PlayerData) -> void:
    _refresh_hud()

func _on_permission_denied(message: String) -> void:
    show_denied(message)
