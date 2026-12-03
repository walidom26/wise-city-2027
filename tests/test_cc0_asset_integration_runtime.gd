extends SceneTree
## End-to-end check for CC0 district exteriors and faction/hospital interior assets.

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
    var police_medical := get_nodes_in_group("world_cc0_medical")
    var hospital_medical := get_nodes_in_group("hospital_cc0_medical_assets")
    if police_medical.size() < 2 or hospital_medical.size() < 4:
        _fail("expected medical assets in Police HQ and hospital, found %d and %d" % [police_medical.size(), hospital_medical.size()])
        return

    for node in landmarks + furniture:
        if not is_instance_valid(node):
            _fail("an imported building or furniture instance is invalid")
            return
        if str(node.get_meta("asset_license", "")) != "CC0 1.0":
            _fail("an imported building or furniture instance has no CC0 provenance")
            return
        var source := str(node.get_meta("asset_source", ""))
        if not source.begins_with("res://assets/models/external/cc0_mint/"):
            _fail("building/furniture path does not resolve to the pinned CC0 pack: " + source)
            return
        if node.find_children("*", "MeshInstance3D", true, false).is_empty():
            _fail("building/furniture asset has no visible mesh: " + source)

    for node in police_medical:
        if str(node.get_meta("asset_license", "")) != "CC0 1.0":
            _fail("Police HQ medical asset has no CC0 provenance")
            return
        if not str(node.get_meta("asset_source", "")).begins_with("res://assets/models/external/mint_cc0/medical/"):
            _fail("Police HQ medical asset is not reusing the shared CC0 medical pack")
            return
    for node in hospital_medical:
        if str(node.get_meta("license", "")) != "CC0-1.0":
            _fail("hospital medical asset has no CC0 license metadata")
            return
        if node.find_children("*", "MeshInstance3D", true, false).is_empty():
            _fail("hospital medical asset has no visible mesh")

    print("[CC0AssetIntegrationTest] PASS: %d landmarks, %d faction furniture props, %d police medical props, %d hospital props" % [landmarks.size(), furniture.size(), police_medical.size(), hospital_medical.size()])
    quit(0)

func _fail(message: String) -> void:
    push_error("[CC0AssetIntegrationTest] FAIL: " + message)
    quit(1)
