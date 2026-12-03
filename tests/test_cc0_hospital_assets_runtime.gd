extends SceneTree
## Godot runtime validation for the imported CC0 hospital GLB set.

const EXPECTED_IDS := [
    "adjustable-hospital-bed",
    "laboratory-microscope",
    "medical-stethoscope",
    "plastic-medical-syringe",
    "steel-wheelchair",
]

func _initialize() -> void:
    call_deferred("_run")

func _run() -> void:
    var manifest_path := "res://assets/models/external/mint_cc0/asset_manifest.json"
    var manifest_text := FileAccess.get_file_as_string(manifest_path)
    var manifest: Dictionary = JSON.parse_string(manifest_text)
    if manifest.is_empty():
        _fail("CC0 asset manifest could not be parsed")
        return
    if str(manifest.get("license", "")) != "CC0-1.0":
        _fail("CC0 license metadata is missing")
        return
    if int(manifest.get("asset_count", 0)) != EXPECTED_IDS.size():
        _fail("CC0 asset manifest count does not match the imported set")
        return

    var by_id: Dictionary = {}
    for item in manifest.get("assets", []):
        by_id[str(item.get("id", ""))] = item

    var checked := 0
    for asset_id in EXPECTED_IDS:
        if not by_id.has(asset_id):
            _fail("manifest entry missing: " + asset_id)
            return
        var item: Dictionary = by_id[asset_id]
        var path := str(item.get("path", ""))
        if not path.begins_with("res://assets/models/external/mint_cc0/medical/"):
            _fail("asset path escaped the approved CC0 import folder: " + path)
            return
        if str(item.get("license", "")) != "CC0-1.0":
            _fail("asset license mismatch: " + asset_id)
            return
        var packed := load(path) as PackedScene
        if packed == null:
            _fail("Godot could not import GLB as PackedScene: " + path)
            return
        var instance := packed.instantiate()
        if not is_instance_valid(instance):
            _fail("GLB instance could not be created: " + asset_id)
            return
        root.add_child(instance)
        await process_frame

        var metrics := {"meshes": 0, "triangles": 0, "valid_bounds": false}
        _inspect_meshes(instance, metrics)
        if int(metrics["meshes"]) <= 0 or int(metrics["triangles"]) < 5000:
            _fail("model is empty or unexpectedly low-detail: " + asset_id)
            return
        if not bool(metrics["valid_bounds"]):
            _fail("model has no valid 3D bounds: " + asset_id)
            return
        instance.queue_free()
        checked += 1

    print("[CC0HospitalAssetsTest] PASS: %d realistic CC0 GLBs imported with renderable mesh geometry" % checked)
    quit(0)

func _inspect_meshes(node: Node, metrics: Dictionary) -> void:
    if node is MeshInstance3D:
        var mesh := (node as MeshInstance3D).mesh
        if mesh != null and mesh.get_surface_count() > 0:
            metrics["meshes"] = int(metrics["meshes"]) + 1
            metrics["triangles"] = int(metrics["triangles"]) + int(mesh.get_faces().size() / 3)
            if mesh.get_aabb().size.length() > 0.05:
                metrics["valid_bounds"] = true
    for child in node.get_children():
        _inspect_meshes(child, metrics)

func _fail(message: String) -> void:
    push_error("[CC0HospitalAssetsTest] FAIL: " + message)
    quit(1)
