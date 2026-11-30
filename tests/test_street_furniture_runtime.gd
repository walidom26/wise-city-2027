extends SceneTree
## Runtime regression test for streamed CC0 street furniture.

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
	var furniture := get_nodes_in_group("world_costa_vista_street_furniture")
	if furniture.size() < 3:
		_fail("expected at least three licensed street-furniture props in the initial downtown sector, found %d" % furniture.size())
		return
	for node in furniture:
		if not is_instance_valid(node):
			_fail("street-furniture instance became invalid")
			return
		if str(node.get_meta("asset_license", "")) != "CC0 1.0":
			_fail("street-furniture instance is missing CC0 provenance")
			return
		if not str(node.get_meta("asset_source", "")).contains("costa_vista_cc0/models/props/"):
			_fail("street-furniture instance does not point to the licensed props pack")
			return
		if str(node.get_meta("asset_category", "")) != "street_furniture":
			_fail("street-furniture instance has an incorrect asset category")
			return
		if node.is_in_group("world_costa_vista_foliage"):
			_fail("street furniture was incorrectly classified as foliage")
			return
	print("[StreetFurnitureTest] PASS: %d streamed CC0 street-furniture props loaded" % furniture.size())
	quit(0)

func _fail(message: String) -> void:
	push_error("[StreetFurnitureTest] FAIL: " + message)
	quit(1)
