extends Node3D
## The arena + match rules. The host (peer 1) is in charge of spawning
## players and bots, scores, the timer and round restarts.

const PLAYER_SCENE := preload("res://scenes/player.tscn")
const GRENADE_SCRIPT := preload("res://scripts/grenade.gd")
const PICKUP_SCRIPT := preload("res://scripts/pickup.gd")
const BOT_NAMES := ["Blaze", "Viper", "Rocket", "Nova", "Tank", "Ghost", "Spark", "Fang",
	"Comet", "Bolt", "Rex", "Zed"]

@onready var players: Node3D = $Players
@onready var effects: Node3D = $Effects
@onready var hud = $HUD
const PLAYER_SCRIPT := preload("res://scripts/player.gd")
var map: Node3D = null
var map_ready := false

var spawn_points: Array[Vector3] = []
var waypoints: Array[Vector3] = []
var pickups: Array = []
var scores := {}            # node name -> {name, kills, deaths, color, bot}
var time_left := 300.0
var match_over := false
var _next_color := 0
var _sync_t := 0.0
var _restart_t := 0.0


func _ready() -> void:
	add_to_group("world")
	if Game.mode != Game.Mode.JOIN:
		_load_map(Game.map_id)

	match Game.mode:
		Game.Mode.SOLO:
			multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
			_start_server()
		Game.Mode.HOST:
			var peer := ENetMultiplayerPeer.new()
			var err := peer.create_server(Game.PORT, Game.MAX_PLAYERS)
			if err != OK:
				Game.leave_to_menu.call_deferred("Could not host on port %d (%s). Is another game running?" % [Game.PORT, error_string(err)])
				return
			multiplayer.multiplayer_peer = peer
			multiplayer.peer_disconnected.connect(_on_peer_disconnected)
			_start_server()
			var ips := Game.local_ipv4_addresses()
			hud.add_feed("Hosting! Friends join with IP: %s" % (", ".join(ips) if ips.size() else "your IP"))
		Game.Mode.JOIN:
			var peer := ENetMultiplayerPeer.new()
			var err := peer.create_client(Game.join_address, Game.PORT)
			if err != OK:
				Game.leave_to_menu.call_deferred("Could not connect (%s)" % error_string(err))
				return
			multiplayer.multiplayer_peer = peer
			multiplayer.connected_to_server.connect(_on_connected)
			multiplayer.connection_failed.connect(func(): Game.leave_to_menu("Could not connect to %s" % Game.join_address))
			multiplayer.server_disconnected.connect(func(): Game.leave_to_menu("The host closed the game."))
			hud.set_center_message("Connecting to %s ..." % Game.join_address)


func _load_map(id: String) -> void:
	if map_ready:
		return
	if not Game.MAPS.has(id):
		id = "red_room"
	map = load(Game.MAPS[id].scene).instantiate()
	map.name = "Map"
	add_child(map)
	move_child(map, 0)
	_collect_markers()
	Game.build_environment(self, map, id)
	_spawn_pickups()
	map_ready = true


## Host -> a joining player: which map to load (sent before their player spawns).
@rpc("authority", "call_remote", "reliable")
func _client_load_map(id: String) -> void:
	_load_map(id)


func _collect_markers() -> void:
	for n in map.find_children("*", "Node3D", true, false):
		var nm := String(n.name)
		var p: Vector3 = (n as Node3D).global_position
		if nm.begins_with("Spawn_"):
			spawn_points.append(p + Vector3(0, 0.2, 0))
		elif nm.begins_with("Way_"):
			waypoints.append(p)
	if spawn_points.is_empty():
		spawn_points.append(Vector3(0, 2, 0))
	if waypoints.is_empty():
		waypoints.append(Vector3.ZERO)


func _spawn_pickups() -> void:
	var markers := map.find_children("Pick_*", "", true, false)
	markers.sort_custom(func(a, b): return String(a.name) < String(b.name))
	for n in markers:
		var kind := String(n.name).trim_prefix("Pick_")
		kind = kind.substr(0, kind.rfind("_"))
		var pk := Area3D.new()
		pk.set_script(PICKUP_SCRIPT)
		pk.kind = kind
		pk.index = pickups.size()
		pk.position = (n as Node3D).global_position
		$Pickups.add_child(pk)
		pickups.append(pk)


# ================================================================ server side

func _start_server() -> void:
	time_left = Game.match_minutes * 60.0
	if Game.trailer:
		hud.visible = false
		var d := Node3D.new()
		d.name = "Director"
		d.set_script(load("res://scripts/trailer_director.gd"))
		add_child(d)
	else:
		_add_player(1, Game.player_name)
	var n_bots := Game.bot_count if Game.mode == Game.Mode.SOLO else Game.host_bots
	for i in n_bots:
		_add_bot(i)


func _add_player(id: int, pname: String) -> void:
	var p := PLAYER_SCENE.instantiate()
	p.name = str(id)
	_setup_new_player(p, pname, false)


func _add_bot(i: int) -> void:
	var p := PLAYER_SCENE.instantiate()
	p.name = "Bot%d" % i
	_setup_new_player(p, "%s [BOT]" % BOT_NAMES[i % BOT_NAMES.size()], true)


func _setup_new_player(p: Node, pname: String, bot: bool) -> void:
	p.display_name = pname
	p.color_index = _next_color
	_next_color += 1
	p.position = pick_spawn_point(null)
	p.net_pos = p.position
	players.add_child(p, true)
	scores[String(p.name)] = {"name": pname, "kills": 0, "deaths": 0, "color": p.color_index, "bot": bot}
	_broadcast()
	_announce.rpc("%s joined" % pname)


func _on_connected() -> void:
	hud.set_center_message("")
	_register.rpc_id(1, Game.player_name)


@rpc("any_peer", "call_remote", "reliable")
func _register(pname: String) -> void:
	if not multiplayer.is_server():
		return
	var id := multiplayer.get_remote_sender_id()
	if players.has_node(str(id)):
		return
	pname = pname.strip_edges().left(16)
	if pname == "":
		pname = "Player %d" % (players.get_child_count() + 1)
	_client_load_map.rpc_id(id, Game.map_id)
	_add_player(id, pname)


func _on_peer_disconnected(id: int) -> void:
	var p := players.get_node_or_null(str(id))
	if p:
		_announce.rpc("%s left" % p.display_name)
		p.queue_free()
	scores.erase(str(id))
	_broadcast()


@rpc("any_peer", "call_local", "reliable")
func report_death(victim: String, attacker: String, weapon: String) -> void:
	if not multiplayer.is_server() or match_over:
		return
	if scores.has(victim):
		scores[victim].deaths += 1
	var self_kill := attacker == "" or attacker == victim
	if not self_kill and scores.has(attacker):
		scores[attacker].kills += 1
	var vname: String = scores[victim].name if scores.has(victim) else victim
	var aname: String = scores[attacker].name if scores.has(attacker) else "?"
	if self_kill:
		_announce.rpc("%s blew up" % vname if weapon == "Grenade" else "%s fell into %s" % [vname, weapon])
	else:
		_announce.rpc("%s  [%s]  %s" % [aname, weapon, vname])
	_broadcast()
	if not self_kill and scores.has(attacker) and scores[attacker].kills >= Game.kill_limit:
		_finish_match()


func _process(delta: float) -> void:
	if not multiplayer.has_multiplayer_peer() or not multiplayer.is_server():
		return
	if match_over:
		_restart_t -= delta
		if _restart_t <= 0.0:
			_new_round()
		return
	time_left -= delta
	_sync_t -= delta
	if _sync_t <= 0.0:
		_sync_t = 1.0
		_broadcast()
	if time_left <= 0.0:
		_finish_match()


func _broadcast() -> void:
	if multiplayer.is_server():
		_sync_state.rpc(scores, time_left, match_over)


func _finish_match() -> void:
	match_over = true
	_restart_t = 12.0
	var best := ""
	var best_k := -1
	for k in scores:
		if scores[k].kills > best_k:
			best_k = scores[k].kills
			best = scores[k].name
	_sync_state.rpc(scores, 0.0, true)
	_match_ended.rpc(best, best_k)


func _new_round() -> void:
	for k in scores:
		scores[k].kills = 0
		scores[k].deaths = 0
	time_left = Game.match_minutes * 60.0
	match_over = false
	_broadcast()
	_round_started.rpc()


# ================================================================ all peers

@rpc("authority", "call_local", "reliable")
func _sync_state(s: Dictionary, t: float, over: bool) -> void:
	scores = s
	time_left = t
	match_over = over
	hud.update_scores(scores, time_left)


@rpc("authority", "call_local", "reliable")
func _announce(text: String) -> void:
	hud.add_feed(text)


@rpc("authority", "call_local", "reliable")
func _match_ended(winner: String, kills: int) -> void:
	match_over = true
	Sfx.play_ui("win")
	hud.show_match_end(winner, kills, scores)


@rpc("authority", "call_local", "reliable")
func _round_started() -> void:
	match_over = false
	hud.hide_match_end()
	for p in players.get_children():
		if p.is_multiplayer_authority():
			p.force_respawn()


@rpc("any_peer", "call_local", "unreliable")
func show_shot(from: Vector3, to: Vector3, weapon: int, hit_player: bool) -> void:
	_tracer(from, to)
	if weapon >= 0:
		Sfx.play_at(PLAYER_SCRIPT.WEAPONS[weapon].sound, from, self)
		_flash(from, Color(1, 0.8, 0.4), 2.5, 0.05)
	_puff(to, Color(1, 0.2, 0.15) if hit_player else Color(1, 0.9, 0.6), 0.25 if hit_player else 0.15)


@rpc("any_peer", "call_local", "unreliable")
func play_sfx(sound: String, pos: Vector3) -> void:
	Sfx.play_at(sound, pos, self)


@rpc("any_peer", "call_local", "reliable")
func throw_grenade(owner_name: String, start: Vector3, vel: Vector3) -> void:
	var g := RigidBody3D.new()
	g.set_script(GRENADE_SCRIPT)
	g.owner_name = owner_name
	g.position = start
	g.linear_velocity = vel
	effects.add_child(g)


@rpc("any_peer", "call_local", "reliable")
func spawn_death_fx(pos: Vector3, color_idx: int) -> void:
	var c: Color = Game.PLAYER_COLORS[color_idx % Game.PLAYER_COLORS.size()]
	for i in 10:
		var bit := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3.ONE * randf_range(0.15, 0.3)
		bit.mesh = bm
		bit.material_override = Game.make_flat_material(c)
		bit.position = pos
		effects.add_child(bit)
		var tw := bit.create_tween().set_parallel(true)
		var dest := pos + Vector3(randf_range(-1.5, 1.5), randf_range(-0.8, 1.6), randf_range(-1.5, 1.5))
		tw.tween_property(bit, "position", dest, 0.6).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
		tw.tween_property(bit, "rotation", Vector3(randf() * 6, randf() * 6, 0), 0.6)
		tw.tween_property(bit, "scale", Vector3.ONE * 0.01, 0.6).set_delay(0.4)
		tw.chain().tween_callback(bit.queue_free)
	_puff(pos, c, 1.0)
	Sfx.play_at("death", pos, self)


@rpc("any_peer", "call_local", "reliable")
func pickup_taken(index: int) -> void:
	if index >= 0 and index < pickups.size():
		pickups[index].take()


func explosion_fx(pos: Vector3) -> void:
	var director := get_node_or_null("Director")
	if director:
		director.notify_explosion(pos)
	_flash(pos, Color(1, 0.5, 0.2), 8.0, 0.25)
	_puff(pos, Color(1, 0.55, 0.15), 3.2, 0.45)
	_puff(pos, Color(0.25, 0.2, 0.2), 4.2, 0.8)
	Sfx.play_at("explosion", pos, self)


func _tracer(from: Vector3, to: Vector3) -> void:
	var length := from.distance_to(to)
	if length < 0.1:
		return
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(0.035, 0.035, length)
	mi.mesh = bm
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = Color(1, 0.85, 0.45)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mi.material_override = m
	effects.add_child(mi)
	mi.look_at_from_position((from + to) * 0.5, to, Vector3.UP if abs((to - from).normalized().y) < 0.99 else Vector3.RIGHT)
	var tw := mi.create_tween()
	tw.tween_property(m, "albedo_color:a", 0.0, 0.08)
	tw.tween_callback(mi.queue_free)


func _puff(pos: Vector3, color: Color, size: float, time := 0.25) -> void:
	var mi := MeshInstance3D.new()
	var sm := SphereMesh.new()
	sm.radius = 0.5
	sm.height = 1.0
	sm.radial_segments = 8
	sm.rings = 4
	mi.mesh = sm
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = color
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mi.material_override = m
	mi.position = pos
	mi.scale = Vector3.ONE * 0.1
	effects.add_child(mi)
	var tw := mi.create_tween().set_parallel(true)
	tw.tween_property(mi, "scale", Vector3.ONE * size, time).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	tw.tween_property(m, "albedo_color:a", 0.0, time)
	tw.chain().tween_callback(mi.queue_free)


func _flash(pos: Vector3, color: Color, energy: float, time: float) -> void:
	var l := OmniLight3D.new()
	l.light_color = color
	l.light_energy = energy
	l.omni_range = 6.0 + energy
	l.position = pos
	effects.add_child(l)
	var tw := l.create_tween()
	tw.tween_property(l, "light_energy", 0.0, time)
	tw.tween_callback(l.queue_free)


# ================================================================ helpers

func pick_spawn_point(for_player) -> Vector3:
	var best := spawn_points[randi() % spawn_points.size()]
	var best_d := -1.0
	var candidates := spawn_points.duplicate()
	candidates.shuffle()
	for sp in candidates:
		var nearest := 999.0
		for o in players.get_children():
			if o == for_player or o.dead:
				continue
			nearest = min(nearest, sp.distance_to(o.global_position))
		if nearest > best_d:
			best_d = nearest
			best = sp
	return best


func random_waypoint() -> Vector3:
	return waypoints[randi() % waypoints.size()]


func health_goal(from: Vector3) -> Vector3:
	var best := random_waypoint()
	var bd := INF
	for pk in pickups:
		if (pk.kind == "health" or pk.kind == "medkit") and pk.available:
			var d: float = from.distance_to(pk.global_position)
			if d < bd:
				bd = d
				best = pk.global_position
	return best
