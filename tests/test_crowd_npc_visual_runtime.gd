extends SceneTree
## Runtime test for casual, worker and faction soldier NPC GLBs.

const CROWD_VISUAL := preload("res://scripts/crowd_npc_visual.gd")
const CASUAL_ROOT := "res://assets/models/user_pack/vinish_casual_people/"
const CASUAL_IDS := [
	"man-in-hoodie", "woman-in-summer-dress", "man-in-shorts-and-cap",
	"woman-in-denim-jacket", "man-in-flannel-shirt",
	"woman-in-oversized-sweater", "older-man-in-cardigan",
	"woman-in-puffer-jacket", "man-with-backpack", "woman-in-dungarees",
	"man-in-polo-shirt", "woman-in-tracksuit"
]
const PACK_ROOT := "res://assets/models/user_pack/vinish_assets/"

func _initialize() -> void:
	call_deferred("_run")

func _manifest_ids(pack_id: String) -> Array[String]:
	var result: Array[String] = []
	var path := PACK_ROOT + pack_id + "/manifest.json"
	if not FileAccess.file_exists(path):
		return result
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not parsed is Dictionary:
		return result
	for asset in parsed.get("assets", []):
		result.append(str(asset.get("file", "")).get_file().get_basename())
	return result

func _check_current_model(visual: Node3D, expected_id: String) -> bool:
	if str(visual.call("get_model_id")) != expected_id:
		_fail("wrong model selected: expected %s, got %s" % [expected_id, str(visual.call("get_model_id"))])
		return false
	var animation_player := visual.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if animation_player == null:
		_fail("AnimationPlayer missing for " + expected_id)
		return false
	var clips := []
	for clip_name in animation_player.get_animation_list():
		clips.append(str(clip_name).to_lower())
	for required in ["idle", "walk", "run"]:
		if not clips.has(required):
			_fail("required clip '%s' missing for %s" % [required, expected_id])
			return false
	visual.call("set_motion", 1.2, true)
	if animation_player.current_animation.to_lower() != "walk":
		_fail("walk clip did not activate for " + expected_id)
		return false
	visual.call("set_motion", 0.0, true)
	if animation_player.current_animation.to_lower() != "idle":
		_fail("idle clip did not activate for " + expected_id)
		return false
	return true

func _run() -> void:
	var city_ids: Array[String] = []
	for model_id in CASUAL_IDS:
		city_ids.append(model_id)
	city_ids.append_array(_manifest_ids("workers_and_jobs"))
	if city_ids.size() != 24:
		_fail("expected 12 casual + 12 worker models, found %d" % city_ids.size())
		return

	var visual := Node3D.new()
	visual.set_script(CROWD_VISUAL)
	root.add_child(visual)
	await process_frame
	if int(visual.call("get_model_count")) != city_ids.size():
		_fail("city NPC pool did not expose all 24 models")
		return
	for index in range(city_ids.size()):
		visual.call("set_variant", index)
		await process_frame
		await process_frame
		if not _check_current_model(visual, city_ids[index]):
			return

	var soldier_ids := _manifest_ids("soldiers")
	if soldier_ids.size() != 12:
		_fail("expected 12 soldier models, found %d" % soldier_ids.size())
		return
	visual.call("set_faction_model", "army", 0)
	await process_frame
	if int(visual.call("get_model_count")) != 12:
		_fail("army faction model pool did not load")
		return
	for index in range(soldier_ids.size()):
		visual.call("set_faction_model", "army", index)
		await process_frame
		await process_frame
		if not _check_current_model(visual, soldier_ids[index]):
			return

	visual.call("set_faction_model", "republican_guard", 0)
	await process_frame
	if not _check_current_model(visual, soldier_ids[0]):
		return
	print("[CrowdNpcVisualTest] PASS: 24 city NPCs + 12 soldier models load with Idle/Walk/Run clips")
	quit(0)

func _fail(message: String) -> void:
	push_error("[CrowdNpcVisualTest] FAIL: " + message)
	quit(1)
