extends CanvasLayer
## Persistent in-world clock and weekly race reminders.
## The game clock is fixed to UTC+01:00; it does not display a country or
## depend on the device's manually selected timezone.

var _clock_label: Label
var _notice_label: Label
var _last_second := -1
var _last_reminder_date := ""
var _last_start_date := ""
var _notice_remaining := 0.0

func _ready() -> void:
    layer = 30
    var root := Control.new()
    root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    add_child(root)

    var panel := PanelContainer.new()
    panel.anchor_left = 1.0
    panel.anchor_top = 1.0
    panel.anchor_right = 1.0
    panel.anchor_bottom = 1.0
    panel.offset_left = -252.0
    panel.offset_top = -43.0
    panel.offset_right = -14.0
    panel.offset_bottom = -12.0
    var style := StyleBoxFlat.new()
    style.bg_color = Color(0.025, 0.035, 0.05, 0.68)
    style.border_color = Color(0.72, 0.76, 0.82, 0.28)
    style.set_border_width_all(1)
    style.set_corner_radius_all(8)
    style.content_margin_left = 10
    style.content_margin_right = 10
    style.content_margin_top = 4
    style.content_margin_bottom = 4
    panel.add_theme_stylebox_override("panel", style)
    root.add_child(panel)

    _clock_label = Label.new()
    _clock_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    _clock_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
    _clock_label.add_theme_font_size_override("font_size", 13)
    _clock_label.add_theme_color_override("font_color", Color(0.91, 0.93, 0.96, 0.94))
    panel.add_child(_clock_label)

    _notice_label = Label.new()
    _notice_label.anchor_left = 0.5
    _notice_label.anchor_right = 0.5
    _notice_label.anchor_top = 1.0
    _notice_label.anchor_bottom = 1.0
    _notice_label.offset_left = -230.0
    _notice_label.offset_right = 230.0
    _notice_label.offset_top = -92.0
    _notice_label.offset_bottom = -54.0
    _notice_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    _notice_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
    _notice_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    _notice_label.add_theme_font_size_override("font_size", 15)
    _notice_label.add_theme_color_override("font_color", Color(1.0, 0.88, 0.48))
    _notice_label.visible = false
    root.add_child(_notice_label)

    _update_clock()

func _process(delta: float) -> void:
    _notice_remaining = maxf(0.0, _notice_remaining - delta)
    if _notice_remaining <= 0.0:
        _notice_label.visible = false
    var now := int(Time.get_unix_time_from_system()) + 3600
    var second := now
    if second != _last_second:
        _last_second = second
        _update_clock()
        _check_weekly_race(now)

func _game_datetime() -> Dictionary:
    return Time.get_datetime_dict_from_unix_time(int(Time.get_unix_time_from_system()) + 3600)

func _update_clock() -> void:
    var d := _game_datetime()
    _clock_label.text = "%02d/%02d/%04d   •   %02d:%02d:%02d" % [
        int(d.day), int(d.month), int(d.year),
        int(d.hour), int(d.minute), int(d.second)
    ]

func _check_weekly_race(unix_time: int) -> void:
    var d := Time.get_datetime_dict_from_unix_time(unix_time)
    if int(d.weekday) != 5:
        return
    var date_key := "%04d-%02d-%02d" % [int(d.year), int(d.month), int(d.day)]
    var minutes := int(d.hour) * 60 + int(d.minute)
    if minutes >= 19 * 60 and minutes < 20 * 60 and _last_reminder_date != date_key:
        _last_reminder_date = date_key
        var remaining := 60 - int(d.minute)
        _show_notice("🏁 استعدوا! السباق الأسبوعي يبدأ بعد %d دقيقة. جهّزوا سياراتكم وانضموا إلى أصدقائكم!" % remaining, 12.0)
    elif minutes >= 20 * 60 and _last_start_date != date_key:
        _last_start_date = date_key
        _show_notice("🔥 حان موعد السباق الأسبوعي! افتحوا لوحة الفعاليات للمشاركة. بالتوفيق للجميع!", 14.0)

func _show_notice(message: String, duration: float) -> void:
    _notice_label.text = message
    _notice_label.visible = true
    _notice_remaining = duration
