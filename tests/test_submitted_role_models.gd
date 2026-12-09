extends SceneTree

const CHARACTER_VISUAL_SCRIPT := preload("res://scripts/character_visual.gd")
const ROOT := "res://assets/models/submitted_materials/source_archive/222"
const CASES := [
	{"name":"civilian_female", "profile":{"gender":"female", "faction_id":"civilian", "on_duty":false}, "expected":ROOT + "/New Folder 4/woman-base-character-rigged.glb", "uniform_overlay":false},
	{"name":"police", "profile":{"gender":"male", "faction_id":"police", "on_duty":true}, "expected":ROOT + "/New Folder 7/police-officer-rigged.glb", "uniform_overlay":false},
	{"name":"army", "profile":{"gender":"male", "faction_id":"army", "on_duty":true}, "expected":ROOT + "/New Folder 8/soldier-rigged.glb", "uniform_overlay":true},
	{"name":"ems_female", "profile":{"gender":"female", "faction_id":"ems", "on_duty":true}, "expected":ROOT + "/New Folder 10/nurse-rigged.glb", "uniform_overlay":true},
	{"name":"ems_male", "profile":{"gender":"male", "faction_id":"ems", "on_duty":true}, "expected":ROOT + "/New Folder 6/doctor-rigged.glb", "uniform_overlay":true},
]

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var visual := Node3D.new()
	visual.name = "CharacterVisualTest"
	visual.set_script(CHARACTER_VISUAL_SCRIPT)
	root.add_child(visual)
	await process_frame
	var failures := 0
	for test_case in CASES:
		visual.call("use_supplied_role_model", test_case.profile)
		var actual := str(visual.get("current_external_model_path"))
		var skeleton := visual.get("external_skeleton") as Skeleton3D
		var animation_player := visual.find_child("AnimationPlayer", true, false) as AnimationPlayer
		var has_walk_run := animation_player != null and animation_player.has_animation("walk") and animation_player.has_animation("run")
		visual.call("set_animation_state", "walk")
		await process_frame
		var playing_walk := animation_player != null and animation_player.current_animation == "walk"
		var overlay_ok := true
		if bool(test_case.uniform_overlay):
			visual.call("apply_official_uniform", test_case.profile)
			overlay_ok = (visual.get("official_uniform_nodes") as Array).size() > 0
		var ok := actual == str(test_case.expected) and skeleton != null and has_walk_run and playing_walk and overlay_ok
		print("ROLE_MODEL name=%s ok=%s path=%s bones=%d walk_run=%s playing_walk=%s uniform_overlay=%s" % [
			test_case.name, str(ok), actual, skeleton.get_bone_count() if skeleton else 0,
			str(has_walk_run), str(playing_walk), str(overlay_ok)])
		if not ok:
			failures += 1
	visual.queue_free()
	quit(1 if failures else 0)
