extends SceneTree

var _failures: Array[String] = []
var _checks := 0

func _initialize() -> void:
    call_deferred("_run")

func _run() -> void:
    _check(WiseTerritoryRules.can_enter("civilian"), "السماح للمدني بدخول منطقة العصابات")
    _check(WiseTerritoryRules.can_enter("police"), "السماح للشرطة بدخول منطقة العصابات")
    _check(WiseTerritoryRules.can_enter("army"), "السماح للجيش بدخول منطقة العصابات")
    _check(WiseTerritoryRules.combat_is_allowed(), "السماح بالقتال داخل مناطق العصابات")
    _check(WiseTerritoryRules.can_capture("gang", "red_dragons", true), "السماح لعصابة موثقة بالسيطرة")
    _check(not WiseTerritoryRules.can_capture("police", "blue_unit", true), "منع الفصائل غير العصابية من امتلاك المنطقة")
    _check(not WiseTerritoryRules.can_capture("gang", "red_dragons", false), "رفض السيطرة دون مصادقة")
    _check(not WiseTerritoryRules.can_capture("gang", "", true), "رفض السيطرة دون هوية عصابة")
    _check(WiseTerritoryRules.gang_team_key("gang", "red_dragons", true) == "gang:red_dragons", "فصل كل عصابة كفريق مستقل")
    _check(WiseTerritoryRules.gang_team_key("gang", "red_dragons", false) == "", "رفض فريق غير موثق")
    _check(WiseTerritoryRules.can_receive_owner_payout("red_dragons", true, true), "دفع الدخل للعصابة المالكة فقط")
    _check(not WiseTerritoryRules.can_receive_owner_payout("blue_unit", false, true), "منع دخل العصابة غير المالكة")
    var payout := WiseTerritoryRules.owner_payout()
    _check(int(payout.get("interval_seconds", 0)) == 3600, "وجود فترة دخل دورية مضبوطة")
    _check(int(payout.get("cash", 0)) == 25000, "وجود مكافأة نقدية محددة للمالك")
    _check(not str(payout.get("gift_id", "")).is_empty(), "وجود هدية دورية محددة للمالك")
    print("[TerritoryParticipationTest] checks=%d failures=%d" % [_checks, _failures.size()])
    for failure in _failures:
        push_error(failure)
    quit(1 if not _failures.is_empty() else 0)

func _check(condition: bool, label: String) -> void:
    _checks += 1
    if not condition:
        _failures.append(label)
