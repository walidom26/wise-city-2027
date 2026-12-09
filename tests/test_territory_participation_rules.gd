extends SceneTree

var _failures: Array[String] = []
var _checks := 0

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	for faction_id in WiseTerritoryRules.PARTICIPATING_FACTIONS:
		_check(WiseTerritoryRules.can_participate(faction_id), "السماح بالمشاركة للفصيل: " + faction_id)
		_check(WiseTerritoryRules.contribution_weight(faction_id) == 1.0, "وزن مشاركة متساوٍ للفصيل: " + faction_id)
	_check(WiseTerritoryRules.can_participate("civilian"), "السماح للمدنيين بالمشاركة")
	_check(not WiseTerritoryRules.can_participate("unknown_faction"), "رفض هوية فصيل غير معروفة")
	_check(WiseTerritoryRules.capture_side_key("gang", "red_dragons") == "gang:red_dragons", "فصل فرق العصابات حسب هوية العصابة")
	_check(WiseTerritoryRules.capture_side_key("gang") == "", "رفض فريق عصابة دون هوية عصابة")
	_check(WiseTerritoryRules.capture_side_key("civilian") == "civilian", "هوية فريق المدنيين")
	print("[TerritoryParticipationTest] checks=%d failures=%d" % [_checks, _failures.size()])
	for failure in _failures:
		push_error(failure)
	quit(1 if not _failures.is_empty() else 0)

func _check(condition: bool, label: String) -> void:
	_checks += 1
	if not condition:
		_failures.append(label)
