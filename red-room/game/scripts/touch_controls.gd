extends Control
## PUBG-style on-screen controls for phones and tablets (multi-touch).
##
##  - fixed joystick (or floating) with SPRINT LOCK: slide past the top of the
##    stick to keep running, tap the stick to stop
##  - drag anywhere on the right half to look; the FIRE button also aims
##    while you hold it
##  - optional left FIRE button, SCOPE (tap or hold), JUMP/JETPACK,
##    GRENADE, RELOAD, shoulder swap, weapon slots with ammo
##  - edit mode (`editing = true`): drag buttons to move them; the settings
##    panel changes the selected button's size. Saved in Game.touch_cfg.

signal selection_changed(key: String)

const BASE := Vector2(1280, 720)   # layout is designed on this canvas
const STICK_RANGE := 1.0           # stick deflection radius = button radius
const SPRINT_LOCK_AT := 1.75       # drag this many radii up to lock sprint

## key: [x, y] on the 1280x720 design canvas, radius, action, label, color, kind
const BUTTONS := {
	"stick":    {"p": Vector2(190, 530), "r": 105.0, "action": "", "label": "", "color": Color(1, 1, 1), "kind": "stick"},
	"fire":     {"p": Vector2(1100, 455), "r": 80.0, "action": "fire", "label": "FIRE", "color": Color(0.92, 0.18, 0.12), "kind": "fire"},
	"fire_l":   {"p": Vector2(110, 215), "r": 50.0, "action": "fire", "label": "FIRE", "color": Color(0.92, 0.18, 0.12), "kind": "hold"},
	"jet":      {"p": Vector2(1200, 640), "r": 56.0, "action": "jump", "label": "JUMP", "color": Color(0.2, 0.62, 1.0), "kind": "hold"},
	"aim":      {"p": Vector2(1205, 300), "r": 46.0, "action": "aim", "label": "SCOPE", "color": Color(0.95, 0.95, 0.95), "kind": "scope"},
	"reload":   {"p": Vector2(1045, 640), "r": 40.0, "action": "reload", "label": "R", "color": Color(0.95, 0.75, 0.2), "kind": "hold"},
	"grenade":  {"p": Vector2(955, 560), "r": 40.0, "action": "grenade", "label": "NADE", "color": Color(0.35, 0.8, 0.3), "kind": "hold"},
	"pick":     {"p": Vector2(955, 410), "r": 44.0, "action": "interact", "label": "TAKE", "color": Color(1.0, 0.8, 0.25), "kind": "hold"},
	"zoomc":    {"p": Vector2(1120, 300), "r": 32.0, "action": "scope_cycle", "label": "1x", "color": Color(0.5, 0.9, 1.0), "kind": "hold"},
	"shoulder": {"p": Vector2(1205, 190), "r": 34.0, "action": "shoulder", "label": "L|R", "color": Color(0.8, 0.8, 0.85), "kind": "hold"},
	"w1":       {"p": Vector2(530, 672), "r": 34.0, "action": "weapon_1", "label": "PISTOL", "color": Color(0.85, 0.85, 0.9), "kind": "slot"},
	"w2":       {"p": Vector2(640, 672), "r": 34.0, "action": "weapon_2", "label": "RIFLE", "color": Color(0.85, 0.85, 0.9), "kind": "slot"},
	"w3":       {"p": Vector2(750, 672), "r": 34.0, "action": "weapon_3", "label": "SHOTGUN", "color": Color(0.85, 0.85, 0.9), "kind": "slot"},
	"score":    {"p": Vector2(380, 45), "r": 27.0, "action": "scoreboard", "label": "TAB", "color": Color(0.7, 0.7, 0.75), "kind": "hold"},
	"pause":    {"p": Vector2(440, 45), "r": 27.0, "action": "", "label": "II", "color": Color(0.7, 0.7, 0.75), "kind": "pause"},
}

var hud = null
var editing := false
var selected := ""
var block_rect := Rect2()          # settings panel area (ignored in edit mode)

var _look_delta := Vector2.ZERO
var assist_slow := 1.0             # aim assist: slower look while on an enemy
var _stick_id := -1
var _stick_origin := Vector2.ZERO
var _stick_vec := Vector2.ZERO
var _sprint_lock := false
var _lock_hint := false
var _look_id := -1
var _held := {}                    # touch index -> button key
var _drag_id := -1                 # edit mode
var _drag_off := Vector2.ZERO
var _font: Font


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font = ThemeDB.fallback_font
	if Game.touch_cfg.is_empty():
		Game.load_touch_settings()


# ---------------------------------------------------------------- layout

func _scale() -> float:
	return size.y / BASE.y if size.y > 0 else 1.0


## Button state on screen: position, radius, enabled.
func btn(key: String) -> Dictionary:
	var d: Dictionary = BUTTONS[key]
	var lay: Dictionary = Game.touch_cfg.get("layout", {})
	var fx: float = d.p.x / BASE.x
	var fy: float = d.p.y / BASE.y
	var sc := 1.0
	if lay.has(key):
		fx = lay[key][0]
		fy = lay[key][1]
		sc = lay[key][2]
	var enabled := true
	if key == "fire_l" and not Game.touch_cfg.get("left_fire", true):
		enabled = false
	if key == "pick" and not editing and not (hud and hud.player and hud.player.pending_node):
		enabled = false
	return {"pos": Vector2(fx * size.x, fy * size.y), "r": d.r * sc * float(Game.touch_cfg.get("size", 1.0)) * _scale(),
		"scale": sc, "enabled": enabled}


func set_button(key: String, pos: Vector2, sc: float) -> void:
	var lay: Dictionary = Game.touch_cfg.get("layout", {})
	pos.x = clamp(pos.x, 20.0, size.x - 20.0)
	pos.y = clamp(pos.y, 20.0, size.y - 20.0)
	lay[key] = [pos.x / size.x, pos.y / size.y, sc]
	Game.touch_cfg["layout"] = lay


func get_selected_scale() -> float:
	return btn(selected).scale if selected != "" else 1.0


func set_selected_scale(sc: float) -> void:
	if selected != "":
		set_button(selected, btn(selected).pos, sc)


# ---------------------------------------------------------------- look

func consume_look() -> Vector2:
	var sens: float = 0.0045 * float(Game.touch_cfg.get("look_sens", 1.0)) * assist_slow
	if Input.is_action_pressed("aim"):
		sens *= float(Game.touch_cfg.get("scope_sens", 0.55))
		if hud and hud.player and hud.player.is_scoped():
			sens *= 2.0 / float(hud.player.zoom_for(hud.player.weapon_index))
	var d := _look_delta * sens
	_look_delta = Vector2.ZERO
	return d


# ---------------------------------------------------------------- input

func _input(event: InputEvent) -> void:
	if not is_visible_in_tree():
		return
	if event is InputEventScreenTouch:
		if editing:
			_edit_touch(event)
		elif event.pressed:
			_touch_down(event.index, event.position)
		else:
			_touch_up(event.index)
	elif event is InputEventScreenDrag:
		if editing:
			if event.index == _drag_id and selected != "":
				set_button(selected, event.position + _drag_off, btn(selected).scale)
			return
		if event.index == _stick_id:
			_update_stick(event.position)
		elif event.index == _look_id or _held.get(event.index, "") == "fire":
			_look_delta += event.relative


func _hit(pos: Vector2, slack := 1.15) -> String:
	var best := ""
	var best_d := INF
	for key in BUTTONS:
		var b := btn(key)
		if not b.enabled and not editing:
			continue
		if key == "stick" and not editing:
			continue
		var d: float = pos.distance_to(b.pos)
		if BUTTONS[key].kind == "slot":
			var half := Vector2(b.r * 1.5, b.r * 0.78) * slack
			if abs(pos.x - b.pos.x) <= half.x and abs(pos.y - b.pos.y) <= half.y:
				d = 0.0
			else:
				continue
		if d <= b.r * slack and d < best_d:
			best_d = d
			best = key
	return best


func _touch_down(idx: int, pos: Vector2) -> void:
	if hud and hud.is_paused():
		return
	var key := _hit(pos)
	if key != "":
		var d: Dictionary = BUTTONS[key]
		_held[idx] = key
		match d.kind:
			"pause":
				if hud:
					hud.toggle_pause()
			"scope":
				if Game.touch_cfg.get("scope_tap", true):
					if Input.is_action_pressed("aim"):
						Input.action_release("aim")
					else:
						Input.action_press("aim")
				else:
					Input.action_press("aim")
			_:
				Input.action_press(d.action)
		return
	# joystick
	var st := btn("stick")
	var fixed: bool = Game.touch_cfg.get("fixed_stick", true)
	var in_stick_zone: bool = pos.distance_to(st.pos) < st.r * 1.7 if fixed else pos.x < size.x * 0.42
	if _stick_id == -1 and in_stick_zone:
		if _sprint_lock:
			_sprint_lock = false  # tap the stick to stop auto-run
		_stick_id = idx
		_stick_origin = st.pos if fixed else pos
		_update_stick(pos)
		return
	if _look_id == -1:
		_look_id = idx


func _touch_up(idx: int) -> void:
	if _held.has(idx):
		var key: String = _held[idx]
		_held.erase(idx)
		var d: Dictionary = BUTTONS[key]
		if d.kind == "scope":
			if not Game.touch_cfg.get("scope_tap", true):
				Input.action_release("aim")
		elif d.action != "" and not _held.values().has(key):
			Input.action_release(d.action)
	if idx == _stick_id:
		_stick_id = -1
		if _lock_hint:
			_sprint_lock = true
		_lock_hint = false
		_stick_vec = Vector2.ZERO
		_apply_stick()
	if idx == _look_id:
		_look_id = -1


func _update_stick(pos: Vector2) -> void:
	var r: float = btn("stick").r * STICK_RANGE
	var raw := (pos - _stick_origin) / r
	_lock_hint = raw.y < -SPRINT_LOCK_AT and abs(raw.x) < 1.0
	_stick_vec = raw.limit_length(1.0)
	_apply_stick()


func _apply_stick() -> void:
	var v := _stick_vec
	if _sprint_lock and _stick_id == -1:
		v = Vector2(0, -1)
	_set_axis("move_right", max(v.x, 0.0))
	_set_axis("move_left", max(-v.x, 0.0))
	_set_axis("move_forward", max(-v.y, 0.0))
	_set_axis("move_back", max(v.y, 0.0))
	if v.y < -0.9 or _sprint_lock or _lock_hint:
		Input.action_press("sprint")
	else:
		Input.action_release("sprint")


func _set_axis(action: String, strength: float) -> void:
	if strength > 0.05:
		Input.action_press(action, strength)
	else:
		Input.action_release(action)


func release_all() -> void:
	for a in ["fire", "jump", "grenade", "reload", "aim", "scoreboard", "sprint", "shoulder", "scope_cycle", "interact",
			"weapon_1", "weapon_2", "weapon_3", "move_left", "move_right", "move_forward", "move_back"]:
		Input.action_release(a)
	_held.clear()
	_stick_id = -1
	_look_id = -1
	_stick_vec = Vector2.ZERO
	_sprint_lock = false
	_lock_hint = false


# ---------------------------------------------------------------- edit mode

func _edit_touch(event: InputEventScreenTouch) -> void:
	if event.pressed:
		if block_rect.has_point(event.position):
			return
		var key := _hit(event.position, 1.35)
		if key != "":
			selected = key
			_drag_id = event.index
			_drag_off = btn(key).pos - event.position
			selection_changed.emit(key)
	elif event.index == _drag_id:
		_drag_id = -1


# ---------------------------------------------------------------- drawing

func _process(_delta: float) -> void:
	var parent_size: Vector2 = get_parent().size if get_parent() is Control else get_viewport_rect().size
	if size != parent_size:
		size = parent_size
	if _sprint_lock and _stick_id == -1:
		_apply_stick()
	queue_redraw()


func _draw() -> void:
	if hud and hud.is_paused() and not editing:
		return
	var alpha: float = Game.touch_cfg.get("opacity", 0.55)
	var pressed_keys := _held.values()
	var player = hud.player if hud else null
	for key in BUTTONS:
		var d: Dictionary = BUTTONS[key]
		var b := btn(key)
		if not b.enabled and not editing:
			continue
		var a: float = alpha * (0.35 if not b.enabled else 1.0)
		if key == "pick" and b.enabled and not editing:
			a = 1.0
		if key == "stick":
			_draw_stick(b, a)
		elif d.kind == "slot":
			_draw_slot(key, d, b, a, player)
		else:
			var on: bool = pressed_keys.has(key) or (d.kind == "scope" and Input.is_action_pressed("aim"))
			var c: Color = d.color
			draw_circle(b.pos, b.r, Color(0, 0, 0, 0.25 * a))
			draw_circle(b.pos, b.r, Color(c, (0.55 if on else 0.22) * a))
			draw_arc(b.pos, b.r, 0, TAU, 48, Color(c.lightened(0.3), 0.95 * a), max(2.0, b.r * 0.05), true)
			if key == "fire" or key == "fire_l":
				_draw_bullet_icon(b.pos, b.r * 0.45, Color(1, 1, 1, 0.95 * a))
			else:
				var fs := int(clamp(b.r * 0.42, 12, 26))
				var label: String = d.label
				if key == "grenade" and player:
					label = "NADE %d" % player.grenades
				elif key == "pick" and player and player.pending_swap != "":
					label = "TAKE"
				elif key == "zoomc" and player:
					label = "%dx" % player.zoom_for(player.weapon_index)
				_text_center(label, b.pos, fs, Color(1, 1, 1, 0.95 * a))
		if editing:
			var col := Color(1, 0.85, 0.2) if key == selected else Color(1, 1, 1, 0.5)
			draw_arc(b.pos, b.r + 6, 0, TAU, 48, col, 3.0 if key == selected else 1.5, true)
			if not b.enabled:
				_text_center("OFF", b.pos + Vector2(0, b.r + 16), 14, Color(1, 0.6, 0.5))


func _draw_stick(b: Dictionary, a: float) -> void:
	var fixed: bool = Game.touch_cfg.get("fixed_stick", true)
	var center: Vector2 = _stick_origin if (_stick_id != -1 and not fixed) else b.pos
	if not fixed and _stick_id == -1 and not editing:
		center = b.pos
	draw_circle(center, b.r, Color(0, 0, 0, 0.22 * a))
	draw_arc(center, b.r, 0, TAU, 64, Color(1, 1, 1, 0.6 * a), 3.0, true)
	var knob: Vector2 = center + (_stick_vec * b.r if _stick_id != -1 else (Vector2(0, -1) * b.r * 0.6 if _sprint_lock else Vector2.ZERO))
	draw_circle(knob, b.r * 0.42, Color(1, 1, 1, 0.5 * a))
	# sprint-lock target above the stick
	var lock_pos: Vector2 = center + Vector2(0, -b.r * SPRINT_LOCK_AT - 10)
	if _stick_id != -1 or _sprint_lock or editing:
		var lc := Color(1, 0.8, 0.2, 0.95) if (_lock_hint or _sprint_lock) else Color(1, 1, 1, 0.45 * a)
		draw_arc(lock_pos, 24, 0, TAU, 32, lc, 3.0, true)
		_text_center("RUN", lock_pos, 13, lc)
	if editing:
		_text_center("MOVE", center, 18, Color(1, 1, 1, 0.8))


func _draw_slot(key: String, d: Dictionary, b: Dictionary, a: float, player) -> void:
	var w: float = b.r * 3.0
	var h: float = b.r * 1.55
	var rect := Rect2(b.pos - Vector2(w, h) / 2.0, Vector2(w, h))
	var si := int(key.substr(1)) - 1
	var label: String = ["PISTOL", "MAIN 1", "MAIN 2"][si]
	var owned := true
	var active := false
	var ammo := ""
	if player:
		var id: int = player.slots[si]
		owned = id >= 0
		active = player.cur_slot == si
		if owned:
			label = String(player.WEAPONS[id].name).to_upper()
			var res: int = player.reserve[id]
			ammo = "%d / %s" % [player.mag[id], "inf" if res < 0 else str(res)]
		else:
			label = "EMPTY"
	var bg := Color(0.9, 0.2, 0.15, 0.6 * a) if active else Color(0, 0, 0, 0.4 * a)
	draw_rect(rect, bg)
	draw_rect(rect, Color(1, 1, 1, (0.9 if active else 0.4) * a), false, 2.0)
	var tc := Color(1, 1, 1, (0.95 if owned else 0.35) * a)
	_text_center(label, b.pos + Vector2(0, -h * 0.16), int(clamp(b.r * 0.42, 11, 18)), tc)
	if ammo != "":
		_text_center(ammo, b.pos + Vector2(0, h * 0.24), int(clamp(b.r * 0.38, 10, 16)), tc)


func _draw_bullet_icon(c: Vector2, s: float, col: Color) -> void:
	var w := s * 0.45
	draw_rect(Rect2(c + Vector2(-w / 2, -s * 0.2), Vector2(w, s * 0.9)), col)
	draw_colored_polygon(PackedVector2Array([c + Vector2(-w / 2, -s * 0.2), c + Vector2(w / 2, -s * 0.2),
		c + Vector2(0, -s * 0.85)]), col)


func _text_center(t: String, c: Vector2, fs: int, col: Color) -> void:
	var tw := _font.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	draw_string_outline(_font, c + Vector2(-tw / 2.0, fs * 0.35), t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 4, Color(0, 0, 0, col.a * 0.6))
	draw_string(_font, c + Vector2(-tw / 2.0, fs * 0.35), t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)
