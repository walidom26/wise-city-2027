extends Node3D
## Lightweight visual controller for licensed rigged NPC GLBs.
## Civilian crowds use casual + worker models; faction spawners can select soldiers.

const CASUAL_ROOT := "res://assets/models/user_pack/vinish_casual_people/"
const CASUAL_MODEL_IDS := PackedStringArray([
	"man-in-hoodie",
	"woman-in-summer-dress",
	"man-in-shorts-and-cap",
	"woman-in-denim-jacket",
	"man-in-flannel-shirt",
	"woman-in-oversized-sweater",
	"older-man-in-cardigan",
	"woman-in-puffer-jacket",
	"man-with-backpack",
	"woman-in-dungarees",
	"man-in-polo-shirt",
	"woman-in-tracksuit"
])
const VINISH_PACK_ROOT := "res://assets/models/user_pack/vinish_assets/"

var _model_paths := PackedStringArray()
var _variant := -1
var _model: Node3D
var _animation_player: AnimationPlayer
var _active_clip := ""

func _ready() -> void:
	if _model_paths.is_empty():
		set_model_pool("city")
	if _variant < 0:
		_variant = 0
	_load_model()

func set_variant(value: int) -> void:
	if _model_paths.is_empty():
		set_model_pool("city")
	if _model_paths.is_empty():
		return
	var next_variant := posmod(value, _model_paths.size())
	if _variant == next_variant and is_instance_valid(_model):
		return
	_variant = next_variant
	if is_inside_tree():
		_load_model()

func set_model_pool(pool_id: String) -> void:
	_model_paths.clear()
	var pool := pool_id.strip_edges().to_lower()
	if pool in ["city", "civilian", "workers"]:
		for model_id in CASUAL_MODEL_IDS:
			var path := CASUAL_ROOT + model_id + ".glb"
			if FileAccess.file_exists(path):
				_model_paths.append(path)
	if pool in ["city", "workers"]:
		_append_pack_paths("workers_and_jobs")
	elif pool in ["army", "republican_guard", "soldiers"]:
		_append_pack_paths("soldiers")
	if _model_paths.is_empty():
		push_warning("[CrowdNpcVisual] No models available for pool: " + pool)
		return
	_variant = clampi(_variant, 0, _model_paths.size() - 1)
	if is_inside_tree():
		_load_model()

func set_faction_model(faction_id: String, variant: int = 0) -> void:
	var faction := faction_id.strip_edges().to_lower()
	if faction in ["army", "republican_guard", "republican guard"]:
		set_model_pool("soldiers")
	elif faction in ["ems", "mechanic", "taxi", "security"]:
		set_model_pool("workers")
	else:
		set_model_pool("city")
	set_variant(variant)

func set_motion(speed: float, grounded: bool = true) -> void:
	if not is_instance_valid(_animation_player):
		return
	var clip := "Idle"
	if grounded and speed > 2.15:
		clip = "Run"
	elif grounded and speed > 0.08:
		clip = "Walk"
	_play_clip(clip)

func set_animation_state(state: String) -> void:
	var normalized := state.strip_edges().to_lower()
	match normalized:
		"run":
			_play_clip("Run")
		"walk":
			_play_clip("Walk")
		_:
			_play_clip("Idle")

func get_model_id() -> String:
	if _variant < 0 or _variant >= _model_paths.size():
		return ""
	return _model_paths[_variant].get_file().get_basename()

func get_model_path() -> String:
	if _variant < 0 or _variant >= _model_paths.size():
		return ""
	return _model_paths[_variant]

func get_model_count() -> int:
	return _model_paths.size()

func _append_pack_paths(pack_id: String) -> void:
	var manifest_path := VINISH_PACK_ROOT + pack_id + "/manifest.json"
	if not FileAccess.file_exists(manifest_path):
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(manifest_path))
	if not parsed is Dictionary:
		push_warning("[CrowdNpcVisual] Invalid pack manifest: " + manifest_path)
		return
	for asset in parsed.get("assets", []):
		var path := "res://" + str(asset.get("file", ""))
		if FileAccess.file_exists(path):
			_model_paths.append(path)

func _load_model() -> void:
	if is_instance_valid(_model):
		_model.queue_free()
	_model = null
	_animation_player = null
	_active_clip = ""
	if _variant < 0 or _variant >= _model_paths.size():
		return
	var model_path := _model_paths[_variant]
	var packed := load(model_path) as PackedScene
	if packed == null:
		push_warning("[CrowdNpcVisual] Could not load NPC model: " + model_path)
		return
	_model = packed.instantiate() as Node3D
	if _model == null:
		push_warning("[CrowdNpcVisual] NPC GLB did not instantiate as Node3D: " + model_path)
		return
	_model.name = "NPC_" + model_path.get_file().get_basename()
	# Source packs face +Z; the pedestrian controller faces Godot's -Z.
	_model.rotation.y = PI
	add_child(_model)
	_animation_player = find_child("AnimationPlayer", true, false) as AnimationPlayer
	if _animation_player == null:
		push_warning("[CrowdNpcVisual] No AnimationPlayer found in: " + model_path)
		return
	_play_clip("Idle")

func _play_clip(requested: String) -> void:
	if not is_instance_valid(_animation_player):
		return
	var resolved := ""
	for clip_name in _animation_player.get_animation_list():
		if str(clip_name).to_lower() == requested.to_lower():
			resolved = str(clip_name)
			break
	if resolved.is_empty() or resolved == _active_clip:
		return
	_active_clip = resolved
	_animation_player.play(resolved)
