extends SceneTree
## Import/runtime gate for licensed soldiers, workers and hospital assets.

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var manifest_path := "res://assets/models/user_pack/vinish_assets/manifest.json"
	if not FileAccess.file_exists(manifest_path):
		_fail("combined Vinish asset manifest is missing")
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(manifest_path))
	if not parsed is Dictionary or int(parsed.get("asset_count", 0)) != 48:
		_fail("expected 48 imported licensed GLBs")
		return

	var pack_ids := ["soldiers", "workers_and_jobs", "hospital_room", "medical_equipment"]
	var total_loaded := 0
	var total_meshes := 0
	var total_clips := 0
	var largest_rig := 0
	for pack_id in pack_ids:
		var pack_manifest_path := "res://assets/models/user_pack/vinish_assets/%s/manifest.json" % pack_id
		if not FileAccess.file_exists(pack_manifest_path):
			_fail("pack manifest missing: " + pack_id)
			return
		var pack_data: Variant = JSON.parse_string(FileAccess.get_file_as_string(pack_manifest_path))
		if not pack_data is Dictionary:
			_fail("pack manifest invalid: " + pack_id)
			return
		for asset in pack_data.get("assets", []):
			var resource_path := "res://" + str(asset.get("file", ""))
			var packed := load(resource_path) as PackedScene
			if packed == null:
				_fail("Godot could not import: " + resource_path)
				return
			var instance := packed.instantiate()
			if instance == null:
				_fail("Could not instantiate: " + resource_path)
				return
			var mesh_count := 0
			for mesh_node in instance.find_children("*", "MeshInstance3D", true, false):
				var mesh_instance := mesh_node as MeshInstance3D
				if mesh_instance.mesh != null and mesh_instance.mesh.get_surface_count() > 0:
					mesh_count += 1
			if mesh_count == 0:
				_fail("model contains no imported mesh surfaces: " + resource_path)
				return
			total_meshes += mesh_count
			if pack_id in ["soldiers", "workers_and_jobs"]:
				var bones := 0
				var clips := 0
				for skeleton_node in instance.find_children("*", "Skeleton3D", true, false):
					bones = maxi(bones, (skeleton_node as Skeleton3D).get_bone_count())
				for player_node in instance.find_children("*", "AnimationPlayer", true, false):
					var player := player_node as AnimationPlayer
					for clip_name in player.get_animation_list():
						var clip := player.get_animation(clip_name)
						if clip != null and clip.length > 0.0:
							clips += 1
				if bones < 15 or clips < 3:
					_fail("rig/Idle-Walk-Run clips missing: " + resource_path)
					return
				largest_rig = maxi(largest_rig, bones)
				total_clips += clips
			instance.free()
			total_loaded += 1

	if total_loaded != 48:
		_fail("only %d of 48 GLB scenes loaded" % total_loaded)
		return
	if total_meshes < 48 or largest_rig < 15 or total_clips < 72:
		_fail("imported geometry or humanoid animation coverage is incomplete")
		return
	print("[VinishPackTest] PASS: %d scenes, %d mesh nodes, %d clips, %d-bone humanoid rig" % [total_loaded, total_meshes, total_clips, largest_rig])
	quit(0)

func _fail(message: String) -> void:
	push_error("[VinishPackTest] FAIL: " + message)
	quit(1)
