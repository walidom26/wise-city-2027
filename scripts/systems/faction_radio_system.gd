extends Node
## Private faction/gang radio transport. The backend chooses the room from the
## authenticated account's current membership; the client cannot select a room.

signal radio_state_changed(state: String, message: String)
signal channel_changed(channel_name: String, channel_type: String)
signal radio_activity_changed(active: bool)

const SAMPLE_RATE := 48000
const FRAME_SAMPLES := 480
const MIC_BUS := "Mic"

var connected := false
var microphone_open := false
var channel_id := ""
var channel_name := ""
var channel_type := ""
var _room: Object
var _audio_source: Object
var _audio_track: Object
var _mic_player: AudioStreamPlayer
var _mic_capture: AudioEffectCapture
var _mic_queue := PackedFloat32Array()
var _remote_audio: Array[Dictionary] = []
var _speaking := false
var _renew_clock := 0.0
var _access_check_clock := 0.0

func _ready() -> void:
    if not ApiClient.request_finished.is_connected(_on_api_request_finished):
        ApiClient.request_finished.connect(_on_api_request_finished)

func connect_radio() -> void:
    if connected:
        radio_state_changed.emit("connected", "أنت متصل باللاسلكي الخاص بعضويتك الحالية.")
        return
    if ApiClient.access_token.is_empty():
        radio_state_changed.emit("error", "سجّل الدخول أولاً لاستخدام اللاسلكي.")
        return
    if OS.has_feature("android") and not OS.get_granted_permissions().has("android.permission.RECORD_AUDIO"):
        OS.request_permissions()
        radio_state_changed.emit("permission", "اسمح باستخدام الميكروفون ثم اضغط اتصال اللاسلكي مرة أخرى.")
        return
    leave_radio()
    radio_state_changed.emit("connecting", "جارٍ التحقق من عضويتك وفتح قناة اللاسلكي...")
    ApiClient.fetch_private_radio_token()

func leave_radio() -> void:
    microphone_open = false
    _mic_queue.clear()
    if is_instance_valid(_mic_player):
        _mic_player.stop()
        _mic_player.queue_free()
    _mic_player = null
    _mic_capture = null
    if _audio_track != null and _audio_track.has_method("mute"):
        _audio_track.call("mute")
    _clear_remote_audio()
    if _room != null and _room.has_method("disconnect_from_room"):
        _room.call("disconnect_from_room")
    _room = null
    _audio_source = null
    _audio_track = null
    connected = false
    _renew_clock = 0.0
    _access_check_clock = 0.0
    channel_id = ""
    channel_name = ""
    channel_type = ""
    _set_speaking(false)
    radio_state_changed.emit("disconnected", "تم إغلاق اللاسلكي.")

func _process(delta: float) -> void:
    if connected:
        _renew_clock += delta
        _access_check_clock += delta
        if _access_check_clock >= 30.0:
            _access_check_clock = 0.0
            ApiClient.fetch_private_radio_access()
        if _renew_clock >= 120.0:
            _renew_clock = 0.0
            leave_radio()
            connect_radio()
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
            _audio_source.call("capture_frame", frame, SAMPLE_RATE, 1, frame.size())
    for stream_data in _remote_audio:
        var stream: Object = stream_data.get("stream")
        var playback: AudioStreamGeneratorPlayback = stream_data.get("playback")
        if stream != null and is_instance_valid(playback):
            stream.call("poll", playback)

func _on_api_request_finished(operation: String, success: bool, payload: Dictionary) -> void:
    if operation == "private_radio_access":
        if not connected:
            return
        if not success or str(payload.get("channel_id", "")) != channel_id:
            leave_radio()
            radio_state_changed.emit("revoked", "تم إغلاق اللاسلكي لأن عضويتك أو صلاحية قناتك تغيّرت.")
        return
    if operation != "private_radio_token":
        return
    if not success:
        radio_state_changed.emit("error", str(payload.get("detail", "تعذر فتح قناة اللاسلكي.")))
        return
    if not ClassDB.class_exists("LiveKitRoom") or not ClassDB.class_exists("LiveKitAudioSource") or not ClassDB.class_exists("LiveKitLocalAudioTrack"):
        radio_state_changed.emit("unavailable", "إضافة LiveKit غير موجودة في نسخة اللعبة؛ لم يتم تشغيل صوت وهمي.")
        return
    channel_id = str(payload.get("channel_id", ""))
    channel_name = str(payload.get("channel_name", "اللاسلكي"))
    channel_type = str(payload.get("channel_type", ""))
    channel_changed.emit(channel_name, channel_type)
    _room = ClassDB.instantiate("LiveKitRoom")
    if _room == null:
        radio_state_changed.emit("error", "تعذر إنشاء اتصال LiveKit.")
        return
    _room.connect("connected", Callable(self, "_on_room_connected"))
    _room.connect("disconnected", Callable(self, "_on_room_disconnected"))
    _room.connect("connection_failed", Callable(self, "_on_room_failed"))
    _room.connect("track_subscribed", Callable(self, "_on_track_subscribed"))
    _room.connect("track_unsubscribed", Callable(self, "_on_track_unsubscribed"))
    _room.connect("participant_disconnected", Callable(self, "_on_participant_disconnected"))
    _room.connect("data_received", Callable(self, "_on_room_data_received"))
    var started: bool = bool(_room.call("connect_to_room", str(payload.get("url", "")), str(payload.get("token", "")),
        {"auto_subscribe": true, "auto_reconnect": true}))
    if not started:
        radio_state_changed.emit("error", "تعذر بدء اتصال اللاسلكي.")

func _on_room_connected() -> void:
    _audio_source = ClassDB.class_call_static("LiveKitAudioSource", "create", SAMPLE_RATE, 1, 200)
    if _audio_source == null:
        radio_state_changed.emit("error", "تعذر إنشاء مصدر الميكروفون.")
        leave_radio()
        return
    _audio_track = ClassDB.class_call_static("LiveKitLocalAudioTrack", "create", "faction_radio_microphone", _audio_source)
    if _audio_track == null or not _setup_microphone_capture():
        radio_state_changed.emit("error", "تعذر تجهيز الميكروفون؛ لن يتم فتح اللاسلكي.")
        leave_radio()
        return
    if _audio_track.has_method("mute"):
        _audio_track.call("mute")
    var participant: Object = _room.call("get_local_participant")
    participant.call("publish_track", _audio_track, {})
    connected = true
    microphone_open = false
    _renew_clock = 0.0
    _access_check_clock = 0.0
    radio_state_changed.emit("connected", "اللاسلكي متصل. اضغط مطولاً على زر التحدث لإرسال صوتك.")

func _setup_microphone_capture() -> bool:
    var bus_index := AudioServer.get_bus_index(MIC_BUS)
    if bus_index < 0 or AudioServer.get_bus_effect_count(bus_index) == 0:
        return false
    _mic_capture = AudioServer.get_bus_effect(bus_index, 0) as AudioEffectCapture
    if _mic_capture == null:
        return false
    _mic_player = AudioStreamPlayer.new()
    _mic_player.name = "FactionRadioMicrophoneInput"
    _mic_player.stream = AudioStreamMicrophone.new()
    _mic_player.bus = MIC_BUS
    add_child(_mic_player)
    _mic_player.play()
    return true

func set_microphone_open(enabled: bool) -> void:
    if not connected or _audio_track == null:
        radio_state_changed.emit("error", "اتصل باللاسلكي أولاً.")
        return
    if enabled:
        if VoiceChatSystem.microphone_open:
            VoiceChatSystem.set_microphone_open(false)
        if VoiceInterviewSystem.microphone_enabled:
            VoiceInterviewSystem.set_microphone_enabled(false)
    microphone_open = enabled
    _mic_queue.clear()
    if enabled:
        if is_instance_valid(_mic_player) and not _mic_player.playing:
            _mic_player.play()
        if _audio_track.has_method("unmute"):
            _audio_track.call("unmute")
        radio_state_changed.emit("transmitting", "أنت تتحدث عبر اللاسلكي الآن.")
    else:
        if is_instance_valid(_mic_player):
            _mic_player.stop()
        if is_instance_valid(_mic_capture):
            _mic_capture.clear_buffer()
        if _audio_track.has_method("mute"):
            _audio_track.call("mute")
        _set_speaking(false)
        radio_state_changed.emit("connected", "تم إيقاف الإرسال. اضغط مطولاً للتحدث.")

func _set_speaking(value: bool) -> void:
    if _speaking == value:
        return
    _speaking = value
    if _room != null and connected:
        var participant: Object = _room.call("get_local_participant")
        participant.call("publish_data", JSON.stringify({"speaking": value}).to_utf8_buffer(), true, PackedStringArray(), "radio_activity")

func _on_room_data_received(data: PackedByteArray, _participant: Object, _kind: int, topic: String) -> void:
    if topic == "radio_activity":
        var parsed: Variant = JSON.parse_string(data.get_string_from_utf8())
        if parsed is Dictionary:
            radio_activity_changed.emit(bool(parsed.get("speaking", false)))

func _on_track_subscribed(track: Object, _publication: Object, participant: Object) -> void:
    if int(track.call("get_kind")) != 1 or not ClassDB.class_exists("LiveKitAudioStream"):
        return
    var audio_stream: Object = ClassDB.class_call_static("LiveKitAudioStream", "from_track", track)
    if audio_stream == null:
        return
    var generator := AudioStreamGenerator.new()
    generator.mix_rate = int(audio_stream.call("get_sample_rate"))
    generator.buffer_length = 0.25
    var player := AudioStreamPlayer.new()
    player.name = "FactionRadio_" + str(participant.call("get_identity"))
    player.stream = generator
    add_child(player)
    player.play()
    _remote_audio.append({"account_id": int(str(participant.call("get_identity"))), "stream": audio_stream, "player": player, "playback": player.get_stream_playback() as AudioStreamGeneratorPlayback})

func _on_track_unsubscribed(_track: Object, _publication: Object, participant: Object) -> void:
    if participant == null:
        return
    _remove_remote_audio_for_account(int(str(participant.call("get_identity"))))

func _on_participant_disconnected(participant: Object) -> void:
    if participant == null:
        return
    _remove_remote_audio_for_account(int(str(participant.call("get_identity"))))

func _remove_remote_audio_for_account(account_id: int) -> void:
    for index in range(_remote_audio.size() - 1, -1, -1):
        var entry: Dictionary = _remote_audio[index]
        if int(entry.get("account_id", 0)) != account_id:
            continue
        var stream: Object = entry.get("stream")
        var player: AudioStreamPlayer = entry.get("player")
        if stream != null and stream.has_method("close"):
            stream.call("close")
        if is_instance_valid(player):
            player.stop()
            player.queue_free()
        _remote_audio.remove_at(index)

func _clear_remote_audio() -> void:
    for entry in _remote_audio:
        var stream: Object = entry.get("stream")
        var player: AudioStreamPlayer = entry.get("player")
        if stream != null and stream.has_method("close"):
            stream.call("close")
        if is_instance_valid(player):
            player.stop()
            player.queue_free()
    _remote_audio.clear()

func _on_room_disconnected() -> void:
    connected = false
    _clear_remote_audio()
    microphone_open = false
    if is_instance_valid(_mic_player):
        _mic_player.stop()
    _set_speaking(false)
    radio_state_changed.emit("disconnected", "انقطع اتصال اللاسلكي.")

func _on_room_failed(error: String) -> void:
    connected = false
    _clear_remote_audio()
    microphone_open = false
    if is_instance_valid(_mic_player):
        _mic_player.stop()
    _set_speaking(false)
    radio_state_changed.emit("error", "فشل اتصال اللاسلكي: " + error)

func _notification(what: int) -> void:
    if (what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_WM_CLOSE_REQUEST) and microphone_open and connected:
        set_microphone_open(false)
