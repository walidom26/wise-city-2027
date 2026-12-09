extends SceneTree

var _failures: Array[String] = []
var _checks := 0


func _initialize() -> void:
    call_deferred("_run")


func _run() -> void:
    var packed := load("res://scenes/main.tscn") as PackedScene
    if packed == null:
        _fail("تعذر تحميل المشهد الرئيسي")
        _finish()
        return

    var game := packed.instantiate()
    root.add_child(game)
    await process_frame
    await physics_frame
    await process_frame

    var expansion := game.get_node_or_null("WorldExpansion")
    if expansion == null:
        _fail("طبقة WorldExpansion غير موجودة في المشهد")
        _finish()
        return

    var summary: Dictionary = expansion.call("get_world_summary")
    _check(str(summary.get("world_mode", "")) == "single_continuous_city",
        "تشغيل خريطة واحدة متصلة بدلاً من خرائط القطاعات")
    _check(int(summary.get("neighborhoods", 0)) == 25,
        "إنشاء 25 حياً داخل شبكة حضرية واحدة")
    var mainland: Vector2 = summary.get("mainland_size_m", Vector2.ZERO)
    _check(is_equal_approx(mainland.x, 3200.0) and is_equal_approx(mainland.y, 3200.0),
        "مساحة اليابسة الرئيسية 3.2 × 3.2 كم")
    _check(is_equal_approx(float(summary.get("world_east_west_span_m", 0.0)), 5650.0),
        "امتداد العالم شرقاً وغرباً 5.65 كم")
    _check(is_equal_approx(float(summary.get("estimated_playable_land_area_km2", 0.0)), 12.67),
        "مساحة اليابسة المعلنة 12.67 كم²")

    _check(expansion.get_node_or_null("OpenOcean") != null,
        "وجود البحر المفتوح حول اليابسة والجزر")
    _check(expansion.get_node_or_null("ContinuousMetroMainland") != null,
        "وجود كتلة المدينة الرئيسية المتصلة")
    _check(expansion.get_node_or_null("EasternAirportIsland") != null,
        "وجود جزيرة المطار المنفصلة")
    _check(expansion.get_node_or_null("WesternPortReclaimedCoast") != null,
        "وجود منطقة الميناء المستصلحة على الساحل الغربي المقابل")

    var routes: Array = summary.get("roads", [])
    _check(routes.size() >= 300,
        "شبكة شوارع حضرية واسعة ومتصلة (%d مقطعاً)" % routes.size())
    _check(int(summary.get("road_triangles", 0)) >= 1000,
        "توليد أسطح الطرق كشبكة مثلثات قابلة للتصادم")

    var bridge_segments := 0
    var bridge_length := 0.0
    for segment in routes:
        if str(segment.get("name", "")) == "جسر المطار البحري الطويل":
            bridge_segments += 1
            bridge_length += float(segment.get("length", 0.0))
    _check(bridge_segments == 6 and absf(bridge_length - 990.0) < 1.0,
        "جسر المطار البحري بطول 990 م في ستة مقاطع (%d، %.1f م)" % [bridge_segments, bridge_length])
    _check(int(summary.get("airport_bridge_guardrail_segments", 0)) == 90,
        "حاجزا حماية مزدوجان متصلان على جانبي الجسر (%d مقطعاً)" % int(summary.get("airport_bridge_guardrail_segments", 0)))
    _check(int(summary.get("airport_bridge_guardrail_posts", 0)) == 92,
        "دعامات حماية موزعة على طرفي الجسر (%d دعامة)" % int(summary.get("airport_bridge_guardrail_posts", 0)))
    _check(str(summary.get("port_side", "")) == "west_opposite_airport",
        "الميناء الصناعي على الساحل المقابل للمطار")

    var gang_zones := get_nodes_in_group("gang_territory")
    _check(gang_zones.size() == 5,
        "وجود خمس مناطق استيلاء مربعة للعصابات داخل المدينة المتصلة (%d)" % gang_zones.size())
    var capture_boundaries := get_nodes_in_group("capture_territory_boundary")
    _check(capture_boundaries.size() == 5,
        "ظهور حدود مربعة مرئية لكل مناطق الاستيلاء (%d)" % capture_boundaries.size())
    var complete_square_boundaries := 0
    for capture_boundary in capture_boundaries:
        if capture_boundary.get_child_count() == 4 and str(capture_boundary.get_meta("boundary_shape", "")) == "square":
            complete_square_boundaries += 1
    _check(complete_square_boundaries == 5,
        "كل منطقة استيلاء لها أربعة أضلاع مرئية (%d/5)" % complete_square_boundaries)
    var building_nodes := get_nodes_in_group("wise_metro_buildings")
    _check(building_nodes.size() >= 100,
        "تحميل نماذج مبانٍ حضرية فعلية (%d)" % building_nodes.size())

    var road_collision := expansion.get_node_or_null("ConnectedDriveableRoadNetwork")
    _check(road_collision is StaticBody3D and (road_collision as StaticBody3D).collision_layer == (1 << 19),
        "وجود جسم تصادم authoritative لشبكة الطرق")

    if road_collision is StaticBody3D:
        var space: PhysicsDirectSpaceState3D = game.get_world_3d().direct_space_state
        var bridge_surface_hits := 0
        for x in [1500.0, 1700.0, 1900.0, 2100.0, 2300.0]:
            var deck_y := float(expansion.call("_airport_bridge_height", x))
            var query := PhysicsRayQueryParameters3D.create(
                Vector3(x, deck_y + 15.0, 7.0),
                Vector3(x, deck_y - 2.0, 7.0))
            query.collision_mask = 1 << 19
            var hit: Dictionary = space.intersect_ray(query)
            if not hit.is_empty() and hit.get("collider") == road_collision:
                bridge_surface_hits += 1
        _check(bridge_surface_hits == 5,
            "اختبار تصادم سطح الجسر في خمسة مواقع (%d/5)" % bridge_surface_hits)

    _finish()


func _check(condition: bool, description: String) -> void:
    _checks += 1
    if condition:
        print("PASS: ", description)
    else:
        _fail(description)


func _fail(description: String) -> void:
    _failures.append(description)
    push_error("FAIL: " + description)


func _finish() -> void:
    if _failures.is_empty():
        print("WORLD_EXPANSION_TESTS_PASSED checks=%d" % _checks)
        quit(0)
    else:
        printerr("WORLD_EXPANSION_TESTS_FAILED checks=%d failures=%d" % [_checks, _failures.size()])
        quit(1)
