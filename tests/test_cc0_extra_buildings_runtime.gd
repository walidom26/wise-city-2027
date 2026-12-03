extends SceneTree
## Loads all additional CC0 building models through the same factory used by streamed city sectors.

const FACTORY = preload("res://scripts/cc0_asset_factory.gd")
const MANIFEST_PATH := "res://assets/models/external/cc0_buildings/asset_manifest.json"

func _initialize() -> void:
    call_deferred("_run")

func _run() -> void:
    var raw := FileAccess.get_file_as_string(MANIFEST_PATH)
    if raw.is_empty():
        _fail("additional CC0 building manifest is missing")
        return
    var parsed = JSON.parse_string(raw)
    if not parsed is Dictionary:
        _fail("additional CC0 building manifest is invalid JSON")
        return
    var assets: Array = parsed.get("assets", [])
    if assets.size() != 17:
        _fail("expected 17 unique additional building assets")
        return

    var parent := Node3D.new()
    parent.name = "CC0_Extra_Building_Runtime_Test"
    root.add_child(parent)
    await process_frame

    for index in range(assets.size()):
        var record: Dictionary = assets[index]
        var target_values: Array = record.get("target_size_m", [20.0, 15.0, 20.0])
        if target_values.size() != 3:
            _fail("invalid target size for " + str(record.get("id", "unknown")))
            return
        var target := Vector3(float(target_values[0]), float(target_values[1]), float(target_values[2]))
        var position := Vector3(float(index) * 100.0, 0.0, 0.0)
        var asset_id := str(record.get("id", ""))
        var instance := FACTORY.add_model(parent, "buildings", asset_id, position, target)
        if instance == null:
            _fail("factory could not load " + asset_id)
            return
        if str(instance.get_meta("asset_license", "")) != "CC0 1.0":
            _fail("factory lost CC0 provenance metadata for " + asset_id)
            return
        if not instance.is_in_group("world_cc0_buildings"):
            _fail("factory did not register building group for " + asset_id)
            return
        var meshes := instance.find_children("*", "MeshInstance3D", true, false)
        if meshes.is_empty():
            _fail("building has no MeshInstance3D geometry: " + asset_id)
            return
        var has_material := false
        for node in meshes:
            var mesh_instance := node as MeshInstance3D
            if mesh_instance == null or mesh_instance.mesh == null or mesh_instance.mesh.get_surface_count() == 0:
                _fail("invalid mesh geometry in " + asset_id)
                return
            for surface in range(mesh_instance.mesh.get_surface_count()):
                if mesh_instance.get_active_material(surface) != null:
                    has_material = true
        if not has_material:
            _fail("building has no imported surface materials: " + asset_id)
            return
        print("[CC0ExtraBuildingsTest] PASS ", asset_id, " meshes=", meshes.size())

    print("[CC0ExtraBuildingsTest] PASS: all 17 unique CC0 landmarks load through the production factory")
    quit(0)

func _fail(message: String) -> void:
    push_error("[CC0ExtraBuildingsTest] FAIL: " + message)
    quit(1)
