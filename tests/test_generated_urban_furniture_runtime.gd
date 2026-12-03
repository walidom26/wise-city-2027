extends SceneTree
## Runtime gate: primitive generated props must not enter the player-facing city.

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var packed := load("res://scenes/main.tscn") as PackedScene
	if packed == null:
		_fail("main scene could not be loaded")
		return
	var game := packed.instantiate()
	root.add_child(game)
	await process_frame
	await physics_frame

	var prototypes := get_nodes_in_group("world_generated_street_furniture")
	if not prototypes.is_empty():
		_fail("prototype-only procedural street props are still visible in the production world")
		return

	var props := get_nodes_in_group("world_realistic_street_furniture")
	if props.size() < 5:
		_fail("expected at least five licensed authored city-furniture GLBs, found %d" % props.size())
		return
	var unique_sources := {}
	for node in props:
		if not is_instance_valid(node):
			_fail("licensed city-furniture instance became invalid")
			return
		var source := str(node.get_meta("asset_source", ""))
		if not source.begins_with("res://assets/models/props/city_furniture/"):
			_fail("city-furniture source is not an authored licensed GLB: " + source)
			return
		if str(node.get_meta("asset_license", "")) != "CC BY 4.0":
			_fail("city-furniture attribution metadata is missing: " + source)
			return
		if str(node.get_meta("asset_origin", "")) != "vinish.dev":
			_fail("city-furniture creator attribution is missing: " + source)
			return
		if str(node.get_meta("asset_category", "")) != "street_furniture":
			_fail("city-furniture category metadata is invalid: " + source)
			return
		if node.get_child_count() == 0:
			_fail("licensed prop anchor has no visual child: " + source)
			return
		unique_sources[source] = true
	if unique_sources.size() < 4:
		_fail("the streamed city repeats too few distinct authored prop types")
		return
	print("[CityFurnitureQualityTest] PASS: %d licensed authored props (%d unique); procedural prototypes excluded" % [props.size(), unique_sources.size()])
	quit(0)

func _fail(message: String) -> void:
	push_error("[CityFurnitureQualityTest] FAIL: " + message)
	quit(1)
