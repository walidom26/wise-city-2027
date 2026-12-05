extends Node3D
## Isolated visual/import gallery for the 20 low-polycount Poly Haven assets.
## This scene is intentionally NOT the live city. It allows import review without
## adding unverified models to gameplay or changing existing district generation.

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

const COLUMNS := 5
const SPACING := 6.0
const MODEL_SCALE := 0.7


func _ready() -> void:
	_build_environment()
	_build_floor()
	_build_camera()
	_build_gallery()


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
	key.light_energy = 1.25
	key.shadow_enabled = true
	add_child(key)

	var fill := DirectionalLight3D.new()
	fill.name = "GalleryFillLight"
	fill.rotation_degrees = Vector3(-25.0, 145.0, 0.0)
	fill.light_energy = 0.45
	fill.shadow_enabled = false
	add_child(fill)


func _build_floor() -> void:
	var floor := MeshInstance3D.new()
	floor.name = "GalleryFloor"
	var plane := PlaneMesh.new()
	plane.size = Vector2(36.0, 30.0)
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
	camera.position = Vector3(20.0, 24.0, 32.0)
	camera.fov = 58.0
	camera.look_at(Vector3.ZERO, Vector3.UP)
	camera.current = true
	add_child(camera)


func _build_gallery() -> void:
	var loaded := 0
	var missing := 0
	for i in range(ASSETS.size()):
		var item: Dictionary = ASSETS[i]
		var path: String = item["path"]
		if not ResourceLoader.exists(path):
			push_warning("[PolyHavenGallery] missing: " + path)
			missing += 1
			continue
		var packed := load(path) as PackedScene
		if packed == null:
			push_warning("[PolyHavenGallery] failed to load PackedScene: " + path)
			missing += 1
			continue

		var col := i % COLUMNS
		var row := int(i / COLUMNS)
		var x := (float(col) - 2.0) * SPACING
		var z := (float(row) - 2.0) * SPACING + 3.0
		var holder := Node3D.new()
		holder.name = "Asset_" + String(item["id"])
		holder.position = Vector3(x, 0.0, z)
		holder.scale = Vector3.ONE * MODEL_SCALE
		add_child(holder)

		var instance := packed.instantiate()
		instance.name = "Model"
		holder.add_child(instance)

		var label := Label3D.new()
		label.name = "AssetName"
		label.text = String(item["id"])
		label.font_size = 32
		label.pixel_size = 0.004
		label.position = Vector3(0.0, 2.2, 0.0)
		label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		label.no_depth_test = true
		holder.add_child(label)
		loaded += 1

	print("[PolyHavenGallery] loaded=", loaded, " missing_or_failed=", missing,
		" catalog_candidates=", ASSETS.size())
