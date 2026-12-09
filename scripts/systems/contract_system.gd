extends Node
## Timed contract board. Rewards are granted only after backend confirmation.
signal contracts_updated(contracts: Array)
signal contract_accepted(contract_id: String)
signal contract_tick(contract_id: String, seconds_left: int)
signal contract_completed(contract_id: String, reward_cash: int, reward_xp: int)
signal contract_failed(contract_id: String, reason: String)
signal contract_error(message: String)

const BOARD := [
    {"id":"courier_01","title":"توصيل عاجل","description":"أوصل الطرد إلى مركز التداول.","destination":"مركز التداول","target_x":62.0,"target_z":-28.0,"duration":900,"cash":850,"xp":90,"job_id":"quick_delivery"},
    {"id":"mechanic_01","title":"مساعدة ميكانيكي","description":"توجه إلى مركز صيانة الميكانيك.","destination":"مركز صيانة الميكانيك","target_x":82.0,"target_z":-63.0,"duration":1200,"cash":1100,"xp":120,"job_id":"quick_mechanic"},
    {"id":"taxi_01","title":"رحلة أجرة","description":"أوصل الراكب إلى مركز سيارات الأجرة.","destination":"مركز سيارات الأجرة","target_x":-82.0,"target_z":-48.0,"duration":720,"cash":700,"xp":75,"job_id":"quick_taxi"}
]
var active_contract: Dictionary = {}
var _remaining := 0.0
var _tick_accumulator := 0.0
var _awaiting_acceptance := false
var _deadline_reached := false
var _abandon_retry_elapsed := 0.0
var _cancel_pending := false

func _process(delta: float) -> void:
    if active_contract.is_empty() or _awaiting_acceptance or _cancel_pending:
        return
    _remaining = maxf(0.0, _remaining - delta)
    _tick_accumulator += delta
    if _tick_accumulator >= 1.0:
        _tick_accumulator = 0.0
        contract_tick.emit(str(active_contract.id), int(ceil(_remaining)))
    if _remaining <= 0.0:
        _deadline_reached = true
        _abandon_retry_elapsed += delta
        if _abandon_retry_elapsed >= 5.0 and ApiClient.active_job_run_id > 0:
            _abandon_retry_elapsed = 0.0
            var abandon_error: Error = ApiClient.abandon_job()
            if abandon_error != OK:
                contract_error.emit("انتهى وقت العقد؛ ستتم إعادة محاولة إغلاقه على الخادم.")

func get_remaining_seconds() -> int:
    return int(ceil(_remaining))

func get_board() -> Array:
    var result: Array = []
    for item in BOARD:
        result.append(item.duplicate(true))
    return result

func accept_contract(contract_id: String) -> Error:
    if not active_contract.is_empty():
        contract_error.emit("لديك عقد نشط بالفعل.")
        return ERR_BUSY
    for item in BOARD:
        if str(item.id) == contract_id:
            active_contract = item.duplicate(true)
            _remaining = 0.0
            _tick_accumulator = 0.0
            _awaiting_acceptance = true
            _deadline_reached = false
            var err: Error = ApiClient.accept_job(str(item.job_id))
            if err != OK:
                active_contract.clear()
                _awaiting_acceptance = false
                contract_failed.emit(contract_id, "تعذر إرسال قبول المهمة للخادم.")
                return err
            return OK
    return ERR_DOES_NOT_EXIST

func request_completion() -> Error:
    if active_contract.is_empty():
        return ERR_DOES_NOT_EXIST
    return ApiClient.complete_job()

func cancel_contract() -> void:
    if active_contract.is_empty() or _cancel_pending:
        return
    if ApiClient.active_job_run_id <= 0:
        contract_error.emit("لم يؤكد الخادم بدء المهمة بعد؛ انتظر لحظة ثم أعد المحاولة.")
        return
    _cancel_pending = true
    var err: Error := ApiClient.abandon_job()
    if err != OK:
        _cancel_pending = false
        contract_error.emit("تعذر إرسال إلغاء العقد: " + error_string(err))

func _on_api_request_finished(operation: String, success: bool, payload: Dictionary) -> void:
    if operation == "accept_job" and _awaiting_acceptance:
        if not success:
            var failed_id := str(active_contract.get("id", ""))
            active_contract.clear()
            _awaiting_acceptance = false
            contract_failed.emit(failed_id, str(payload.get("detail", "رفض الخادم قبول المهمة.")))
            return
        var start_error: Error = ApiClient.start_job(str(active_contract.get("job_id", "")))
        if start_error != OK:
            var failed_start_id := str(active_contract.get("id", ""))
            active_contract.clear()
            _awaiting_acceptance = false
            contract_failed.emit(failed_start_id, "تعذر بدء المهمة على الخادم.")
    elif operation == "start_job" and _awaiting_acceptance:
        if success and int(payload.get("run_id", 0)) > 0:
            _awaiting_acceptance = false
            _remaining = float(active_contract.get("duration", 0))
            contract_accepted.emit(str(active_contract.get("id", "")))
            contracts_updated.emit(get_board())
        else:
            var failed_run_id := str(active_contract.get("id", ""))
            active_contract.clear()
            _awaiting_acceptance = false
            contract_failed.emit(failed_run_id, str(payload.get("detail", "لم يبدأ الخادم المهمة.")))
    elif operation == "abandon_job" and not active_contract.is_empty():
        if success or int(payload.get("http_status", 0)) == 409:
            var expired_id := str(active_contract.get("id", ""))
            var was_manual_cancel := _cancel_pending
            active_contract.clear()
            _remaining = 0.0
            _deadline_reached = false
            _abandon_retry_elapsed = 0.0
            _cancel_pending = false
            contract_failed.emit(expired_id, "أُلغي العقد بتأكيد الخادم." if was_manual_cancel else "انتهت مهلة العقد على الخادم.")
            contracts_updated.emit(get_board())
        else:
            _cancel_pending = false
            _abandon_retry_elapsed = 0.0
            contract_error.emit(str(payload.get("detail", "تعذر إلغاء العقد على الخادم؛ ستتم إعادة المحاولة.")))
    elif operation == "complete_job" and not active_contract.is_empty():
        if success:
            var done := active_contract.duplicate(true)
            active_contract.clear()
            _remaining = 0.0
            contract_completed.emit(str(done.id), int(payload.get("reward", done.cash)), int(payload.get("xp_reward", done.xp)))
            contracts_updated.emit(get_board())
        elif int(payload.get("http_status", 0)) == 409 and str(payload.get("detail", "")).contains("deadline"):
            var expired_id := str(active_contract.get("id", ""))
            active_contract.clear()
            _remaining = 0.0
            _deadline_reached = false
            _abandon_retry_elapsed = 0.0
            _cancel_pending = false
            contract_failed.emit(expired_id, "انتهت مهلة العقد على الخادم.")
            contracts_updated.emit(get_board())
        else:
            _cancel_pending = false
            _abandon_retry_elapsed = 0.0
            contract_error.emit(str(payload.get("detail", "تعذر إغلاق العقد على الخادم؛ ستتم إعادة المحاولة.")))

func _ready() -> void:
    if not ApiClient.request_finished.is_connected(_on_api_request_finished):
        ApiClient.request_finished.connect(_on_api_request_finished)
