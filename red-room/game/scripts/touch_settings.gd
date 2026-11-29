extends Control
## "Controls & Sensitivity" screen for phones.
## Top bar: DONE / RESET / size of the selected button / opacity / MORE.
## MORE opens sensitivity sliders and options. Buttons themselves are
## dragged around on the TouchControls node that this screen edits.

signal closed

var touch                     # the TouchControls being edited
var _bar: PanelContainer
var _more: PanelContainer
var _size_slider: HSlider
var _sel_label: Label


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	touch.editing = true
	touch.release_all()
	touch.selection_changed.connect(_on_selected)

	_bar = PanelContainer.new()
	_bar.add_theme_stylebox_override("panel", _style(0.82))
	add_child(_bar)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 14)
	_bar.add_child(h)
	_btn(h, "DONE", _done, Color(0.2, 0.6, 0.25))
	_btn(h, "RESET", _reset, Color(0.45, 0.12, 0.1))
	var v := VBoxContainer.new()
	h.add_child(v)
	_sel_label = _lbl(v, "Tap a button to select it", 16)
	_size_slider = _slider(v, 0.6, 1.8, 1.0, func(x): touch.set_selected_scale(x))
	_size_slider.editable = false
	var v2 := VBoxContainer.new()
	h.add_child(v2)
	_lbl(v2, "Opacity", 16)
	_slider(v2, 0.15, 1.0, Game.touch_cfg.opacity, func(x): Game.touch_cfg.opacity = x)
	_btn(h, "MORE", func(): _more.visible = not _more.visible, Color(0.3, 0.3, 0.38))

	_more = PanelContainer.new()
	_more.add_theme_stylebox_override("panel", _style(0.92))
	add_child(_more)
	var mv := VBoxContainer.new()
	mv.add_theme_constant_override("separation", 10)
	_more.add_child(mv)
	_lbl(mv, "SENSITIVITY & OPTIONS", 22)
	_lbl(mv, "Camera look sensitivity", 16)
	_slider(mv, 0.3, 2.5, Game.touch_cfg.look_sens, func(x): Game.touch_cfg.look_sens = x, 420)
	_lbl(mv, "Scope (aiming) sensitivity", 16)
	_slider(mv, 0.2, 1.2, Game.touch_cfg.scope_sens, func(x): Game.touch_cfg.scope_sens = x, 420)
	_lbl(mv, "All buttons size", 16)
	_slider(mv, 0.7, 1.5, Game.touch_cfg.size, func(x): Game.touch_cfg.size = x, 420)
	_check(mv, "Aim assist", "aim_assist")
	_check(mv, "Left FIRE button", "left_fire")
	_check(mv, "Tap to scope (off = hold)", "scope_tap")
	_check(mv, "Fixed joystick (off = floating)", "fixed_stick")
	_check(mv, "Auto switch shoulder at walls", "auto_shoulder")
	_btn(mv, "CLOSE", func(): _more.visible = false, Color(0.3, 0.3, 0.38))
	_more.visible = false


func _process(_delta: float) -> void:
	var s := get_viewport_rect().size
	_bar.position = Vector2((s.x - _bar.size.x) / 2.0, 8)
	_more.position = (s - _more.size) / 2.0
	var r := _bar.get_global_rect().grow(6)
	if _more.visible:
		r = r.merge(_more.get_global_rect().grow(6))
	touch.block_rect = r


func _on_selected(key: String) -> void:
	var lab: String = touch.BUTTONS[key].label
	_sel_label.text = "Size: " + (lab if lab != "" else "JOYSTICK")
	_size_slider.editable = true
	_size_slider.set_value_no_signal(touch.get_selected_scale())


func _reset() -> void:
	Game.touch_cfg = Game.TOUCH_DEFAULTS.duplicate(true)
	touch.selected = ""
	_size_slider.editable = false
	_sel_label.text = "Tap a button to select it"
	# rebuild so sliders/toggles show the defaults
	var parent := get_parent()
	var t = touch
	var cb := closed.get_connections()
	queue_free()
	var fresh = load("res://scripts/touch_settings.gd").new()
	fresh.touch = t
	for c in cb:
		fresh.closed.connect(c.callable)
	parent.add_child(fresh)


func _done() -> void:
	Game.save_touch_settings()
	touch.editing = false
	touch.selected = ""
	touch.block_rect = Rect2()
	closed.emit()
	queue_free()


# ---------------------------------------------------------------- widgets

func _style(alpha: float) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.08, 0.02, 0.03, alpha)
	sb.border_color = Color(0.86, 0.16, 0.12)
	sb.border_width_bottom = 3
	sb.set_corner_radius_all(10)
	sb.content_margin_left = 16
	sb.content_margin_right = 16
	sb.content_margin_top = 10
	sb.content_margin_bottom = 10
	return sb


func _lbl(parent: Node, t: String, fs: int) -> Label:
	var l := Label.new()
	l.text = t
	l.add_theme_font_size_override("font_size", fs)
	parent.add_child(l)
	return l


func _btn(parent: Node, t: String, cb: Callable, color: Color) -> Button:
	var b := Button.new()
	b.text = t
	b.custom_minimum_size = Vector2(120, 54)
	b.add_theme_font_size_override("font_size", 20)
	for state in ["normal", "hover", "pressed"]:
		var sb := StyleBoxFlat.new()
		sb.bg_color = color.lightened(0.15 if state == "hover" else 0.0)
		sb.set_corner_radius_all(8)
		b.add_theme_stylebox_override(state, sb)
	b.pressed.connect(cb)
	parent.add_child(b)
	return b


func _slider(parent: Node, lo: float, hi: float, val: float, cb: Callable, width := 220) -> HSlider:
	var s := HSlider.new()
	s.min_value = lo
	s.max_value = hi
	s.step = 0.01
	s.value = val
	s.custom_minimum_size = Vector2(width, 34)
	s.value_changed.connect(cb)
	parent.add_child(s)
	return s


func _check(parent: Node, t: String, key: String) -> void:
	var c := CheckButton.new()
	c.text = t
	c.button_pressed = Game.touch_cfg.get(key, true)
	c.add_theme_font_size_override("font_size", 18)
	c.toggled.connect(func(on): Game.touch_cfg[key] = on)
	parent.add_child(c)
