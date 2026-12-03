extends SceneTree
## End-to-end check for CC0 city exteriors and real faction interior furniture.

func _initialize() -> void:
    call_deferred("_run")

func _run() -> void:
    var packed := load("res://scenes/main.tscn") as PackedScene
    if packed == null:
        _fail("main scene could not be loaded")
        return
    var game := packed.instantiate()
    root.add_child(game)
    for _frame in range(5):
        await process_frame

    var landmarks := get_nodes_in_group("world_cc0_building_landmarks")
    if landmarks.size() < 5:
        _fail("expected at least five streamed downtown CC0 landmarks, found %d" % landmarks.size())
        return

    if not game.has_method("_enter_interior"):
        _fail("main scene does not expose the existing faction interior entry flow")
        return
    game.call("_enter_interior", "Police HQ", "Police", Vector3.ZERO)
    for _frame in range(2):
        await process_frame
    game.call("_enter_interior", "Army HQ", "Mountain Military", Vector3.ZERO)
    for _frame in range(2):
        await process_frame
    game.call("_enter_interior", "Republican Guard HQ", "Republican Guard", Vector3.ZERO)
    for _frame in range(2):
        await process_frame
    game.call("_enter_interior", "General Hospital", "Hospital", Vector3.ZERO)
    for _frame in range(2):
        await process_frame

    var furniture := get_nodes_in_group("world_cc0_furniture")
    if furniture.size() < 15:
        _fail("expected real CC0 furniture across faction headquarters, found %d" % furniture.size())
        return
    var medical := get_nodes_in_group("world_cc0_medical")
    if medical.size() < 2:
        _fail("expected two imported adjustable hospital beds in Police HQ, found %d" % medical.size())
        return

    for node in landmarks + furniture + medical:
        if not is_instance_valid(node):
            _fail("an imported asset instance is invalid")
            return
        if str(node.get_meta("asset_license", "")) != "CC0 1.0":
            _fail("an imported asset has no CC0 provenance")
            return
        var source := str(node.get_meta("asset_source", ""))
        if not source.begins_with("res://assets/models/external/cc0_mint/"):
            _fail("asset path does not resolve to the pinned CC0 pack: " + source)
            return
        if node.find_children("*", "MeshInstance3D", true, false).is_empty():
            _fail("an imported asset has no visible mesh: " + source)

    print("[CC0AssetIntegrationTest] PASS: %d landmarks, %d faction furniture props, %d medical props" % [landmarks.size(), furniture.size(), medical.size()])
    quit(0)

func _fail(message: String) -> void:
    push_error("[CC0AssetIntegrationTest] FAIL: " + message)
    quit(1)
