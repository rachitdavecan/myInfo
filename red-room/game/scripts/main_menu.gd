extends Node3D
## Main menu: the arena slowly orbits in the background, UI on top.

@onready var cam: Camera3D = $Camera3D
var _t := 0.0
var name_edit: LineEdit
var ip_edit: LineEdit
var bots_spin: SpinBox
var host_bots_spin: SpinBox
var diff_buttons: Array[Button] = []
var map_buttons := {}
var msg_label: Label


func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	Game.build_environment(self, $Map)
	_build_ui()


func _process(delta: float) -> void:
	_t += delta * 0.06
	cam.position = Vector3(sin(_t) * 30.0, 20.0, cos(_t) * 17.0)
	cam.look_at(Vector3(0, 6, 0))


func _build_ui() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	layer.add_child(root)

	var shade := ColorRect.new()
	shade.color = Color(0.05, 0.0, 0.01, 0.55)
	shade.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	shade.custom_minimum_size = Vector2(470, 0)
	shade.size.x = 470
	root.add_child(shade)

	var scroll := ScrollContainer.new()
	scroll.set_anchors_and_offsets_preset(Control.PRESET_LEFT_WIDE)
	scroll.offset_right = 470
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	root.add_child(scroll)
	var margin := MarginContainer.new()
	margin.custom_minimum_size.x = 460
	for side in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + side, 28)
	scroll.add_child(margin)

	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	margin.add_child(v)

	var title := _label(v, "RED ROOM", 64)
	title.add_theme_color_override("font_color", Color(1.0, 0.25, 0.18))
	title.add_theme_constant_override("outline_size", 12)
	title.add_theme_color_override("font_outline_color", Color(0.15, 0.0, 0.0))
	_label(v, "Jetpack arena shooter", 18).modulate = Color(1, 0.85, 0.75)
	v.add_child(_spacer(8))

	_label(v, "Your name", 14)
	name_edit = LineEdit.new()
	name_edit.text = Game.player_name
	name_edit.max_length = 16
	v.add_child(name_edit)

	var row := HBoxContainer.new()
	v.add_child(row)
	_label(row, "Bots (solo)", 14).custom_minimum_size.x = 110
	bots_spin = _spin(row, 0, 11, Game.bot_count)

	_label(v, "BOT DIFFICULTY", 14)
	var drow := HBoxContainer.new()
	drow.add_theme_constant_override("separation", 6)
	v.add_child(drow)
	var dcols := [Color(0.2, 0.6, 0.25), Color(0.85, 0.55, 0.1), Color(0.75, 0.12, 0.1)]
	for i in 3:
		var b := _toggle(drow, ["EASY", "NORMAL", "HARD"][i], dcols[i])
		b.pressed.connect(_set_difficulty.bind(i))
		diff_buttons.append(b)
	_set_difficulty(Game.bot_difficulty)

	_label(v, "MAP", 14)
	var mrow := HBoxContainer.new()
	mrow.add_theme_constant_override("separation", 6)
	v.add_child(mrow)
	for id in Game.MAPS:
		var b := _toggle(mrow, String(Game.MAPS[id].name).to_upper(), Color(0.35, 0.18, 0.4))
		b.add_theme_font_size_override("font_size", 13)
		b.pressed.connect(_set_map.bind(id))
		map_buttons[id] = b
	_set_map(Game.map_id)

	_button(v, "PLAY SOLO  (vs bots)", _on_solo, Color(0.8, 0.14, 0.1))
	v.add_child(_spacer(6))

	_label(v, "MULTIPLAYER  (LAN / online, port %d)" % Game.PORT, 16).modulate = Color(1, 0.7, 0.6)
	var row2 := HBoxContainer.new()
	v.add_child(row2)
	_label(row2, "Bots when hosting", 14).custom_minimum_size.x = 160
	host_bots_spin = _spin(row2, 0, 10, Game.host_bots)
	_button(v, "HOST GAME", _on_host, Color(0.55, 0.1, 0.1))
	var row3 := HBoxContainer.new()
	v.add_child(row3)
	ip_edit = LineEdit.new()
	ip_edit.text = Game.join_address
	ip_edit.placeholder_text = "Host IP, e.g. 192.168.1.5"
	ip_edit.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row3.add_child(ip_edit)
	var jb := _button(row3, "JOIN", _on_join, Color(0.55, 0.1, 0.1))
	jb.custom_minimum_size.x = 110

	msg_label = _label(v, Game.last_message, 14)
	msg_label.modulate = Color(1, 0.75, 0.4)
	msg_label.autowrap_mode = TextServer.AUTOWRAP_WORD
	v.add_child(_spacer(6))

	var help_text := "WASD move  -  Mouse aim  -  Left click shoot\nSpace jump / hold to JETPACK  -  Shift sprint\nRight click zoom  -  R reload  -  1 2 3 / wheel weapons\nG grenade  -  Tab scores  -  Esc menu"
	if Game.touch_mode:
		help_text = "Left thumb: move (push all the way up to sprint)\nRight thumb: drag to look  -  hold FIRE and drag to aim\nHold JET to jump and fly  -  II pauses"
	var help := _label(v, help_text, 13)
	help.modulate = Color(1, 1, 1, 0.75)
	if Game.touch_mode:
		_button(v, "CONTROLS & SENSITIVITY", _open_controls, Color(0.3, 0.3, 0.38))
	_button(v, "QUIT", func(): get_tree().quit(), Color(0.25, 0.08, 0.08))


func _spacer(h: float) -> Control:
	var c := Control.new()
	c.custom_minimum_size.y = h
	return c


func _label(parent: Node, text: String, size: int) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	parent.add_child(l)
	return l


func _spin(parent: Node, lo: int, hi: int, val: int) -> SpinBox:
	var s := SpinBox.new()
	s.min_value = lo
	s.max_value = hi
	s.value = val
	parent.add_child(s)
	return s


func _button(parent: Node, text: String, cb: Callable, color: Color) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(0, 46)
	b.add_theme_font_size_override("font_size", 18)
	for state in ["normal", "hover", "pressed"]:
		var sb := StyleBoxFlat.new()
		sb.bg_color = color.lightened(0.15 if state == "hover" else (-0.1 if state == "pressed" else 0.0))
		sb.set_corner_radius_all(8)
		b.add_theme_stylebox_override(state, sb)
	b.pressed.connect(cb)
	parent.add_child(b)
	return b


func _open_controls() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 20
	add_child(layer)
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	layer.add_child(root)
	var dim := ColorRect.new()
	dim.color = Color(0.05, 0.0, 0.01, 0.6)
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_STOP
	root.add_child(dim)
	var tc = load("res://scripts/touch_controls.gd").new()
	root.add_child(tc)
	var ts = load("res://scripts/touch_settings.gd").new()
	ts.touch = tc
	ts.closed.connect(layer.queue_free)
	root.add_child(ts)


func _toggle(parent: Node, text: String, color: Color) -> Button:
	var b := Button.new()
	b.text = text
	b.toggle_mode = true
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.custom_minimum_size = Vector2(0, 42)
	b.add_theme_font_size_override("font_size", 15)
	var off := StyleBoxFlat.new()
	off.bg_color = Color(0.12, 0.05, 0.06, 0.9)
	off.border_color = color
	off.set_border_width_all(2)
	off.set_corner_radius_all(8)
	var on := StyleBoxFlat.new()
	on.bg_color = color
	on.set_corner_radius_all(8)
	b.add_theme_stylebox_override("normal", off)
	b.add_theme_stylebox_override("hover", off)
	b.add_theme_stylebox_override("pressed", on)
	b.add_theme_stylebox_override("hover_pressed", on)
	parent.add_child(b)
	return b


func _set_difficulty(i: int) -> void:
	Game.bot_difficulty = i
	for k in diff_buttons.size():
		diff_buttons[k].set_pressed_no_signal(k == i)


func _set_map(id: String) -> void:
	Game.map_id = id
	for k in map_buttons:
		map_buttons[k].set_pressed_no_signal(k == id)


func _apply() -> void:
	Game.player_name = name_edit.text.strip_edges() if name_edit.text.strip_edges() != "" else "Player"
	Game.bot_count = int(bots_spin.value)
	Game.host_bots = int(host_bots_spin.value)
	pass


func _on_solo() -> void:
	_apply()
	Game.start_solo()


func _on_host() -> void:
	_apply()
	Game.start_host()


func _on_join() -> void:
	_apply()
	Game.start_join(ip_edit.text)
