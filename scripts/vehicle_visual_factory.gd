extends RefCounted
## Runtime loader for the original WISE CITY RP vehicle fleet.
## The GLB assets are generated in-project and mapped by stable catalog IDs.

const ASSET_ROOT := "res://assets/models/vehicles/"
const CATALOG_ASSET_ROOT := "res://assets/models/catalog/vehicles/"
const CATALOG_MODEL_MAP := {
	"delivery_van": "car-park-and-road-vehicle-fleet-delivery-van-f64e48f5.glb",
	"pickup": "car-park-and-road-vehicle-fleet-double-cab-pickup-5198b9ad.glb",
	"ems_van": "car-park-and-road-vehicle-fleet-ambulance-response-est-505d3afe.glb",
}
# Higher-detail, individually licensed user-pack models replace the low-detail
# procedural stand-ins for the most visible civilian and emergency vehicles.
const PREMIUM_MODEL_MAP := {
	"compact_sedan": "user_retro_city_car",
	"economy_hatch": "user_hot_hatchback",
	"family_sedan": "user_sport_sedan",
	"luxury_sedan": "user_executive_sedan",
	"electric_sedan": "user_electric_fastback",
	"taxi_sedan": "user_yellow_city_cab",
	"sport_coupe": "user_mid_engine_supercar",
	"family_suv": "user_luxury_suv",
	"offroad_4x4": "user_boxy_off_roader",
	"police_sedan": "user_police_car",
	"police_suv": "user_police_suv",
	"sport_motorcycle": "user_enduro_motorcycle",
	"chopper_motorcycle": "user_chopper",
	"scooter_motorcycle": "user_scooter",
	"moped_motorcycle": "user_moped",
	"enduro_motorcycle": "user_enduro_motorcycle",
	"luxury_limousine": "user_luxury_limousine",
	"grand_tourer": "user_grand_tourer",
	"drag_coupe": "user_drag_coupe",
	"track_day_coupe": "user_track_day_coupe",
	"rear_engine_sports_coupe": "user_rear_engine_sports_coupe",
	"hypercar": "user_hypercar",
}
const PAINT_PARTS := ["MainBody", "CabinPaint", "Roof", "CargoBody", "BedSide", "FrontFairing", "FuelTank"]
const FALLBACK_MODEL := "compact_sedan"

static func apply_model(vehicle_root: Node3D, model_id: String, color_hex: String = "") -> bool:
	if not is_instance_valid(vehicle_root):
		return false
	var safe_id := model_id.strip_edges().to_lower()
	if safe_id.is_empty():
		safe_id = FALLBACK_MODEL
	var path := _resolve_model_path(safe_id)
	if not ResourceLoader.exists(path):
		push_warning("[VehicleVisualFactory] Missing model '%s'; keeping current visual." % safe_id)
		return false
	var packed := load(path) as PackedScene
	if packed == null:
		push_error("[VehicleVisualFactory] GLB did not import as PackedScene: " + path)
		return false

	# Remove only visual nodes; preserve the vehicle script and physics body.
	for child in vehicle_root.get_children():
		if child is MeshInstance3D or child is SpotLight3D or child.name == "VehicleVisual":
			if child.name == "VehicleVisual":
				child.name = "VehicleVisual_Expired"
			child.queue_free()
	var visual := Node3D.new()
	visual.name = "VehicleVisual"
	vehicle_root.add_child(visual)
	var instance := packed.instantiate()
	instance.name = "Model_" + safe_id
	visual.add_child(instance)

	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color.from_string(color_hex, Color(0.78, 0.12, 0.12)) if not color_hex.is_empty() else Color(1, 1, 1)
	paint.metallic = 0.46
	paint.roughness = 0.24
	paint.clearcoat_enabled = true
	paint.clearcoat = 0.82
	paint.clearcoat_roughness = 0.16
	if not color_hex.is_empty():
		for node in instance.find_children("*", "MeshInstance3D", true, false):
			var mesh_instance := node as MeshInstance3D
			if mesh_instance.mesh == null:
				continue
			for surface in range(mesh_instance.mesh.get_surface_count()):
				var active_material := mesh_instance.get_active_material(surface)
				var material_name := active_material.resource_name.to_lower() if active_material != null else ""
				var mesh_name := mesh_instance.name.to_lower()
				var is_paint := node.name in PAINT_PARTS or material_name.begins_with("paint") or mesh_name.contains("paint")
				if is_paint:
					mesh_instance.set_surface_override_material(surface, paint)

	# Fit collision to the imported model's real bounds. This keeps high-detail
	# user-pack vehicles from inheriting the dimensions of their old placeholders.
	var bounds := _calculate_visual_bounds(instance)
	if bounds.size.x > 0.05 and bounds.size.y > 0.05 and bounds.size.z > 0.05:
		var collider := vehicle_root.get_node_or_null("VehicleCollision") as CollisionShape3D
		if collider and collider.shape is BoxShape3D:
			var shape := (collider.shape as BoxShape3D).duplicate() as BoxShape3D
			collider.shape = shape
			shape.size = Vector3(
				maxf(0.6, bounds.size.x * 0.92),
				maxf(0.75, bounds.size.y * 0.78),
				maxf(1.0, bounds.size.z * 0.88)
			)
			collider.position = bounds.position + bounds.size * 0.5
		_add_headlights(vehicle_root, bounds)
	return true

static func get_model_config(model_id: String) -> Dictionary:
	var record := _read_manifest_record(model_id)
	if record.is_empty():
		return {"max_speed": 42.0, "acceleration": 9.5}
	return {"id": model_id, "class": str(record.get("class", "family")), "max_speed": float(record.get("max_speed", 42.0)), "acceleration": 9.5, "seats": int(record.get("seats", 4))}

static func _read_manifest_record(model_id: String) -> Dictionary:
	var path := "res://assets/models/vehicles/vehicle_asset_manifest.json"
	if not FileAccess.file_exists(path):
		return {}
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return {}
	var parsed: Variant = JSON.parse_string(file.get_as_text())
	if not parsed is Dictionary:
		return {}
	for record in parsed.get("vehicles", []):
		if str(record.get("id", "")) == model_id:
			return record
	return {}

static func _calculate_visual_bounds(root: Node3D) -> AABB:
	var found := false
	var combined := AABB()
	for node in root.find_children("*", "MeshInstance3D", true, false):
		var mesh_instance := node as MeshInstance3D
		if mesh_instance.mesh == null:
			continue
		var local_transform := Transform3D.IDENTITY
		var current: Node = mesh_instance
		# Include the imported scene root transform, but stop before the visual
		# wrapper because the collider is positioned in the vehicle-root space.
		while current != null and current != root.get_parent():
			if current is Node3D:
				local_transform = (current as Node3D).transform * local_transform
			current = current.get_parent()
		var mesh_bounds: AABB = local_transform * mesh_instance.get_aabb()
		if found:
			combined = combined.merge(mesh_bounds)
		else:
			combined = mesh_bounds
			found = true
	return combined


static func _add_headlights(parent: Node3D, bounds: AABB) -> void:
	for side in [-1.0, 1.0]:
		var light := SpotLight3D.new()
		light.name = "VehicleHeadlight"
		light.position = Vector3(
			bounds.position.x + bounds.size.x * (0.5 + side * 0.29),
			bounds.position.y + maxf(0.45, bounds.size.y * 0.48),
			bounds.position.z + bounds.size.z * 0.08
		)
		light.rotation_degrees.y = 180.0
		light.spot_range = 22.0
		light.spot_angle = 38.0
		light.light_energy = 1.35
		light.visible = false
		parent.add_child(light)

static func _resolve_model_path(safe_id: String) -> String:
	var premium_id := str(PREMIUM_MODEL_MAP.get(safe_id, ""))
	if not premium_id.is_empty():
		var premium_path := _resolve_user_pack_path(premium_id)
		if not premium_path.is_empty():
			return premium_path
	var catalog_name := str(CATALOG_MODEL_MAP.get(safe_id, ""))
	if not catalog_name.is_empty():
		var catalog_path := CATALOG_ASSET_ROOT + catalog_name
		if ResourceLoader.exists(catalog_path):
			return catalog_path
	var user_path := _resolve_user_pack_path(safe_id)
	if not user_path.is_empty():
		return user_path
	return ASSET_ROOT + safe_id + ".glb"


static func _resolve_user_pack_path(asset_id: String) -> String:
	var user_manifest_path := "res://assets/models/user_pack/user_vehicle_manifest.json"
	if not ResourceLoader.exists(user_manifest_path):
		return ""
	var file := FileAccess.open(user_manifest_path, FileAccess.READ)
	if file == null:
		return ""
	var parsed: Variant = JSON.parse_string(file.get_as_text())
	if not parsed is Dictionary:
		return ""
	for record in parsed.get("vehicles", []):
		if str(record.get("id", "")) == asset_id:
			var asset_path := str(record.get("path", ""))
			if ResourceLoader.exists(asset_path):
				return asset_path
	return ""
