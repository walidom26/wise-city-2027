extends SceneTree
## Runtime regression test for the streamed warm street lights introduced in V50.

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
	var expansion := game.get_node_or_null("WorldExpansion")
	if expansion == null:
		_fail("WorldExpansion node is missing")
		return
	var lamps := get_nodes_in_group("world_street_lamp_light")
	if lamps.is_empty():
		_fail("no streamed street lamp light sources were created")
		return
	expansion.call("set_night_lighting", true)
	await process_frame
	for lamp in lamps:
		if not is_instance_valid(lamp) or not (lamp is OmniLight3D) or not (lamp as OmniLight3D).visible:
			_fail("a streamed lamp did not switch on at night")
			return
	expansion.call("set_night_lighting", false)
	await process_frame
	for lamp in lamps:
		if not is_instance_valid(lamp) or not (lamp is OmniLight3D) or (lamp as OmniLight3D).visible:
			_fail("a streamed lamp remained on during daytime")
			return
	print("[NightLightingTest] PASS: %d streamed lamps switch on at night and off by day" % lamps.size())
	quit(0)

func _fail(message: String) -> void:
	push_error("[NightLightingTest] FAIL: " + message)
	quit(1)
