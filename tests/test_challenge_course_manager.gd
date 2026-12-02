extends SceneTree

var failures: Array[String] = []
var checks := 0

func _initialize() -> void:
    call_deferred("_run")

func _run() -> void:
    var manager_script := load("res://scripts/systems/challenge_course_manager.gd")
    _check(manager_script != null, "تحميل مدير مسارات التحديات")
    if manager_script == null:
        _finish()
        return
    var manager: Node3D = manager_script.new() as Node3D
    root.add_child(manager)
    await process_frame
    var player := CharacterBody3D.new()
    var vehicle := CharacterBody3D.new()
    root.add_child(player)
    root.add_child(vehicle)
    manager.call("configure", player, vehicle)
    for event_id in ["city_sprint", "desert_drift", "precision_park", "rooftop_parkour", "team_relay", "stunt_arena"]:
        var activated: bool = manager.call("activate_course", event_id)
        _check(activated, "تجهيز المسار " + event_id)
        _check(manager.get_child_count() == 5, "إنشاء خمس بوابات للمسار " + event_id)
        var first := manager.get_child(0) as Area3D
        _check(first != null and first.monitoring, "تفعيل البوابة الأولى للمسار " + event_id)
        _check(first != null and absf(first.rotation.y) > 0.05, "توجيه البوابة عمودياً على مسار القيادة")
        manager.call("confirm_checkpoint", 1, true)
        var second := manager.get_child(1) as Area3D
        _check(second != null and second.monitoring, "تفعيل البوابة الثانية بعد قبول الأولى")
        manager.call("confirm_checkpoint", 2, false)
        _check(second.monitoring, "إعادة تفعيل البوابة عند رفض الخادم")
        manager.call("deactivate_course")
        await process_frame
        _check(manager.get_child_count() == 0, "تنظيف بوابات المسار")
    _finish()

func _check(condition: bool, description: String) -> void:
    checks += 1
    if condition:
        print("PASS: ", description)
    else:
        failures.append(description)
        push_error("FAIL: " + description)

func _finish() -> void:
    if failures.is_empty():
        print("CHALLENGE_COURSE_TESTS_PASSED checks=%d" % checks)
        quit(0)
    else:
        printerr("CHALLENGE_COURSE_TESTS_FAILED checks=%d failures=%d" % [checks, failures.size()])
        quit(1)
