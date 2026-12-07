extends SceneTree
## Verify the pinned CC0 animation pack imports as real Godot scenes with clips.

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var manifest_path := "res://assets/animations/kinemiq_cc0/manifest.json"
	if not FileAccess.file_exists(manifest_path):
		_fail("CC0 animation manifest is missing from the imported project")
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(manifest_path))
	if not parsed is Dictionary:
		_fail("CC0 animation manifest is not valid JSON")
		return
	var assets: Array = parsed.get("assets", [])
	if assets.size() < 30:
		_fail("expected at least 30 CC0 animation files, found %d" % assets.size())
		return

	var loaded_count := 0
	var clip_count := 0
	var max_bones := 0
	for item in assets:
		var relative := str(item.get("file", ""))
		var resource_path := "res://" + relative
		if relative.is_empty() or not FileAccess.file_exists(resource_path):
			_fail("animation file is missing: " + relative)
			return
		var packed := load(resource_path) as PackedScene
		if packed == null:
			_fail("Godot could not import animation scene: " + relative)
			return
		var instance := packed.instantiate()
		if instance == null:
			_fail("animation scene could not be instantiated: " + relative)
			return
		loaded_count += 1
		for player_node in instance.find_children("*", "AnimationPlayer", true, false):
			var player := player_node as AnimationPlayer
			for clip_name in player.get_animation_list():
				var clip := player.get_animation(clip_name)
				if clip != null and clip.length > 0.0:
					clip_count += 1
		for skeleton_node in instance.find_children("*", "Skeleton3D", true, false):
			max_bones = maxi(max_bones, (skeleton_node as Skeleton3D).get_bone_count())
		instance.free()

	if loaded_count < 30:
		_fail("only %d animation scenes loaded" % loaded_count)
		return
	if clip_count < 30:
		_fail("expected at least 30 usable animation clips, found %d" % clip_count)
		return
	if max_bones < 60:
		_fail("expected the source humanoid rig (60+ bones), found %d" % max_bones)
		return
	print("[AnimationPackTest] PASS: %d scenes, %d clips, source rig %d bones" % [loaded_count, clip_count, max_bones])
	quit(0)

func _fail(message: String) -> void:
	push_error("[AnimationPackTest] FAIL: " + message)
	quit(1)
