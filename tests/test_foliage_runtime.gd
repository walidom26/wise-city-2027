extends SceneTree
## Runtime regression test for the V51 licensed foliage replacement.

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
	var foliage := get_nodes_in_group("world_costa_vista_foliage")
	if foliage.size() < 4:
		_fail("expected at least four detailed CC0 palms in the initial city district, found %d" % foliage.size())
		return
	for node in foliage:
		if not is_instance_valid(node) or str(node.get_meta("asset_license", "")) != "CC0 1.0":
			_fail("a streamed foliage instance is missing its CC0 provenance metadata")
			return
		if str(node.get_meta("asset_category", "")) != "foliage":
			_fail("a foliage instance has an incorrect asset category")
			return
		if node.is_in_group("world_costa_vista_street_furniture"):
			_fail("foliage was incorrectly classified as street furniture")
			return
	print("[FoliageTest] PASS: %d licensed foliage instances loaded in the initial city district" % foliage.size())
	quit(0)

func _fail(message: String) -> void:
	push_error("[FoliageTest] FAIL: " + message)
	quit(1)
