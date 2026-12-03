extends SceneTree
## Runtime gate for the 24 unique CC0 buildings streamed into all eight city sectors.

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var world := Node3D.new()
	world.name = "WorldExpansionAssetTest"
	world.set_script(load("res://scripts/world_expansion.gd"))
	root.add_child(world)
	world.call("build_world")
	world.call("debug_load_all_sectors")
	await process_frame
	await physics_frame

	var civic := get_nodes_in_group("city_cc0_landmarks")
	if civic.size() != 13:
		_fail("expected 13 civic/transport CC0 landmarks, found %d" % civic.size())
		return
	var civic_sources := {}
	for node in civic:
		var source := str(node.get_meta("asset_source", ""))
		if not source.begins_with("res://assets/models/external/cc0_buildings/"):
			_fail("civic landmark is not sourced from the CC0 building pack: " + source)
			return
		if node.get_child_count() == 0:
			_fail("civic landmark has no fitted visual child: " + source)
			return
		civic_sources[source] = true
	if civic_sources.size() != 13:
		_fail("civic landmarks reuse a building model; unique=%d" % civic_sources.size())
		return

	var venues := get_nodes_in_group("city_commercial_venues")
	var venue_sources := {}
	for node in venues:
		var source := str(node.get_meta("venue_asset", ""))
		if source.begins_with("res://assets/models/external/cc0_buildings/"):
			venue_sources[source] = true
	if venue_sources.size() != 11:
		_fail("expected 11 distinct CC0 commercial buildings, found %d" % venue_sources.size())
		return

	print("[CC0CityBuildingsRuntimeTest] PASS: 13 civic + 11 commercial unique CC0 buildings")
	quit(0)

func _fail(message: String) -> void:
	push_error("[CC0CityBuildingsRuntimeTest] FAIL: " + message)
	quit(1)
