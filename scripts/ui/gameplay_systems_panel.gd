extends Control
## Compact mobile-first access to the V64 gameplay services.
var _game_root: Node
var _panel: PanelContainer
var _body: VBoxContainer
var _status: Label
var _vitals_text: Label
var _contract_text: Label
var _profile_text: Label
var _active_tab := "contracts"
var _complaint_target: LineEdit
var _complaint_category: OptionButton
var _complaint_description: TextEdit
var _complaint_results: VBoxContainer
var _rating_ticket_select: OptionButton
var _rating_service_select: OptionButton
var _rating_performance_select: OptionButton
var _rating_discipline_select: OptionButton
var _rating_note: LineEdit

func configure(game_root: Node) -> void:
    _game_root = game_root
    set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    mouse_filter = Control.MOUSE_FILTER_PASS
    _build_ui()
    _connect_services()
    _refresh_all()

func _build_ui() -> void:
    var tabs := HBoxContainer.new()
    tabs.set_anchors_preset(Control.PRESET_TOP_RIGHT)
    tabs.position = Vector2(-318, 126)
    tabs.size = Vector2(306, 42)
    tabs.add_theme_constant_override("separation", 5)
    add_child(tabs)
    _add_tab_button(tabs, "المهام", "contracts")
    _add_tab_button(tabs, "الحالة", "vitals")
    _add_tab_button(tabs, "الملف", "profile")
    _add_tab_button(tabs, "شكوى", "complaints")
    _add_tab_button(tabs, "تقييم", "ratings")

    _panel = PanelContainer.new()
    _panel.name = "GameplaySystemsPanel"
    _panel.position = Vector2(12, 174)
    _panel.size = Vector2(minf(440.0, get_viewport_rect().size.x - 24.0), 450)
    _panel.visible = false
    add_child(_panel)
    var margin := MarginContainer.new()
    margin.add_theme_constant_override("margin_left", 12)
    margin.add_theme_constant_override("margin_right", 12)
    margin.add_theme_constant_override("margin_top", 10)
    margin.add_theme_constant_override("margin_bottom", 10)
    _panel.add_child(margin)
    var column := VBoxContainer.new()
    column.add_theme_constant_override("separation", 8)
    margin.add_child(column)
    var heading_row := HBoxContainer.new()
    column.add_child(heading_row)
    var heading := Label.new()
    heading.text = "أنظمة وايز سيتي"
    heading.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    heading.add_theme_font_size_override("font_size", 19)
    heading_row.add_child(heading)
    var close := Button.new()
    close.text = "إغلاق"
    close.pressed.connect(func(): _panel.visible = false)
    heading_row.add_child(close)
    _status = Label.new()
    _status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    _status.add_theme_color_override("font_color", Color(0.95, 0.82, 0.48))
    column.add_child(_status)
    var divider := HSeparator.new()
    column.add_child(divider)
    var scroll := ScrollContainer.new()
    scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
    column.add_child(scroll)
    _body = VBoxContainer.new()
    _body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    _body.add_theme_constant_override("separation", 8)
    scroll.add_child(_body)

func _add_tab_button(parent: HBoxContainer, title: String, tab: String) -> void:
    var button := Button.new()
    button.text = title
    button.custom_minimum_size = Vector2(56, 40)
    button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    button.pressed.connect(func(): _show_tab(tab))
    parent.add_child(button)

func _connect_services() -> void:
    if not ApiClient.request_finished.is_connected(_on_api_request_finished):
        ApiClient.request_finished.connect(_on_api_request_finished)
    if not ContractSystem.contract_tick.is_connected(_on_contract_tick):
        ContractSystem.contract_tick.connect(_on_contract_tick)
    if not ContractSystem.contract_accepted.is_connected(_on_contract_changed):
        ContractSystem.contract_accepted.connect(_on_contract_changed)
    if not ContractSystem.contract_completed.is_connected(_on_contract_completed):
        ContractSystem.contract_completed.connect(_on_contract_completed)
    if not ContractSystem.contract_failed.is_connected(_on_contract_failed):
        ContractSystem.contract_failed.connect(_on_contract_failed)
    if not VitalsVehicleSystem.vitals_changed.is_connected(_on_vitals_changed):
        VitalsVehicleSystem.vitals_changed.connect(_on_vitals_changed)
    if not VitalsVehicleSystem.vehicle_state_changed.is_connected(_on_vehicle_changed):
        VitalsVehicleSystem.vehicle_state_changed.connect(_on_vehicle_changed)
    if not ProfileAchievementsSystem.profile_updated.is_connected(_on_profile_updated):
        ProfileAchievementsSystem.profile_updated.connect(_on_profile_updated)
    if not ProfileAchievementsSystem.achievement_unlocked.is_connected(_on_achievement_unlocked):
        ProfileAchievementsSystem.achievement_unlocked.connect(_on_achievement_unlocked)
    if not WantedReputationSystem.wanted_changed.is_connected(_on_wanted_changed):
        WantedReputationSystem.wanted_changed.connect(_on_wanted_changed)
    if not WantedReputationSystem.jurisdiction_denied.is_connected(_on_system_notice):
        WantedReputationSystem.jurisdiction_denied.connect(_on_system_notice)
    if not VitalsVehicleSystem.vehicle_action_rejected.is_connected(_on_vehicle_action_rejected):
        VitalsVehicleSystem.vehicle_action_rejected.connect(_on_vehicle_action_rejected)
    if not ContractSystem.contract_error.is_connected(_on_system_notice):
        ContractSystem.contract_error.connect(_on_system_notice)

func _show_tab(tab: String) -> void:
    _active_tab = tab
    _panel.visible = true
    _refresh_all()

func _refresh_all() -> void:
    if not is_instance_valid(_body):
        return
    for child in _body.get_children():
        child.queue_free()
    match _active_tab:
        "contracts": _build_contracts_tab()
        "vitals": _build_vitals_tab()
        "profile": _build_profile_tab()
        "complaints": _build_complaints_tab()
        "ratings": _build_ratings_tab()

func _build_contracts_tab() -> void:
    _add_heading("العقود والمهام السريعة")
    var active: Dictionary = ContractSystem.active_contract
    if not active.is_empty():
        var seconds := ContractSystem.get_remaining_seconds()
        _contract_text = _add_label("العقد النشط: %s\\nوجهة التسليم: %s\\nالوقت المتبقي: %s" % [str(active.get("title", "")), str(active.get("destination", "نقطة التسليم")), _format_time(seconds)])
        var finish := Button.new()
        finish.text = "تسليم المهمة"
        finish.pressed.connect(func():
            var err := ContractSystem.request_completion()
            _set_status("أُرسل طلب إكمال المهمة إلى الخادم." if err == OK else "تعذر إرسال الإكمال: " + error_string(err))
        )
        _body.add_child(finish)
        var cancel := Button.new()
        cancel.text = "إلغاء العقد"
        cancel.pressed.connect(func():
            ContractSystem.cancel_contract()
            _refresh_all()
        )
        _body.add_child(cancel)
        return
    _add_label("اختر عقداً واحداً. تبدأ المهلة بعد اعتماد الخادم.")
    for item in ContractSystem.get_board():
        var row := VBoxContainer.new()
        _body.add_child(row)
        var label := Label.new()
        label.text = "%s\\n%s\\nالوجهة: %s\\nالمكافأة: WC$ %d + %d خبرة | المهلة: %d دقيقة" % [
            str(item.title), str(item.description), str(item.get("destination", "نقطة محددة")),
            int(item.cash), int(item.xp), int(item.duration) / 60
        ]
        label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
        row.add_child(label)
        var accept := Button.new()
        accept.text = "قبول العقد"
        var contract_id := str(item.id)
        accept.pressed.connect(func():
            var err := ContractSystem.accept_contract(contract_id)
            _set_status("أُرسل طلب قبول العقد إلى الخادم." if err == OK else "تعذر قبول العقد: " + error_string(err))
        )
        row.add_child(accept)
        row.add_child(HSeparator.new())

func _build_vitals_tab() -> void:
    _add_heading("حالة الشخصية")
    _vitals_text = _add_label("")
    _refresh_vitals_text()
    var food_row := HBoxContainer.new()
    _body.add_child(food_row)
    _add_action_button(food_row, "تناول وجبة", func(): VitalsVehicleSystem.use_consumable("sandwich", 30.0, 5.0))
    _add_action_button(food_row, "شرب ماء", func(): VitalsVehicleSystem.use_consumable("water", 0.0, 35.0))
    _body.add_child(HSeparator.new())
    _add_heading("المركبة الحالية")
    var vehicle_id := _get_active_vehicle_id()
    if vehicle_id <= 0:
        _add_label("لا توجد مركبة شخصية مستدعاة حالياً.")
        return
    var state: Dictionary = VitalsVehicleSystem.vehicle_states.get(str(vehicle_id), {})
    _add_label("رقم المركبة: %d\nالوقود: %.0f%% | السلامة: %.0f%%\nالمحرك: %s\nالقفل: %s" % [
        vehicle_id, float(state.get("fuel", 0.0)), float(state.get("health", 0.0)),
        "يعمل" if bool(state.get("engine_on", false)) else "متوقف",
        "مغلق" if bool(state.get("locked", true)) else "مفتوح"
    ])
    var vehicle_row := HBoxContainer.new()
    _body.add_child(vehicle_row)
    _add_action_button(vehicle_row, "قفل", func(): _request_vehicle(vehicle_id, "lock"))
    _add_action_button(vehicle_row, "فتح", func(): _request_vehicle(vehicle_id, "unlock"))
    var engine_row := HBoxContainer.new()
    _body.add_child(engine_row)
    _add_action_button(engine_row, "تشغيل المحرك", func(): _request_vehicle(vehicle_id, "engine_start"))
    _add_action_button(engine_row, "إطفاء المحرك", func(): _request_vehicle(vehicle_id, "engine_stop"))
    var service_row := HBoxContainer.new()
    _body.add_child(service_row)
    _add_action_button(service_row, "إصلاح", func(): _request_vehicle(vehicle_id, "repair"))
    _add_action_button(service_row, "تعبئة الوقود", func(): _request_vehicle(vehicle_id, "refuel"))

func _build_complaints_tab() -> void:
    _add_heading("شكوى إدارية رسمية")
    _add_label("أرسل بلاغاً موثقاً ضد إداري عند وجود إساءة أو تجاوز. لا ترسل كلمات المرور أو معلوماتك السرية. تتم مراجعة الشكوى من الإدارة العليا.")
    _complaint_target = LineEdit.new()
    _complaint_target.placeholder_text = "رقم حساب الإداري المشكو منه"
    _complaint_target.virtual_keyboard_type = LineEdit.KEYBOARD_TYPE_NUMBER
    _body.add_child(_complaint_target)
    _complaint_category = OptionButton.new()
    for item in [["إساءة استخدام الصلاحيات","abuse"],["سلوك غير مهني","unprofessional"],["تجاوز الصلاحيات","power_misuse"],["إهمال متكرر","neglect"],["أخرى","other"]]:
        _complaint_category.add_item(item[0])
        _complaint_category.set_item_metadata(_complaint_category.item_count - 1, item[1])
    _body.add_child(_complaint_category)
    _complaint_description = TextEdit.new()
    _complaint_description.placeholder_text = "اشرح ما حدث، مع ذكر الوقت التقريبي وما يثبت الواقعة (20 حرفاً على الأقل)."
    _complaint_description.custom_minimum_size = Vector2(0, 120)
    _complaint_description.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    _body.add_child(_complaint_description)
    var submit := Button.new()
    submit.text = "إرسال الشكوى إلى الإدارة"
    submit.pressed.connect(_submit_player_complaint)
    _body.add_child(submit)
    var refresh := Button.new()
    refresh.text = "عرض شكاواي السابقة"
    refresh.pressed.connect(_load_player_complaints)
    _body.add_child(refresh)
    _add_heading("سجل الشكاوى")
    _complaint_results = VBoxContainer.new()
    _complaint_results.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    _body.add_child(_complaint_results)
    _load_player_complaints()

func _build_ratings_tab() -> void:
    _add_heading("تقييم خدمة الإدارة")
    _add_label("بعد إغلاق تذكرتك، قيّم الإداري الذي تابعها. يمكن إرسال تقييم واحد فقط لكل تذكرة.")
    _rating_ticket_select = OptionButton.new()
    _rating_ticket_select.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    _body.add_child(_rating_ticket_select)
    _rating_service_select = _make_rating_select("سرعة الخدمة")
    _rating_performance_select = _make_rating_select("جودة التعامل")
    _rating_discipline_select = _make_rating_select("الالتزام والاحتراف")
    _rating_note = LineEdit.new()
    _rating_note.placeholder_text = "ملاحظة اختيارية (حتى 500 حرف)"
    _body.add_child(_rating_note)
    var actions := HBoxContainer.new()
    _body.add_child(actions)
    _add_action_button(actions, "تحديث التذاكر", _load_rateable_tickets)
    _add_action_button(actions, "إرسال التقييم", _submit_admin_rating)
    _load_rateable_tickets()


func _make_rating_select(title: String) -> OptionButton:
    var row := HBoxContainer.new()
    _body.add_child(row)
    var label := Label.new()
    label.text = title
    label.custom_minimum_size.x = 125
    row.add_child(label)
    var select := OptionButton.new()
    select.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    for score in range(1, 6):
        select.add_item(str(score) + " / 5")
    row.add_child(select)
    return select


func _load_rateable_tickets() -> void:
    if ApiClient.access_token.is_empty():
        _set_status("سجّل الدخول لعرض التذاكر القابلة للتقييم.")
        return
    var err := V25AdminService.rateable_tickets()
    if err != OK:
        _set_status("تعذر تحميل التذاكر القابلة للتقييم: " + error_string(err))


func _submit_admin_rating() -> void:
    if not is_instance_valid(_rating_ticket_select) or _rating_ticket_select.item_count == 0:
        _set_status("لا توجد تذكرة مغلقة قابلة للتقييم.")
        return
    var ticket_data: Dictionary = _rating_ticket_select.get_item_metadata(_rating_ticket_select.selected)
    var ticket_id := int(ticket_data.get("ticket_id", 0))
    var admin_id := int(ticket_data.get("admin_id", 0))
    if ticket_id <= 0 or admin_id <= 0:
        _set_status("بيانات التذكرة أو الإداري غير صالحة.")
        return
    var note := _rating_note.text.strip_edges() if is_instance_valid(_rating_note) else ""
    if note.length() > 500:
        _set_status("الملاحظة لا يمكن أن تتجاوز 500 حرف.")
        return
    var err := V25AdminService.rate_admin(
        admin_id, ticket_id,
        _rating_service_select.selected + 1,
        _rating_performance_select.selected + 1,
        _rating_discipline_select.selected + 1,
        note
    )
    _set_status("جارٍ إرسال التقييم..." if err == OK else "تعذر إرسال التقييم: " + error_string(err))


func _submit_player_complaint() -> void:
    if ApiClient.access_token.is_empty():
        _set_status("سجّل الدخول أولاً لإرسال الشكوى.")
        return
    var target_id := int(_complaint_target.text.strip_edges())
    var description := _complaint_description.text.strip_edges()
    if target_id <= 0 or description.length() < 20:
        _set_status("أدخل رقم حساب صحيحاً ووصفاً لا يقل عن 20 حرفاً.")
        return
    var category := str(_complaint_category.get_item_metadata(_complaint_category.selected))
    var err := V25AdminService.create_staff_complaint(target_id, category, description)
    _set_status("جارٍ إرسال الشكوى..." if err == OK else "تعذر إرسال الشكوى: " + error_string(err))

func _load_player_complaints() -> void:
    if ApiClient.access_token.is_empty():
        _set_status("سجّل الدخول لعرض الشكاوى السابقة.")
        return
    var err := V25AdminService.staff_complaints()
    if err != OK:
        _set_status("تعذر تحميل الشكاوى: " + error_string(err))

func _on_api_request_finished(operation: String, success: bool, payload: Dictionary) -> void:
    if not is_instance_valid(_panel) or not _panel.visible:
        return
    if _active_tab == "complaints":
        if operation == "v27_staff_complaint_create":
            if success:
                _set_status("تم تسجيل الشكوى بنجاح. رقمها: %s" % str(payload.get("complaint_id", "—")))
                if is_instance_valid(_complaint_description):
                    _complaint_description.text = ""
                _load_player_complaints()
            else:
                _set_status("رفض الخادم الشكوى: " + str(payload.get("detail", payload)))
        elif operation == "v27_staff_complaints":
            if not success:
                _set_status("تعذر تحميل سجل الشكاوى.")
                return
            if not is_instance_valid(_complaint_results):
                return
            for child in _complaint_results.get_children():
                child.queue_free()
            var items: Array = payload.get("complaints", [])
            if items.is_empty():
                _add_complaint_result("لا توجد شكاوى مسجلة.")
                return
            for item in items:
                var status := str(item.get("status", "open"))
                var status_ar := "قيد المراجعة" if status == "open" else "تم تثبيت المخالفة" if status == "upheld" else "مرفوضة"
                var details := str(item.get("decision_reason", ""))
                if details.is_empty():
                    details = str(item.get("description", ""))
                _add_complaint_result("شكوى #%s | حساب الإداري: %s\nالحالة: %s\nالنوع: %s\nالتفاصيل: %s" % [
                    str(item.get("id", "")), str(item.get("subject_id", "")), status_ar,
                    str(item.get("category", "")), details
                ])
    elif _active_tab == "ratings":
        if operation == "v27_rating_eligible":
            if not success:
                _set_status("تعذر تحميل التذاكر القابلة للتقييم: " + str(payload.get("detail", payload)))
                return
            if not is_instance_valid(_rating_ticket_select):
                return
            _rating_ticket_select.clear()
            var items: Array = payload.get("tickets", [])
            for item in items:
                var ticket_id := int(item.get("ticket_id", 0))
                var admin_id := int(item.get("assigned_admin_id", 0))
                var subject := str(item.get("subject", "تذكرة"))
                var admin_name := str(item.get("admin_name", "الإداري #" + str(admin_id)))
                _rating_ticket_select.add_item("#%d — %s — %s" % [ticket_id, subject, admin_name])
                _rating_ticket_select.set_item_metadata(_rating_ticket_select.item_count - 1, {
                    "ticket_id": ticket_id, "admin_id": admin_id
                })
            if items.is_empty():
                _set_status("لا توجد تذاكر مغلقة جديدة تحتاج إلى تقييم.")
            else:
                _set_status("اختر التذكرة ثم قيّم الخدمة من 1 إلى 5.")
        elif operation == "v27_admin_rating":
            if success:
                _set_status("تم حفظ تقييمك. شكراً لمساعدتنا على تحسين الإدارة.")
                if is_instance_valid(_rating_note):
                    _rating_note.text = ""
                _load_rateable_tickets()
            else:
                _set_status("رفض الخادم التقييم أو سبق تقييم هذه التذكرة: " + str(payload.get("detail", payload)))

func _add_complaint_result(value: String) -> void:
    var label := Label.new()
    label.text = value
    label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    _complaint_results.add_child(label)
    _complaint_results.add_child(HSeparator.new())

func _build_profile_tab() -> void:
    _add_heading("الملف والإنجازات")
    var snapshot := ProfileAchievementsSystem.get_profile_snapshot()
    var stats: Dictionary = snapshot.get("statistics", {})
    var player_profile: Dictionary = snapshot.get("profile", {})
    _profile_text = _add_label("%s | المستوى %d\nالرصيد: WC$ %d | الخبرة: %d XP\nالعقود المكتملة: %d\nالمسافة: %d كم\nالمركبات: %d\nوقت اللعب: %d دقيقة\nالسمعة: %d\nالمطلوبية: %d/5" % [
        str(player_profile.get("display_name", "Citizen")), int(player_profile.get("level", 1)),
        int(player_profile.get("cash", 0)), int(player_profile.get("xp", 0)),
        int(stats.get("contracts_completed", 0)), int(stats.get("distance_km", 0)),
        int(stats.get("vehicles_owned", 0)), int(stats.get("playtime_minutes", 0)),
        WantedReputationSystem.reputation, WantedReputationSystem.wanted_level
    ])
    _add_heading("سجل المخالفات الأخير")
    if WantedReputationSystem.offence_history.is_empty():
        _add_label("لا توجد مخالفات مسجلة.")
    else:
        for offence in WantedReputationSystem.offence_history.slice(0, 5):
            _add_label("%s — شدة %d" % [str(offence.get("description", offence.get("code", "مخالفة"))), int(offence.get("severity", 1))])
    _add_heading("الألقاب المفتوحة")
    if ProfileAchievementsSystem.unlocked.is_empty():
        _add_label("لم تفتح إنجازات بعد. أكمل العقود وحقق أهداف القيادة.")
    else:
        for achievement_id in ProfileAchievementsSystem.unlocked:
            var spec_title := achievement_id
            for spec in ProfileAchievementsSystem.ACHIEVEMENTS:
                if str(spec.id) == achievement_id:
                    spec_title = str(spec.title)
                    break
            var button := Button.new()
            button.text = "استخدام لقب: " + spec_title
            button.pressed.connect(func():
                ProfileAchievementsSystem.set_title(achievement_id)
                _set_status("أُرسل طلب تغيير اللقب إلى الخادم.")
            )
            _body.add_child(button)

func _add_heading(value: String) -> void:
    var label := Label.new()
    label.text = value
    label.add_theme_font_size_override("font_size", 17)
    _body.add_child(label)

func _add_label(value: String) -> Label:
    var label := Label.new()
    label.text = value
    label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    _body.add_child(label)
    return label

func _add_action_button(parent: HBoxContainer, title: String, action: Callable) -> void:
    var button := Button.new()
    button.text = title
    button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    button.pressed.connect(action)
    parent.add_child(button)

func _request_vehicle(vehicle_id: int, action: String) -> void:
    var err := VitalsVehicleSystem.request_vehicle_action(str(vehicle_id), action)
    _set_status("أُرسل طلب المركبة إلى الخادم." if err == OK else "تعذر تنفيذ الإجراء: " + error_string(err))

func _get_active_vehicle_id() -> int:
    if not is_instance_valid(_game_root):
        return 0
    return int(_game_root.get("active_server_vehicle_id"))

func _refresh_vitals_text() -> void:
    if not is_instance_valid(_vitals_text):
        return
    var data: Dictionary = VitalsVehicleSystem.vitals
    _vitals_text.text = "الصحة: %.0f%%\nالجوع: %.0f%%\nالعطش: %.0f%%\nالحالة: %s" % [
        float(data.get("health", 100.0)), float(data.get("hunger", 100.0)),
        float(data.get("thirst", 100.0)), str(data.get("condition", "healthy"))
    ]

func _format_time(seconds: int) -> String:
    return "%02d:%02d" % [seconds / 60, seconds % 60]

func _set_status(message: String) -> void:
    if is_instance_valid(_status):
        _status.text = message

func _on_contract_tick(_contract_id: String, seconds_left: int) -> void:
    if _active_tab == "contracts" and is_instance_valid(_contract_text):
        _contract_text.text = "الوقت المتبقي: " + _format_time(seconds_left)

func _on_contract_changed(_contract_id: String) -> void:
    if _active_tab == "contracts": _refresh_all()

func _on_contract_completed(_contract_id: String, reward_cash: int, reward_xp: int) -> void:
    _set_status("اكتملت المهمة: +WC$ %d و+%d خبرة." % [reward_cash, reward_xp])
    _refresh_all()

func _on_contract_failed(_contract_id: String, reason: String) -> void:
    _set_status("لم تكتمل المهمة: " + reason)
    _refresh_all()

func _on_vitals_changed(_snapshot: Dictionary) -> void:
    if _active_tab == "vitals": _refresh_vitals_text()

func _on_vehicle_changed(_vehicle_id: String, _snapshot: Dictionary) -> void:
    if _active_tab == "vitals": _refresh_all()

func _on_profile_updated(_profile: Dictionary) -> void:
    if _active_tab == "profile": _refresh_all()

func _on_achievement_unlocked(_id: String, title: String, reward_cash: int, reward_xp: int) -> void:
    _set_status("إنجاز جديد: %s — WC$ %d + %d خبرة" % [title, reward_cash, reward_xp])
    if _active_tab == "profile": _refresh_all()

func _on_wanted_changed(level: int, _reason: String) -> void:
    if _active_tab == "profile": _refresh_all()

func _on_system_notice(message: String) -> void:
    _set_status(message)

func _on_vehicle_action_rejected(_vehicle_id: String, reason: String) -> void:
    _set_status(reason)
