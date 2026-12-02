extends CanvasLayer
## V54: Arabic-first personal garage using the existing server-owned vehicle services.

var _panel: PanelContainer
var _list: VBoxContainer
var _status: Label
var _vehicle_select: OptionButton
var _upgrade_select: OptionButton
var _color_input: LineEdit
var _selected_vehicle_id := 0
var _vehicles: Array = []
var _pending_operation := ""
signal store_requested(vehicle_id: int)

func configure(_main_node: Node3D) -> void:
    if not ApiClient.request_finished.is_connected(_on_request_finished):
        ApiClient.request_finished.connect(_on_request_finished)
    _build_ui()

func _build_ui() -> void:
    var root := Control.new()
    root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    root.mouse_filter = Control.MOUSE_FILTER_IGNORE
    root.layout_direction = Control.LAYOUT_DIRECTION_RTL
    add_child(root)

    var toggle := Button.new()
    toggle.text = "مرآبي"
    toggle.position = Vector2(18, 260)
    toggle.custom_minimum_size = Vector2(150, 46)
    toggle.pressed.connect(_toggle_panel)
    root.add_child(toggle)

    _panel = PanelContainer.new()
    _panel.set_anchors_preset(Control.PRESET_TOP_LEFT)
    var viewport_width := get_viewport().get_visible_rect().size.x
    var panel_width := minf(460.0, maxf(290.0, viewport_width - 24.0))
    _panel.offset_left = 12
    _panel.offset_top = 72
    _panel.offset_right = 12 + panel_width
    _panel.offset_bottom = 700
    _panel.visible = false
    root.add_child(_panel)

    var body := VBoxContainer.new()
    body.add_theme_constant_override("separation", 7)
    _panel.add_child(body)

    var heading := Label.new()
    heading.text = "المرآب الشخصي"
    heading.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    heading.add_theme_font_size_override("font_size", 22)
    body.add_child(heading)

    var subtitle := Label.new()
    subtitle.text = "إدارة مركباتك وصيانتها وتأمينها وترقيتها"
    subtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    body.add_child(subtitle)

    _status = Label.new()
    _status.text = "اضغط تحديث لتحميل مركباتك"
    _status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    body.add_child(_status)

    _vehicle_select = OptionButton.new()
    _vehicle_select.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    _vehicle_select.item_selected.connect(_on_vehicle_selected)
    body.add_child(_vehicle_select)

    var scroll := ScrollContainer.new()
    scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
    scroll.custom_minimum_size = Vector2(0, 230)
    body.add_child(scroll)
    _list = VBoxContainer.new()
    _list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    _list.add_theme_constant_override("separation", 5)
    scroll.add_child(_list)

    var driving_row := HBoxContainer.new()
    body.add_child(driving_row)
    _add_action_button(driving_row, "إخراج للقيادة", _spawn_selected_vehicle)
    _add_action_button(driving_row, "إرجاع للمرآب", _store_selected_vehicle)

    var service_title := Label.new()
    service_title.text = "الخدمات"
    service_title.add_theme_font_size_override("font_size", 17)
    body.add_child(service_title)

    var service_row := HBoxContainer.new()
    body.add_child(service_row)
    _add_action_button(service_row, "إصلاح", _repair_vehicle)
    _add_action_button(service_row, "تعبئة الوقود", _refuel_vehicle)
    _add_action_button(service_row, "تأمين 7 أيام", _renew_insurance)

    var insurance_row := HBoxContainer.new()
    body.add_child(insurance_row)
    _add_action_button(insurance_row, "مطالبة تأمين", _claim_insurance)
    _add_action_button(insurance_row, "إيداع بالمرآب", _store_vehicle)
    _add_action_button(insurance_row, "قفل / فتح", _toggle_lock)

    var upgrade_row := HBoxContainer.new()
    body.add_child(upgrade_row)
    _upgrade_select = OptionButton.new()
    _upgrade_select.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    for item in ["المحرك", "الفرامل", "التعليق", "الأداء"]:
        _upgrade_select.add_item(item)
    upgrade_row.add_child(_upgrade_select)
    _add_action_button(upgrade_row, "شراء ترقية", _upgrade_vehicle)

    var color_row := HBoxContainer.new()
    body.add_child(color_row)
    _color_input = LineEdit.new()
    _color_input.placeholder_text = "لون HEX مثال #20252B"
    _color_input.text = "#20252B"
    _color_input.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    color_row.add_child(_color_input)
    _add_action_button(color_row, "تغيير اللون", _change_color)

    var footer := HBoxContainer.new()
    body.add_child(footer)
    _add_action_button(footer, "تحديث", _load_vehicles)
    _add_action_button(footer, "إغلاق", func(): _panel.visible = false)

func _add_action_button(parent: Node, label: String, callback: Callable) -> void:
    var button := Button.new()
    button.text = label
    button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    button.pressed.connect(callback)
    parent.add_child(button)

func _toggle_panel() -> void:
    _panel.visible = not _panel.visible
    if _panel.visible and _vehicles.is_empty():
        _load_vehicles()

func _load_vehicles() -> void:
    if not _begin_request("vehicle_mine", "جارٍ تحميل المرآب..."):
        return
    var err := ApiClient.fetch_my_vehicles()
    if err != OK:
        _end_request("تعذر إرسال طلب المرآب.")

func _begin_request(operation: String, message: String) -> bool:
    if not _pending_operation.is_empty():
        _status.text = "انتظر انتهاء العملية الحالية."
        return false
    _pending_operation = operation
    _status.text = message
    _set_controls_disabled(true)
    return true

func _end_request(message: String) -> void:
    _pending_operation = ""
    _status.text = message
    _set_controls_disabled(false)

func _set_controls_disabled(disabled: bool) -> void:
    if is_instance_valid(_vehicle_select):
        _vehicle_select.disabled = disabled
    if is_instance_valid(_upgrade_select):
        _upgrade_select.disabled = disabled

func _selected_vehicle() -> Dictionary:
    for item in _vehicles:
        if item is Dictionary and int(item.get("id", 0)) == _selected_vehicle_id:
            return item
    return {}

func _render_vehicles() -> void:
    _vehicle_select.clear()
    for child in _list.get_children():
        child.queue_free()
    var previous_id := _selected_vehicle_id
    _selected_vehicle_id = 0
    for item in _vehicles:
        if not item is Dictionary:
            continue
        var vehicle_id := int(item.get("id", 0))
        var stored_text := "داخل المرآب" if bool(item.get("stored", true)) else "خارج المرآب"
        var label := "%s | %s | #%d" % [str(item.get("display_name", item.get("model_id", "مركبة"))), stored_text, vehicle_id]
        _vehicle_select.add_item(label)
        if _selected_vehicle_id == 0:
            _selected_vehicle_id = vehicle_id
        if vehicle_id == previous_id:
            _vehicle_select.select(_vehicle_select.item_count - 1)
            _selected_vehicle_id = vehicle_id
        var card := PanelContainer.new()
        _list.add_child(card)
        var details := VBoxContainer.new()
        card.add_child(details)
        var name := Label.new()
        name.text = str(item.get("display_name", "مركبة")) + " — " + str(item.get("plate", "بدون لوحة"))
        details.add_child(name)
        var state := Label.new()
        state.text = "الحالة: %s | القفل: %s | الصحة: %d/1000 | الوقود: %.1f%%" % [
            stored_text,
            "مغلق" if bool(item.get("locked", true)) else "مفتوح",
            int(item.get("health", 1000)),
            float(item.get("fuel", 100.0))
        ]
        details.add_child(state)
        var upgrades := Label.new()
        upgrades.text = "المحرك %d/5 | الفرامل %d/5 | التعليق %d/5 | الأداء %d/5" % [
            int(item.get("engine_level", 0)), int(item.get("brakes_level", 0)),
            int(item.get("suspension_level", 0)), int(item.get("performance_level", 0))
        ]
        details.add_child(upgrades)
        var insurance_until := int(item.get("insurance_until", 0))
        var insurance := Label.new()
        insurance.text = "التأمين: ساري" if insurance_until > int(Time.get_unix_time_from_system()) else "التأمين: منتهي أو غير موجود"
        details.add_child(insurance)
    if _vehicle_select.item_count > 0:
        if _vehicle_select.selected < 0:
            _vehicle_select.select(0)
        _status.text = "لديك %d مركبة مسجلة في المرآب." % _vehicles.size()
    else:
        _status.text = "لا تملك مركبات بعد. يمكنك شراء مركبة من المعارض."

func _on_vehicle_selected(index: int) -> void:
    if index >= 0 and index < _vehicle_select.item_count:
        var item := _vehicles[index]
        if item is Dictionary:
            _selected_vehicle_id = int(item.get("id", 0))

func _send_vehicle_action(operation: String, message: String, callback: Callable) -> void:
    if _selected_vehicle_id <= 0:
        _status.text = "اختر مركبة أولاً."
        return
    if not _begin_request(operation, message):
        return
    var err: Error = callback.call()
    if err != OK:
        _end_request("تعذر إرسال العملية. تحقق من الاتصال وحاول مجدداً.")

func _spawn_selected_vehicle() -> void:
    var vehicle := _selected_vehicle()
    if vehicle.is_empty():
        _status.text = "لا توجد مركبة محددة. اشترِ مركبة أولاً من المعرض."
        return
    if not bool(vehicle.get("stored", true)):
        _status.text = "هذه المركبة خارج المرآب بالفعل."
        return
    _send_vehicle_action("vehicle_spawn", "جارٍ إخراج المركبة للقيادة...", func(): return ApiClient.spawn_owned_vehicle(_selected_vehicle_id))

func _store_selected_vehicle() -> void:
    var vehicle := _selected_vehicle()
    if vehicle.is_empty():
        _status.text = "اختر مركبة أولاً."
        return
    if bool(vehicle.get("stored", true)):
        _status.text = "المركبة موجودة بالفعل داخل المرآب."
        return
    if not _begin_request("vehicle_store", "جارٍ إرجاع المركبة إلى المرآب..."):
        return
    store_requested.emit(_selected_vehicle_id)

func _repair_vehicle() -> void:
    var vehicle := _selected_vehicle()
    if bool(vehicle.get("stored", true)):
        _status.text = "أخرج المركبة إلى مركز الصيانة قبل الإصلاح."
        return
    _send_vehicle_action("vehicle_service", "جارٍ إصلاح المركبة...", func(): return ApiClient.service_vehicle(_selected_vehicle_id, "repair"))

func _refuel_vehicle() -> void:
    var vehicle := _selected_vehicle()
    if bool(vehicle.get("stored", true)):
        _status.text = "أخرج المركبة إلى محطة الوقود قبل التعبئة."
        return
    _send_vehicle_action("vehicle_service", "جارٍ تعبئة الوقود...", func(): return ApiClient.service_vehicle(_selected_vehicle_id, "refuel"))

func _renew_insurance() -> void:
    _send_vehicle_action("vehicle_insurance", "جارٍ تجديد التأمين لمدة 7 أيام...", func(): return ApiClient.insure_owned_vehicle(_selected_vehicle_id, "renew"))

func _claim_insurance() -> void:
    _send_vehicle_action("vehicle_insurance", "جارٍ إرسال مطالبة التأمين...", func(): return ApiClient.insure_owned_vehicle(_selected_vehicle_id, "claim"))

func _store_vehicle() -> void:
    var vehicle := _selected_vehicle()
    if bool(vehicle.get("stored", true)):
        _status.text = "هذه المركبة موجودة بالفعل داخل المرآب."
        return
    _send_vehicle_action("vehicle_garage", "جارٍ إيداع المركبة...", func(): return ApiClient.set_vehicle_garage(_selected_vehicle_id, true))

func _toggle_lock() -> void:
    var vehicle := _selected_vehicle()
    if vehicle.is_empty():
        _status.text = "اختر مركبة أولاً."
        return
    var next_locked := not bool(vehicle.get("locked", true))
    _send_vehicle_action("vehicle_lock", "جارٍ تغيير حالة القفل...", func(): return ApiClient.set_owned_vehicle_lock(_selected_vehicle_id, next_locked))

func _upgrade_vehicle() -> void:
    var vehicle := _selected_vehicle()
    if not bool(vehicle.get("stored", true)):
        _status.text = "يجب إيداع المركبة في المرآب قبل ترقيتها."
        return
    var upgrades := ["engine", "brakes", "suspension", "performance"]
    var index := clampi(_upgrade_select.selected, 0, upgrades.size() - 1)
    _send_vehicle_action("vehicle_upgrade", "جارٍ تنفيذ الترقية...", func(): return ApiClient.upgrade_owned_vehicle(_selected_vehicle_id, upgrades[index]))

func _change_color() -> void:
    var vehicle := _selected_vehicle()
    if not bool(vehicle.get("stored", true)):
        _status.text = "يجب إيداع المركبة في المرآب قبل تعديلها."
        return
    var color := _color_input.text.strip_edges().to_upper()
    if color.length() != 7 or not color.begins_with("#"):
        _status.text = "أدخل اللون بصيغة HEX مثل #20252B."
        return
    _send_vehicle_action("vehicle_custom", "جارٍ تغيير لون المركبة...", func(): return ApiClient.customize_owned_vehicle(_selected_vehicle_id, {"color":color}))

func store_request_failed(message: String) -> void:
    if _pending_operation == "vehicle_store":
        _end_request(message)

func _on_request_finished(operation: String, success: bool, payload: Dictionary) -> void:
    if operation == "vehicle_spawn":
        if success:
            _pending_operation = ""
            _set_controls_disabled(false)
            _status.text = "تم إخراج المركبة. اقترب منها واضغط زر التفاعل للدخول والقيادة."
            _load_vehicles()
        else:
            _end_request("تعذر إخراج المركبة: " + str(payload.get("detail", "تحقق من حالتها.")))
        return
    if operation == "vehicle_store":
        if success:
            _pending_operation = ""
            _set_controls_disabled(false)
            _status.text = "تم إرجاع المركبة وحفظها في المرآب."
            _load_vehicles()
        else:
            _end_request("تعذر إرجاع المركبة: " + str(payload.get("detail", "تحقق من عهدة القيادة.")))
        return
    if operation == "vehicle_mine":
        if not success:
            _end_request("فشل تحميل المرآب: " + str(payload.get("detail", "خطأ في الاتصال")))
            return
        var rows: Variant = payload.get("items", [])
        _vehicles = rows if rows is Array else []
        _pending_operation = ""
        _set_controls_disabled(false)
        _render_vehicles()
        return
    if operation != _pending_operation:
        return
    if success:
        var detail := "اكتملت العملية بنجاح."
        if payload.has("cost"):
            detail += " التكلفة: %s$" % _format_money(int(payload.get("cost", 0)))
        if payload.has("cash"):
            detail += " | النقد: %s$" % _format_money(int(payload.get("cash", 0)))
        if payload.has("bank"):
            detail += " | البنك: %s$" % _format_money(int(payload.get("bank", 0)))
        _pending_operation = ""
        _set_controls_disabled(false)
        _status.text = detail
        _load_vehicles()
    else:
        _end_request("لم تنجح العملية: " + str(payload.get("detail", "راجع حالة المركبة والرصيد.")))

func _format_money(amount: int) -> String:
    var raw := str(maxi(0, amount))
    var result := ""
    for index in range(raw.length()):
        if index > 0 and (raw.length() - index) % 3 == 0:
            result += ","
        result += raw.substr(index, 1)
    return result
