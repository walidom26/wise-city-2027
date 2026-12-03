extends SceneTree
## Verifies unique licensed furniture sets for all three faction headquarters.

const FURNITURE = preload("res://scripts/systems/faction_interior_furniture.gd")
const FACTIONS := ["police", "army", "republican_guard"]

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var seen: Dictionary = {}
	var total := 0
	for faction_id in FACTIONS:
		var root := Node3D.new()
		root.name = faction_id
		get_root().add_child(root)
		var expected := FURNITURE.get_layout_count(faction_id)
		var added := FURNITURE.decorate_faction(root, faction_id, Vector3.ZERO)
		await process_frame
		if expected != 5 or added != expected:
			_fail("%s loaded %d/%d furniture assets" % [faction_id, added, expected])
			return
		for child in root.get_children():
			if not child is Node3D or not child.has_meta("asset_model_id"):
				continue
			var model_id := str(child.get_meta("asset_model_id"))
			if seen.has(model_id):
				_fail("duplicate furniture model across faction interiors: " + model_id)
				return
			seen[model_id] = true
			if str(child.get_meta("asset_license")) != "CC BY 4.0":
				_fail("missing asset license metadata: " + model_id)
				return
			if not _contains_mesh(child):
				_fail("furniture model has no renderable mesh: " + model_id)
				return
		total += added
		root.queue_free()
	print("[FactionInteriorFurnitureTest] PASS: %d unique licensed furniture models instantiated across %d faction HQs" % [total, FACTIONS.size()])
	quit(0)

func _contains_mesh(node: Node) -> bool:
	if node is MeshInstance3D:
		var mesh := (node as MeshInstance3D).mesh
		if mesh != null and mesh.get_surface_count() > 0:
			return true
	for child in node.get_children():
		if _contains_mesh(child):
			return true
	return false

func _fail(message: String) -> void:
	push_error("[FactionInteriorFurnitureTest] FAIL: " + message)
	quit(1)
