extends Node

signal recruitment_updated(snapshot: Dictionary)
signal board_updated(items: Array)
signal interviewers_updated(items: Array)
signal outfit_changed(uniform: Dictionary)
signal status_changed(message: String, is_error: bool)

const FACTIONS := ["police", "ems", "army", "republican_guard"]
const ROLE_TO_FACTION := {
    "Police": "police",
    "Hospital": "ems",
    "Mountain Military": "army",
    "Republican Guard": "republican_guard"
}
const COLORS := {
    "police": Color("#0088FF"),
    "ems": Color("#FF1744"),
    "army": Color("#00C853"),
    "republican_guard": Color("#2B303A")
}

var faction_config: Dictionary = {}
var application: Dictionary = {}
var board_items: Array = []
var interviewer_items: Array = []
var selected_recruitment_id := 0
var available_faction := ""
var can_sign_here := false
var _checkpoint_pending := ""
var _checkpoint_clock := 0.0

func _ready() -> void:
    if not ApiClient.request_finished.is_connected(_on_api_request_finished):
        ApiClient.request_finished.connect(_on_api_request_finished)

func refresh() -> void:
    if ApiClient.access_token.is_empty():
        status_changed.emit("سجّل الدخول أولاً.", true)
        return
    ApiClient.fetch_faction_recruitment_config()
    ApiClient.fetch_my_faction_recruitment()

func sign_up(faction_id: String) -> void:
    if faction_id not in FACTIONS:
        status_changed.emit("الفصيل غير معروف.", true)
        return
    if not can_sign_here or available_faction != faction_id:
        status_changed.emit("اقترب من استقبال مقر الفصيل قبل التوقيع.", true)
        return
    ApiClient.sign_faction_recruitment(faction_id)

func refresh_board() -> void:
    ApiClient.fetch_faction_recruitment_board()

func assign_interviewer(account_id: int, active: bool = true) -> void:
    ApiClient.assign_faction_interviewer(account_id, active)

func start_interview(recruitment_id: int) -> void:
    selected_recruitment_id = recruitment_id
    ApiClient.start_faction_voice_interview(recruitment_id)

func submit_interview_result(passed: bool, note: String) -> void:
    if selected_recruitment_id <= 0:
        status_changed.emit("اختر متقدماً من لوحة الفصيل.", true)
        return
    ApiClient.submit_faction_voice_interview_result(selected_recruitment_id, passed, note)

func invite(recruitment_id: int) -> void:
    ApiClient.send_faction_recruitment_invite(recruitment_id)

func accept_invite(recruitment_id: int) -> void:
    ApiClient.accept_faction_recruitment_invite(recruitment_id)

func update_local_position(world_position: Vector3, interior_role: String, delta: float) -> void:
    _checkpoint_clock += delta
    if _checkpoint_clock < 0.35:
        return
    _checkpoint_clock = 0.0
    var faction_id := str(ROLE_TO_FACTION.get(interior_role, ""))
    available_faction = ""
    can_sign_here = false
    if faction_id.is_empty() or faction_id not in FACTIONS:
        return
    var points: Array = faction_config.get("factions", {}).get(faction_id, {}).get("checkpoints", [])
    for point in points:
        var target := Vector3(float(point.get("x", 0.0)), float(point.get("y", 0.0)), float(point.get("z", 0.0)))
        if str(point.get("id", "")) == ("reception" if faction_id in ["police", "ems"] else "gate"):
            if world_position.distance_to(target) <= float(point.get("radius", 7.0)):
                available_faction = faction_id
                can_sign_here = application.is_empty()
    if application.get("status", "") != "trainee" or str(application.get("faction_id", "")) != faction_id:
        return
    var done: Array = application.get("tour_progress", [])
    for point in points:
        var checkpoint_id := str(point.get("id", ""))
        if checkpoint_id in done or checkpoint_id == _checkpoint_pending:
            continue
        var target := Vector3(float(point.get("x", 0.0)), float(point.get("y", 0.0)), float(point.get("z", 0.0)))
        if world_position.distance_to(target) <= float(point.get("radius", 7.0)):
            _checkpoint_pending = checkpoint_id
            var err: Error := ApiClient.complete_faction_tour_checkpoint(checkpoint_id)
            if err != OK:
                _checkpoint_pending = ""
                status_changed.emit("تعذر تسجيل نقطة الجولة: " + error_string(err), true)
            return

func _on_api_request_finished(operation: String, success: bool, payload: Dictionary) -> void:
    if operation in ["login", "register"] and success:
        ApiClient.fetch_faction_recruitment_config()
        ApiClient.fetch_my_faction_recruitment()
        return
    if operation not in [
        "faction_recruitment_config", "faction_recruitment_sign", "faction_recruitment_me",
        "faction_recruitment_tour", "faction_recruitment_board", "faction_interviewer_assign",
        "faction_interviewers", "faction_interview_start", "faction_interview_result",
        "faction_recruitment_invite", "faction_recruitment_accept"
    ]:
        return
    if not success:
        _checkpoint_pending = ""
        status_changed.emit(str(payload.get("detail", "تعذر تنفيذ إجراء التوظيف.")), true)
        return
    match operation:
        "faction_recruitment_config":
            faction_config = payload
        "faction_recruitment_board":
            board_items = payload.get("items", [])
            board_updated.emit(board_items)
        "faction_recruitment_me":
            var current_application: Variant = payload.get("application", {})
            application = current_application if current_application is Dictionary else {}
            recruitment_updated.emit(application)
        "faction_recruitment_sign", "faction_recruitment_tour":
            application = payload
            _checkpoint_pending = ""
            if payload.has("uniform"):
                _apply_local_faction_state(payload)
                outfit_changed.emit(payload.uniform)
            recruitment_updated.emit(application)
        "faction_interview_start":
            selected_recruitment_id = int(payload.get("id", selected_recruitment_id))
            refresh_board()
            VoiceInterviewSystem.join_interview(selected_recruitment_id)
        "faction_interview_result":
            refresh_board()
            VoiceInterviewSystem.leave_interview()
            status_changed.emit("تم حفظ نتيجة المقابلة وملاحظتها في سجل القيادة.", false)
        "faction_recruitment_accept":
            application = {"status": "joined", "faction_id": payload.get("faction_id", ""), "rank": 1}
            if payload.has("uniform"):
                _apply_local_faction_state(payload)
                outfit_changed.emit(payload.uniform)
            recruitment_updated.emit(application)
        "faction_recruitment_invite":
            status_changed.emit("تم إرسال الدعوة الرسمية. ينتظر قبول المتقدم.", false)
            refresh_board()
        "faction_interviewer_assign":
            status_changed.emit("تم تحديث لجنة المقابلات.", false)
            ApiClient.fetch_faction_interviewers()
            refresh_board()
        "faction_interviewers":
            interviewer_items = payload.get("items", [])
            interviewers_updated.emit(interviewer_items)

func _apply_local_faction_state(payload: Dictionary) -> void:
    var faction_id := str(payload.get("faction_id", ""))
    var rank := int(payload.get("rank", 0))
    var unit := str(payload.get("unit_id", "training" if rank == 0 else "general"))
    if payload.has("uniform") and payload.uniform is Dictionary:
        unit = str(payload.uniform.get("unit_id", unit))
    GameCore.profile["faction"] = faction_id
    GameCore.profile["faction_id"] = faction_id
    GameCore.profile["rank"] = rank
    GameCore.profile["faction_rank"] = rank
    GameCore.profile["faction_unit"] = unit
    GameCore.profile["faction_on_duty"] = true
    GameCore.profile["faction_on_leave"] = false
    if faction_id == "police":
        GameCore.profile["police_rank"] = rank
        GameCore.profile["police_unit"] = unit
        GameCore.profile["police_on_duty"] = true
    GameCore.save_local()
