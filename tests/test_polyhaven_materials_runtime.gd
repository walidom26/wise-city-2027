extends SceneTree
## Verify Poly Haven materials import as complete mobile-friendly StandardMaterial3D resources.

const ASSET_IDS := [
	"sand_01", "snow_02", "rock_01", "concrete_floor_01",
	"brick_wall_001", "wood_floor", "metal_plate", "gravel_ground_01",
]

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	for asset_id in ASSET_IDS:
		var path := "res://assets/textures/pbr/polyhaven/%s/%s.tres" % [asset_id, asset_id]
		var material := load(path) as StandardMaterial3D
		if material == null:
			_fail("Cannot load PBR material: " + path)
			return
		if material.albedo_texture == null or material.normal_texture == null or material.roughness_texture == null:
			_fail("PBR material is missing a required texture map: " + asset_id)
			return
		if not material.uv1_triplanar:
			_fail("PBR material is not configured for world-space triplanar mapping: " + asset_id)
			return
	print("[PolyHavenPBRRuntimeTest] PASS: 8 CC0 materials imported with albedo/normal/roughness maps")
	quit(0)

func _fail(message: String) -> void:
	push_error("[PolyHavenPBRRuntimeTest] FAIL: " + message)
	quit(1)
