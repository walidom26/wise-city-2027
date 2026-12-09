extends Node
## Timed contract board. Rewards are granted only after backend confirmation.
signal contracts_updated(contracts: Array)
signal contract_accepted(contract_id: String)
signal contract_tick(contract_id: String, seconds_left: int)
signal contract_completed(contract_id: String, reward_cash: int, reward_xp: int)
signal contract_failed(contract_id: String, reason: String)
signal contract_error(message: String)

const BOARD := [
    {"id":"courier_01","title":"توصيل عاجل","description":"أوصل الطرد إلى نقطة التسليم.","duration":900,"cash":850,"xp":90,"job_id":"courier"},
    {"id":"mechanic_01","title":"مساعدة ميكانيكي","description":"أكمل مهمة صيانة مركبة.","duration":1200,"cash":1100,"xp":120,"job_id":"mechanic"},
    {"id":"taxi_01","title":"رحلة أجرة","description":"أكمل رحلة نقل راكب.","duration":720,"cash":700,"xp":75,"job_id":"taxi"}
]
var active_contract: Dictionary = {}
var _remaining := 0.0
var _tick_accumulator := 0.0

func _process(delta: float) -> void:
    if active_contract.is_empty():
        return
    _remaining = maxf(0.0, _remaining - delta)
    _tick_accumulator += delta
    if _tick_accumulator >= 1.0:
        _tick_accumulator = 0.0
        contract_tick.emit(str(active_contract.id), int(ceil(_remaining)))
    if _remaining <= 0.0:
        var expired_id := str(active_contract.id)
        active_contract.clear()
        contract_failed.emit(expired_id, "انتهى الوقت")
        contracts_updated.emit(get_board())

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
            _remaining = float(item.duration)
            _tick_accumulator = 0.0
            contract_accepted.emit(contract_id)
            contracts_updated.emit(get_board())
            # Backend job acceptance is required before rewards can be claimed.
            var err: Error = ApiClient.accept_job(str(item.job_id))
            if err != OK:
                active_contract.clear()
                _remaining = 0.0
                contract_failed.emit(contract_id, "تعذر إرسال قبول المهمة للخادم.")
                return err
            return OK
    return ERR_DOES_NOT_EXIST

func request_completion() -> Error:
    if active_contract.is_empty():
        return ERR_DOES_NOT_EXIST
    return ApiClient.complete_job()

func cancel_contract() -> void:
    if active_contract.is_empty():
        return
    var contract_id := str(active_contract.id)
    active_contract.clear()
    _remaining = 0.0
    contract_failed.emit(contract_id, "ألغى اللاعب العقد")
    contracts_updated.emit(get_board())

func _on_api_request_finished(operation: String, success: bool, payload: Dictionary) -> void:
    if operation == "complete_job" and not active_contract.is_empty():
        if success:
            var done := active_contract.duplicate(true)
            active_contract.clear()
            _remaining = 0.0
            contract_completed.emit(str(done.id), int(done.cash), int(done.xp))
            contracts_updated.emit(get_board())
        else:
            contract_error.emit(str(payload.get("detail", "رفض الخادم إكمال العقد.")))

func _ready() -> void:
    if not ApiClient.request_finished.is_connected(_on_api_request_finished):
        ApiClient.request_finished.connect(_on_api_request_finished)
