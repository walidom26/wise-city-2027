extends Node
## Client presentation cache only. Health, inventory, fuel and ownership require server validation.
signal vitals_changed(snapshot: Dictionary)
signal vitals_warning(kind: String, value: float)
signal vehicle_state_changed(vehicle_id: String, snapshot: Dictionary)
signal vehicle_action_requested(vehicle_id: String, action: String, value: Variant)
signal vehicle_action_rejected(vehicle_id: String, reason: String)
signal server_sync_required(domain: String, payload: Dictionary)

const VITAL_LIMIT := 100.0
const SAVE_PATH := "user://wise_city_vitals_vehicle.json"
var vitals := {"hunger":100.0,"thirst":100.0,"health":100.0,"condition":"healthy"}
var vehicle_states: Dictionary = {}
var _elapsed := 0.0

func _ready() -> void:
    _load_local()

func _process(delta: float) -> void:
    _elapsed += delta
    if _elapsed < 60.0:
        return
    var minutes := floori(_elapsed / 60.0)
    _elapsed = fmod(_elapsed, 60.0)
    vitals["hunger"] = maxf(0.0, float(vitals.hunger) - 0.7 * minutes)
    vitals["thirst"] = maxf(0.0, float(vitals.thirst) - 1.0 * minutes)
    if float(vitals.hunger) <= 15.0:
        vitals_warning.emit("hunger", float(vitals.hunger))
    if float(vitals.thirst) <= 15.0:
        vitals_warning.emit("thirst", float(vitals.thirst))
    _refresh_condition()
    _save_local()
    vitals_changed.emit(vitals.duplicate(true))
    server_sync_required.emit("vitals", vitals.duplicate(true))

func apply_server_vitals(snapshot: Dictionary) -> void:
    for key in ["hunger","thirst","health"]:
        if snapshot.has(key):
            vitals[key] = clampf(float(snapshot[key]), 0.0, VITAL_LIMIT)
    _refresh_condition()
    vitals_changed.emit(vitals.duplicate(true))
    _save_local()

func use_consumable(item_id: String, hunger_gain: float, thirst_gain: float) -> void:
    if item_id.strip_edges().is_empty():
        return
    var payload := {"item_id":item_id,"hunger_gain":clampf(hunger_gain,0,100),"thirst_gain":clampf(thirst_gain,0,100)}
    server_sync_required.emit("consume_item", payload)
    # Do not grant local inventory or vitals until server responds.
    vehicle_action_requested.emit("", "consume_item", payload)

func set_vehicle_snapshot(vehicle_id: String, snapshot: Dictionary) -> void:
    if vehicle_id.is_empty():
        return
    var clean := {"fuel":clampf(float(snapshot.get("fuel",100)),0,100),"health":clampf(float(snapshot.get("health",100)),0,100),"locked":bool(snapshot.get("locked",true)),"engine_on":bool(snapshot.get("engine_on",false)),"damaged":bool(snapshot.get("damaged",false))}
    vehicle_states[vehicle_id] = clean
    vehicle_state_changed.emit(vehicle_id, clean.duplicate(true))

func request_vehicle_action(vehicle_id: String, action: String, value: Variant = null) -> Error:
    if vehicle_id.is_empty() or not vehicle_states.has(vehicle_id):
        return ERR_DOES_NOT_EXIST
    if not ["lock","unlock","engine_start","engine_stop","refuel","repair"].has(action):
        return ERR_INVALID_PARAMETER
    var current: Dictionary = vehicle_states[vehicle_id]
    if action == "engine_start" and float(current.fuel) <= 0.0:
        vehicle_action_rejected.emit(vehicle_id, "نفد الوقود.")
        return ERR_UNAVAILABLE
    if action == "engine_start" and bool(current.damaged):
        vehicle_action_rejected.emit(vehicle_id, "المركبة متضررة وتحتاج إلى إصلاح.")
        return ERR_UNAVAILABLE
    if action == "refuel" and (float(value) <= 0.0 or float(value) > 100.0):
        return ERR_INVALID_PARAMETER
    vehicle_action_requested.emit(vehicle_id, action, value)
    server_sync_required.emit("vehicle_action", {"vehicle_id":vehicle_id,"action":action,"value":value})
    return OK

func apply_server_vehicle_state(vehicle_id: String, snapshot: Dictionary) -> void:
    set_vehicle_snapshot(vehicle_id, snapshot)

func _refresh_condition() -> void:
    var h := float(vitals.health)
    var hunger := float(vitals.hunger)
    var thirst := float(vitals.thirst)
    vitals.condition = "critical" if h < 25.0 or hunger <= 0.0 or thirst <= 0.0 else ("weak" if h < 60.0 or hunger < 20.0 or thirst < 20.0 else "healthy")

func _save_local() -> void:
    var file := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
    if file != null:
        file.store_string(JSON.stringify({"vitals":vitals,"vehicles":vehicle_states}))

func _load_local() -> void:
    if not FileAccess.file_exists(SAVE_PATH):
        return
    var file := FileAccess.open(SAVE_PATH, FileAccess.READ)
    if file == null:
        return
    var parsed: Variant = JSON.parse_string(file.get_as_text())
    if parsed is Dictionary:
        if parsed.get("vitals", {}) is Dictionary:
            apply_server_vitals(parsed.vitals)
        if parsed.get("vehicles", {}) is Dictionary:
            vehicle_states = parsed.vehicles.duplicate(true)
