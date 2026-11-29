extends CanvasLayer
## In-game HUD, built in code: health/fuel bars, ammo, timer, kill feed,
## crosshair, scoreboard (Tab), pause menu (Esc) and the match-end screen.

const RED := Color(0.86, 0.16, 0.12)
const CREAM := Color(1.0, 0.94, 0.85)

var player = null
var touch = null       # on-screen controls (phones)
var _paused := false
var _scores := {}
var _time := 0.0

var health_bar: ProgressBar
var fuel_bar: ProgressBar
var armor_bar: ProgressBar
var status_label: Label
var scope_overlay: Control
var health_label: Label
var ammo_label: Label
var weapon_label: Label
var grenade_label: Label
var timer_label: Label
var lead_label: Label
var center_label: Label
var feed_box: VBoxContainer
var crosshair: Control
var hit_t := 0.0
var damage_rect: ColorRect
var scoreboard: PanelContainer
var score_grid: GridContainer
var pause_panel: PanelContainer
var end_panel: PanelContainer
var end_label: Label
var reload_label: Label


func _ready() -> void:
	layer = 10
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)

	damage_rect = ColorRect.new()
	damage_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	damage_rect.color = Color(0.9, 0.0, 0.0, 0.0)
	damage_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(damage_rect)

	crosshair = Control.new()
	crosshair.set_anchors_preset(Control.PRESET_CENTER)
	crosshair.mouse_filter = Control.MOUSE_FILTER_IGNORE
	crosshair.draw.connect(_draw_crosshair)
	root.add_child(crosshair)

	# bottom-left: health + fuel
	var bl := _panel(root, Control.PRESET_BOTTOM_LEFT, Vector2(20, -20))
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	bl.add_child(v)
	health_label = _label(v, "HEALTH 100", 18)
	health_bar = _bar(v, RED, 280)
	armor_bar = _bar(v, Color(0.55, 0.7, 1.0), 280, 8)
	_label(v, "JETPACK", 14)
	fuel_bar = _bar(v, Color(0.25, 0.75, 1.0), 280, 12)
	status_label = _label(v, "", 14)
	status_label.add_theme_color_override("font_color", Color(0.6, 0.85, 1.0))

	# scope view: dark mask with a round lens and reticle (2x / 3x / 6x)
	scope_overlay = Control.new()
	scope_overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	scope_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	scope_overlay.draw.connect(_draw_scope)
	scope_overlay.visible = false
	root.add_child(scope_overlay)
	root.move_child(scope_overlay, 1)

	# bottom-right: weapon + ammo
	var br := _panel(root, Control.PRESET_BOTTOM_RIGHT, Vector2(-20, -20))
	var v2 := VBoxContainer.new()
	v2.alignment = BoxContainer.ALIGNMENT_END
	br.add_child(v2)
	weapon_label = _label(v2, "RIFLE", 18)
	ammo_label = _label(v2, "30 / 120", 34)
	grenade_label = _label(v2, "GRENADES x2   [G]", 14)
	for l in [weapon_label, ammo_label, grenade_label]:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT

	# top-center: timer + leader
	var tc := _panel(root, Control.PRESET_CENTER_TOP, Vector2(0, 14))
	var v3 := VBoxContainer.new()
	tc.add_child(v3)
	timer_label = _label(v3, "5:00", 30)
	lead_label = _label(v3, "", 14)
	timer_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lead_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER

	# top-right: kill feed
	feed_box = VBoxContainer.new()
	feed_box.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	feed_box.position = Vector2(-440, 16)
	feed_box.custom_minimum_size = Vector2(420, 0)
	feed_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(feed_box)

	center_label = Label.new()
	center_label.set_anchors_preset(Control.PRESET_CENTER)
	center_label.position = Vector2(-300, 60)
	center_label.custom_minimum_size = Vector2(600, 80)
	center_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	center_label.add_theme_font_size_override("font_size", 28)
	center_label.add_theme_color_override("font_color", CREAM)
	center_label.add_theme_constant_override("outline_size", 8)
	center_label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	root.add_child(center_label)

	reload_label = _label(root, "RELOADING", 16)
	reload_label.set_anchors_preset(Control.PRESET_CENTER)
	reload_label.position = Vector2(-50, 30)
	reload_label.visible = false

	# scoreboard
	scoreboard = _panel(root, Control.PRESET_CENTER, Vector2.ZERO)
	scoreboard.custom_minimum_size = Vector2(520, 0)
	score_grid = GridContainer.new()
	score_grid.columns = 3
	score_grid.add_theme_constant_override("h_separation", 40)
	scoreboard.add_child(score_grid)
	scoreboard.visible = false

	# pause menu
	pause_panel = _panel(root, Control.PRESET_CENTER, Vector2.ZERO)
	var pv := VBoxContainer.new()
	pv.add_theme_constant_override("separation", 10)
	pause_panel.add_child(pv)
	_label(pv, "PAUSED", 30).horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var ip_l := _label(pv, "", 14)
	ip_l.name = "IpLabel"
	_label(pv, "Mouse sensitivity", 14)
	var sens := HSlider.new()
	sens.min_value = 0.0005
	sens.max_value = 0.006
	sens.step = 0.0001
	sens.value = Game.mouse_sensitivity
	sens.custom_minimum_size = Vector2(300, 24)
	sens.value_changed.connect(func(x): Game.mouse_sensitivity = x; Game.save_settings())
	pv.add_child(sens)
	_button(pv, "RESUME", _resume)
	if Game.touch_mode:
		_button(pv, "CONTROLS & SENSITIVITY", _open_controls)
	_button(pv, "LEAVE TO MENU", func(): Game.leave_to_menu())
	pause_panel.visible = false

	# match end
	end_panel = _panel(root, Control.PRESET_CENTER, Vector2.ZERO)
	end_label = _label(end_panel, "", 26)
	end_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	end_panel.visible = false

	if Game.touch_mode:
		# phones: health/jetpack top-left; ammo lives on the weapon slots
		bl.set_anchors_and_offsets_preset(Control.PRESET_TOP_LEFT, Control.PRESET_MODE_MINSIZE)
		bl.grow_vertical = Control.GROW_DIRECTION_END
		bl.position = Vector2(16, 16)
		br.visible = false
		touch = load("res://scripts/touch_controls.gd").new()
		touch.hud = self
		root.add_child(touch)
		root.move_child(touch, 2)


# ---------------------------------------------------------------- builders

func _style(alpha := 0.55) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.08, 0.02, 0.03, alpha)
	sb.border_color = Color(RED, 0.8)
	sb.border_width_left = 3
	sb.set_corner_radius_all(8)
	sb.content_margin_left = 14
	sb.content_margin_right = 14
	sb.content_margin_top = 10
	sb.content_margin_bottom = 10
	return sb


func _panel(parent: Control, preset: int, offset: Vector2) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", _style())
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(p)
	p.set_anchors_and_offsets_preset(preset, Control.PRESET_MODE_MINSIZE)
	match preset:
		Control.PRESET_BOTTOM_LEFT:
			p.grow_vertical = Control.GROW_DIRECTION_BEGIN
		Control.PRESET_BOTTOM_RIGHT:
			p.grow_vertical = Control.GROW_DIRECTION_BEGIN
			p.grow_horizontal = Control.GROW_DIRECTION_BEGIN
		Control.PRESET_CENTER_TOP, Control.PRESET_CENTER:
			p.grow_horizontal = Control.GROW_DIRECTION_BOTH
			if preset == Control.PRESET_CENTER:
				p.grow_vertical = Control.GROW_DIRECTION_BOTH
	p.position += offset
	return p


func _label(parent: Node, text: String, size: int) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", CREAM)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(l)
	return l


func _bar(parent: Node, color: Color, width: float, height := 18) -> ProgressBar:
	var b := ProgressBar.new()
	b.custom_minimum_size = Vector2(width, height)
	b.show_percentage = false
	b.max_value = 100
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(0, 0, 0, 0.5)
	bg.set_corner_radius_all(4)
	var fg := StyleBoxFlat.new()
	fg.bg_color = color
	fg.set_corner_radius_all(4)
	b.add_theme_stylebox_override("background", bg)
	b.add_theme_stylebox_override("fill", fg)
	parent.add_child(b)
	return b


func _button(parent: Node, text: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(300, 44)
	b.add_theme_font_size_override("font_size", 18)
	b.pressed.connect(cb)
	parent.add_child(b)
	return b


func _draw_scope() -> void:
	var sz := scope_overlay.size
	var c := sz / 2.0
	var rad: float = min(sz.x, sz.y) * 0.46
	var black := Color(0, 0, 0, 0.96)
	# mask: a very thick ring around the lens hides everything outside it
	var thick: float = max(sz.x, sz.y) * 1.3
	scope_overlay.draw_arc(c, rad + thick / 2.0, 0, TAU, 128, black, thick, false)
	scope_overlay.draw_arc(c, rad, 0, TAU, 128, Color(0.05, 0.05, 0.05), 10.0, true)
	# reticle
	var col := Color(0.05, 0.05, 0.05, 0.9)
	scope_overlay.draw_line(c - Vector2(rad, 0), c - Vector2(12, 0), col, 2.0)
	scope_overlay.draw_line(c + Vector2(12, 0), c + Vector2(rad, 0), col, 2.0)
	scope_overlay.draw_line(c - Vector2(0, rad), c - Vector2(0, 12), col, 2.0)
	scope_overlay.draw_line(c + Vector2(0, 12), c + Vector2(0, rad), col, 2.0)
	for k in range(1, 6):
		scope_overlay.draw_line(c + Vector2(-6, k * rad / 7.0), c + Vector2(6, k * rad / 7.0), col, 2.0)
	scope_overlay.draw_circle(c, 2.5, Color(1, 0.15, 0.1))
	if player:
		var z: int = player.zoom_for(player.weapon_index)
		var t := "%dx" % z
		scope_overlay.draw_string(ThemeDB.fallback_font, c + Vector2(rad * 0.55, rad * 0.8), t,
			HORIZONTAL_ALIGNMENT_LEFT, -1, 28, Color(1, 1, 1, 0.9))


func _draw_crosshair() -> void:
	var c := Color(1, 1, 1, 0.9)
	var gap := 6.0
	var ln := 9.0
	for d in [Vector2.RIGHT, Vector2.LEFT, Vector2.UP, Vector2.DOWN]:
		crosshair.draw_line(d * gap, d * (gap + ln), Color(0, 0, 0, 0.6), 4)
		crosshair.draw_line(d * gap, d * (gap + ln), c, 2)
	if hit_t > 0.0:
		var hc := Color(1, 0.25, 0.2, hit_t / 0.2)
		for d in [Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)]:
			crosshair.draw_line(d * 7, d * 15, hc, 3)


# ---------------------------------------------------------------- API

func bind_player(p) -> void:
	player = p


func is_paused() -> bool:
	return _paused


func set_center_message(t: String) -> void:
	center_label.text = t


func show_hitmarker() -> void:
	hit_t = 0.2


func flash_damage() -> void:
	damage_rect.color.a = 0.35


func add_feed(text: String) -> void:
	var l := _label(feed_box, text, 16)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	l.add_theme_constant_override("outline_size", 6)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
	while feed_box.get_child_count() > 6:
		feed_box.get_child(0).free()
	var tw := l.create_tween()
	tw.tween_interval(6.0)
	tw.tween_property(l, "modulate:a", 0.0, 1.0)
	tw.tween_callback(l.queue_free)


func update_scores(scores: Dictionary, time_left: float) -> void:
	_scores = scores
	_time = time_left
	var t := int(max(0.0, time_left))
	timer_label.text = "%d:%02d" % [t / 60, t % 60]
	var rows := _sorted_rows()
	if rows.size() > 0:
		lead_label.text = "Leader: %s (%d)   |   First to %d kills" % [rows[0].name, rows[0].kills, Game.kill_limit]
	_fill_scoreboard(rows)


func _sorted_rows() -> Array:
	var rows := []
	for k in _scores:
		var r: Dictionary = _scores[k].duplicate()
		r["id"] = k
		rows.append(r)
	rows.sort_custom(func(a, b): return a.kills > b.kills or (a.kills == b.kills and a.deaths < b.deaths))
	return rows


func _fill_scoreboard(rows: Array) -> void:
	for c in score_grid.get_children():
		c.queue_free()
	for h in ["PLAYER", "KILLS", "DEATHS"]:
		_label(score_grid, h, 14).add_theme_color_override("font_color", Color(1, 0.5, 0.45))
	for r in rows:
		var n := _label(score_grid, r.name, 18)
		n.add_theme_color_override("font_color", Game.PLAYER_COLORS[r.color % Game.PLAYER_COLORS.size()].lightened(0.25))
		if player and r.id == String(player.name):
			n.text = "> " + r.name
		_label(score_grid, str(r.kills), 18)
		_label(score_grid, str(r.deaths), 18)


func show_match_end(winner: String, kills: int, scores: Dictionary) -> void:
	_scores = scores
	var rows := _sorted_rows()
	var txt := "MATCH OVER\n\n%s WINS with %d kills!\n\n" % [winner, kills]
	for i in min(5, rows.size()):
		txt += "%d.  %s   %d / %d\n" % [i + 1, rows[i].name, rows[i].kills, rows[i].deaths]
	txt += "\nNext round starts soon..."
	end_label.text = txt
	end_panel.visible = true


func hide_match_end() -> void:
	end_panel.visible = false


func _resume() -> void:
	_paused = false
	pause_panel.visible = false
	if not Game.touch_mode:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _open_controls() -> void:
	pause_panel.visible = false
	var ts = load("res://scripts/touch_settings.gd").new()
	ts.touch = touch
	ts.closed.connect(func(): pause_panel.visible = true)
	touch.get_parent().add_child(ts)


func toggle_pause() -> void:
	if _paused:
		_resume()
		return
	_paused = true
	pause_panel.visible = true
	if touch:
		touch.release_all()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var ip_l := pause_panel.find_child("IpLabel", true, false) as Label
	if Game.mode == Game.Mode.HOST:
		ip_l.text = "Hosting. Friends join with: %s" % ", ".join(Game.local_ipv4_addresses())
	elif Game.mode == Game.Mode.JOIN:
		ip_l.text = "Connected to %s" % Game.join_address
	else:
		ip_l.text = "Solo match vs bots"


func _notification(what: int) -> void:
	# phone: pause when the app goes to the background / back button pressed
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and Game.touch_mode and not _paused:
		toggle_pause()
	elif what == NOTIFICATION_WM_GO_BACK_REQUEST:
		toggle_pause()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("pause"):
		toggle_pause()
		get_viewport().set_input_as_handled()


func _process(delta: float) -> void:
	scoreboard.visible = Input.is_action_pressed("scoreboard") and not end_panel.visible
	if damage_rect.color.a > 0.0:
		damage_rect.color.a = max(0.0, damage_rect.color.a - delta * 1.2)
	if hit_t > 0.0:
		hit_t -= delta
	crosshair.queue_redraw()
	if player == null:
		return
	health_bar.value = player.health
	health_label.text = "HEALTH %d" % max(0, player.health) + ("   ARMOR %d" % player.armor if player.armor > 0 else "")
	armor_bar.value = player.armor
	armor_bar.visible = player.armor > 0
	status_label.text = ("ENERGY BOOST %ds" % ceil(player.boost_t)) if player.boost_t > 0.0 else ""
	status_label.visible = player.boost_t > 0.0
	var scoped: bool = player.is_scoped()
	if player.pending_node and player.pending_swap != "" and not player.dead:
		var nm: String = player.pending_swap.substr(2).to_upper()
		var cur: String = String(player.WEAPONS[player.weapon_index].name).to_upper()
		center_label.text = "%s  -  %s to swap for your %s" % [nm, "tap TAKE" if Game.touch_mode else "press F", cur]
	elif center_label.text.contains(" to swap for your "):
		center_label.text = ""
	if scope_overlay.visible != scoped:
		scope_overlay.visible = scoped
	if scoped:
		scope_overlay.queue_redraw()
	fuel_bar.value = player.fuel
	var wi: int = player.weapon_index
	var w: Dictionary = player.WEAPONS[wi]
	var zoom: int = player.zoom_for(wi)
	weapon_label.text = String(w.name).to_upper() + ("  [%dx]" % zoom if zoom > 1 else "") + "   [1 2 3 / Z scope]"
	var res: int = player.reserve[wi]
	ammo_label.text = "%d / %s" % [player.mag[wi], "inf" if res < 0 else str(res)]
	grenade_label.text = "GRENADES x%d   [G]" % player.grenades
	reload_label.visible = player.reload_t > 0.0
	crosshair.visible = not player.dead and not scoped
