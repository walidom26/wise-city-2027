extends Node3D
## Runtime loader for the generated WISE CITY RP floor packages.
## Loads one floor at a time, creates collision only for architectural surfaces,
## and exposes floor/elevator and exit controls for touch devices.

signal floor_changed(building_id: String, floor: int)
signal exit_requested

var _registry: Node
var _building_id := ""
var _current_floor := 0
var _available_floors: Array[int] = []
var _player: CharacterBody3D
var _access_context: Dictionary = {}
var _world_offset := Vector3.ZERO
var _floor_container: Node3D
var _ui_layer: CanvasLayer
var _floor_label: Label
var _status_label: Label

func open_building(building_id: String, first_floor: int, world_offset: Vector3, player: CharacterBody3D, access_context: Dictionary) -> Dictionary:
    _registry = get_node_or_null("/root/InteriorPropertyRegistry")
    if _registry == null:
        return {"ok": false, "reason": "registry_missing"}
    _building_id = building_id
    _player = player
    _access_context = access_context.duplicate(true)
    _world_offset = world_offset
    _available_floors = _registry.get_available_floors(_building_id)
    if _available_floors.is_empty():
        return {"ok": false, "reason": "no_floor_assets"}
    _floor_container = Node3D.new()
    _floor_container.name = "ImportedInteriorFloor"
    _floor_container.position = _world_offset
    add_child(_floor_container)
    _build_controls()
    var result := change_floor(first_floor)
    if not bool(result.get("ok", false)):
        _floor_container.queue_free()
        _floor_container = null
        if is_instance_valid(_ui_layer):
            _ui_layer.queue_free()
            _ui_layer = null
        return result
    return {"ok": true, "building_id": _building_id, "floor": _current_floor, "floors": _available_floors}

func change_floor(floor: int) -> Dictionary:
    if _registry == null or _floor_container == null:
        return {"ok": false, "reason": "runtime_not_open"}
    if floor not in _available_floors:
        return {"ok": false, "reason": "floor_not_in_manifest"}
    var result: Dictionary = _registry.request_floor_access(_building_id, floor, _access_context)
    if not bool(result.get("ok", false)):
        _set_runtime_status("لا تملك صلاحية هذا الطابق أو أن ملفه غير متاح.")
        return result
    var packed: PackedScene = result.get("scene") as PackedScene
    if packed == null:
        _set_runtime_status("تعذر تحميل مشهد هذا الطابق.")
        return {"ok": false, "reason": "invalid_packed_scene"}
    for child in _floor_container.get_children():
        child.queue_free()
    var instance := packed.instantiate() as Node3D
    if instance == null:
        return {"ok": false, "reason": "scene_root_not_node3d"}
    instance.name = "Floor_%02d" % floor
    _floor_container.add_child(instance)
    _add_architecture_collisions(instance)
    _current_floor = floor
    if is_instance_valid(_player):
        _player.global_position = _world_offset + Vector3(0.0, 0.38, 0.0)
        _player.velocity = Vector3.ZERO
    if is_instance_valid(_floor_label):
        _floor_label.text = "الطابق %d من %d" % [floor, _available_floors.size()]
    _set_runtime_status("تم تحميل الطابق %d بنجاح." % floor)
    floor_changed.emit(_building_id, floor)
    return {"ok": true, "building_id": _building_id, "floor": floor}

func close_runtime() -> void:
    if is_instance_valid(_ui_layer):
        _ui_layer.queue_free()
        _ui_layer = null
    if is_instance_valid(_floor_container):
        _floor_container.queue_free()
        _floor_container = null

func _add_architecture_collisions(root: Node3D) -> void:
    var meshes: Array[MeshInstance3D] = []
    _collect_architecture_meshes(root, meshes)
    var root_inverse := root.global_transform.affine_inverse()
    for mesh_instance in meshes:
        if mesh_instance.mesh == null:
            continue
        var mesh_name := str(mesh_instance.name).to_lower()
        var is_architecture := mesh_name.contains("floor") or mesh_name.contains("wall") or mesh_name.contains("partition") or mesh_name.contains("stage deck")
        var is_furniture := mesh_name.contains("desk") or mesh_name.contains("cabinet") or mesh_name.contains("bed") or mesh_name.contains("sofa") or mesh_name.contains("reception") or mesh_name.contains("table") or mesh_name.contains("locker") or mesh_name.contains("counter") or mesh_name.contains("shelf") or mesh_name.contains("chair") or mesh_name.contains("trolley")
        if not is_architecture and not is_furniture:
            continue
        var shape: Shape3D = mesh_instance.mesh.create_trimesh_shape() if is_architecture else mesh_instance.mesh.create_convex_shape()
        if shape == null:
            continue
        var body := StaticBody3D.new()
        body.name = "ArchitectureCollision_" + mesh_instance.name
        body.collision_layer = 1
        body.collision_mask = 1
        body.transform = root_inverse * mesh_instance.global_transform
        var collision := CollisionShape3D.new()
        collision.shape = shape
        body.add_child(collision)
        root.add_child(body)

func _collect_architecture_meshes(node: Node, output: Array[MeshInstance3D]) -> void:
    for child in node.get_children():
        if child is MeshInstance3D:
            var mesh_name := str(child.name).to_lower()
            if mesh_name.contains("floor") or mesh_name.contains("wall") or mesh_name.contains("partition") or mesh_name.contains("stage deck") or mesh_name.contains("desk") or mesh_name.contains("cabinet") or mesh_name.contains("bed") or mesh_name.contains("sofa") or mesh_name.contains("reception") or mesh_name.contains("table") or mesh_name.contains("locker") or mesh_name.contains("counter") or mesh_name.contains("shelf") or mesh_name.contains("chair") or mesh_name.contains("trolley"):
                output.append(child)
        _collect_architecture_meshes(child, output)

func _build_controls() -> void:
    _ui_layer = CanvasLayer.new()
    _ui_layer.name = "InteriorFloorControls"
    _ui_layer.layer = 30
    add_child(_ui_layer)
    var panel := PanelContainer.new()
    panel.name = "FloorControlPanel"
    panel.anchor_left = 1.0
    panel.anchor_right = 1.0
    panel.anchor_top = 0.0
    panel.anchor_bottom = 0.0
    panel.offset_left = -236.0
    panel.offset_right = -12.0
    panel.offset_top = 92.0
    panel.offset_bottom = 370.0
    _ui_layer.add_child(panel)
    var column := VBoxContainer.new()
    column.add_theme_constant_override("separation", 7)
    panel.add_child(column)
    var title := Label.new()
    title.text = "إدارة المبنى"
    title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    column.add_child(title)
    _floor_label = Label.new()
    _floor_label.text = "جارٍ تحميل الطابق..."
    _floor_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    column.add_child(_floor_label)
    for floor in _available_floors:
        var floor_button := Button.new()
        floor_button.text = "الطابق %d" % floor
        floor_button.custom_minimum_size = Vector2(0, 42)
        var selected_floor := floor
        floor_button.pressed.connect(func(): change_floor(selected_floor))
        column.add_child(floor_button)
    _status_label = Label.new()
    _status_label.text = ""
    _status_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    column.add_child(_status_label)
    var exit_button := Button.new()
    exit_button.text = "الخروج إلى المدينة"
    exit_button.custom_minimum_size = Vector2(0, 46)
    exit_button.pressed.connect(func(): exit_requested.emit())
    column.add_child(exit_button)

func _set_runtime_status(message: String) -> void:
    if is_instance_valid(_status_label):
        _status_label.text = message
