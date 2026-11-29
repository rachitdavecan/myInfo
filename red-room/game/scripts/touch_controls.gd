extends Control
## On-screen controls for phones and tablets (multi-touch).
## Left side: a floating joystick wherever you put your thumb.
## Right side: drag to look around, plus action buttons.
## Buttons press the same input actions the keyboard uses, so the rest of the
## game doesn't need to know about touch at all.

const STICK_RADIUS := 110.0
const LOOK_SENS := 0.0045

var hud = null
var look_delta := Vector2.ZERO

var _stick_id := -1
var _stick_origin := Vector2.ZERO
var _stick_vec := Vector2.ZERO
var _look_id := -1
var _held := {}            # touch index -> button key
var _font: Font


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font = ThemeDB.fallback_font


## Button layout in screen pixels, recomputed from the current size.
func _buttons() -> Dictionary:
	var s := size
	return {
		"fire":    {"pos": Vector2(s.x - 150, s.y - 160), "r": 86.0, "action": "fire", "label": "FIRE", "color": Color(0.9, 0.15, 0.1)},
		"jet":     {"pos": Vector2(s.x - 310, s.y - 95), "r": 70.0, "action": "jump", "label": "JET", "color": Color(0.2, 0.6, 1.0)},
		"grenade": {"pos": Vector2(s.x - 330, s.y - 255), "r": 46.0, "action": "grenade", "label": "NADE", "color": Color(0.3, 0.7, 0.25)},
		"reload":  {"pos": Vector2(s.x - 210, s.y - 330), "r": 44.0, "action": "reload", "label": "R", "color": Color(0.85, 0.65, 0.15)},
		"swap":    {"pos": Vector2(s.x - 80, s.y - 345), "r": 44.0, "action": "weapon_next", "label": "SWAP", "color": Color(0.6, 0.6, 0.65)},
		"zoom":    {"pos": Vector2(s.x - 70, s.y - 470), "r": 40.0, "action": "aim", "label": "ZOOM", "color": Color(0.6, 0.6, 0.65)},
		"score":   {"pos": Vector2(s.x / 2.0 + 205, 50), "r": 32.0, "action": "scoreboard", "label": "TAB", "color": Color(0.5, 0.5, 0.55)},
		"pause":   {"pos": Vector2(s.x / 2.0 - 205, 50), "r": 32.0, "action": "", "label": "II", "color": Color(0.5, 0.5, 0.55)},
	}


func consume_look() -> Vector2:
	var d := look_delta * LOOK_SENS * (Game.mouse_sensitivity / 0.0025)
	look_delta = Vector2.ZERO
	return d


func _input(event: InputEvent) -> void:
	if not is_visible_in_tree():
		return
	if event is InputEventScreenTouch:
		if event.pressed:
			_touch_down(event.index, event.position)
		else:
			_touch_up(event.index)
		queue_redraw()
	elif event is InputEventScreenDrag:
		if event.index == _stick_id:
			_stick_vec = ((event.position - _stick_origin) / STICK_RADIUS).limit_length(1.0)
			_apply_stick()
			queue_redraw()
		elif event.index == _look_id or _held.get(event.index, "") == "fire":
			look_delta += event.relative


func _touch_down(idx: int, pos: Vector2) -> void:
	if hud and hud.is_paused():
		return  # let the pause menu buttons get the touch
	var btns := _buttons()
	for key in btns:
		var b: Dictionary = btns[key]
		if pos.distance_to(b.pos) <= b.r * 1.15:
			_held[idx] = key
			if key == "pause":
				if hud:
					hud.toggle_pause()
			else:
				Input.action_press(b.action)
			return
	if pos.x < size.x * 0.42 and _stick_id == -1:
		_stick_id = idx
		_stick_origin = pos
		_stick_vec = Vector2.ZERO
	elif _look_id == -1:
		_look_id = idx


func _touch_up(idx: int) -> void:
	if _held.has(idx):
		var key: String = _held[idx]
		_held.erase(idx)
		var action: String = _buttons()[key].action
		if action != "" and not _held.values().has(key):
			Input.action_release(action)
	if idx == _stick_id:
		_stick_id = -1
		_stick_vec = Vector2.ZERO
		_apply_stick()
	if idx == _look_id:
		_look_id = -1


func _apply_stick() -> void:
	var v := _stick_vec
	_set_axis("move_right", max(v.x, 0.0))
	_set_axis("move_left", max(-v.x, 0.0))
	_set_axis("move_forward", max(-v.y, 0.0))
	_set_axis("move_back", max(v.y, 0.0))
	if v.y < -0.92:
		Input.action_press("sprint")
	else:
		Input.action_release("sprint")


func _set_axis(action: String, strength: float) -> void:
	if strength > 0.05:
		Input.action_press(action, strength)
	else:
		Input.action_release(action)


func release_all() -> void:
	for a in ["fire", "jump", "grenade", "reload", "weapon_next", "aim", "scoreboard", "sprint",
			"move_left", "move_right", "move_forward", "move_back"]:
		Input.action_release(a)
	_held.clear()
	_stick_id = -1
	_look_id = -1
	_stick_vec = Vector2.ZERO


func _process(_delta: float) -> void:
	var parent_size: Vector2 = get_parent().size
	if size != parent_size:
		size = parent_size
	queue_redraw()


func _draw() -> void:
	if hud and hud.is_paused():
		return
	var pressed_keys := _held.values()
	var btns := _buttons()
	for key in btns:
		var b: Dictionary = btns[key]
		var c: Color = b.color
		var down: bool = pressed_keys.has(key)
		draw_circle(b.pos, b.r, Color(c, 0.55 if down else 0.28))
		draw_arc(b.pos, b.r, 0, TAU, 48, Color(c.lightened(0.4), 0.9), 3.0, true)
		var fs := 22 if b.r > 60 else 16
		var tw := _font.get_string_size(b.label, HORIZONTAL_ALIGNMENT_CENTER, -1, fs).x
		draw_string(_font, b.pos + Vector2(-tw / 2.0, fs * 0.35), b.label, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(1, 1, 1, 0.9))
	# joystick
	if _stick_id != -1:
		draw_circle(_stick_origin, STICK_RADIUS, Color(1, 1, 1, 0.12))
		draw_arc(_stick_origin, STICK_RADIUS, 0, TAU, 48, Color(1, 1, 1, 0.5), 3.0, true)
		draw_circle(_stick_origin + _stick_vec * STICK_RADIUS, 46, Color(1, 1, 1, 0.45))
	else:
		var hint := Vector2(200, size.y - 190)
		draw_arc(hint, STICK_RADIUS, 0, TAU, 48, Color(1, 1, 1, 0.18), 2.0, true)
		draw_string(_font, hint + Vector2(-34, 6), "MOVE", HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color(1, 1, 1, 0.35))
