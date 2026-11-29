extends Node
## Global game manager (autoload "Game").
## Holds settings, input bindings, network mode and shared helpers.

const PORT := 7777
const MAX_PLAYERS := 12
const SETTINGS_PATH := "user://settings.cfg"

enum Mode { SOLO, HOST, JOIN }

const PLAYER_COLORS: Array[Color] = [
	Color(0.90, 0.16, 0.12), Color(0.16, 0.45, 0.95), Color(0.20, 0.80, 0.28),
	Color(0.97, 0.80, 0.12), Color(0.68, 0.28, 0.92), Color(1.00, 0.52, 0.10),
	Color(0.10, 0.82, 0.85), Color(0.95, 0.95, 0.95), Color(0.98, 0.42, 0.70),
	Color(0.35, 0.35, 0.38), Color(0.55, 0.33, 0.12), Color(0.60, 1.00, 0.40),
]

var mode: Mode = Mode.SOLO
var player_name := "Player"
var bot_count := 5
var bot_difficulty := 0          # 0 easy, 1 normal, 2 hard
var map_id := "red_room"

## Maps: scene + lighting. sky = [top, horizon, ground], sun = [color, energy],
## ambient = [color, energy], lamp = [color, energy, range]
const MAPS := {
	"red_room": {"name": "Red Room", "scene": "res://assets/models/map.glb",
		"sky": [Color(0.16, 0.12, 0.2), Color(0.75, 0.5, 0.42), Color(0.2, 0.08, 0.06)],
		"sun": [Color(1.0, 0.9, 0.78), 0.95], "ambient": [Color(0.78, 0.74, 0.76), 0.45],
		"lamp": [Color(1.0, 0.35, 0.25), 0.7, 12.0], "fog": [Color(0.5, 0.35, 0.32), 0.0025]},
	"rooftops": {"name": "Neon Rooftops", "scene": "res://assets/models/map_rooftops.glb",
		"sky": [Color(0.02, 0.02, 0.07), Color(0.25, 0.1, 0.3), Color(0.03, 0.02, 0.05)],
		"sun": [Color(0.7, 0.72, 1.0), 0.5], "ambient": [Color(0.62, 0.6, 0.75), 0.5],
		"lamp": [Color(1.0, 0.3, 0.8), 1.4, 14.0], "fog": [Color(0.15, 0.12, 0.25), 0.004], "glow": 0.2},
	"yard": {"name": "Container Yard", "scene": "res://assets/models/map_yard.glb",
		"sky": [Color(0.25, 0.45, 0.85), Color(0.75, 0.85, 0.95), Color(0.4, 0.4, 0.4)],
		"sun": [Color(1.0, 0.95, 0.85), 1.05], "ambient": [Color(0.75, 0.8, 0.9), 0.45],
		"lamp": [Color(1.0, 0.85, 0.6), 0.5, 10.0], "fog": [Color(0.7, 0.78, 0.9), 0.002]},
}
var host_bots := 3
var join_address := "127.0.0.1"
var match_minutes := 5
var kill_limit := 25
var mouse_sensitivity := 0.0025
var last_message := ""           # shown on the main menu (errors etc.)

# test hooks (command line: -- --autotest / --autohost / --autojoin)
var autotest := ""
var autotest_seconds := 40.0
var shots_dir := ""
var trailer := false             # -- --trailer : bots only + cinematic camera
var touch_mode := false

## Phone control settings (saved to user://controls.cfg).
## layout: button key -> [x fraction, y fraction, size scale]
const TOUCH_DEFAULTS := {
	"opacity": 0.55,
	"size": 1.0,
	"look_sens": 1.0,
	"scope_sens": 0.55,
	"left_fire": true,
	"scope_tap": true,
	"fixed_stick": true,
	"auto_shoulder": true,
	"aim_assist": true,
	"layout": {},
}
var touch_cfg := {}          # on-screen controls (phones / tablets)


func _ready() -> void:
	_setup_inputs()
	load_settings()
	var args := OS.get_cmdline_user_args()
	touch_mode = OS.has_feature("mobile") or "--touch" in args
	if touch_mode:
		_enable_touch_mode()
	for a in args:
		if a in ["--autotest", "--autohost", "--autojoin"]:
			autotest = a.trim_prefix("--")
		elif a.begins_with("--shots="):
			shots_dir = a.get_slice("=", 1)
		elif a.begins_with("--diff="):
			bot_difficulty = int(a.get_slice("=", 1))
		elif a.begins_with("--map="):
			map_id = a.get_slice("=", 1)
		elif a.begins_with("--seconds="):
			autotest_seconds = float(a.get_slice("=", 1))
	if "--trailer" in args:
		trailer = true
		bot_count = 8
		bot_difficulty = 1
		call_deferred("start_solo")
	elif autotest != "":
		call_deferred("_run_autotest")
	elif "--aimtest" in args:
		call_deferred("_aim_test")
	elif shots_dir != "" and "--camtest" in args:
		call_deferred("_cam_test")
	elif shots_dir != "":
		call_deferred("_take_shots")


func _shot(file: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(shots_dir.path_join(file))
	print("SHOT ", file)


## Measures hit rate: still target (aim once), still target (tracked),
## moving bot (tracked with 0.12 s human-like delay).
func _aim_test() -> void:
	bot_count = 1
	autotest = "aim"
	start_solo()
	await get_tree().create_timer(2.0).timeout
	var world := get_tree().get_first_node_in_group("world")
	var p = world.players.get_node("1")
	var bot = world.players.get_node("Bot0")
	for scenario in ["still_aim_once", "still_tracked", "moving_tracked"]:
		for dist in [12.0, 25.0, 40.0]:
			# find a spot with a clear line of sight over `dist` metres
			var space: PhysicsDirectSpaceState3D = p.get_world_3d().direct_space_state
			var start := Vector3.ZERO
			var dirv := Vector3.FORWARD
			for tries in 400:
				start = Vector3(randf_range(-35, 35), 0.2, randf_range(-22, 22))
				dirv = Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)).normalized()
				var endp: Vector3 = start + dirv * dist
				if abs(endp.x) > 38 or abs(endp.z) > 23:
					continue
				var down := space.intersect_ray(PhysicsRayQueryParameters3D.create(start + Vector3(0, 3, 0), start + Vector3(0, -1, 0), 1))
				var down2 := space.intersect_ray(PhysicsRayQueryParameters3D.create(endp + Vector3(0, 3, 0), endp + Vector3(0, -1, 0), 1))
				if down.is_empty() or down2.is_empty() or down.position.y > 0.3 or down2.position.y > 0.3:
					continue
				var clear := true
				for h in [0.8, 1.5]:
					if not space.intersect_ray(PhysicsRayQueryParameters3D.create(start + Vector3(0, h, 0) - dirv * 4.0, endp + Vector3(0, h, 0), 1)).is_empty():
						clear = false
				if clear:
					break
			p.position = start
			p.velocity = Vector3.ZERO
			p.protect_t = 0.0
			p.health = 100
			p._reset_loadout()
			p.reserve[1] = 999
			bot.set_physics_process(scenario.begins_with("moving"))
			bot.protect_t = 0.0
			bot.protected = false
			bot.position = p.position + dirv * dist
			bot.velocity = Vector3.ZERO
			await get_tree().create_timer(0.3).timeout
			p.shots_fired = 0
			p.shots_hit = 0
			var lag: Array = []
			var t := 0.0
			var tracked := false
			Input.action_press("fire")
			while t < 3.0:
				await get_tree().physics_frame
				t += 1.0 / 60.0
				bot.health = 100000
				bot.dead = false
				if scenario == "moving_tracked" and bot.position.distance_to(p.position) > dist + 8:
					bot.position = p.position + (bot.position - p.position).normalized() * dist
				lag.append(bot.global_position + Vector3(0, 1.2, 0))
				var target: Vector3 = lag[max(0, lag.size() - (8 if scenario == "moving_tracked" else 1))]
				if scenario != "still_aim_once" or not tracked:
					var cam: Vector3 = p.camera.global_position if p.camera else p.get_eye()
					var d: Vector3 = target - cam
					p.yaw = atan2(-d.x, -d.z)
					p.aim_pitch = atan2(d.y, Vector2(d.x, d.z).length())
					tracked = true
				if p.mag[p.weapon_index] == 0:
					p.mag[p.weapon_index] = 30
			Input.action_release("fire")
			print("AIMTEST %s %dm: hit %d / %d shots = %d%%" % [scenario, dist, p.shots_hit, p.shots_fired,
				100 * p.shots_hit / max(1, p.shots_fired)])
	get_tree().quit()


func _cam_test() -> void:
	bot_count = 0
	autotest = "shots"
	start_solo()
	await get_tree().create_timer(2.5).timeout
	var world := get_tree().get_first_node_in_group("world")
	var p = world.players.get_node("1")
	p.protect_t = 0.0
	var poses := [
		["wall_right", Vector3(-41.3, 0.2, 0.0), PI, 0.0, false],
		["wall_right_aim", Vector3(-41.3, 0.2, 0.0), PI, 0.05, true],
		["corner", Vector3(-41.3, 0.2, 23.6), PI, 0.0, false],
		["corner_look_up", Vector3(-41.3, 0.2, 23.6), PI, 1.15, false],
		["open_look_up", Vector3(-20.0, 0.2, 10.0), 0.5, 1.2, false],
		["back_to_wall", Vector3(-41.3, 0.2, 5.0), -PI / 2.0, 0.1, false],
	]
	for pose in poses:
		p.position = pose[1]
		p.velocity = Vector3.ZERO
		p.yaw = pose[2]
		p.aim_pitch = pose[3]
		if pose[4]:
			Input.action_press("aim")
		else:
			Input.action_release("aim")
		await get_tree().create_timer(1.2).timeout
		await _shot("cam_%s.png" % pose[0])
	Input.action_release("aim")
	p.position = Vector3(-8, 0.2, 2)
	p.yaw = 0.6
	p.aim_pitch = -0.15
	p.try_pickup("w_sniper")
	p.try_pickup("scope6")
	await get_tree().create_timer(0.6).timeout
	await _shot("third_person_sniper.png")
	Input.action_press("aim")
	await get_tree().create_timer(0.8).timeout
	await _shot("scope_6x.png")
	Input.action_release("aim")
	if touch_mode:
		world.hud.toggle_pause()
		await get_tree().create_timer(0.5).timeout
		await _shot("pause.png")
		world.hud._open_controls()
		await get_tree().create_timer(0.5).timeout
		await _shot("edit.png")
		var ts = world.hud.touch.get_parent().get_child(world.hud.touch.get_parent().get_child_count() - 1)
		ts._more.visible = true
		await get_tree().create_timer(0.4).timeout
		await _shot("more.png")
	get_tree().quit()


func _take_shots() -> void:
	await get_tree().create_timer(3.0).timeout
	await _shot("menu.png")
	bot_count = 6
	autotest = "shots"
	start_solo()
	for i in 3:
		await get_tree().create_timer(5.0).timeout
		await _shot("game_%d.png" % i)
	get_tree().quit()


func _run_autotest() -> void:
	match autotest:
		"autotest":
			bot_count = 6
			var d := bot_difficulty
			start_solo()
			bot_difficulty = d
		"autohost":
			host_bots = 2
			start_host()
		"autojoin":
			player_name = "Joiner"
			start_join("127.0.0.1")
	await get_tree().create_timer(autotest_seconds).timeout
	var world := get_tree().get_first_node_in_group("world")
	if world:
		print("AUTOTEST scores: ", world.scores)
		print("AUTOTEST map: ", world.map.scene_file_path if world.map else "none", " pickups=", world.pickups.size(), " spawns=", world.spawn_points.size())
		print("AUTOTEST players: ", world.get_node("Players").get_children().map(func(p): return p.name))
	get_tree().quit()


# ---------------------------------------------------------------- inputs

func _setup_inputs() -> void:
	_bind_keys("move_forward", [KEY_W, KEY_UP])
	_bind_keys("move_back", [KEY_S, KEY_DOWN])
	_bind_keys("move_left", [KEY_A, KEY_LEFT])
	_bind_keys("move_right", [KEY_D, KEY_RIGHT])
	_bind_keys("jump", [KEY_SPACE])
	_bind_keys("sprint", [KEY_SHIFT])
	_bind_keys("reload", [KEY_R])
	_bind_keys("grenade", [KEY_G])
	_bind_keys("weapon_1", [KEY_1])
	_bind_keys("weapon_2", [KEY_2])
	_bind_keys("weapon_3", [KEY_3])
	_bind_keys("scoreboard", [KEY_TAB])
	_bind_keys("pause", [KEY_ESCAPE])
	_bind_keys("shoulder", [KEY_V])
	_bind_keys("scope_cycle", [KEY_Z])
	_bind_keys("interact", [KEY_F])
	_bind_mouse("fire", MOUSE_BUTTON_LEFT)
	_bind_mouse("aim", MOUSE_BUTTON_RIGHT)
	_bind_mouse("weapon_next", MOUSE_BUTTON_WHEEL_DOWN)
	_bind_mouse("weapon_prev", MOUSE_BUTTON_WHEEL_UP)
	_bind_keys("weapon_next", [KEY_Q])


## Phones: touches are also turned into fake mouse clicks (so menus work),
## so remove the mouse bindings that would otherwise fire the gun.
func _enable_touch_mode() -> void:
	for action in ["fire", "aim", "weapon_next", "weapon_prev"]:
		for ev in InputMap.action_get_events(action):
			if ev is InputEventMouseButton:
				InputMap.action_erase_event(action, ev)
	get_viewport().msaa_3d = Viewport.MSAA_DISABLED


func _ensure_action(action: String) -> void:
	if not InputMap.has_action(action):
		InputMap.add_action(action)


func _bind_keys(action: String, keys: Array) -> void:
	_ensure_action(action)
	for k in keys:
		var ev := InputEventKey.new()
		ev.physical_keycode = k
		InputMap.action_add_event(action, ev)


func _bind_mouse(action: String, button: MouseButton) -> void:
	_ensure_action(action)
	var ev := InputEventMouseButton.new()
	ev.button_index = button
	InputMap.action_add_event(action, ev)


# ---------------------------------------------------------------- settings

func load_touch_settings() -> void:
	touch_cfg = TOUCH_DEFAULTS.duplicate(true)
	var cfg := ConfigFile.new()
	if cfg.load("user://controls.cfg") != OK:
		return
	for k in TOUCH_DEFAULTS:
		touch_cfg[k] = cfg.get_value("touch", k, touch_cfg[k])


func save_touch_settings() -> void:
	if autotest != "" or trailer:
		return
	var cfg := ConfigFile.new()
	for k in touch_cfg:
		cfg.set_value("touch", k, touch_cfg[k])
	cfg.save("user://controls.cfg")


func reset_touch_layout() -> void:
	touch_cfg.layout = {}


func load_settings() -> void:
	load_touch_settings()
	var cfg := ConfigFile.new()
	if cfg.load(SETTINGS_PATH) != OK:
		return
	player_name = cfg.get_value("player", "name", player_name)
	bot_count = cfg.get_value("game", "bots", bot_count)
	host_bots = cfg.get_value("game", "host_bots", host_bots)
	bot_difficulty = cfg.get_value("game", "difficulty", bot_difficulty)
	map_id = cfg.get_value("game", "map", map_id)
	if not MAPS.has(map_id):
		map_id = "red_room"
	join_address = cfg.get_value("net", "address", join_address)
	mouse_sensitivity = cfg.get_value("player", "sensitivity", mouse_sensitivity)


func save_settings() -> void:
	if autotest != "" or shots_dir != "" or trailer:
		return
	var cfg := ConfigFile.new()
	cfg.set_value("player", "name", player_name)
	cfg.set_value("player", "sensitivity", mouse_sensitivity)
	cfg.set_value("game", "bots", bot_count)
	cfg.set_value("game", "host_bots", host_bots)
	cfg.set_value("game", "difficulty", bot_difficulty)
	cfg.set_value("game", "map", map_id)
	cfg.set_value("net", "address", join_address)
	cfg.save(SETTINGS_PATH)


# ---------------------------------------------------------------- flow

func start_solo() -> void:
	mode = Mode.SOLO
	_go_to_world()


func start_host() -> void:
	mode = Mode.HOST
	_go_to_world()


func start_join(address: String) -> void:
	mode = Mode.JOIN
	join_address = address.strip_edges()
	if join_address == "":
		join_address = "127.0.0.1"
	_go_to_world()


func _go_to_world() -> void:
	last_message = ""
	save_settings()
	get_tree().change_scene_to_file("res://scenes/world.tscn")


func leave_to_menu(message := "") -> void:
	last_message = message
	var peer := multiplayer.multiplayer_peer
	if peer and not (peer is OfflineMultiplayerPeer):
		peer.close()
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	if autotest != "":
		print("AUTOTEST left to menu: ", message)
	get_tree().change_scene_to_file("res://scenes/main_menu.tscn")


func local_ipv4_addresses() -> PackedStringArray:
	var out := PackedStringArray()
	for a in IP.get_local_addresses():
		if a.count(".") == 3 and not a.begins_with("127.") and not a.begins_with("169.254."):
			out.append(a)
	return out


# ---------------------------------------------------------------- visuals

## Adds sky, ambient light, sun and red lamp lights to `parent`.
## `markers` is the imported map scene (used to find Lamp_xx nodes).
func build_environment(parent: Node, markers: Node, map := "red_room") -> void:
	var cfg: Dictionary = MAPS.get(map, MAPS["red_room"])
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = cfg.sky[0]
	sky_mat.sky_horizon_color = cfg.sky[1]
	sky_mat.ground_horizon_color = cfg.sky[1].darkened(0.2)
	sky_mat.ground_bottom_color = cfg.sky[2]
	var sky := Sky.new()
	sky.sky_material = sky_mat

	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = cfg.ambient[0]
	env.ambient_light_energy = cfg.ambient[1]
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 0.9
	env.glow_enabled = true
	env.glow_intensity = cfg.get("glow", 0.6)
	env.glow_bloom = 0.05
	env.fog_enabled = true
	env.fog_light_color = cfg.fog[0]
	env.fog_density = cfg.fog[1]
	var we := WorldEnvironment.new()
	we.environment = env
	parent.add_child(we)

	var sun := DirectionalLight3D.new()
	sun.light_color = cfg.sun[0]
	sun.light_energy = cfg.sun[1]
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 60.0 if touch_mode else 120.0
	sun.rotation_degrees = Vector3(-55, 35, 0)
	parent.add_child(sun)

	if markers:
		for n in markers.find_children("Lamp_*", "", true, false):
			var l := OmniLight3D.new()
			l.light_color = cfg.lamp[0]
			l.light_energy = cfg.lamp[1]
			l.omni_range = cfg.lamp[2]
			l.position = (n as Node3D).global_position if n.is_inside_tree() else (n as Node3D).position
			parent.add_child(l)


func make_flat_material(color: Color, emission := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = 0.85
	if emission > 0.0:
		m.emission_enabled = true
		m.emission = color
		m.emission_energy_multiplier = emission
	return m
