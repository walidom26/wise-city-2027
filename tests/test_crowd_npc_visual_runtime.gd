extends SceneTree
## Runtime test for the 12 imported CC-BY civilian NPC models and embedded clips.

const CROWD_VISUAL := preload("res://scripts/crowd_npc_visual.gd")
const MODEL_IDS := [
	"man-in-hoodie", "woman-in-summer-dress", "man-in-shorts-and-cap",
	"woman-in-denim-jacket", "man-in-flannel-shirt",
	"woman-in-oversized-sweater", "older-man-in-cardigan",
	"woman-in-puffer-jacket", "man-with-backpack", "woman-in-dungarees",
	"man-in-polo-shirt", "woman-in-tracksuit"
]

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	for index in range(MODEL_IDS.size()):
		var visual := Node3D.new()
		visual.set_script(CROWD_VISUAL)
		visual.call("set_variant", index)
		root.add_child(visual)
		await process_frame
		if str(visual.call("get_model_id")) != MODEL_IDS[index]:
			_fail("wrong model selected at index %d" % index)
			return
		var animation_player := visual.find_child("AnimationPlayer", true, false) as AnimationPlayer
		if animation_player == null:
			_fail("AnimationPlayer missing for " + MODEL_IDS[index])
			return
		var clips := []
		for clip_name in animation_player.get_animation_list():
			clips.append(str(clip_name).to_lower())
		for required in ["idle", "walk", "run"]:
			if not clips.has(required):
				_fail("required clip '%s' missing for %s" % [required, MODEL_IDS[index]])
				return
		visual.call("set_motion", 1.2, true)
		if animation_player.current_animation.to_lower() != "walk":
			_fail("walk clip did not activate for " + MODEL_IDS[index])
			return
		visual.call("set_motion", 0.0, true)
		if animation_player.current_animation.to_lower() != "idle":
			_fail("idle clip did not activate for " + MODEL_IDS[index])
			return
	print("[CrowdNpcVisualTest] PASS: all 12 civilian models load with Idle/Walk/Run clips")
	quit(0)

func _fail(message: String) -> void:
	push_error("[CrowdNpcVisualTest] FAIL: " + message)
	quit(1)
