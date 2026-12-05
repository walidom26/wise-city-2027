extends Node3D
## Low-memory Poly Haven review scene.
## Only ONE model is instantiated at a time; this scene is not the live city.

const ASSETS: Array[Dictionary] = [
	{"id":"outdoor_table_chair_set_01","path":"res://assets/models/external/polyhaven/outdoor_table_chair_set_01/outdoor_table_chair_set_01_2k.gltf"},
	{"id":"rollershutter_window_03","path":"res://assets/models/external/polyhaven/rollershutter_window_03/rollershutter_window_03_2k.gltf"},
	{"id":"painted_wooden_sofa","path":"res://assets/models/external/polyhaven/painted_wooden_sofa/painted_wooden_sofa_2k.gltf"},
	{"id":"security_light","path":"res://assets/models/external/polyhaven/security_light/security_light_2k.gltf"},
	{"id":"WoodenTable_03","path":"res://assets/models/external/polyhaven/WoodenTable_03/WoodenTable_03_2k.gltf"},
	{"id":"metal_office_desk","path":"res://assets/models/external/polyhaven/metal_office_desk/metal_office_desk_2k.gltf"},
	{"id":"industrial_wall_lamp","path":"res://assets/models/external/polyhaven/industrial_wall_lamp/industrial_wall_lamp_2k.gltf"},
	{"id":"rollershutter_window_01","path":"res://assets/models/external/polyhaven/rollershutter_window_01/rollershutter_window_01_2k.gltf"},
	{"id":"folding_wooden_stool","path":"res://assets/models/external/polyhaven/folding_wooden_stool/folding_wooden_stool_2k.gltf"},
	{"id":"rollershutter_window_02","path":"res://assets/models/external/polyhaven/rollershutter_window_02/rollershutter_window_02_2k.gltf"},
	{"id":"rollershutter_door","path":"res://assets/models/external/polyhaven/rollershutter_door/rollershutter_door_2k.gltf"},
	{"id":"plastic_crate_02","path":"res://assets/models/external/polyhaven/plastic_crate_02/plastic_crate_02_2k.gltf"},
	{"id":"utility_box_01","path":"res://assets/models/external/polyhaven/utility_box_01/utility_box_01_2k.gltf"},
	{"id":"korean_fire_extinguisher_01","path":"res://assets/models/external/polyhaven/korean_fire_extinguisher_01/korean_fire_extinguisher_01_2k.gltf"},
	{"id":"industrial_pipe_lamp","path":"res://assets/models/external/polyhaven/industrial_pipe_lamp/industrial_pipe_lamp_2k.gltf"},
	{"id":"vintage_day_bed","path":"res://assets/models/external/polyhaven/vintage_day_bed/vintage_day_bed_2k.gltf"},
	{"id":"hanging_industrial_lamp","path":"res://assets/models/external/polyhaven/hanging_industrial_lamp/hanging_industrial_lamp_2k.gltf"},
	{"id":"bench_vice_01","path":"res://assets/models/external/polyhaven/bench_vice_01/bench_vice_01_2k.gltf"},
	{"id":"sofa_03","path":"res://assets/models/external/polyhaven/sofa_03/sofa_03_2k.gltf"},
	{"id":"fire_alarm","path":"res://assets/models/external/polyhaven/fire_alarm/fire_alarm_2k.gltf"},
	{"id":"water_manhole_cover","path":"res://assets/models/external/polyhaven/water_manhole_cover/water_manhole_cover_2k.gltf"}
]

var _index := 0
var _holder: Node3D
var _status: Label


func _ready() -> void:
	_build_environment()
	_build_floor()
	_build_camera()
	_build_controls()
	_show_asset(0)


func _build_environment() -> void:
	var world := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.055, 0.075, 0.10)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.72, 0.78, 0.88)
	env.ambient_light_energy = 0.8
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	world.environment = env
	add_child(world)

	var key := DirectionalLight3D.new()
	key.name = "GalleryKeyLight"
	key.rotation_degrees = Vector3(-48.0, -28.0, 0.0)
	key.light_energy = 1.0
	key.shadow_enabled = false
	add_child(key)


func _build_floor() -> void:
	var floor := MeshInstance3D.new()
	floor.name = "GalleryFloor"
	var plane := PlaneMesh.new()
	plane.size = Vector2(16.0, 16.0)
	floor.mesh = plane
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.16, 0.19, 0.22)
	mat.roughness = 0.82
	floor.material_override = mat
	floor.position = Vector3(0.0, -0.08, 0.0)
	add_child(floor)


func _build_camera() -> void:
	var camera := Camera3D.new()
	camera.name = "GalleryCamera"
	camera.position = Vector3(5.5, 5.0, 7.0)
	camera.fov = 55.0
	camera.look_at(Vector3.ZERO, Vector3.UP)
	camera.current = true
	add_child(camera)


func _build_controls() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var panel := PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	panel.offset_top = -86.0
	panel.offset_bottom = -12.0
	panel.offset_left = 12.0
	panel.offset_right = -12.0
	layer.add_child(panel)

	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	panel.add_child(row)

	var previous := Button.new()
	previous.text = "السابق"
	previous.custom_minimum_size = Vector2(105, 52)
	previous.pressed.connect(_previous_asset)
	row.add_child(previous)

	_status = Label.new()
	_status.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_status.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	row.add_child(_status)

	var next := Button.new()
	next.text = "التالي"
	next.custom_minimum_size = Vector2(105, 52)
	next.pressed.connect(_next_asset)
	row.add_child(next)


func _previous_asset() -> void:
	_show_asset(_index - 1)


func _next_asset() -> void:
	_show_asset(_index + 1)


func _show_asset(requested_index: int) -> void:
	_index = posmod(requested_index, ASSETS.size())
	if is_instance_valid(_holder):
		_holder.queue_free()
		_holder = null

	var item: Dictionary = ASSETS[_index]
	var path: String = item["path"]
	_status.text = "%d / %d\n%s\nجارٍ التحميل..." % [_index + 1, ASSETS.size(), item["id"]]
	if not ResourceLoader.exists(path):
		_status.text = "%d / %d\n%s\nالملف غير مستورد بعد" % [_index + 1, ASSETS.size(), item["id"]]
		push_warning("[PolyHavenGallery] resource not imported: " + path)
		return

	var packed := load(path) as PackedScene
	if packed == null:
		_status.text = "%d / %d\n%s\nفشل تحميل المشهد" % [_index + 1, ASSETS.size(), item["id"]]
		push_warning("[PolyHavenGallery] failed to load PackedScene: " + path)
		return

	_holder = Node3D.new()
	_holder.name = "CurrentAsset_" + String(item["id"])
	add_child(_holder)
	_holder.add_child(packed.instantiate())
	_status.text = "%d / %d\n%s" % [_index + 1, ASSETS.size(), item["id"]]
	print("[PolyHavenGallery] showing ", item["id"], " (", _index + 1, "/", ASSETS.size(), ")")
