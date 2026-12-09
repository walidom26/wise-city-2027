extends CanvasLayer
## V26.1 Arabic server-authoritative administration console.
## Every mutating action is sent to the existing V25 API and is audited server-side.

var panel: PanelContainer
var output: RichTextLabel
var target_input: LineEdit
var player_search_input: LineEdit
var reason_input: LineEdit
var duration_input: LineEdit
var pending_duration_seconds := 0
var action_select: OptionButton
var ticket_input: LineEdit
var ticket_reply_input: LineEdit
var ticket_admin_input: LineEdit
var ticket_status_select: OptionButton
var ticket_assign_button: Control
var ticket_claim_button: Control
var supervisor_id_input: LineEdit
var faction_select: OptionButton
var leader_id_input: LineEdit
var supervision_reason_input: LineEdit
var nav_tabs: HBoxContainer
var supervision_box: PanelContainer
var supervisor_assignment_row: Control
var supervisor_assignment_button: Control
var supervisor_removal_button: Control
var supervisor_roster_button: Control
var leader_management_row: Control
var duty_controls_row: Control
var player_action_panel: Control
var ticket_panel: Control
var appeals_panel: PanelContainer
var staff_panel: PanelContainer
var staff_id_input: LineEdit
var staff_reason_input: LineEdit
var staff_role_select: OptionButton
var staff_manage_row: Control
var staff_tab_button: Button
var audit_tab_button: Button
var archive_month_button: Button
var discipline_target_input: LineEdit
var discipline_reason_input: LineEdit
var discipline_duration_input: LineEdit
var discipline_action_select: OptionButton
var discipline_controls: Control
var discipline_appeal_id_input: LineEdit
var discipline_appeal_reason_input: LineEdit
var discipline_appeal_review_controls: Control
var staff_complaint_target_input: LineEdit
var staff_complaint_category_select: OptionButton
var staff_complaint_description_input: LineEdit
var staff_complaint_id_input: LineEdit
var staff_complaint_decision_reason_input: LineEdit
var staff_complaint_review_controls: Control
var appeal_id_input: LineEdit
var appeal_reason_input: LineEdit
var appeal_review_controls: Control
var player_search_row: Control
var admin_permissions: Array = []
var admin_role_name := ""
var status_line: Label
var confirmation_token := ""
var pending_sensitive_action := ""
var pending_sensitive_target := 0
var pending_sensitive_position := Vector3.ZERO
var _duty_active := false
var _last_activity_msec := 0
var _heartbeat_elapsed := 0.0

const BG := Color("#0b141a")
const CARD := Color("#14252d")
const TEAL := Color("#45d6bd")
const GOLD := Color("#e2b968")
const INK := Color("#eaf2f4")
const MUTED := Color("#9cb0b5")

func _ready() -> void:
    layer = 80
    _last_activity_msec = Time.get_ticks_msec()
    ApiClient.request_finished.connect(_on_request_finished)
    _build()
    visible = false

func _style(bg: Color, border := Color("#294650")) -> StyleBoxFlat:
    var s := StyleBoxFlat.new()
    s.bg_color = bg
    s.border_color = border
    s.set_border_width_all(1)
    s.set_corner_radius_all(10)
    s.content_margin_left = 14
    s.content_margin_right = 14
    s.content_margin_top = 10
    s.content_margin_bottom = 10
    return s

func _button(text: String, cb: Callable, primary := false) -> Button:
    var b := Button.new()
    b.text = text
    b.custom_minimum_size.y = 42
    b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    b.add_theme_font_size_override("font_size", 15)
    b.add_theme_color_override("font_color", Color("#102027") if primary else INK)
    b.add_theme_stylebox_override("normal", _style(TEAL if primary else CARD, TEAL if primary else Color("#294650")))
    b.add_theme_stylebox_override("hover", _style(Color("#2d5962")))
    b.pressed.connect(cb)
    return b

func _line(placeholder: String) -> LineEdit:
    var e := LineEdit.new()
    e.placeholder_text = placeholder
    e.alignment = HORIZONTAL_ALIGNMENT_RIGHT
    e.custom_minimum_size.y = 42
    e.add_theme_color_override("font_color", INK)
    e.add_theme_stylebox_override("normal", _style(Color("#102027")))
    return e

func _label(text: String, size := 15, color := INK) -> Label:
    var l := Label.new()
    l.text = text
    l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
    l.add_theme_font_size_override("font_size", size)
    l.add_theme_color_override("font_color", color)
    l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    return l

func _build() -> void:
    panel = PanelContainer.new()
    panel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    panel.add_theme_stylebox_override("panel", _style(BG, TEAL))
    add_child(panel)
    var margin := MarginContainer.new()
    margin.add_theme_constant_override("margin_left", 28)
    margin.add_theme_constant_override("margin_right", 28)
    margin.add_theme_constant_override("margin_top", 22)
    margin.add_theme_constant_override("margin_bottom", 22)
    panel.add_child(margin)
    var root := VBoxContainer.new()
    root.add_theme_constant_override("separation", 10)
    margin.add_child(root)
    var header := HBoxContainer.new()
    root.add_child(header)
    var title := _label("لوحة إدارة WISE CITY — تشغيل الخادم", 25, TEAL)
    title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    header.add_child(title)
    header.add_child(_button("إغلاق", func(): visible = false))
    root.add_child(_label("لا توجد إجراءات شكلية: الصلاحيات، التأكيد، التنفيذ، والحفظ تتم على الخادم. تظهر رسائل الرفض هنا.", 13, MUTED))
    nav_tabs = HBoxContainer.new()
    var tabs := nav_tabs
    tabs.add_theme_constant_override("separation", 6)
    root.add_child(tabs)
    tabs.add_child(_button("لوحة الملخص", func(): _load_dashboard(), true))
    tabs.add_child(_button("اللاعبون والمراقبة", func(): _load_players()))
    tabs.add_child(_button("التذاكر والمحادثات", func(): _load_tickets()))
    tabs.add_child(_button("استئنافات العقوبات", func(): _load_appeals()))
    tabs.add_child(_button("الفصائل والبلاغات", func(): _load_tools()))
    audit_tab_button = _button("السجلات", func(): _load_audit())
    tabs.add_child(audit_tab_button)
    staff_tab_button = _button("فريق الإدارة", func(): _load_staff())
    tabs.add_child(staff_tab_button)
    tabs.add_child(_button("تقييمات وساعات الإداريين", func(): _load_monthly()))
    archive_month_button = _button("إغلاق وأرشفة الشهر السابق", func(): _archive_previous_month())
    tabs.add_child(archive_month_button)
    tabs.add_child(_button("الأرشيف الشهري", func(): _load_monthly_archive()))
    supervision_box = PanelContainer.new()
    supervision_box.add_theme_stylebox_override("panel", _style(CARD))
    root.add_child(supervision_box)
    var supervision_content := VBoxContainer.new()
    supervision_content.add_theme_constant_override("separation", 7)
    supervision_box.add_child(supervision_content)
    supervision_content.add_child(_label("إشراف الفصائل — تعيين المشرف والقائد فقط", 16, GOLD))
    supervision_content.add_child(_label("المشرف لا يتدخل في الرتب أو التجنيد أو العقوبات أو العمليات اليومية؛ صلاحياته محصورة في تعيين قائد فصيله وعزله.", 12, MUTED))
    var supervisor_row := HBoxContainer.new()
    supervisor_assignment_row = supervisor_row
    supervision_content.add_child(supervisor_row)
    supervisor_id_input = _line("معرّف الإداري المراد تعيينه مشرفاً")
    supervisor_row.add_child(supervisor_id_input)
    faction_select = OptionButton.new()
    for item in [["الشرطة","police"],["الجيش","army"],["الحرس الجمهوري","republican_guard"],["الطب / EMS","ems"]]:
        faction_select.add_item(item[0])
        faction_select.set_item_metadata(faction_select.item_count - 1, item[1])
    supervisor_row.add_child(faction_select)
    supervision_reason_input = _line("سبب التعيين أو تغيير القائد")
    supervision_content.add_child(supervision_reason_input)
    supervisor_assignment_button = _button("تعيين كمشرف للفصيل المحدد", func(): _assign_supervisor(), true)
    supervision_content.add_child(supervisor_assignment_button)
    supervisor_removal_button = _button("عزل المشرف وإرجاع رتبته السابقة", func(): _remove_supervisor())
    supervision_content.add_child(supervisor_removal_button)
    supervisor_roster_button = _button("عرض قائمة مشرفي الفصائل", func(): V25AdminService.faction_supervisors())
    supervision_content.add_child(supervisor_roster_button)
    var leader_row := HBoxContainer.new()
    leader_management_row = leader_row
    supervision_content.add_child(leader_row)
    leader_id_input = _line("معرّف عضو الفصيل ليصبح القائد")
    leader_row.add_child(leader_id_input)
    leader_row.add_child(_button("تعيين قائداً", func(): _appoint_leader(), true))
    leader_row.add_child(_button("عزل القائد", func(): _remove_leader()))
    supervision_content.add_child(_button("عرض الفصيل المسند إليّ والقائد الحالي", func(): V25AdminService.faction_supervision_scope()))
    var duty_row := HBoxContainer.new()
    duty_controls_row = duty_row
    duty_row.add_theme_constant_override("separation", 6)
    root.add_child(duty_row)
    duty_row.add_child(_button("بدء المناوبة", func(): _start_duty(), true))
    duty_row.add_child(_button("إنهاء المناوبة", func(): _stop_duty()))
    duty_row.add_child(_button("تحديث وقت النشاط", func(): V25AdminService.duty_heartbeat()))
    var actions := PanelContainer.new()
    player_action_panel = actions
    actions.add_theme_stylebox_override("panel", _style(CARD))
    root.add_child(actions)
    var action_box := VBoxContainer.new()
    action_box.add_theme_constant_override("separation", 7)
    actions.add_child(action_box)
    action_box.add_child(_label("إجراء مباشر على لاعب — النقل، الإحضار، التجميد، العقوبات", 16, GOLD))
    var fields := HBoxContainer.new()
    action_box.add_child(fields)
    target_input = _line("رقم حساب اللاعب المستهدف")
    target_input.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    fields.add_child(target_input)
    reason_input = _line("السبب الإجباري — 5 أحرف على الأقل")
    reason_input.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    fields.add_child(reason_input)
    duration_input = _line("المدة بالثواني (0 = دائم للإداري)")
    duration_input.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    fields.add_child(duration_input)
    action_select = OptionButton.new()
    for item in [["تحذير","warn"],["كتم","mute"],["رفع الكتم","unmute"],["إصلاح مركبة","repair_vehicle"],["تجميد","freeze"],["رفع التجميد","unfreeze"],["مراقبة","spectate"],["نقل","teleport"],["إحضار","bring"],["إخراج من المركبة","eject_vehicle"],["سجن","jail"],["طرد","kick"],["حظر","ban"],["رفع الحظر","pardon"]]:
        action_select.add_item(item[0])
        action_select.set_item_metadata(action_select.item_count - 1, item[1])
    action_box.add_child(action_select)
    var action_row := HBoxContainer.new()
    action_box.add_child(action_row)
    action_row.add_child(_button("تنفيذ مع تحقق الصلاحية", func(): _perform_action(), true))
    action_row.add_child(_button("قراءة تفاصيل اللاعب", func(): _load_player_detail()))
    action_row.add_child(_button("قراءة سجل اللاعب", func(): _load_player_history()))
    var ticket_box := PanelContainer.new()
    ticket_panel = ticket_box
    ticket_box.add_theme_stylebox_override("panel", _style(CARD))
    root.add_child(ticket_box)
    var ticket_content := VBoxContainer.new()
    ticket_content.add_theme_constant_override("separation", 7)
    ticket_box.add_child(ticket_content)
    ticket_content.add_child(_label("التذاكر والمحادثات — فتح، رد، تعيين، إغلاق وإعادة فتح", 16, GOLD))
    var ticket_fields := HBoxContainer.new()
    ticket_content.add_child(ticket_fields)
    ticket_input = _line("رقم التذكرة")
    ticket_fields.add_child(ticket_input)
    ticket_admin_input = _line("رقم الإداري للتعيين")
    ticket_fields.add_child(ticket_admin_input)
    ticket_reply_input = _line("الرد على اللاعب")
    ticket_content.add_child(ticket_reply_input)
    ticket_status_select = OptionButton.new()
    for item in [["قيد المعالجة", "in_progress"], ["بانتظار اللاعب", "waiting_player"], ["مغلقة", "closed"], ["مفتوحة", "open"]]:
        ticket_status_select.add_item(item[0])
        ticket_status_select.set_item_metadata(ticket_status_select.item_count - 1, item[1])
    ticket_content.add_child(ticket_status_select)
    var ticket_actions := HBoxContainer.new()
    ticket_content.add_child(ticket_actions)
    ticket_actions.add_child(_button("قائمة التذاكر", func(): _load_tickets(), true))
    ticket_actions.add_child(_button("فتح التذكرة والمحادثة", func(): _load_ticket()))
    ticket_actions.add_child(_button("إرسال الرد", func(): _reply_ticket()))
    ticket_claim_button = _button("استلام التذكرة", func(): _claim_ticket())
    ticket_actions.add_child(ticket_claim_button)
    ticket_assign_button = _button("تعيين لإداري", func(): _assign_ticket())
    ticket_actions.add_child(ticket_assign_button)
    ticket_actions.add_child(_button("تحديث الحالة", func(): _update_ticket_status()))
    appeals_panel = PanelContainer.new()
    appeals_panel.add_theme_stylebox_override("panel", _style(CARD))
    root.add_child(appeals_panel)
    var appeals_content := VBoxContainer.new()
    appeals_content.add_theme_constant_override("separation", 7)
    appeals_panel.add_child(appeals_content)
    appeals_content.add_child(_label("استئنافات العقوبات — مراجعة موثقة", 16, GOLD))
    appeals_content.add_child(_label("يمكن للاعب استئناف عقوبة نشطة مرة واحدة. المساعد يطالع الطلب، والمودريتور فما فوق يقرر القبول أو الرفض مع سبب.", 12, MUTED))
    var appeal_row := HBoxContainer.new()
    appeals_content.add_child(appeal_row)
    appeal_id_input = _line("رقم الاستئناف")
    appeal_row.add_child(appeal_id_input)
    appeal_reason_input = _line("سبب القرار (5 أحرف على الأقل)")
    appeals_content.add_child(appeal_reason_input)
    var appeal_buttons := HBoxContainer.new()
    appeals_content.add_child(appeal_buttons)
    appeal_buttons.add_child(_button("عرض قائمة الاستئنافات", func(): _load_appeals(), true))
    appeal_review_controls = HBoxContainer.new()
    appeal_buttons.add_child(appeal_review_controls)
    appeal_review_controls.add_child(_button("قبول ورفع العقوبة", func(): _review_appeal("approved")))
    appeal_review_controls.add_child(_button("رفض الاستئناف", func(): _review_appeal("rejected")))
    staff_panel = PanelContainer.new()
    staff_panel.add_theme_stylebox_override("panel", _style(CARD))
    root.add_child(staff_panel)
    var staff_content := VBoxContainer.new()
    staff_content.add_theme_constant_override("separation", 7)
    staff_panel.add_child(staff_content)
    staff_content.add_child(_label("فريق الإدارة — الرتب والتعيينات", 16, GOLD))
    staff_content.add_child(_label("التعيين أو خفض الرتبة يخضعان لتحقق الخادم: لا تعديل على رتبة مساوية أو أعلى، ولا تغيير رتبة الحساب الشخصي.", 12, MUTED))
    staff_manage_row = HBoxContainer.new()
    staff_content.add_child(staff_manage_row)
    staff_id_input = _line("رقم حساب الإداري")
    staff_manage_row.add_child(staff_id_input)
    staff_role_select = OptionButton.new()
    staff_role_select.add_item("اختر الإجراء")
    staff_role_select.set_item_metadata(0, "")
    for item in [["إزالة من الإدارة","player"],["مساعد","helper"],["مشرف","moderator"],["إداري","administrator"],["إداري أول","senior_admin"]]:
        staff_role_select.add_item(item[0])
        staff_role_select.set_item_metadata(staff_role_select.item_count - 1, item[1])
    staff_manage_row.add_child(staff_role_select)
    staff_manage_row.add_child(_button("تعيين / تغيير الرتبة", func(): _set_staff_role(), true))
    staff_reason_input = _line("سبب التعيين أو تغيير الرتبة")
    staff_content.add_child(staff_reason_input)
    staff_content.add_child(_button("عرض قائمة فريق الإدارة", func(): _load_staff()))
    discipline_controls = VBoxContainer.new()
    staff_content.add_child(discipline_controls)
    discipline_controls.add_child(_label("الرقابة والانضباط الإداري — صلاحية الإدارة العليا", 15, GOLD))
    discipline_controls.add_child(_label("الإنذار يُسجل في الملف. الإيقاف يعلّق جميع صلاحيات الإدارة حتى انتهاء المدة. لا يمكن معاقبة حساب OWNER.", 12, MUTED))
    discipline_target_input = _line("رقم حساب الإداري المخالف")
    discipline_controls.add_child(discipline_target_input)
    discipline_action_select = OptionButton.new()
    discipline_action_select.add_item("اختر نوع الإجراء")
    discipline_action_select.set_item_metadata(0, "")
    discipline_action_select.add_item("إنذار رسمي")
    discipline_action_select.set_item_metadata(1, "warning")
    discipline_action_select.add_item("إيقاف صلاحيات مؤقت")
    discipline_action_select.set_item_metadata(2, "suspension")
    discipline_controls.add_child(discipline_action_select)
    discipline_duration_input = _line("مدة الإيقاف بالساعات (من 1 إلى 720)")
    discipline_duration_input.virtual_keyboard_type = LineEdit.KEYBOARD_TYPE_NUMBER
    discipline_controls.add_child(discipline_duration_input)
    discipline_reason_input = _line("أسباب المخالفة والأدلة المختصرة (10 أحرف على الأقل)")
    staff_content.add_child(discipline_reason_input)
    discipline_controls.add_child(_button("تسجيل الإنذار / إيقاف الصلاحيات", func(): _issue_staff_discipline(), true))
    discipline_controls.add_child(_button("عرض سجل المخالفات الإدارية", func(): _load_staff_discipline()))
    discipline_controls.add_child(_button("عرض الاستئنافات الإدارية", func(): _load_staff_discipline_appeals()))
    discipline_appeal_id_input = _line("رقم الاستئناف الإداري")
    discipline_controls.add_child(discipline_appeal_id_input)
    discipline_appeal_reason_input = _line("سبب قرار الاستئناف (10 أحرف على الأقل)")
    discipline_controls.add_child(discipline_appeal_reason_input)
    discipline_appeal_review_controls = HBoxContainer.new()
    discipline_controls.add_child(discipline_appeal_review_controls)
    discipline_appeal_review_controls.add_child(_button("قبول الاستئناف وإلغاء الإجراء", func(): _review_staff_discipline_appeal("approved")))
    discipline_appeal_review_controls.add_child(_button("رفض الاستئناف", func(): _review_staff_discipline_appeal("rejected")))


    var complaint_box := VBoxContainer.new()
    staff_content.add_child(complaint_box)
    complaint_box.add_child(_label("شكاوى التجاوزات الإدارية — مراجعة مستقلة", 15, GOLD))
    complaint_box.add_child(_label("يستطيع المستخدم تقديم شكوى موثقة ضد إداري. الاطلاع العام للإداري الأول والمالك، والقرار النهائي للمالك فقط، مع منع المالك من الفصل في شكوى تخص حسابه.", 12, MUTED))
    staff_complaint_target_input = _line("رقم حساب الإداري المشكو منه")
    complaint_box.add_child(staff_complaint_target_input)
    staff_complaint_category_select = OptionButton.new()
    for item in [["إساءة استخدام الصلاحيات","abuse"],["سلوك غير مهني","unprofessional"],["تجاوز الصلاحيات","power_misuse"],["إهمال متكرر","neglect"],["أخرى","other"]]:
        staff_complaint_category_select.add_item(item[0])
        staff_complaint_category_select.set_item_metadata(staff_complaint_category_select.item_count - 1, item[1])
    complaint_box.add_child(staff_complaint_category_select)
    staff_complaint_description_input = _line("وصف الواقعة والأدلة (20 حرفاً على الأقل)")
    complaint_box.add_child(staff_complaint_description_input)
    var complaint_submit_row := HBoxContainer.new()
    complaint_box.add_child(complaint_submit_row)
    complaint_submit_row.add_child(_button("إرسال الشكوى", func(): _submit_staff_complaint(), true))
    complaint_submit_row.add_child(_button("عرض الشكاوى المتاحة", func(): _load_staff_complaints()))
    staff_complaint_id_input = _line("رقم الشكوى")
    complaint_box.add_child(staff_complaint_id_input)
    staff_complaint_decision_reason_input = _line("سبب القرار (10 أحرف على الأقل)")
    complaint_box.add_child(staff_complaint_decision_reason_input)
    staff_complaint_review_controls = HBoxContainer.new()
    complaint_box.add_child(staff_complaint_review_controls)
    staff_complaint_review_controls.add_child(_button("تثبيت المخالفة", func(): _review_staff_complaint("upheld")))
    staff_complaint_review_controls.add_child(_button("رفض الشكوى", func(): _review_staff_complaint("dismissed")))


    var search_box := HBoxContainer.new()
    player_search_row = search_box
    root.add_child(search_box)
    player_search_input = _line("بحث باسم اللاعب أو المعرف")
    search_box.add_child(player_search_input)
    search_box.add_child(_button("بحث عن اللاعبين", func(): _search_players(), true))
    search_box.add_child(_button("الصلاحيات والرتبة", func(): V25AdminService.permissions()))
    status_line = _label("جاهز — اختر عملية من الأعلى", 14, GOLD)
    root.add_child(status_line)
    var scroll := ScrollContainer.new()
    scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
    root.add_child(scroll)
    output = RichTextLabel.new()
    output.bbcode_enabled = true
    output.fit_content = true
    output.scroll_active = true
    output.custom_minimum_size.y = 260
    output.add_theme_font_size_override("normal_font_size", 14)
    output.add_theme_color_override("default_color", INK)
    output.text = "[right]ستظهر هنا نتائج الخادم، بما فيها الرفض وأخطاء الصلاحيات.[/right]"
    scroll.add_child(output)

func _input(event: InputEvent) -> void:
    if event is InputEventKey or event is InputEventScreenTouch or event is InputEventScreenDrag or event is InputEventMouseButton:
        _last_activity_msec = Time.get_ticks_msec()

func _process(delta: float) -> void:
    if not _duty_active:
        _heartbeat_elapsed = 0.0
        return
    _heartbeat_elapsed += delta
    if _heartbeat_elapsed >= 30.0:
        _heartbeat_elapsed = 0.0
        if Time.get_ticks_msec() - _last_activity_msec <= 60000:
            V25AdminService.duty_heartbeat()

func open() -> void:
    visible = true
    var err := V25AdminService.permissions()
    if err != OK: _set_status("تعذر تحميل صلاحيات الحساب الإداري: " + str(err), true)

func _set_status(text: String, error := false) -> void:
    status_line.text = text
    status_line.add_theme_color_override("font_color", Color("#ff8e8e") if error else GOLD)

func _show(title: String, data: Variant) -> void:
    output.text = "[right][font_size=18][color=#45d6bd]" + title + "[/color][/font_size]\n" + str(data).replace("{", "{\n").replace("}", "\n}").replace(",", ",\n") + "[/right]"

func _load_dashboard() -> void:
    var err := V25AdminService.dashboard()
    if err != OK: _set_status("تعذر طلب لوحة الملخص: " + str(err), true)

func _load_players() -> void:
    var search := player_search_input.text.strip_edges() if is_instance_valid(player_search_input) else ""
    var err := V25AdminService.players(search, 100)
    if err != OK: _set_status("تعذر تحميل اللاعبين: " + str(err), true)

func _search_players() -> void:
    _load_players()

func _load_staff() -> void:
    if not (_has_permission("roles.read") or _has_permission("roles.manage")):
        _set_status("لا تملك صلاحية عرض فريق الإدارة", true)
        return
    var err := V25AdminService.admin_roles()
    if err != OK: _set_status("تعذر تحميل فريق الإدارة: " + str(err), true)

func _set_staff_role() -> void:
    var aid := int(staff_id_input.text.strip_edges())
    var reason := staff_reason_input.text.strip_edges()
    if not _has_permission("roles.manage"):
        _set_status("لا تملك صلاحية تغيير رتب الإداريين", true)
        return
    if aid <= 0 or reason.length() < 5:
        _set_status("أدخل رقم حساب صحيحاً وسبباً من 5 أحرف على الأقل", true)
        return
    var level_name := str(staff_role_select.get_item_metadata(staff_role_select.selected))
    if level_name.is_empty():
        _set_status("اختر الإجراء والرتبة المطلوبة أولاً", true)
        return
    var err := V25AdminService.set_admin_role(aid, level_name, reason)
    if err != OK: _set_status("تعذر تغيير رتبة الإداري: " + str(err), true)

func _submit_staff_complaint() -> void:
    var target := int(staff_complaint_target_input.text.strip_edges())
    var description := staff_complaint_description_input.text.strip_edges()
    var category := str(staff_complaint_category_select.get_item_metadata(staff_complaint_category_select.selected))
    if target <= 0 or description.length() < 20:
        _set_status("أدخل حساب الإداري ووصفاً لا يقل عن 20 حرفاً", true)
        return
    var err := V25AdminService.create_staff_complaint(target, category, description)
    if err != OK: _set_status("تعذر إرسال الشكوى: " + str(err), true)

func _load_staff_complaints() -> void:
    if admin_role_name not in ["senior_admin", "owner"]:
        _set_status("عرض قائمة الشكاوى الإدارية متاح للإداري الأول والمالك", true)
        return
    var err := V25AdminService.staff_complaints()
    if err != OK: _set_status("تعذر تحميل الشكاوى الإدارية: " + str(err), true)

func _review_staff_complaint(decision: String) -> void:
    if admin_role_name != "owner":
        _set_status("الفصل في الشكاوى الإدارية للمالك فقط", true)
        return
    var complaint_id := int(staff_complaint_id_input.text.strip_edges())
    var reason := staff_complaint_decision_reason_input.text.strip_edges()
    if complaint_id <= 0 or reason.length() < 10:
        _set_status("أدخل رقم الشكوى وسبب قرار لا يقل عن 10 أحرف", true)
        return
    var err := V25AdminService.review_staff_complaint(complaint_id, decision, reason)
    if err != OK: _set_status("تعذر حفظ قرار الشكوى: " + str(err), true)

func _issue_staff_discipline() -> void:
    if admin_role_name not in ["senior_admin", "owner"]:
        _set_status("الانضباط الإداري متاح للإداري الأول والمالك فقط", true)
        return
    var target := int(discipline_target_input.text.strip_edges())
    var reason := discipline_reason_input.text.strip_edges()
    var action := str(discipline_action_select.get_item_metadata(discipline_action_select.selected))
    var hours := int(discipline_duration_input.text.strip_edges())
    if target <= 0 or reason.length() < 10 or action.is_empty():
        _set_status("تحقق من رقم الحساب ونوع الإجراء والسبب، ولا تعاقب حسابك", true)
        return
    if action == "suspension" and (hours < 1 or hours > 720):
        _set_status("مدة الإيقاف يجب أن تكون بين ساعة و720 ساعة", true)
        return
    if action == "warning":
        hours = 0
    var err := V25AdminService.staff_discipline(target, action, reason, hours * 3600)
    if err != OK: _set_status("تعذر تسجيل الإجراء الإداري: " + str(err), true)

func _load_staff_discipline() -> void:
    if admin_role_name not in ["senior_admin", "owner"]:
        _set_status("لا تملك صلاحية سجل الانضباط الإداري", true)
        return
    var err := V25AdminService.staff_discipline_cases()
    if err != OK: _set_status("تعذر تحميل سجل الانضباط: " + str(err), true)

func _load_staff_discipline_appeals() -> void:
    if admin_role_name not in ["senior_admin", "owner"]:
        _set_status("لا تملك صلاحية عرض الاستئنافات الإدارية العامة", true)
        return
    var err := V25AdminService.staff_discipline_appeals()
    if err != OK: _set_status("تعذر تحميل الاستئنافات الإدارية: " + str(err), true)

func _review_staff_discipline_appeal(decision: String) -> void:
    if admin_role_name != "owner":
        _set_status("قرار الاستئناف الإداري للمالك فقط", true)
        return
    var appeal_id := int(discipline_appeal_id_input.text.strip_edges())
    var reason := discipline_appeal_reason_input.text.strip_edges()
    if appeal_id <= 0 or reason.length() < 10:
        _set_status("أدخل رقم الاستئناف وسبباً من 10 أحرف على الأقل", true)
        return
    var err := V25AdminService.review_staff_discipline_appeal(appeal_id, decision, reason)
    if err != OK: _set_status("تعذر تسجيل قرار الاستئناف الإداري: " + str(err), true)

func _load_appeals() -> void:
    var err := V25AdminService.appeals()
    if err != OK: _set_status("تعذر تحميل الاستئنافات: " + str(err), true)

func _review_appeal(decision: String) -> void:
    var appeal_id := int(appeal_id_input.text.strip_edges())
    var reason := appeal_reason_input.text.strip_edges()
    if appeal_id <= 0 or reason.length() < 5:
        _set_status("أدخل رقم الاستئناف وسبب القرار (5 أحرف على الأقل)", true)
        return
    if not _has_permission("appeals.review"):
        _set_status("لا تملك صلاحية البت في الاستئنافات", true)
        return
    var err := V25AdminService.review_appeal(appeal_id, decision, reason)
    if err != OK: _set_status("تعذر تسجيل قرار الاستئناف: " + str(err), true)

func _load_tickets() -> void:
    var err := V25AdminService.tickets()
    if err != OK: _set_status("تعذر تحميل التذاكر: " + str(err), true)

func _ticket_id() -> int:
    return int(ticket_input.text.strip_edges()) if is_instance_valid(ticket_input) else 0

func _load_ticket() -> void:
    var id := _ticket_id()
    if id <= 0: _set_status("أدخل رقم تذكرة صحيحاً", true); return
    var err := V25AdminService.ticket(id)
    if err != OK: _set_status("تعذر فتح التذكرة: " + str(err), true)

func _reply_ticket() -> void:
    var id := _ticket_id()
    var body := ticket_reply_input.text.strip_edges() if is_instance_valid(ticket_reply_input) else ""
    if id <= 0 or body.is_empty(): _set_status("أدخل رقم التذكرة والرد", true); return
    var err := V25AdminService.ticket_message(id, body)
    if err != OK: _set_status("تعذر إرسال الرد: " + str(err), true)


func _claim_ticket() -> void:
    var id := _ticket_id()
    if id <= 0:
        _set_status("أدخل رقم التذكرة التي تريد استلامها", true)
        return
    var err := V25AdminService.ticket_claim(id)
    if err != OK: _set_status("تعذر استلام التذكرة: " + str(err), true)

func _assign_ticket() -> void:
    var id := _ticket_id()
    var admin_id := int(ticket_admin_input.text.strip_edges()) if is_instance_valid(ticket_admin_input) else 0
    if id <= 0 or admin_id <= 0: _set_status("أدخل رقم التذكرة ورقم الإداري", true); return
    var err := V25AdminService.ticket_assign(id, admin_id)
    if err != OK: _set_status("تعذر تعيين التذكرة: " + str(err), true)

func _update_ticket_status() -> void:
    var id := _ticket_id()
    if id <= 0: _set_status("أدخل رقم تذكرة صحيحاً", true); return
    var state := str(ticket_status_select.get_item_metadata(ticket_status_select.selected))
    var err := V25AdminService.ticket_status(id, state)
    if err != OK: _set_status("تعذر تحديث الحالة: " + str(err), true)

func _load_tools() -> void:
    var err := V25AdminService.tools_summary()
    if err != OK: _set_status("تعذر تحميل أدوات المراقبة: " + str(err), true)

func _load_audit() -> void:
    var err := V25AdminService.admin_audit(300)
    if err != OK: _set_status("تعذر تحميل السجلات: " + str(err), true)

func _load_monthly() -> void:
    var err := V25AdminService.monthly_metrics()
    if err != OK: _set_status("تعذر تحميل تقييمات وساعات الإداريين: " + str(err), true)

func _archive_previous_month() -> void:
    if admin_role_name != "owner":
        _set_status("أرشفة الشهر السابق متاحة للمالك فقط", true)
        return
    var err := V25AdminService.archive_month()
    if err != OK: _set_status("تعذر أرشفة الشهر السابق: " + str(err), true)

func _load_monthly_archive() -> void:
    if admin_role_name == "faction_supervisor":
        _set_status("مشرف الفصيل لا يملك صلاحية تقارير الإدارة العامة", true)
        return
    var err := V25AdminService.archived_months()
    if err != OK: _set_status("تعذر تحميل الأرشيف الشهري: " + str(err), true)

func _start_duty() -> void:
    var err := V25AdminService.duty_start()
    if err != OK: _set_status("تعذر بدء المناوبة: " + str(err), true)

func _stop_duty() -> void:
    var err := V25AdminService.duty_stop()
    if err != OK: _set_status("تعذر إنهاء المناوبة: " + str(err), true)

func _load_player_detail() -> void:
    var id := int(target_input.text)
    if id <= 0: _set_status("أدخل رقم حساب صحيحاً", true); return
    var err := V25AdminService.player_detail(id)
    if err != OK: _set_status("تعذر قراءة اللاعب: " + str(err), true)

func _load_player_history() -> void:
    var id := int(target_input.text)
    if id <= 0: _set_status("أدخل رقم حساب صحيحاً", true); return
    var err := V25AdminService.player_history(id)
    if err != OK: _set_status("تعذر قراءة السجل: " + str(err), true)

func _perform_action() -> void:
    var id := int(target_input.text)
    var reason := reason_input.text.strip_edges()
    if id <= 0 or reason.length() < 5:
        _set_status("أدخل رقم الحساب وسبباً من 5 أحرف على الأقل", true); return
    var action := str(action_select.get_item_metadata(action_select.selected))
    var position := Vector3.ZERO
    var raw_duration := duration_input.text.strip_edges()
    pending_duration_seconds = int(raw_duration) if not raw_duration.is_empty() else (86400 if action == "ban" else 300 if action == "jail" else 0)
    if pending_duration_seconds < 0:
        _set_status("المدة لا يمكن أن تكون سالبة", true)
        return
    if action == "teleport" or action == "bring": position = Vector3(0, 0.15, 8)
    pending_sensitive_action = action
    pending_sensitive_target = id
    pending_sensitive_position = position
    if action in ["teleport", "bring", "kick", "jail", "ban", "pardon"]:
        var confirm_err := V25AdminService.prepare_confirmation("players." + ("pardon" if action == "pardon" else action), id)
        if confirm_err != OK: _set_status("رفض طلب التأكيد: " + str(confirm_err), true)
        else: _set_status("تم طلب رمز تأكيد آمن من الخادم…", false)
    else:
        var err := V25AdminService.player_action(id, action, reason, "", pending_duration_seconds, position)
        if err != OK: _set_status("تعذر إرسال الإجراء: " + str(err), true)

func _on_request_finished(operation: String, success: bool, payload: Dictionary) -> void:
    if not visible: return
    if not success:
        if operation == "v27_duty_heartbeat":
            _duty_active = false
            _heartbeat_elapsed = 0.0
            _set_status("انتهت المناوبة أو انقطع الاتصال؛ أُوقف احتساب الوقت حتى تبدأ مناوبة جديدة.", true)
        else:
            _set_status("رفض/خطأ الخادم في " + operation + ": " + str(payload.get("detail", payload)), true)
        _show("تفاصيل الرفض", payload)
        return
    if operation == "v25_permissions":
        admin_role_name = str(payload.get("level", ""))
        admin_permissions = payload.get("permissions", [])
        _apply_permissions()
        if admin_role_name == "faction_supervisor":
            V25AdminService.faction_supervision_scope()
        elif "players.read" in admin_permissions or "*" in admin_permissions:
            _load_dashboard()
        else:
            _set_status("تم تحميل صلاحيات الحساب.")
        _show("الرتبة والصلاحيات الفعلية", payload)
        return
    if operation == "v27_duty_start":
        _duty_active = true
        _last_activity_msec = Time.get_ticks_msec()
        _set_status("بدأت المناوبة؛ يُحسب الوقت عند وجود نشاط فقط.")
        _show("بدء المناوبة", payload)
        return
    if operation == "v27_duty_stop":
        _duty_active = false
        _set_status("تم إنهاء المناوبة وحفظ وقت النشاط.")
        _show("إنهاء المناوبة", payload)
        return
    if operation == "v27_admin_monthly":
        _show("تقرير التقييمات والساعات الشهرية", payload)
        return
    if operation == "v27_admin_archive":
        _show("أُغلق الشهر السابق وحُفظ الأرشيف النهائي", payload)
        return
    if operation == "v27_admin_archives":
        _show("أرشيف أداء الإدارة الشهري", payload)
        return
    if operation == "v27_staff_discipline":
        _show("تم تسجيل إجراء الانضباط الإداري", payload)
        return
    if operation == "v27_staff_discipline_list":
        _show("سجل المخالفات والإجراءات الإدارية", payload)
        return
    if operation == "v27_staff_discipline_appeals":
        _show("استئنافات قرارات الانضباط الإداري", payload)
        return
    if operation == "v27_staff_discipline_appeal_review":
        _show("تم حفظ قرار الاستئناف الإداري", payload)
        return
    if operation == "v27_staff_complaint_create":
        _show("تم تسجيل الشكوى الإدارية", payload)
        return
    if operation == "v27_staff_complaints":
        _show("سجل الشكاوى الإدارية", payload)
        return
    if operation == "v27_staff_complaint_review":
        _show("تم حفظ قرار الشكوى الإدارية", payload)
        return
    if operation == "v25_confirm":
        confirmation_token = str(payload.get("confirmation_token", ""))
        if confirmation_token.is_empty(): _set_status("لم يعط الخادم رمز تأكيد", true); return
        var err := V25AdminService.player_action(pending_sensitive_target, pending_sensitive_action, reason_input.text.strip_edges(), confirmation_token, pending_duration_seconds, pending_sensitive_position)
        if err != OK: _set_status("تعذر تنفيذ الإجراء المؤكد: " + str(err), true)
        return
    if operation.begins_with("v25_") or operation.begins_with("v28_") or operation.begins_with("v29_") or operation in ["admin_dashboard", "admin_players", "admin_player_detail", "admin_player_history"]:
        _set_status("اكتمل الطلب على الخادم: " + operation)
        _show(operation, payload)


func _has_permission(permission: String) -> bool:
    return "*" in admin_permissions or permission in admin_permissions

func _apply_permissions() -> void:
    var supervisor := admin_role_name == "faction_supervisor"
    supervision_box.visible = supervisor or _has_permission("factions.supervisors.read") or _has_permission("factions.supervisors.manage")
    supervisor_assignment_row.visible = _has_permission("factions.supervisors.manage")
    supervisor_assignment_button.visible = _has_permission("factions.supervisors.manage")
    supervisor_removal_button.visible = _has_permission("factions.supervisors.manage")
    supervisor_roster_button.visible = _has_permission("factions.supervisors.read") or _has_permission("factions.supervisors.manage")
    leader_management_row.visible = _has_permission("factions.supervise")
    nav_tabs.visible = not supervisor
    duty_controls_row.visible = not supervisor
    player_action_panel.visible = _has_permission("players.read")
    ticket_panel.visible = _has_permission("tickets.read") or _has_permission("tickets.reply") or _has_permission("tickets.assign_self")
    appeals_panel.visible = _has_permission("appeals.read")
    appeal_review_controls.visible = _has_permission("appeals.review")
    staff_panel.visible = _has_permission("roles.read") or _has_permission("roles.manage")
    staff_tab_button.visible = staff_panel.visible
    staff_manage_row.visible = _has_permission("roles.manage")
    audit_tab_button.visible = _has_permission("audit.read")
    archive_month_button.visible = admin_role_name == "owner"
    discipline_controls.visible = admin_role_name in ["senior_admin", "owner"]
    discipline_appeal_review_controls.visible = admin_role_name == "owner"
    staff_complaint_review_controls.visible = admin_role_name == "owner"
    ticket_claim_button.visible = _has_permission("tickets.assign_self") or _has_permission("tickets.assign")
    ticket_assign_button.visible = _has_permission("tickets.assign")
    ticket_admin_input.visible = _has_permission("tickets.assign")
    player_search_row.visible = _has_permission("players.read")
    var action_permissions := {
        "warn":"players.warn", "mute":"players.mute", "unmute":"players.mute",
        "repair_vehicle":"vehicles.repair", "freeze":"players.freeze", "unfreeze":"players.freeze",
        "spectate":"players.spectate", "unspectate":"players.spectate",
        "teleport":"players.teleport", "bring":"players.bring", "eject_vehicle":"vehicles.manage",
        "jail":"players.jail", "kick":"players.kick", "ban":"players.ban", "pardon":"players.pardon"
    }
    for index in range(action_select.item_count - 1, -1, -1):
        var action_name := str(action_select.get_item_metadata(index))
        if not _has_permission(str(action_permissions.get(action_name, ""))):
            action_select.remove_item(index)
    if action_select.item_count > 0:
        action_select.select(0)
    if supervisor:
        _set_status("صلاحيتك محصورة في تعيين قائد فصيلك وعزله فقط.", false)

func _supervision_reason() -> String:
    return supervision_reason_input.text.strip_edges() if is_instance_valid(supervision_reason_input) else ""

func _assign_supervisor() -> void:
    var aid := int(supervisor_id_input.text.strip_edges())
    var reason := _supervision_reason()
    if aid <= 0 or reason.length() < 5:
        _set_status("أدخل معرّف الإداري وسبباً من 5 أحرف على الأقل", true)
        return
    var faction := str(faction_select.get_item_metadata(faction_select.selected))
    var err := V25AdminService.assign_faction_supervisor(aid, faction, reason)
    if err != OK: _set_status("تعذر تعيين مشرف الفصيل: " + str(err), true)


func _remove_supervisor() -> void:
    var aid := int(supervisor_id_input.text.strip_edges())
    var reason := _supervision_reason()
    if aid <= 0 or reason.length() < 5:
        _set_status("أدخل معرّف المشرف وسبب العزل", true)
        return
    var err := V25AdminService.remove_faction_supervisor(aid, reason)
    if err != OK: _set_status("تعذر عزل مشرف الفصيل: " + str(err), true)

func _appoint_leader() -> void:
    var aid := int(leader_id_input.text.strip_edges())
    var reason := _supervision_reason()
    if aid <= 0 or reason.length() < 5:
        _set_status("أدخل معرّف عضو الفصيل وسبباً من 5 أحرف على الأقل", true)
        return
    var err := V25AdminService.appoint_faction_leader(aid, reason)
    if err != OK: _set_status("تعذر تعيين قائد الفصيل: " + str(err), true)

func _remove_leader() -> void:
    var aid := int(leader_id_input.text.strip_edges())
    var reason := _supervision_reason()
    if aid <= 0 or reason.length() < 5:
        _set_status("أدخل معرّف القائد وسبب العزل من 5 أحرف على الأقل", true)
        return
    var err := V25AdminService.remove_faction_leader(aid, reason)
    if err != OK: _set_status("تعذر عزل قائد الفصيل: " + str(err), true)

