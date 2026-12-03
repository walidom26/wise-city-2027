extends SceneTree
## Runtime regression test for original generated WISE CITY urban props.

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
	var props := get_nodes_in_group("world_generated_street_furniture")
	if props.size() < 5:
		_fail("expected five generated urban props in downtown, found %d" % props.size())
		return
	var seen := {}
	for node in props:
		if not is_instance_valid(node):
			_fail("generated prop instance became invalid")
			return
		var source := str(node.get_meta("asset_source", ""))
		if not source.begins_with("res://assets/models/generated/urban/"):
			_fail("generated prop has an invalid asset source: " + source)
			return
		if str(node.get_meta("asset_origin", "")) != "WISE_CITY_original_generated":
			_fail("generated prop provenance metadata is missing")
			return
		if str(node.get_meta("asset_category", "")) != "street_furniture":
			_fail("generated prop category metadata is invalid")
			return
		if not node.get_child_count() > 0:
			_fail("generated prop anchor has no visual child")
			return
		seen[node.name] = true
	print("[GeneratedUrbanFurnitureTest] PASS: %d original generated props loaded (%d unique)" % [props.size(), seen.size()])
	quit(0)

func _fail(message: String) -> void:
	push_error("[GeneratedUrbanFurnitureTest] FAIL: " + message)
	quit(1)
