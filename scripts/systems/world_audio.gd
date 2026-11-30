extends Node
## V46: low-volume ambient city sound bed. Kept separate from vehicle audio.
var _player: AudioStreamPlayer

func _ready() -> void:
    var city_stream := AudioStreamWAV.load_from_file("res://assets/audio/world/city_ambience_loop.wav")
    if city_stream == null:
        push_warning("Optional city ambience could not be loaded; continuing without it.")
        return
    _player = AudioStreamPlayer.new()
    _player.name = "CityAmbience"
    var loop_stream := city_stream.duplicate() as AudioStreamWAV
    loop_stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
    _player.stream = loop_stream
    _player.volume_db = -25.0
    add_child(_player)
    _player.play()
