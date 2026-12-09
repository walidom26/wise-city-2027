extends SceneTree

const MODEL_PATHS := [
	"res://assets/models/submitted_materials/source_archive/222/New Folder 3/teen-character-rigged.glb",
	"res://assets/models/submitted_materials/source_archive/222/New Folder 4/woman-base-character-rigged.glb",
	"res://assets/models/submitted_materials/source_archive/222/New Folder 5/businessman-rigged.glb",
	"res://assets/models/submitted_materials/source_archive/222/New Folder 6/doctor-rigged.glb",
	"res://assets/models/submitted_materials/source_archive/222/New Folder 7/police-officer-rigged.glb",
	"res://assets/models/submitted_materials/source_archive/222/New Folder 8/soldier-rigged.glb",
	"res://assets/models/submitted_materials/source_archive/222/New Folder 9/scientist-rigged.glb",
	"res://assets/models/submitted_materials/source_archive/222/New Folder 10/nurse-rigged.glb",
]

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var failed := 0
	for path in MODEL_PATHS:
		var document := GLTFDocument.new()
		var state := GLTFState.new()
		var parse_error := document.append_from_file(path, state)
		if parse_error != OK:
			push_error("Could not parse submitted GLB (%d): %s" % [parse_error, path])
			failed += 1
			continue
		var instance := document.generate_scene(state)
		if instance == null:
			push_error("Could not generate scene from submitted GLB: " + path)
			failed += 1
			continue
		var skeleton := instance.find_child("Skeleton3D", true, false) as Skeleton3D
		var animation_player := instance.find_child("AnimationPlayer", true, false) as AnimationPlayer
		print("SUBMITTED_MODEL path=%s skeleton=%s bones=%d animations=%s" % [
			path, str(skeleton != null), skeleton.get_bone_count() if skeleton else 0,
			str(animation_player.get_animation_list()) if animation_player else "none"])
		if skeleton == null:
			push_warning("Model loads but has no Skeleton3D: " + path)
		instance.free()
	quit(1 if failed > 0 else 0)
