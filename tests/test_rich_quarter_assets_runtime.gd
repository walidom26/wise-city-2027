extends SceneTree
## Runtime test that the luxury district loads its detailed licensed landmarks.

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
	expansion.call("debug_focus_at", Vector3(180, 0, 117))
	await process_frame
	await physics_frame
	var landmarks := get_nodes_in_group("world_user_landmark")
	var required := [
		"landmarks/فندق منتجع شاطئ/beach-resort-hotel.glb",
		"landmarks/مبنا بي شقق كثيرة/glass-hotel-tower.glb",
		"buildings/مبنى سكاني رقم 1/apartment-block-01.glb",
		"buildings/مبنى سكاني رقم 2/apartment-block-02 (1).glb"
	]
	var found := {}
	for node in landmarks:
		if is_instance_valid(node):
			found[str(node.get_meta("user_asset_source", ""))] = true
	for asset in required:
		if not found.has(asset):
			_fail("rich quarter did not instantiate landmark: " + asset)
			return
	print("[RichQuarterTest] PASS: all four detailed licensed residential/hotel landmarks are instantiated")
	quit(0)

func _fail(message: String) -> void:
	push_error("[RichQuarterTest] FAIL: " + message)
	quit(1)
