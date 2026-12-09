extends Node

signal voice_state_changed(state: String, message: String)
signal speaking_changed(account_id: int, speaking: bool)
signal world_voice_state_changed(state: String, message: String)
signal radio_state_changed(state: String, message: String)

const SAMPLE_RATE := 48000
const FRAME_SAMPLES := 480
const MIC_BUS := "Mic"

var active_recruitment_id := 0
var active_room := ""
var voice_connected := false
var microphone_enabled := false
var world_voice_mode := false
var world_voice_requested := false
var radio_voice_mode := false
var radio_voice_requested := false
var active_radio_channel := ""

var _room: Object
var _audio_source: Object
var _audio_track: Object
var _mic_player: AudioStreamPlayer
var _mic_capture: AudioEffectCapture
var _audio_processor: Object
var _mic_queue := PackedFloat32Array()
var _remote_audio: Array[Dictionary] = []
var _speaking := false

func _ready() -> void:
    if not ApiClient.request_finished.is_connected(_on_api_request_finished):
        ApiClient.request_finished.connect(_on_api_request_finished)

func connect_world_voice() -> void:
    if ApiClient.access_token.is_empty():
        world_voice_state_changed.emit("error", "سجّل الدخول أولاً لاستخدام صوت المدينة.")
        return
    if voice_connected and world_voice_mode:
        return
    if OS.has_feature("android") and not OS.get_granted_permissions().has("android.permission.RECORD_AUDIO"):
        OS.request_permissions()
        world_voice_state_changed.emit("permission", "اسمح باستخدام الميكروفون ثم اضغط للتحدث مجدداً.")
        return
    if voice_connected:
        leave_interview()
    world_voice_mode = true
    world_voice_state_changed.emit("connecting", "جارٍ الاتصال بقناة صوت المدينة...")
    var request_error: Error = ApiClient.fetch_world_voice_token()
    if request_error != OK:
        world_voice_state_changed.emit("error", "تعذر طلب قناة الصوت: " + error_string(request_error))

func set_world_push_to_talk(pressed: bool) -> void:
    world_voice_requested = pressed
    if not world_voice_mode or not voice_connected:
        if pressed and not world_voice_mode:
            connect_world_voice()
        return
    set_microphone_enabled(pressed)
    world_voice_state_changed.emit("talking" if pressed else "connected", "أنت تتحدث الآن" if pressed else "قناة المدينة متصلة — اضغط مطولاً للتحدث.")

func _process(delta: float) -> void:
    if microphone_enabled and voice_connected and is_instance_valid(_mic_capture) and _audio_source != null:
        var stereo: PackedVector2Array = _mic_capture.get_buffer(FRAME_SAMPLES)
        for sample in stereo:
            _mic_queue.append((sample.x + sample.y) * 0.5)
        while _mic_queue.size() >= FRAME_SAMPLES:
            var frame := PackedFloat32Array()
            frame.resize(FRAME_SAMPLES)
            for index in range(FRAME_SAMPLES):
                frame[index] = _mic_queue[index]
            _mic_queue = _mic_queue.slice(FRAME_SAMPLES)
            _publish_microphone_frame(frame)
    for stream_data in _remote_audio:
        var stream: Object = stream_data.get("stream")
        var playback: AudioStreamGeneratorPlayback = stream_data.get("playback")
        if stream != null and is_instance_valid(playback):
            stream.call("poll", playback)

func connect_radio_channel(channel_id: String) -> void:
    var clean := channel_id.strip_edges()
    if clean.is_empty() or ApiClient.access_token.is_empty():
        radio_state_changed.emit("error", "سجّل الدخول واختر تردداً لاسلكياً صالحاً.")
        return
    if voice_connected and radio_voice_mode and active_radio_channel == clean:
        radio_state_changed.emit("connected", "اللاسلكي متصل — اضغط مطولاً للتحدث.")
        return
    if OS.has_feature("android") and not OS.get_granted_permissions().has("android.permission.RECORD_AUDIO"):
        OS.request_permissions()
        radio_state_changed.emit("permission", "اسمح باستخدام الميكروفون ثم اضغط اللاسلكي مجدداً.")
        return
    if voice_connected:
        leave_interview()
    radio_voice_mode = true
    active_radio_channel = clean
    radio_state_changed.emit("connecting", "جارٍ الاتصال بالتردد اللاسلكي...")
    var request_error: Error = ApiClient.fetch_radio_token(clean)
    if request_error != OK:
        radio_state_changed.emit("error", "تعذر طلب التردد: " + error_string(request_error))

func set_radio_push_to_talk(pressed: bool) -> void:
    radio_voice_requested = pressed
    if not radio_voice_mode or not voice_connected:
        if pressed and not radio_voice_mode and not active_radio_channel.is_empty():
            connect_radio_channel(active_radio_channel)
        return
    set_microphone_enabled(pressed)
    radio_state_changed.emit("talking" if pressed else "connected",
        "ترسل على اللاسلكي الآن" if pressed else "اللاسلكي جاهز — اضغط مطولاً للإرسال.")

func leave_radio() -> void:
    if radio_voice_mode:
        leave_interview()

func join_interview(recruitment_id: int) -> void:
    if recruitment_id <= 0:
        voice_state_changed.emit("error", "رقم المقابلة غير صالح.")
        return
    if OS.has_feature("android") and not OS.get_granted_permissions().has("android.permission.RECORD_AUDIO"):
        OS.request_permissions()
        voice_state_changed.emit("permission", "اسمح باستخدام الميكروفون ثم اضغط الانضمام مرة أخرى.")
        return
    if not ClassDB.class_exists("LiveKitRoom") or not ClassDB.class_exists("LiveKitAudioSource") or not ClassDB.class_exists("LiveKitLocalAudioTrack") or not ClassDB.class_exists("LiveKitAudioStream"):
        voice_state_changed.emit("unavailable", "إضافة Godot LiveKit غير موجودة في نسخة اللعبة.")
        return
    leave_interview()
    active_recruitment_id = recruitment_id
    voice_state_changed.emit("connecting", "جارٍ طلب رمز غرفة المقابلة...")
    ApiClient.fetch_faction_interview_voice_token(recruitment_id)

func set_microphone_enabled(enabled: bool) -> void:
    if not voice_connected or _audio_track == null:
        voice_state_changed.emit("error", "لا توجد قناة صوتية متصلة.")
        return
    microphone_enabled = enabled
    _mic_queue.clear()
    if enabled:
        if is_instance_valid(_mic_player) and not _mic_player.playing:
            _mic_player.play()
        if _audio_track.has_method("unmute"):
            _audio_track.call("unmute")
        voice_state_changed.emit("connected", "الميكروفون مفتوح — يمكنك التحدث.")
    else:
        if is_instance_valid(_mic_player):
            _mic_player.stop()
        if _audio_track.has_method("mute"):
            _audio_track.call("mute")
        _set_speaking(false)
        voice_state_changed.emit("muted", "الميكروفون مكتوم.")

func leave_interview() -> void:
    if voice_connected:
        set_microphone_enabled(false)
    _set_speaking(false)
    for stream_data in _remote_audio:
        var stream: Object = stream_data.get("stream")
        var player: AudioStreamPlayer = stream_data.get("player")
        if stream != null and stream.has_method("close"):
            stream.call("close")
        if is_instance_valid(player):
            player.stop()
            player.queue_free()
    _remote_audio.clear()
    if is_instance_valid(_mic_player):
        _mic_player.stop()
        _mic_player.queue_free()
    _mic_player = null
    _mic_capture = null
    _audio_source = null
    _audio_track = null
    _audio_processor = null
    if _room != null:
        if _room.has_method("disconnect_from_room"):
            _room.call("disconnect_from_room")
    _room = null
    voice_connected = false
    microphone_enabled = false
    active_room = ""
    active_recruitment_id = 0
    world_voice_mode = false
    world_voice_requested = false
    radio_voice_mode = false
    radio_voice_requested = false
    active_radio_channel = ""
    voice_state_changed.emit("disconnected", "غادرت غرفة المقابلة.")
    world_voice_state_changed.emit("disconnected", "انقطع اتصال صوت المدينة.")
    radio_state_changed.emit("disconnected", "انقطع اتصال اللاسلكي.")

func _on_api_request_finished(operation: String, success: bool, payload: Dictionary) -> void:
    var is_world_voice := operation == "world_voice_token"
    var is_radio_voice := operation == "radio_token"
    if not is_world_voice and not is_radio_voice and operation != "faction_interview_voice_token":
        return
    if not success:
        var failure_message := str(payload.get("detail", "تعذر الحصول على رمز الصوت."))
        if is_world_voice:
            world_voice_state_changed.emit("error", failure_message)
        elif is_radio_voice:
            radio_state_changed.emit("error", failure_message)
        else:
            voice_state_changed.emit("error", failure_message)
        return
    world_voice_mode = is_world_voice
    radio_voice_mode = is_radio_voice
    if is_radio_voice:
        active_radio_channel = str(payload.get("channel_id", active_radio_channel))
        radio_state_changed.emit("connecting", "تم إصدار رمز اللاسلكي؛ جارٍ فتح التردد...")
    if is_world_voice:
        active_recruitment_id = 0
        world_voice_state_changed.emit("connecting", "تم إصدار رمز صوت المدينة؛ جارٍ فتح القناة...")
    if not ClassDB.class_exists("LiveKitRoom"):
        if world_voice_mode:
            world_voice_state_changed.emit("unavailable", "إضافة Godot LiveKit غير محملة؛ صوت المدينة غير متاح في هذه النسخة.")
        elif radio_voice_mode:
            radio_state_changed.emit("unavailable", "إضافة Godot LiveKit غير محملة؛ اللاسلكي غير متاح في هذه النسخة.")
        else:
            voice_state_changed.emit("unavailable", "إضافة Godot LiveKit غير محملة؛ لم يتم الادعاء بوجود اتصال صوتي.")
        return
    active_room = str(payload.get("room", ""))
    _room = ClassDB.instantiate("LiveKitRoom")
    if _room == null:
        if world_voice_mode:
            world_voice_state_changed.emit("error", "تعذر إنشاء غرفة LiveKit.")
        elif radio_voice_mode:
            radio_state_changed.emit("error", "تعذر إنشاء غرفة اللاسلكي.")
        else:
            voice_state_changed.emit("error", "تعذر إنشاء غرفة LiveKit.")
        return
    _room.connect("connected", Callable(self, "_on_room_connected"))
    _room.connect("disconnected", Callable(self, "_on_room_disconnected"))
    _room.connect("connection_failed", Callable(self, "_on_room_connection_failed"))
    _room.connect("track_subscribed", Callable(self, "_on_track_subscribed"))
    _room.connect("data_received", Callable(self, "_on_room_data_received"))
    var started: bool = bool(_room.call("connect_to_room", str(payload.get("url", "")),
        str(payload.get("token", "")), {"auto_subscribe": true, "auto_reconnect": true}))
    if not started:
        if world_voice_mode:
            world_voice_state_changed.emit("error", "تعذر بدء اتصال LiveKit.")
        else:
            voice_state_changed.emit("error", "تعذر بدء اتصال LiveKit.")

func _on_room_connected() -> void:
    _audio_source = ClassDB.class_call_static("LiveKitAudioSource", "create", SAMPLE_RATE, 1, 200)
    if _audio_source == null:
        if world_voice_mode:
            world_voice_state_changed.emit("error", "تعذر إنشاء مصدر ميكروفون صوت المدينة.")
        else:
            voice_state_changed.emit("error", "تعذر إنشاء مصدر الميكروفون.")
        _room.call("disconnect_from_room")
        return
    var microphone_track_name := "world_microphone" if world_voice_mode else ("radio_microphone" if radio_voice_mode else "interview_microphone")
    _audio_track = ClassDB.class_call_static("LiveKitLocalAudioTrack", "create", microphone_track_name, _audio_source)
    if _audio_track == null or not _setup_microphone_capture():
        voice_connected = false
        if world_voice_mode:
            world_voice_state_changed.emit("error", "تعذر تجهيز التقاط ميكروفون صوت المدينة.")
        elif radio_voice_mode:
            radio_state_changed.emit("error", "تعذر تجهيز ميكروفون اللاسلكي.")
        else:
            voice_state_changed.emit("error", "تعذر تجهيز التقاط الميكروفون؛ لن تُعتمد المقابلة.")
        _room.call("disconnect_from_room")
        return
    if _audio_track.has_method("mute"):
        _audio_track.call("mute")
    voice_connected = true
    var local_participant: Object = _room.call("get_local_participant")
    local_participant.call("publish_track", _audio_track, {})
    if world_voice_mode:
        world_voice_state_changed.emit("connected", "صوت المدينة متصل — اضغط مطولاً على زر الميكروفون للتحدث.")
        if world_voice_requested:
            set_microphone_enabled(true)
    elif radio_voice_mode:
        radio_state_changed.emit("connected", "اللاسلكي متصل — اضغط مطولاً للإرسال.")
        if radio_voice_requested:
            set_microphone_enabled(true)
    else:
        voice_state_changed.emit("connected", "اتصلت بغرفة المقابلة. اضغط فتح الميكروفون للتحدث.")

func _setup_microphone_capture() -> bool:
    var bus_index := AudioServer.get_bus_index(MIC_BUS)
    if bus_index < 0 or AudioServer.get_bus_effect_count(bus_index) == 0:
        return false
    _mic_capture = AudioServer.get_bus_effect(bus_index, 0) as AudioEffectCapture
    if _mic_capture == null:
        return false
    _mic_player = AudioStreamPlayer.new()
    _mic_player.name = "LiveKitMicrophoneInput"
    _mic_player.stream = AudioStreamMicrophone.new()
    _mic_player.bus = MIC_BUS
    add_child(_mic_player)
    if ClassDB.class_exists("LiveKitAudioProcessingModule"):
        _audio_processor = ClassDB.class_call_static("LiveKitAudioProcessingModule", "create",
            {"noise_suppression": true, "high_pass_filter": true, "auto_gain_control": true})
    return true

func _publish_microphone_frame(frame: PackedFloat32Array) -> void:
    var rms := 0.0
    for sample in frame:
        rms += sample * sample
    rms = sqrt(rms / float(frame.size()))
    var now_speaking := rms > 0.012
    if now_speaking != _speaking:
        _set_speaking(now_speaking)
    var outgoing := frame
    if _audio_processor != null:
        outgoing = _audio_processor.call("process_stream", frame, SAMPLE_RATE, 1)
        if outgoing.is_empty():
            return
    _audio_source.call("capture_frame", outgoing, SAMPLE_RATE, 1, outgoing.size())

func _set_speaking(speaking: bool) -> void:
    if _speaking == speaking:
        return
    _speaking = speaking
    if _room != null and voice_connected:
        var local_participant: Object = _room.call("get_local_participant")
        var data := JSON.stringify({"speaking": speaking}).to_utf8_buffer()
        local_participant.call("publish_data", data, true, PackedStringArray(), "voice_activity")

func _on_room_data_received(data: PackedByteArray, participant: Object, _kind: int, topic: String) -> void:
    if topic != "voice_activity":
        return
    var parsed: Variant = JSON.parse_string(data.get_string_from_utf8())
    if parsed is Dictionary:
        var account_id := int(participant.call("get_identity"))
        speaking_changed.emit(account_id, bool(parsed.get("speaking", false)))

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
    player.name = "InterviewAudio_" + str(participant.call("get_identity"))
    player.stream = generator
    add_child(player)
    player.play()
    var playback := player.get_stream_playback() as AudioStreamGeneratorPlayback
    _remote_audio.append({"stream": audio_stream, "player": player, "playback": playback})

func _on_room_disconnected() -> void:
    voice_connected = false
    microphone_enabled = false
    if is_instance_valid(_mic_player):
        _mic_player.stop()
    if _audio_track != null and _audio_track.has_method("mute"):
        _audio_track.call("mute")
    _set_speaking(false)
    voice_state_changed.emit("disconnected", "انقطع اتصال غرفة المقابلة.")
    if world_voice_mode:
        world_voice_state_changed.emit("disconnected", "انقطع اتصال صوت المدينة.")
    if radio_voice_mode:
        radio_state_changed.emit("disconnected", "انقطع اتصال اللاسلكي.")

func _on_room_connection_failed(error: String) -> void:
    voice_connected = false
    microphone_enabled = false
    if is_instance_valid(_mic_player):
        _mic_player.stop()
    if _audio_track != null and _audio_track.has_method("mute"):
        _audio_track.call("mute")
    _set_speaking(false)
    voice_state_changed.emit("error", "فشل اتصال LiveKit: " + error)
    if world_voice_mode:
        world_voice_state_changed.emit("error", "فشل اتصال صوت المدينة: " + error)
    if radio_voice_mode:
        radio_state_changed.emit("error", "فشل اتصال اللاسلكي: " + error)

