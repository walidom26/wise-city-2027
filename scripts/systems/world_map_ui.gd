extends CanvasLayer
## Arabic-first live world map. Uses the authoritative geometry and location catalog already in the game.
signal waypoint_selected(location: Dictionary)

const WORLD_CATALOG_PATH := "res://data/world_catalog.json"
const MAP_MIN := Vector2(-700.0, -600.0)
const MAP_MAX := Vector2(720.0, 670.0)
const MAP_SPAN := MAP_MAX - MAP_MIN

class MapCanvas extends Control:
	var controller: Node
	func _draw() -> void:
		if controller == null:
			return
		var full: bool = bool(controller.get("full_map_open"))
		var bounds := Rect2(Vector2.ZERO, size)
		draw_rect(bounds, Color(0.025, 0.045, 0.060, 0.97), true)
		draw_rect(bounds, Color(0.35, 0.62, 0.66, 0.95), false, 2.0)
		for i in range(1, 10):
			var x := size.x * float(i) / 10.0
			var y := size.y * float(i) / 10.0
			draw_line(Vector2(x, 0), Vector2(x, size.y), Color(0.18, 0.28, 0.31, 0.35), 1.0)
			draw_line(Vector2(0, y), Vector2(size.x, y), Color(0.18, 0.28, 0.31, 0.35), 1.0)
		# Roads are read from the same route records used by vehicle collision.
		for route in controller.get("routes"):
			if not route.has("from") or not route.has("to"):
				continue
			var a: Vector2 = controller.call("world_to_map", route["from"], size)
			var b: Vector2 = controller.call("world_to_map", route["to"], size)
			var road_type := str(route.get("type", "local"))
			var road_color := Color(0.34, 0.42, 0.45, 0.88)
			var road_width := 1.5
			if road_type in ["highway", "bridge"]:
				road_color = Color(0.91, 0.70, 0.34, 0.96)
				road_width = 3.4 if full else 2.4
			elif road_type in ["arterial", "runway"]:
				road_color = Color(0.68, 0.76, 0.77, 0.95)
				road_width = 2.5 if full else 1.8
			elif road_type == "race":
				road_color = Color(0.90, 0.43, 0.24, 0.95)
				road_width = 2.4 if full else 1.7
			draw_line(a, b, road_color, road_width, true)
		# District labels show the actual streamed world sectors.
		if full:
			var districts := [
				["وسط المدينة", Vector3(35, 0, -22)],
				["الحي الراقي", Vector3(180, 0, 117)],
				["الحي القديم", Vector3(-202, 0, 116)],
				["الميناء والمنطقة الصناعية", Vector3(-410, 0, -74)],
				["المطار الدولي", Vector3(438, 0, -42)],
				["الصحراء وحلبة السباق", Vector3(390, 0, 285)],
				["المدينة الشمالية", Vector3(5, 0, -425)],
				["المرتفعات العسكرية", Vector3(365, 0, -425)],
				["الجامعة الدولية", Vector3(-300, 0, -280)],
				["المنتجع الساحلي", Vector3(-590, 0, 150)],
				["الضواحي الجنوبية", Vector3(80, 0, 535)],
				["المركز المالي الشرقي", Vector3(610, 0, 100)]
			]
			for district in districts:
				var district_point: Vector2 = controller.call("world_to_map", district[1], size)
				draw_string(ThemeDB.fallback_font, district_point + Vector2(4, -9), district[0],
					HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(0.73, 0.87, 0.86, 0.92))
		for location in controller.get("locations"):
			var location_point: Vector2 = controller.call("world_to_map", controller.call("location_position", location), size)
			var kind := str(location.get("type", "public"))
			var marker_color := Color(0.37, 0.80, 0.70)
			if kind in ["faction", "military"]:
				marker_color = Color(0.36, 0.64, 0.96)
			elif kind in ["service", "transport"]:
				marker_color = Color(0.95, 0.82, 0.42)
			elif kind in ["gang_territory"]:
				marker_color = Color(0.95, 0.35, 0.29)
			elif kind in ["market", "commercial"]:
				marker_color = Color(0.75, 0.57, 0.94)
			draw_circle(location_point, 5.0 if full else 3.0, Color(0.02, 0.04, 0.05, 0.9))
			draw_circle(location_point, 3.5 if full else 2.2, marker_color)
			if full:
				draw_string(ThemeDB.fallback_font, location_point + Vector2(7, 4), str(location.get("name_ar", "")),
					HORIZONTAL_ALIGNMENT_LEFT, 180, 12, Color(0.96, 0.96, 0.91))
		var current_waypoint: Dictionary = controller.get("waypoint")
		if not current_waypoint.is_empty():
			var target: Vector3 = controller.call("location_position", current_waypoint)
			var target_point: Vector2 = controller.call("world_to_map", target, size)
			var waypoint_origin: Vector2 = controller.call("world_to_map", controller.call("player_position"), size)
			draw_line(waypoint_origin, target_point, Color(0.25, 0.92, 0.76, 0.95), 2.5 if full else 1.7, true)
			draw_circle(target_point, 8.0 if full else 5.0, Color(0.15, 0.95, 0.72, 0.95))
		var player_point: Vector2 = controller.world_to_map(controller.player_position(), size)
		draw_circle(player_point, 8.0 if full else 5.0, Color(1.0, 1.0, 1.0, 0.95))
		draw_circle(player_point, 4.0 if full else 2.8, Color(0.18, 0.62, 1.0, 1.0))
		if full:
			draw_string(ThemeDB.fallback_font, Vector2(14, size.y - 16),
				"شمال ↑   •   اضغط على موقع لتحديد وجهتك", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(0.82, 0.90, 0.91))

	func _gui_input(event: InputEvent) -> void:
		if controller == null or not bool(controller.get("full_map_open")):
			return
		if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
			controller.call("select_location_at", event.position, size)
			accept_event()
		elif event is InputEventScreenTouch and event.pressed:
			controller.select_location_at(event.position, size)
			accept_event()


var world_ref: Node
var player_ref: Node3D
var routes: Array = []
var locations: Array = []
var waypoint: Dictionary = {}
var full_map_open := false
var _refresh_elapsed := 0.0
var _last_viewport_size := Vector2.ZERO
var map_canvas: MapCanvas
var dim_layer: ColorRect
var map_button: Button
var destination_label: Label


func _ready() -> void:
	layer = 30
	_load_locations()
	_build_interface()


func configure(world: Node, player: Node3D) -> void:
	world_ref = world
	player_ref = player
	if is_instance_valid(world_ref):
		var summary: Dictionary = world_ref.call("get_world_summary")
		routes = summary.get("roads", [])
	if is_instance_valid(map_canvas):
		map_canvas.queue_redraw()


func _load_locations() -> void:
	if not FileAccess.file_exists(WORLD_CATALOG_PATH):
		push_warning("World map: location catalog is missing.")
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(WORLD_CATALOG_PATH))
	if parsed is Dictionary and parsed.get("locations", []) is Array:
		locations = parsed["locations"]


func _build_interface() -> void:
	dim_layer = ColorRect.new()
	dim_layer.name = "WorldMapDim"
	dim_layer.color = Color(0.008, 0.018, 0.026, 0.94)
	dim_layer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	dim_layer.visible = false
	dim_layer.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(dim_layer)

	map_canvas = MapCanvas.new()
	map_canvas.name = "LiveWorldMap"
	map_canvas.controller = self
	map_canvas.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(map_canvas)

	map_button = Button.new()
	map_button.name = "WorldMapToggle"
	map_button.text = "الخريطة الكبيرة"
	map_button.position = Vector2(0, 0)
	map_button.size = Vector2(214, 44)
	map_button.add_theme_font_size_override("font_size", 16)
	map_button.pressed.connect(toggle_full_map)
	add_child(map_button)

	destination_label = Label.new()
	destination_label.name = "WorldMapDestination"
	destination_label.text = "الموقع الحالي"
	destination_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	destination_label.add_theme_font_size_override("font_size", 13)
	destination_label.add_theme_color_override("font_color", Color(0.88, 0.94, 0.91))
	add_child(destination_label)
	_layout_interface()




func _layout_interface() -> void:
	if not is_instance_valid(map_canvas) or not is_instance_valid(map_button):
		return
	var viewport_size := get_viewport().get_visible_rect().size
	if full_map_open:
		map_canvas.position = Vector2(24, 68)
		map_canvas.size = Vector2(maxf(300.0, viewport_size.x - 48.0), maxf(260.0, viewport_size.y - 112.0))
		map_button.position = Vector2(viewport_size.x - 238.0, 14.0)
		map_button.text = "إغلاق الخريطة  ✕"
		destination_label.position = Vector2(28, 18)
		destination_label.size = Vector2(maxf(240.0, viewport_size.x - 280.0), 36)
	else:
		map_canvas.position = Vector2(viewport_size.x - 232.0, 218.0)
		map_canvas.size = Vector2(214.0, 166.0)
		map_button.position = Vector2(viewport_size.x - 232.0, 390.0)
		map_button.text = "الخريطة الكبيرة"
		destination_label.position = Vector2(viewport_size.x - 232.0, 558.0)
		destination_label.size = Vector2(214.0, 38.0)
	dim_layer.visible = full_map_open
	map_canvas.queue_redraw()


func toggle_full_map() -> void:
	full_map_open = not full_map_open
	_layout_interface()


func player_position() -> Vector3:
	if is_instance_valid(player_ref):
		return player_ref.global_position
	return Vector3.ZERO


func world_to_map(position: Vector3, canvas_size: Vector2) -> Vector2:
	var normalized_x := clampf((position.x - MAP_MIN.x) / MAP_SPAN.x, 0.0, 1.0)
	var normalized_y := clampf((position.z - MAP_MIN.y) / MAP_SPAN.y, 0.0, 1.0)
	return Vector2(normalized_x * canvas_size.x, normalized_y * canvas_size.y)


func map_to_world(position: Vector2, canvas_size: Vector2) -> Vector3:
	var normalized := Vector2(position.x / maxf(canvas_size.x, 1.0), position.y / maxf(canvas_size.y, 1.0))
	return Vector3(MAP_MIN.x + normalized.x * MAP_SPAN.x, 0.0, MAP_MIN.y + normalized.y * MAP_SPAN.y)


func location_position(location: Dictionary) -> Vector3:
	var p: Array = location.get("position", [0.0, 0.0, 0.0])
	if p.size() < 3:
		return Vector3.ZERO
	return Vector3(float(p[0]), float(p[1]), float(p[2]))


func select_location_at(screen_point: Vector2, canvas_size: Vector2) -> void:
	var clicked := map_to_world(screen_point, canvas_size)
	var best: Dictionary = {}
	var best_distance := INF
	for location in locations:
		var p := location_position(location)
		var distance := Vector2(p.x - clicked.x, p.z - clicked.z).length()
		if distance < best_distance:
			best_distance = distance
			best = location
	if best.is_empty() or best_distance > 95.0:
		return
	waypoint = best.duplicate(true)
	waypoint_selected.emit(waypoint)
	_update_destination_text()
	map_canvas.queue_redraw()


func _update_destination_text() -> void:
	if waypoint.is_empty():
		destination_label.text = "الموقع الحالي"
		return
	var distance := player_position().distance_to(location_position(waypoint))
	var distance_text := "%.0f م" % distance if distance < 1000.0 else "%.2f كم" % (distance / 1000.0)
	destination_label.text = "الوجهة: %s  •  %s" % [str(waypoint.get("name_ar", "وجهة")), distance_text]


func _process(delta: float) -> void:
	var current_size := get_viewport().get_visible_rect().size
	if current_size != _last_viewport_size:
		_last_viewport_size = current_size
		_layout_interface()
	_refresh_elapsed += delta
	if _refresh_elapsed < 0.2:
		return
	_refresh_elapsed = 0.0
	_update_destination_text()
	if is_instance_valid(map_canvas):
		map_canvas.queue_redraw()
