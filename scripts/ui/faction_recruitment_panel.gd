extends CanvasLayer

var game_root: Node3D
var panel: PanelContainer
var status_label: Label
var application_label: Label
var interviewers_label: Label
var faction_select: OptionButton
var interviewer_input: LineEdit
var candidate_select: OptionButton
var interview_note: LineEdit
var toggle_button: Button
var mic_button: Button
var voice_indicator: Label
var radio_status_label: Label
var radio_connect_button: Button
var radio_mic_button: Button
var _voice_connected := false
var _mic_enabled := false
var _pending_join_faction := ""

func _ready() -> void:
    layer = 44
    FactionRecruitmentSystem.recruitment_updated.connect(_on_recruitment_updated)
    FactionRecruitmentSystem.board_updated.connect(_on_board_updated)
    FactionRecruitmentSystem.interviewers_updated.connect(_on_interviewers_updated)
    FactionRecruitmentSystem.status_changed.connect(_on_status_changed)
    FactionRecruitmentSystem.outfit_changed.connect(_on_outfit_changed)
    VoiceInterviewSystem.voice_state_changed.connect(_on_voice_state_changed)
    VoiceInterviewSystem.speaking_changed.connect(_on_speaking_changed)
    FactionRadioSystem.radio_state_changed.connect(_on_radio_state_changed)
    _build_ui()
    if not ApiClient.access_token.is_empty():
        FactionRecruitmentSystem.refresh()

func configure(root: Node3D) -> void:
    game_root = root

func _build_ui() -> void:
    toggle_button = Button.new()
    toggle_button.text = "الفصائل والتوظيف"
    toggle_button.position = Vector2(18, 250)
    toggle_button.custom_minimum_size = Vector2(190, 46)
    toggle_button.pressed.connect(_toggle_panel)
    add_child(toggle_button)

    panel = PanelContainer.new()
    panel.name = "FactionRecruitmentPanel"
    panel.position = Vector2(18, 304)
    panel.size = Vector2(390, 560)
    panel.visible = false
    add_child(panel)

    var scroll := ScrollContainer.new()
    scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
    panel.add_child(scroll)
    var column := VBoxContainer.new()
    column.add_theme_constant_override("separation", 7)
    column.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    scroll.add_child(column)

    var title := Label.new()
    title.text = "التوظيف والمقابلات للفصائل الأربعة"
    title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    title.add_theme_font_size_override("font_size", 18)
    column.add_child(title)

    application_label = Label.new()
    application_label.text = "سجّل الدخول لعرض حالة طلبك."
    application_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    column.add_child(application_label)

    faction_select = OptionButton.new()
    for item in [["الشرطة", "police"], ["الطب والإسعاف", "ems"], ["الجيش", "army"], ["الحرس الجمهوري", "republican_guard"]]:
        faction_select.add_item(item[0])
        faction_select.set_item_metadata(faction_select.get_item_count() - 1, item[1])
    column.add_child(faction_select)

    _add_button(column, "تحديث حالة التوظيف", func(): FactionRecruitmentSystem.refresh())
    _add_button(column, "انضمام إلى الفصيل", _prepare_sign_selected_faction)
    _add_button(column, "توقيع طلب الانضمام", _sign_selected_faction)
    _add_button(column, "تحديث قائمة المتقدمين", func(): FactionRecruitmentSystem.refresh_board())

    interviewer_input = LineEdit.new()
    interviewer_input.placeholder_text = "رقم حساب العضو لتعيينه مقابِلاً"
    column.add_child(interviewer_input)
    _add_button(column, "تعيين عضو في لجنة المقابلات (القائد 14)", _assign_interviewer)
    interviewers_label = Label.new()
    interviewers_label.text = "لجنة المقابلات: لم يتم تحميلها."
    interviewers_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    column.add_child(interviewers_label)
    _add_button(column, "عرض لجنة المقابلات", func(): ApiClient.fetch_faction_interviewers())

    candidate_select = OptionButton.new()
    candidate_select.add_item("اختر متقدماً من القائمة")
    candidate_select.set_item_metadata(0, 0)
    candidate_select.item_selected.connect(_on_candidate_selected)
    column.add_child(candidate_select)

    _add_button(column, "بدء المقابلة الصوتية (المقابِل)", _start_interview)
    _add_button(column, "الانضمام إلى مقابلة نشطة (المتقدم)", _join_active_interview)

    mic_button = Button.new()
    mic_button.text = "اضغط مطولاً للتحدث"
    mic_button.disabled = true
    mic_button.button_down.connect(_start_interview_ptt)
    mic_button.button_up.connect(_stop_interview_ptt)
    column.add_child(mic_button)
    voice_indicator = Label.new()
    voice_indicator.text = "الصوت: غير متصل"
    voice_indicator.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    column.add_child(voice_indicator)

    interview_note = LineEdit.new()
    interview_note.placeholder_text = "ملاحظة قصيرة للقيادة بعد المقابلة"
    column.add_child(interview_note)
    _add_button(column, "اعتماد اجتياز المقابلة الصوتية", _pass_interview)
    _add_button(column, "إعادة المقابلة لاحقاً", _fail_interview)
    _add_button(column, "إرسال الدعوة الرسمية (الرتب 12–14)", _invite_selected)
    _add_button(column, "قبول دعوة الانضمام (المتقدم)", _accept_my_invite)
    _add_button(column, "مغادرة غرفة المقابلة", func(): VoiceInterviewSystem.leave_interview())

    var radio_title := Label.new()
    radio_title.text = "الاتصالات اللاسلكية الخاصة بالفصائل والعصابات"
    radio_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    column.add_child(radio_title)
    radio_connect_button = Button.new()
    radio_connect_button.text = "اتصال باللاسلكي الخاص بعضويتي"
    radio_connect_button.custom_minimum_size.y = 42
    radio_connect_button.pressed.connect(func(): FactionRadioSystem.connect_radio())
    column.add_child(radio_connect_button)
    radio_mic_button = Button.new()
    radio_mic_button.text = "اضغط مطولاً للتحدث عبر اللاسلكي"
    radio_mic_button.custom_minimum_size.y = 40
    radio_mic_button.disabled = true
    radio_mic_button.button_down.connect(_start_radio_ptt)
    radio_mic_button.button_up.connect(_stop_radio_ptt)
    column.add_child(radio_mic_button)
    _add_button(column, "قطع اتصال اللاسلكي", func(): FactionRadioSystem.leave_radio())
    radio_status_label = Label.new()
    radio_status_label.text = "اللاسلكي غير متصل. بعد الاتصال اضغط مطولاً للتحدث."
    radio_status_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    column.add_child(radio_status_label)

    status_label = Label.new()
    status_label.text = "المقابلة الصوتية لا تستخدم أسئلة آلية."
    status_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    column.add_child(status_label)

func _add_button(parent: VBoxContainer, caption: String, callback: Callable) -> void:
    var button := Button.new()
    button.text = caption
    button.custom_minimum_size.y = 40
    button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    button.pressed.connect(callback)
    parent.add_child(button)

func _toggle_panel() -> void:
    panel.visible = not panel.visible
    if panel.visible:
        FactionRecruitmentSystem.refresh()

func _prepare_sign_selected_faction() -> void:
    var faction_id := str(faction_select.get_item_metadata(faction_select.selected))
    if not FactionRecruitmentSystem.can_sign_here or FactionRecruitmentSystem.available_faction != faction_id:
        _on_status_changed("قف عند علامة استقبال الفصيل أولاً.", true)
        return
    _pending_join_faction = faction_id
    _on_status_changed("تم اختيار %s. اضغط الآن توقيع طلب الانضمام لتسجيلك كمتدرب." % faction_id, false)

func _sign_selected_faction() -> void:
    if _pending_join_faction.is_empty():
        _on_status_changed("اضغط انضمام إلى الفصيل أولاً.", true)
        return
    var selected_faction := str(faction_select.get_item_metadata(faction_select.selected))
    if selected_faction != _pending_join_faction:
        _pending_join_faction = ""
        _on_status_changed("تغيّر الفصيل المحدد؛ أعد خطوة الانضمام قبل التوقيع.", true)
        return
    FactionRecruitmentSystem.sign_up(_pending_join_faction)
    _pending_join_faction = ""

func _assign_interviewer() -> void:
    var account_id := int(interviewer_input.text)
    if account_id <= 0:
        _on_status_changed("أدخل رقم حساب صحيحاً.", true)
        return
    FactionRecruitmentSystem.assign_interviewer(account_id, true)

func _selected_id() -> int:
    if candidate_select.selected < 0:
        return 0
    return int(candidate_select.get_item_metadata(candidate_select.selected))

func _on_candidate_selected(index: int) -> void:
    FactionRecruitmentSystem.selected_recruitment_id = int(candidate_select.get_item_metadata(index))

func _start_interview() -> void:
    var recruitment_id := _selected_id()
    if recruitment_id > 0:
        FactionRecruitmentSystem.start_interview(recruitment_id)

func _join_active_interview() -> void:
    var recruitment_id := int(FactionRecruitmentSystem.application.get("id", 0))
    if recruitment_id > 0 and str(FactionRecruitmentSystem.application.get("status", "")) == "interviewing":
        VoiceInterviewSystem.join_interview(recruitment_id)
    else:
        _on_status_changed("لا توجد مقابلة نشطة لهذا الطلب.", true)

func _start_interview_ptt() -> void:
    if not VoiceInterviewSystem.voice_connected:
        return
    _mic_enabled = true
    VoiceInterviewSystem.set_microphone_enabled(true)
    mic_button.text = "● أنت تتحدث — ارفع إصبعك للإيقاف"
    mic_button.modulate = Color(1.0, 0.82, 0.12)

func _stop_interview_ptt() -> void:
    _mic_enabled = false
    if VoiceInterviewSystem.voice_connected:
        VoiceInterviewSystem.set_microphone_enabled(false)
    if is_instance_valid(mic_button):
        mic_button.text = "اضغط مطولاً للتحدث"
        mic_button.modulate = Color.WHITE

func _invite_selected() -> void:
    var recruitment_id := _selected_id()
    if recruitment_id > 0:
        FactionRecruitmentSystem.invite(recruitment_id)

func _accept_my_invite() -> void:
    var recruitment_id := int(FactionRecruitmentSystem.application.get("id", 0))
    if recruitment_id > 0:
        FactionRecruitmentSystem.accept_invite(recruitment_id)

func _on_recruitment_updated(snapshot: Dictionary) -> void:
    if snapshot.is_empty():
        application_label.text = "لا يوجد طلب توظيف نشط."
        return
    var status := str(snapshot.get("status", ""))
    var progress: Array = snapshot.get("tour_progress", [])
    var required: Array = snapshot.get("tour_required", [])
    application_label.text = "الفصيل: %s | الحالة: %s\nالجولة: %d / %d\nالزي: %s" % [
        str(snapshot.get("faction_name", snapshot.get("faction_id", ""))),
        _status_ar(status), progress.size(), required.size(), str(snapshot.get("outfit_key", "مدني"))
    ]

func _on_interviewers_updated(items: Array) -> void:
    var names := PackedStringArray()
    for item in items:
        names.append("%d" % int(item.get("account_id", 0)))
    interviewers_label.text = "لجنة المقابلات المعيّنة: " + (", ".join(names) if not names.is_empty() else "لا يوجد أعضاء معيّنون.")

func _on_board_updated(items: Array) -> void:
    candidate_select.clear()
    candidate_select.add_item("اختر متقدماً من القائمة")
    candidate_select.set_item_metadata(0, 0)
    for item in items:
        candidate_select.add_item("%s | %s" % [str(item.get("display_name", "متقدم")), _status_ar(str(item.get("status", "")))])
        candidate_select.set_item_metadata(candidate_select.get_item_count() - 1, int(item.get("id", 0)))

func _on_status_changed(message: String, is_error: bool) -> void:
    if is_instance_valid(status_label):
        status_label.text = ("رفض: " if is_error else "") + message

func _on_outfit_changed(uniform: Dictionary) -> void:
    status_label.text = "تم تحديث الزي الخادمي: %s" % str(uniform.get("id", "uniform"))

func _fail_interview() -> void:
    if not VoiceInterviewSystem.voice_connected:
        _on_status_changed("لا يمكن تسجيل نتيجة مقابلة دون اتصال صوتي.", true)
        return
    FactionRecruitmentSystem.submit_interview_result(false, interview_note.text)

func _pass_interview() -> void:
    if not VoiceInterviewSystem.voice_connected:
        _on_status_changed("لا يمكن اعتماد المقابلة دون اتصال صوتي.", true)
        return
    FactionRecruitmentSystem.submit_interview_result(true, interview_note.text)

func _on_speaking_changed(account_id: int, speaking: bool) -> void:
    if is_instance_valid(voice_indicator) and speaking:
        voice_indicator.text = "● المتحدث الآن: %d" % account_id
    elif is_instance_valid(voice_indicator):
        voice_indicator.text = "الصوت متصل — لا يوجد متحدث حالياً"

func _on_voice_state_changed(state: String, message: String) -> void:
    _voice_connected = state in ["connected", "muted"]
    if is_instance_valid(mic_button):
        mic_button.disabled = not _voice_connected
        if not _voice_connected:
            _mic_enabled = false
            mic_button.text = "اضغط مطولاً للتحدث"
            mic_button.modulate = Color.WHITE
    if is_instance_valid(voice_indicator):
        voice_indicator.text = "الصوت: %s" % state
    _on_status_changed("الصوت: %s — %s" % [state, message], state in ["error", "unavailable"])

func _status_ar(status: String) -> String:
    return {
        "trainee": "متدرب",
        "ready_for_interview": "جاهز للمقابلة",
        "interviewing": "مقابلة صوتية جارية",
        "passed_voice_interview": "اجتاز المقابلة الصوتية",
        "invited": "أُرسلت الدعوة",
        "joined": "عضو برتبة 1",
        "rejected": "مرفوض"
    }.get(status, status)

func _start_radio_ptt() -> void:
    if not FactionRadioSystem.connected:
        return
    FactionRadioSystem.set_microphone_open(true)
    radio_mic_button.text = "● أنت تتحدث عبر اللاسلكي — ارفع إصبعك"
    radio_mic_button.modulate = Color(1.0, 0.82, 0.12)

func _stop_radio_ptt() -> void:
    if FactionRadioSystem.connected:
        FactionRadioSystem.set_microphone_open(false)
    if is_instance_valid(radio_mic_button):
        radio_mic_button.text = "اضغط مطولاً للتحدث عبر اللاسلكي"
        radio_mic_button.modulate = Color.WHITE

func _on_radio_state_changed(state: String, message: String) -> void:
    if is_instance_valid(radio_status_label):
        radio_status_label.text = "اللاسلكي: %s — %s" % [state, message]
    if is_instance_valid(radio_mic_button):
        radio_mic_button.disabled = not FactionRadioSystem.connected
        radio_mic_button.text = "● أنت تتحدث عبر اللاسلكي" if FactionRadioSystem.microphone_open else "اضغط مطولاً للتحدث عبر اللاسلكي"
        radio_mic_button.modulate = Color(1.0, 0.82, 0.12) if FactionRadioSystem.microphone_open else Color.WHITE
