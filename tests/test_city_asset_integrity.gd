extends SceneTree

## Runtime integrity check for the player-facing GLB assets used by the city builder.
## Run after Godot's import step: godot --headless --path . --script tests/test_city_asset_integrity.gd

var failures: Array[String] = []
var checks := 0

const ASSETS := [
    ["Apartment facade kit", "res://assets/models/buildings/apartments_facade/modular_urban_apartments_facade.glb"],
    ["Street lamp", "res://assets/models/props/street_lamp/street_lamp_01.glb"],
    ["Fire hydrant", "res://assets/models/props/fire_hydrant/fire_hydrant.glb"],
    ["Planter", "res://assets/models/props/planter_box_01/planter_box_01.glb"],
    ["Road barrier", "res://assets/models/props/concrete_road_barrier/concrete_road_barrier.glb"],
    ["Utility box", "res://assets/models/props/utility_box_01/utility_box_01.glb"],
    ["Quiver tree", "res://assets/models/vegetation/quiver_tree_01/quiver_tree_01.glb"],
    ["Courthouse landmark", "res://assets/models/catalog/civic/city-courthouse-and-records-office-city--5a4acb9c-starter-scene.glb"],
    ["Fire station landmark", "res://assets/models/catalog/emergency/fire-and-emergency-services-station-turn-9a0dc357-starter-scene.glb"],
    ["Cafe table", "res://assets/models/user_pack/costa_vista_cc0/models/props/cafe_table.glb"],
    ["Cafe chair", "res://assets/models/user_pack/costa_vista_cc0/models/props/cafe_chair.glb"],
    ["Market vending machine", "res://assets/models/props/city_furniture/commerce/vending-machine.glb"],
    ["CC0 bus shelter", "res://assets/models/user_pack/costa_vista_cc0/models/props/bus_shelter.glb"]
]

func _initialize() -> void:
    call_deferred("_run")

func _run() -> void:
    for entry in ASSETS:
        var label: String = entry[0]
        var path: String = entry[1]
        _check(ResourceLoader.exists(path), label + " source/import exists")
        if not ResourceLoader.exists(path):
            continue
        var packed := load(path) as PackedScene
        _check(packed != null, label + " imports as PackedScene")
        if packed == null:
            continue
        var instance := packed.instantiate()
        var mesh_stats := {"nodes": 0, "surfaces": 0}
        _count_meshes(instance, mesh_stats)
        _check(int(mesh_stats["nodes"]) > 0, label + " contains renderable MeshInstance3D")
        _check(int(mesh_stats["surfaces"]) > 0, label + " contains at least one mesh surface")
        print("ASSET_OK: ", label, " mesh_nodes=", mesh_stats["nodes"], " surfaces=", mesh_stats["surfaces"])
        instance.free()
    _finish()

func _count_meshes(node: Node, stats: Dictionary) -> void:
    if node is MeshInstance3D:
        var mi := node as MeshInstance3D
        if mi.mesh != null:
            stats["nodes"] = int(stats["nodes"]) + 1
            stats["surfaces"] = int(stats["surfaces"]) + mi.mesh.get_surface_count()
    for child in node.get_children():
        _count_meshes(child, stats)

func _check(condition: bool, description: String) -> void:
    checks += 1
    if condition:
        print("PASS: ", description)
    else:
        failures.append(description)
        push_error("FAIL: " + description)

func _finish() -> void:
    if failures.is_empty():
        print("CITY_ASSET_INTEGRITY_PASSED checks=%d assets=%d" % [checks, ASSETS.size()])
        quit(0)
    else:
        printerr("CITY_ASSET_INTEGRITY_FAILED checks=%d failures=%d" % [checks, failures.size()])
        quit(1)
