extends Node
## Shared proximity voice. Radio remains a separate, membership-authorized room.
signal voice_state_changed(state: String, message: String)
signal speaker_changed(account_id: int, speaking: bool)

const SAMPLE_RATE := 48000
const FRAME_SAMPLES := 480
const MIC_BUS := "Mic"
const VOICE_RANGE_METERS := 24.0
const TOKEN_RENEW_SECONDS := 480.0

var connected := false
var microphone_open := false
var local_account_id := 0
var _room: Object
var _audio_source: Object
var _audio_track: Object
var _mic_player: AudioStreamPlayer
var _mic_capture: AudioEffectCapture
var _audio_processor: Object
var _mic_queue := PackedFloat32Array()
var _remote_audio: Dictionary = {}
var _remote_nodes: Dictionary = {}
var _speakers: Dictionary = {}
var _speaking := false
var _renew_clock := 0.0

func _ready() -> void:
    if not ApiClient.request_finished.is_connected(_on_api_request_finished):
        ApiClient.request_finished.connect(_on_api_request_finished)

func connect_proximity() -> void:
    if connected:
        voice_state_changed.emit("connected", "الصوت القريب متصل.")
        return
    if ApiClient.access_token.is_empty():
        voice_state_changed.emit("error", "سجّل الدخول أولاً لاستخدام الصوت القريب.")
        return
    if OS.has_feature("android") and not OS.get_granted_permissions().has("android.permission.RECORD_AUDIO"):
        OS.request_permissions()
        voice_state_changed.emit("permission", "اسمح باستخدام الميكروفون ثم أعد الاتصال.")
        return
    disconnect_proximity()
    voice_state_changed.emit("connecting", "جارٍ الاتصال بقناة الصوت القريب للمدينة...")
    var err: Error = ApiClient.fetch_proximity_voice_token()
    if err != OK:
        voice_state_changed.emit("error", "تعذر طلب اتصال الصوت: " + error_string(err))

func disconnect_proximity() -> void:
    if _speaking:
        _set_speaking(false)
    microphone_open = false
    _mic_queue.clear()
    if is_instance_valid(_mic_player):
        _mic_player.stop()
        _mic_player.queue_free()
    _mic_player = null
    _mic_capture = null
    _audio_processor = null
    _clear_speakers()
    if _audio_track != null and _audio_track.has_method("mute"):
        _audio_track.call("mute")
    if _room != null and _room.has_method("disconnect_from_room"):
        _room.call("disconnect_from_room")
    _room = null
    _audio_source = null
    _audio_track = null
    connected = false
    _speaking = false
    local_account_id = 0
    for account_key in _remote_audio.keys():
        _close_remote_audio(int(account_key))
    voice_state_changed.emit("disconnected", "تم إيقاف الصوت القريب.")

func set_microphone_open(enabled: bool) -> void:
    if not enabled:
        microphone_open = false
        _mic_queue.clear()
        if is_instance_valid(_mic_player):
            _mic_player.stop()
        if is_instance_valid(_mic_capture):
            _mic_capture.clear_buffer()
        if _audio_track != null and _audio_track.has_method("mute"):
            _audio_track.call("mute")
        _set_speaking(false)
        if connected:
            voice_state_changed.emit("connected", "الميكروفون مكتوم.")
        return
    if not connected or _audio_track == null:
        voice_state_changed.emit("error", "اتصل بالصوت القريب أولاً.")
        return
    if FactionRadioSystem.microphone_open:
        FactionRadioSystem.set_microphone_open(false)
    if VoiceInterviewSystem.microphone_enabled:
        VoiceInterviewSystem.set_microphone_enabled(false)
    if OS.has_feature("android") and not OS.get_granted_permissions().has("android.permission.RECORD_AUDIO"):
        OS.request_permissions()
        voice_state_changed.emit("permission", "اسمح باستخدام الميكروفون ثم اضغط مطولاً مرة أخرى.")
        return
    if not is_instance_valid(_mic_player) or not is_instance_valid(_mic_capture):
        voice_state_changed.emit("error", "التقاط الميكروفون غير جاهز.")
        return
    microphone_open = true
    _mic_queue.clear()
    _mic_capture.clear_buffer()
    if not _mic_player.playing:
        _mic_player.play()
    if _audio_track.has_method("unmute"):
        _audio_track.call("unmute")
    voice_state_changed.emit("transmitting", "أنت تتحدث بالصوت القريب.")

func register_remote_player(account_id: int, remote: Node3D) -> void:
    if account_id <= 0 or not is_instance_valid(remote):
        return
    _remote_nodes[account_id] = remote
    if bool(_speakers.get(account_id, false)):
        speaker_changed.emit(account_id, true)
    if _remote_audio.has(account_id):
        _attach_remote_audio(account_id)

func unregister_remote_player(account_id: int) -> void:
    _remote_nodes.erase(account_id)
    if _speakers.has(account_id):
        _speakers.erase(account_id)
        speaker_changed.emit(account_id, false)
    _close_remote_audio(account_id)

func _process(delta: float) -> void:
    if connected:
        _renew_clock += delta
        if _renew_clock >= TOKEN_RENEW_SECONDS:
            _renew_clock = 0.0
            disconnect_proximity()
            connect_proximity()
            return
    if microphone_open and connected and is_instance_valid(_mic_capture) and _audio_source != null:
        var stereo: PackedVector2Array = _mic_capture.get_buffer(FRAME_SAMPLES)
        for sample in stereo:
            _mic_queue.append((sample.x + sample.y) * 0.5)
        while _mic_queue.size() >= FRAME_SAMPLES:
            var frame := PackedFloat32Array()
            frame.resize(FRAME_SAMPLES)
            for i in range(FRAME_SAMPLES):
                frame[i] = _mic_queue[i]
            _mic_queue = _mic_queue.slice(FRAME_SAMPLES)
            var rms := 0.0
            for sample in frame:
                rms += sample * sample
            rms = sqrt(rms / float(frame.size()))
            _set_speaking(rms > 0.012)
            var outgoing := frame
            if _audio_processor != null:
                outgoing = _audio_processor.call("process_stream", frame, SAMPLE_RATE, 1)
                if outgoing.is_empty():
                    continue
            _audio_source.call("capture_frame", outgoing, SAMPLE_RATE, 1, outgoing.size())
    for account_key in _remote_audio.keys():
        var account_id := int(account_key)
        var entry: Dictionary = _remote_audio[account_key]
        var stream: Object = entry.get("stream")
        var playback: AudioStreamGeneratorPlayback = entry.get("playback")
        if stream != null and is_instance_valid(playback):
            stream.call("poll", playback)
        var audio_player: AudioStreamPlayer3D = entry.get("player")
        var remote: Node3D = _remote_nodes.get(account_id)
        if is_instance_valid(audio_player) and is_instance_valid(remote) and audio_player.get_parent() != remote:
            _attach_remote_audio(account_id)

func _on_api_request_finished(operation: String, success: bool, payload: Dictionary) -> void:
    if operation != "proximity_voice_token":
        return
    if not success:
        voice_state_changed.emit("error", str(payload.get("detail", "تعذر الحصول على رمز الصوت القريب.")))
        return
    if not ClassDB.class_exists("LiveKitRoom") or not ClassDB.class_exists("LiveKitAudioSource") or not ClassDB.class_exists("LiveKitLocalAudioTrack") or not ClassDB.class_exists("LiveKitAudioStream"):
        voice_state_changed.emit("unavailable", "إضافة Godot LiveKit غير مثبتة في ملفات اللعبة؛ لم يتم تشغيل صوت وهمي.")
        return
    local_account_id = int(payload.get("account_id", 0))
    _room = ClassDB.instantiate("LiveKitRoom")
    if _room == null:
        voice_state_changed.emit("error", "تعذر إنشاء غرفة الصوت.")
        return
    _room.connect("connected", Callable(self, "_on_room_connected"))
    _room.connect("disconnected", Callable(self, "_on_room_disconnected"))
    _room.connect("connection_failed", Callable(self, "_on_room_failed"))
    _room.connect("track_subscribed", Callable(self, "_on_track_subscribed"))
    _room.connect("track_unsubscribed", Callable(self, "_on_track_unsubscribed"))
    _room.connect("participant_disconnected", Callable(self, "_on_participant_disconnected"))
    _room.connect("data_received", Callable(self, "_on_room_data_received"))
    var started: bool = bool(_room.call("connect_to_room", str(payload.get("url", "")), str(payload.get("token", "")), {"auto_subscribe": true, "auto_reconnect": true}))
    if not started:
        voice_state_changed.emit("error", "تعذر بدء اتصال الصوت القريب.")

func _on_room_connected() -> void:
    _audio_source = ClassDB.class_call_static("LiveKitAudioSource", "create", SAMPLE_RATE, 1, 200)
    if _audio_source == null:
        voice_state_changed.emit("error", "تعذر إنشاء مصدر الصوت.")
        disconnect_proximity()
        return
    _audio_track = ClassDB.class_call_static("LiveKitLocalAudioTrack", "create", "proximity_microphone", _audio_source)
    if _audio_track == null or not _setup_microphone_capture():
        voice_state_changed.emit("error", "تعذر تجهيز التقاط الميكروفون.")
        disconnect_proximity()
        return
    _audio_track.call("mute")
    var local_participant: Object = _room.call("get_local_participant")
    local_participant.call("publish_track", _audio_track, {})
    connected = true
    microphone_open = false
    _renew_clock = 0.0
    voice_state_changed.emit("connected", "الصوت القريب متصل. اضغط مطولاً للتحدث.")

func _setup_microphone_capture() -> bool:
    var bus_index := AudioServer.get_bus_index(MIC_BUS)
    if bus_index < 0 or AudioServer.get_bus_effect_count(bus_index) == 0:
        return false
    _mic_capture = AudioServer.get_bus_effect(bus_index, 0) as AudioEffectCapture
    if _mic_capture == null:
        return false
    _mic_player = AudioStreamPlayer.new()
    _mic_player.name = "ProximityMicrophoneInput"
    _mic_player.stream = AudioStreamMicrophone.new()
    _mic_player.bus = MIC_BUS
    add_child(_mic_player)
    if ClassDB.class_exists("LiveKitAudioProcessingModule"):
        _audio_processor = ClassDB.class_call_static("LiveKitAudioProcessingModule", "create", {
            "noise_suppression": true,
            "high_pass_filter": true,
            "auto_gain_control": true,
        })
    return true

func _set_speaking(value: bool) -> void:
    if _speaking == value:
        return
    _speaking = value
    if _room != null and connected:
        var local_participant: Object = _room.call("get_local_participant")
        local_participant.call("publish_data", JSON.stringify({"speaking": value}).to_utf8_buffer(), true, PackedStringArray(), "voice_activity")
    speaker_changed.emit(local_account_id, value)

func _on_room_data_received(data: PackedByteArray, participant: Object, _kind: int, topic: String) -> void:
    if topic != "voice_activity" or participant == null:
        return
    var parsed: Variant = JSON.parse_string(data.get_string_from_utf8())
    if parsed is Dictionary:
        var account_id := int(str(participant.call("get_identity")))
        if account_id > 0:
            var speaking := bool(parsed.get("speaking", false))
            _speakers[account_id] = speaking
            speaker_changed.emit(account_id, speaking)

func _on_track_subscribed(track: Object, _publication: Object, participant: Object) -> void:
    if int(track.call("get_kind")) != 1:
        return
    var account_id := int(str(participant.call("get_identity")))
    if account_id <= 0 or not ClassDB.class_exists("LiveKitAudioStream"):
        return
    var audio_stream: Object = ClassDB.class_call_static("LiveKitAudioStream", "from_track", track)
    if audio_stream == null:
        return
    _close_remote_audio(account_id)
    var generator := AudioStreamGenerator.new()
    generator.mix_rate = int(audio_stream.call("get_sample_rate"))
    generator.buffer_length = 0.25
    var audio_player := AudioStreamPlayer3D.new()
    audio_player.name = "ProximityVoice_" + str(account_id)
    audio_player.stream = generator
    audio_player.max_distance = VOICE_RANGE_METERS
    audio_player.unit_size = 2.0
    audio_player.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
    _remote_audio[account_id] = {"stream": audio_stream, "player": audio_player, "playback": null}
    _attach_remote_audio(account_id)
    audio_player.play()
    _remote_audio[account_id]["playback"] = audio_player.get_stream_playback() as AudioStreamGeneratorPlayback

func _attach_remote_audio(account_id: int) -> void:
    if not _remote_audio.has(account_id):
        return
    var entry: Dictionary = _remote_audio[account_id]
    var audio_player: AudioStreamPlayer3D = entry.get("player")
    if not is_instance_valid(audio_player):
        return
    var remote: Node3D = _remote_nodes.get(account_id)
    if is_instance_valid(remote):
        if audio_player.get_parent() != remote:
            if audio_player.get_parent() != null:
                audio_player.reparent(remote)
            else:
                remote.add_child(audio_player)
        audio_player.position = Vector3(0.0, 1.35, 0.0)
    else:
        var scene := get_tree().current_scene
        if is_instance_valid(scene) and audio_player.get_parent() == null:
            scene.add_child(audio_player)
        if is_instance_valid(scene):
            audio_player.global_position = Vector3.ZERO

func _on_track_unsubscribed(_track: Object, _publication: Object, participant: Object) -> void:
    if participant != null:
        var account_id := int(str(participant.call("get_identity")))
        _speakers.erase(account_id)
        speaker_changed.emit(account_id, false)
        _close_remote_audio(account_id)

func _on_participant_disconnected(participant: Object) -> void:
    if participant == null:
        return
    var account_id := int(str(participant.call("get_identity")))
    if account_id > 0:
        _speakers.erase(account_id)
        speaker_changed.emit(account_id, false)
        _close_remote_audio(account_id)

func _clear_speakers() -> void:
    for speaker_key in _speakers.keys():
        speaker_changed.emit(int(speaker_key), false)
    _speakers.clear()

func _close_remote_audio(account_id: int) -> void:
    if not _remote_audio.has(account_id):
        return
    var entry: Dictionary = _remote_audio[account_id]
    var stream: Object = entry.get("stream")
    var audio_player: AudioStreamPlayer3D = entry.get("player")
    if stream != null and stream.has_method("close"):
        stream.call("close")
    if is_instance_valid(audio_player):
        audio_player.stop()
        audio_player.queue_free()
    _remote_audio.erase(account_id)

func _on_room_disconnected() -> void:
    connected = false
    microphone_open = false
    _set_speaking(false)
    _clear_speakers()
    if is_instance_valid(_mic_player):
        _mic_player.stop()
    for account_key in _remote_audio.keys():
        var account_id := int(account_key)
        speaker_changed.emit(account_id, false)
        _close_remote_audio(account_id)
    voice_state_changed.emit("disconnected", "انقطع اتصال الصوت القريب.")

func _on_room_failed(error: String) -> void:
    connected = false
    microphone_open = false
    _set_speaking(false)
    _clear_speakers()
    if is_instance_valid(_mic_player):
        _mic_player.stop()
    if _audio_track != null and _audio_track.has_method("mute"):
        _audio_track.call("mute")
    voice_state_changed.emit("error", "فشل اتصال الصوت القريب: " + error)

func _notification(what: int) -> void:
    if what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_WM_CLOSE_REQUEST:
        set_microphone_open(false)
