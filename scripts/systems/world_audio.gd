extends Node
## V49: adaptive ambient sound bed for time-of-day and server-authoritative weather.
## The city ambience sample is optional; gameplay must continue if audio is unavailable.

const AMBIENCE_PATH := "res://assets/audio/world/city_ambience_loop.wav"
const DAY_VOLUME_DB := -25.0
const NIGHT_VOLUME_DB := -22.0
const RAIN_VOLUME_DB := -28.0
const STORM_VOLUME_DB := -32.0

var _player: AudioStreamPlayer
var _target_volume_db := DAY_VOLUME_DB
var _current_volume_db := DAY_VOLUME_DB
var _world_hour := 12.0
var _weather := "clear"

func _ready() -> void:
	var city_stream := AudioStreamWAV.load_from_file(AMBIENCE_PATH)
	if city_stream == null:
		push_warning("Optional city ambience could not be loaded; continuing without it.")
		return
	_player = AudioStreamPlayer.new()
	_player.name = "CityAmbience"
	var loop_stream := city_stream.duplicate() as AudioStreamWAV
	loop_stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
	_player.stream = loop_stream
	_player.volume_db = DAY_VOLUME_DB
	_player.bus = "Master"
	add_child(_player)
	_player.play()

## Called with the same authoritative clock/weather state used by the world visuals.
func set_world_state(hour: float, weather: String) -> void:
	_world_hour = fposmod(hour, 24.0)
	_weather = weather.strip_edges().to_lower()
	var night_factor := 1.0 - clampf(sin((_world_hour - 6.0) * PI / 12.0) * 0.5 + 0.5, 0.0, 1.0)
	_target_volume_db = lerpf(DAY_VOLUME_DB, NIGHT_VOLUME_DB, night_factor)
	match _weather:
		"rain", "snow", "fog":
			_target_volume_db = minf(_target_volume_db, RAIN_VOLUME_DB)
		"storm":
			_target_volume_db = STORM_VOLUME_DB
		_:
			pass

func _process(delta: float) -> void:
	if not is_instance_valid(_player):
		return
	_current_volume_db = lerpf(_current_volume_db, _target_volume_db, 1.0 - exp(-1.8 * delta))
	_player.volume_db = _current_volume_db
	if not _player.playing:
		_player.play()
