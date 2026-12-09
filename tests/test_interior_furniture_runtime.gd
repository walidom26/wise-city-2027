extends SceneTree
## Runtime validation for the licensed real-scale chair and sofa packs.

const ROOT_PATH := "res://assets/models/user_pack/vinish_interior_furniture/"
const EXPECTED_CHAIRS := [
	"adirondack-chair", "bentwood-chair", "counter-stool", "deck-chair",
	"director-chair", "folding-chair", "gaming-chair", "high-chair",
	"ladder-back-chair", "papasan-chair", "rocking-chair", "stacking-chair",
	"windsor-chair", "wingback-chair"
]
const EXPECTED_SOFAS := [
	"camelback-sofa", "chaise-longue", "corner-sofa", "curved-velvet-sofa",
	"futon-sofa", "mid-century-sofa", "modular-sofa", "rattan-outdoor-sofa",
	"recliner-sofa", "sofa-bed", "tufted-leather-sofa", "two-seat-sofa"
]

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var manifest_text := FileAccess.get_file_as_string(ROOT_PATH + "manifest.json")
	var manifest: Dictionary = JSON.parse_string(manifest_text)
	if manifest.is_empty() or str(manifest.get("license", "")) != "CC BY 4.0":
		_fail("furniture manifest or license metadata is missing")
		return
	var license_text := FileAccess.get_file_as_string(ROOT_PATH + "LICENSE.txt")
	if not license_text.contains("vinish.dev") or not license_text.contains("CC BY 4.0"):
		_fail("furniture attribution notice is incomplete")
		return
	var checked := 0
	for category in ["chairs", "sofas"]:
		var expected: Array = EXPECTED_CHAIRS if category == "chairs" else EXPECTED_SOFAS
		var pack: Dictionary = manifest.get("packs", {}).get(category, {})
		if int(pack.get("count", 0)) != expected.size():
			_fail("manifest count mismatch for " + category)
			return
		for model_id in expected:
			var path: String = ROOT_PATH + str(category) + "/" + str(model_id) + ".glb"
			var packed := load(path) as PackedScene
			if packed == null:
				_fail("GLB did not import as PackedScene: " + path)
				return
			var instance := packed.instantiate()
			if instance == null:
				_fail("GLB could not be instantiated: " + path)
				return
			root.add_child(instance)
			await process_frame
			if not _contains_mesh(instance):
				_fail("GLB contains no visible mesh: " + path)
				return
			instance.queue_free()
			checked += 1
	print("[InteriorFurnitureTest] PASS: %d licensed chairs and sofas imported with renderable meshes" % checked)
	quit(0)

func _contains_mesh(node: Node) -> bool:
	if node is MeshInstance3D:
		var mesh := (node as MeshInstance3D).mesh
		if mesh != null and mesh.get_surface_count() > 0 and mesh.get_aabb().size.length() > 0.01:
			return true
	for child in node.get_children():
		if _contains_mesh(child):
			return true
	return false

func _fail(message: String) -> void:
	push_error("[InteriorFurnitureTest] FAIL: " + message)
	quit(1)
