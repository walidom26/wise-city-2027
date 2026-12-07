extends SceneTree
## Runtime smoke test for the eight downloaded static CC0 role NPC models.

func _initialize() -> void:
    call_deferred("_run")

func _run() -> void:
    var library := root.get_node_or_null("RoleNpcAssetLibrary")
    if library == null:
        push_error("[RoleNpcAssetsTest] RoleNpcAssetLibrary autoload is missing")
        quit(1)
        return

    var role_ids: PackedStringArray = library.get_role_ids()
    if role_ids.size() != 8:
        push_error("[RoleNpcAssetsTest] Expected 8 imported role NPC models, found %d" % role_ids.size())
        quit(1)
        return

    for role_id in role_ids:
        var visual: Node3D = library.instantiate_visual(role_id)
        if visual == null:
            push_error("[RoleNpcAssetsTest] Could not instantiate role: " + role_id)
            quit(1)
            return
        root.add_child(visual)
        var meshes := visual.find_children("*", "MeshInstance3D", true, false)
        if meshes.is_empty():
            push_error("[RoleNpcAssetsTest] No MeshInstance3D found in role: " + role_id)
            visual.free()
            quit(1)
            return
        visual.free()

    print("[RoleNpcAssetsTest] PASS: 8 CC0 role NPC GLBs imported and instantiated")
    quit(0)
