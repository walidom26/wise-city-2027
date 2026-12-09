extends Node
## Achievement evaluator. Persistent rewards must be confirmed by the backend.
signal statistic_changed(key: String, value: int)
signal achievement_unlocked(achievement_id: String, title: String, reward_cash: int, reward_xp: int)
signal profile_updated(profile: Dictionary)
signal reward_sync_required(achievement_id: String, reward_cash: int, reward_xp: int)

const ACHIEVEMENTS := [
    {"id":"first_steps","title":"بداية الرحلة","stat":"contracts_completed","target":1,"cash":250,"xp":50},
    {"id":"courier_veteran","title":"ساعي المدينة","stat":"contracts_completed","target":10,"cash":2500,"xp":300},
    {"id":"clean_driver","title":"سائق محترف","stat":"distance_km","target":100,"cash":1500,"xp":200},
    {"id":"good_citizen","title":"مواطن صالح","stat":"reputation","target":100,"cash":1000,"xp":150},
    {"id":"road_legend","title":"أسطورة الطرق","stat":"distance_km","target":1000,"cash":10000,"xp":1000}
]
var statistics := {"contracts_completed":0,"distance_km":0,"vehicles_owned":0,"playtime_minutes":0,"reputation":0}
var unlocked: Array[String] = []
var selected_title := ""
var _profile := {"display_name":"Citizen","level":1,"xp":0,"cash":0,"joined_at":0}

func _ready() -> void:
    if not ContractSystem.contract_completed.is_connected(_on_contract_completed):
        ContractSystem.contract_completed.connect(_on_contract_completed)
    if not WantedReputationSystem.reputation_changed.is_connected(_on_reputation_changed):
        WantedReputationSystem.reputation_changed.connect(_on_reputation_changed)
    if not ApiClient.request_finished.is_connected(_on_api_request_finished):
        ApiClient.request_finished.connect(_on_api_request_finished)

func _on_api_request_finished(operation: String, success: bool, payload: Dictionary) -> void:
    if not success:
        return
    if operation == "progression":
        apply_server_progression(payload)
    elif operation == "progression_title":
        selected_title = str(payload.get("selected_title", selected_title))
        profile_updated.emit(get_profile_snapshot())

func apply_server_progression(snapshot: Dictionary) -> void:
    var server_profile: Variant = snapshot.get("profile", {})
    if server_profile is Dictionary:
        for key in ["display_name", "level", "xp", "cash", "bank", "faction", "job"]:
            if server_profile.has(key):
                _profile[key] = server_profile[key]
    var server_stats: Variant = snapshot.get("statistics", {})
    if server_stats is Dictionary:
        for key in statistics:
            if server_stats.has(key):
                statistics[key] = int(server_stats[key])
                statistic_changed.emit(key, int(statistics[key]))
    var previous_unlocked := unlocked.duplicate()
    var server_achievements: Variant = snapshot.get("achievements", [])
    if server_achievements is Array:
        unlocked.clear()
        for item in server_achievements:
            if item is Dictionary:
                var achievement_id := str(item.get("id", ""))
                unlocked.append(achievement_id)
                if not previous_unlocked.has(achievement_id):
                    var spec: Dictionary = {}
                    for candidate in ACHIEVEMENTS:
                        if str(candidate.id) == achievement_id:
                            spec = candidate
                            break
                    achievement_unlocked.emit(achievement_id, str(spec.get("title", achievement_id)), int(item.get("reward_cash", 0)), int(item.get("reward_xp", 0)))
    selected_title = str(snapshot.get("selected_title", selected_title))
    _profile["reputation"] = int(snapshot.get("reputation", _profile.get("reputation", 0)))
    WantedReputationSystem.apply_server_status({
        "wanted": int(snapshot.get("wanted", WantedReputationSystem.wanted_level)),
        "reputation": int(snapshot.get("reputation", WantedReputationSystem.reputation)),
        "custody_until": int(snapshot.get("custody_until", WantedReputationSystem.custody_until_unix)),
        "offences": snapshot.get("offences", [])
    })
    profile_updated.emit(get_profile_snapshot())

func _on_contract_completed(_contract_id: String, _reward_cash: int, _reward_xp: int) -> void:
    # Server has already committed the job run, statistic and any one-time rewards.
    ApiClient.fetch_progression()

func _on_reputation_changed(score: int, _reason: String) -> void:
    statistics["reputation"] = score
    statistic_changed.emit("reputation", score)
    profile_updated.emit(get_profile_snapshot())

func record_stat(key: String, increment: int = 1) -> void:
    if not statistics.has(key) or increment <= 0:
        return
    statistics[key] = int(statistics[key]) + increment
    statistic_changed.emit(key, int(statistics[key]))
    _evaluate_achievements(key)
    profile_updated.emit(get_profile_snapshot())

func apply_server_profile(snapshot: Dictionary) -> void:
    for key in ["display_name","level","xp","cash"]:
        if snapshot.has(key):
            _profile[key] = snapshot[key]
    if snapshot.get("statistics", {}) is Dictionary:
        for key in statistics:
            if snapshot.statistics.has(key):
                statistics[key] = maxi(0, int(snapshot.statistics[key]))
                statistic_changed.emit(key, int(statistics[key]))
    var server_unlocked: Variant = snapshot.get("achievements", unlocked)
    if server_unlocked is Array:
        unlocked.clear()
        for item in server_unlocked:
            unlocked.append(str(item))
    profile_updated.emit(get_profile_snapshot())

func set_title(achievement_id: String) -> bool:
    for item in ACHIEVEMENTS:
        if str(item.id) == achievement_id and unlocked.has(achievement_id):
            var err: Error := ApiClient.set_progression_title(achievement_id)
            if err != OK:
                return false
            return true
    return false

func get_profile_snapshot() -> Dictionary:
    return {"profile":_profile.duplicate(true),"statistics":statistics.duplicate(true),"unlocked":unlocked.duplicate(),"selected_title":selected_title}

func _evaluate_achievements(_changed_stat: String) -> void:
    # Achievement thresholds and rewards are server-authoritative.
    pass
