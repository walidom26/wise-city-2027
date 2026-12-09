extends Node

signal voice_state_changed(state: String, message: String)
signal speaking_changed(account_id: int, speaking: bool)

var active_recruitment_id := 0
var active_room := ""
var voice_connected := false
var microphone_enabled := false
var _voice_client: Object

func _ready() -> void:
    if not ApiClient.request_finished.is_connected(_on_api_request_finished):
        ApiClient.request_finished.connect(_on_api_request_finished)

func join_interview(recruitment_id: int) -> void:
    if recruitment_id <= 0:
        voice_state_changed.emit("error", "رقم المقابلة غير صالح.")
        return
    active_recruitment_id = recruitment_id
    voice_connected = false
    microphone_enabled = false
    voice_state_changed.emit("connecting", "جارٍ طلب رمز قناة المقابلة الصوتية...")
    ApiClient.fetch_faction_interview_voice_token(recruitment_id)

func set_microphone_enabled(enabled: bool) -> void:
    if not voice_connected or _voice_client == null:
        voice_state_changed.emit("error", "لا توجد قناة صوتية متصلة.")
        return
    if not _voice_client.has_method("set_microphone_enabled"):
        voice_state_changed.emit("error", "إضافة LiveKit لا تدعم التحكم بالميكروفون.")
        return
    _voice_client.call("set_microphone_enabled", enabled)
    microphone_enabled = enabled
    voice_state_changed.emit("connected" if enabled else "muted", "الميكروفون مفتوح." if enabled else "الميكروفون مكتوم.")

func leave_interview() -> void:
    if _voice_client != null and _voice_client.has_method("leave_room"):
        _voice_client.call("leave_room")
    voice_connected = false
    microphone_enabled = false
    active_room = ""
    active_recruitment_id = 0
    _voice_client = null
    voice_state_changed.emit("disconnected", "غادرت غرفة المقابلة.")

func _on_api_request_finished(operation: String, success: bool, payload: Dictionary) -> void:
    if operation != "faction_interview_voice_token":
        return
    if not success:
        voice_state_changed.emit("error", str(payload.get("detail", "تعذر الحصول على رمز الصوت.")))
        return
    if not Engine.has_singleton("LiveKitVoiceClient"):
        voice_state_changed.emit("unavailable", "رمز LiveKit جاهز، لكن إضافة LiveKit الأصلية للصوت والميكروفون غير مثبتة في هذا الإصدار.")
        return
    _voice_client = Engine.get_singleton("LiveKitVoiceClient")
    if not _voice_client.has_method("join_room") or not _voice_client.has_method("set_microphone_enabled"):
        _voice_client = null
        voice_state_changed.emit("unavailable", "إضافة LiveKit الأصلية موجودة لكن واجهة الاتصال المطلوبة غير مكتملة.")
        return
    active_room = str(payload.get("room", ""))
    var result: Variant = _voice_client.call("join_room", str(payload.get("url", "")), str(payload.get("token", "")), active_room)
    if result is bool and not result:
        _voice_client = null
        voice_state_changed.emit("error", "فشل الاتصال بغرفة LiveKit.")
        return
    voice_connected = true
    voice_state_changed.emit("connected", "اتصلت بغرفة المقابلة. افتح الميكروفون لبدء الحديث.")
    if _voice_client.has_signal("speaking_changed"):
        var callback := Callable(self, "_on_native_speaking_changed")
        if not _voice_client.is_connected("speaking_changed", callback):
            _voice_client.connect("speaking_changed", callback)

func _on_native_speaking_changed(account_id: int, speaking: bool) -> void:
    speaking_changed.emit(account_id, speaking)
