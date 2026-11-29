extends CharacterBody3D
## A soldier: either the local human, a remote human, or an AI bot.
## Nodes named "Bot..." are bots (owned by the host); every other node is
## named after the network peer id that controls it.

const BotBrain := preload("res://scripts/bot_brain.gd")

const GRAVITY := 24.0
const WALK_SPEED := 7.5
const SPRINT_SPEED := 10.5
const GROUND_ACCEL := 70.0
const AIR_ACCEL := 14.0
const JUMP_VELOCITY := 8.5
const JET_ACCEL := 46.0
const JET_MAX_UP := 9.5
const FUEL_MAX := 100.0
const FUEL_DRAIN := 30.0
const FUEL_REFILL := 32.0
const MAX_HEALTH := 100
const RESPAWN_TIME := 3.5
const SPAWN_PROTECT := 2.0
const MAX_GRENADES := 4
const EYE_HEIGHT := 1.55

## Weapon ids: 0 Pistol, 1 Rifle, 2 Shotgun, 3 SMG, 4 Sniper, 5 LMG.
## max_scope = highest scope it accepts, base_scope = built-in zoom.
const WEAPONS := [
	{"name": "Pistol", "scene": "res://assets/models/pistol.glb", "damage": 20, "rate": 0.26,
	 "mag": 12, "reserve": -1, "spread": 0.007, "scoped_spread": 0.003, "pellets": 1, "reload": 1.0,
	 "range": 120.0, "auto": false, "max_scope": 2, "base_scope": 1, "sound": "pistol", "kick": 0.02},
	{"name": "Rifle", "scene": "res://assets/models/rifle.glb", "damage": 13, "rate": 0.095,
	 "mag": 30, "reserve": 120, "spread": 0.011, "scoped_spread": 0.0025, "pellets": 1, "reload": 1.6,
	 "range": 170.0, "auto": true, "max_scope": 6, "base_scope": 1, "sound": "rifle", "kick": 0.014},
	{"name": "Shotgun", "scene": "res://assets/models/shotgun.glb", "damage": 11, "rate": 0.85,
	 "mag": 6, "reserve": 18, "spread": 0.075, "scoped_spread": 0.06, "pellets": 9, "reload": 2.0,
	 "range": 45.0, "auto": false, "max_scope": 2, "base_scope": 1, "sound": "shotgun", "kick": 0.045},
	{"name": "SMG", "scene": "res://assets/models/smg.glb", "damage": 10, "rate": 0.07,
	 "mag": 35, "reserve": 140, "spread": 0.016, "scoped_spread": 0.008, "pellets": 1, "reload": 1.4,
	 "range": 90.0, "auto": true, "max_scope": 3, "base_scope": 1, "sound": "smg", "kick": 0.009},
	{"name": "Sniper", "scene": "res://assets/models/sniper.glb", "damage": 90, "rate": 1.3,
	 "mag": 5, "reserve": 20, "spread": 0.05, "scoped_spread": 0.0008, "pellets": 1, "reload": 2.4,
	 "range": 320.0, "auto": false, "max_scope": 6, "base_scope": 3, "sound": "sniper", "kick": 0.06},
	{"name": "LMG", "scene": "res://assets/models/lmg.glb", "damage": 12, "rate": 0.085,
	 "mag": 75, "reserve": 150, "spread": 0.018, "scoped_spread": 0.007, "pellets": 1, "reload": 3.2,
	 "range": 160.0, "auto": true, "max_scope": 3, "base_scope": 1, "sound": "rifle", "kick": 0.012},
]
const WEAPON_IDS := {"pistol": 0, "rifle": 1, "shotgun": 2, "smg": 3, "sniper": 4, "lmg": 5}
const SCOPE_FOV := {1: 55.0, 2: 38.0, 3: 26.0, 6: 13.0}
const REGEN_DELAY := 5.0
const REGEN_RATE := 4.0
const MAX_ARMOR := 100
## aim assist cone (radians) by difficulty: easy, normal, hard
const ASSIST_ANGLE := [0.045, 0.03, 0.018]

# --- replicated (see player.tscn synchronizer) ---
var display_name := "Player"
var color_index := 0
var health := MAX_HEALTH
var weapon_index := 1        # id of the weapon in hand (see WEAPONS)
var scope_vis := 1           # zoom of the scope fitted to the weapon in hand (visual)
var jetting := false
var dead := false
var protected := false
var aim_pitch := 0.0
var net_pos := Vector3.ZERO
var net_yaw := 0.0
var net_vel := Vector3.ZERO

# --- local state (authority only) ---
var is_bot := false
var yaw := 0.0
var fuel := FUEL_MAX
var slots: Array[int] = [0, 1, -1]   # slot 0 = pistol, slots 1-2 = main weapons (weapon ids)
var cur_slot := 1
var mag: Array[int] = [0, 0, 0, 0, 0, 0]       # by weapon id
var reserve: Array[int] = [0, 0, 0, 0, 0, 0]   # by weapon id
var scopes: Array[int] = [1]                    # owned scope zooms
var scope_pick := {}                            # weapon id -> chosen zoom
var armor := 0
var pending_swap := ""        # weapon pickup you're standing on while both slots are full
var pending_node: Node = null
var boost_t := 0.0
var regen_wait := 0.0
var _regen_acc := 0.0
var grenades := 2
var fire_cd := 0.0
var grenade_cd := 0.0
var reload_t := 0.0
var respawn_t := 0.0
var protect_t := 0.0
var killer_name := ""
var shots_fired := 0
var _recoil := 0.0
var _last_shot_ms := 0
var shots_hit := 0
var brain = null

# --- nodes ---
var world: Node
var model: Node3D
var leg_l: Node3D
var leg_r: Node3D
var arm_l: Node3D
var arm_r: Node3D
var flame: Node3D
var gun_pivot: Node3D
var gun_models: Array[Node3D] = []
var scope_models := {}       # zoom -> Node3D (attached to the gun in hand)
var name_label: Label3D
var camera: Camera3D
var shoulder := 1.0          # 1 = right shoulder, -1 = left (V key / touch button)
var _shoulder_x := 0.7
var _cam_dist := 3.8
var _cam_shape: SphereShape3D
var _hide_self := false
var jet_sound: AudioStreamPlayer3D
var hud = null
var _anim_t := 0.0


func _enter_tree() -> void:
	is_bot = String(name).begins_with("Bot")
	set_multiplayer_authority(1 if is_bot else String(name).to_int())


func is_local_human() -> bool:
	return not is_bot and is_multiplayer_authority()


func _ready() -> void:
	world = get_tree().get_first_node_in_group("world")
	collision_layer = 2
	collision_mask = 1
	add_to_group("players")

	model = $Model
	leg_l = model.find_child("LegL", true, false)
	leg_r = model.find_child("LegR", true, false)
	arm_l = model.find_child("ArmL", true, false)
	arm_r = model.find_child("ArmR", true, false)
	flame = model.find_child("Flame", true, false)
	_apply_colors()

	gun_pivot = Node3D.new()
	gun_pivot.position = Vector3(0.26, 1.40, -0.05)
	model.add_child(gun_pivot)
	for w in WEAPONS:
		var g: Node3D = load(w.scene).instantiate()
		g.position = Vector3(0, -0.06, -0.52)
		gun_pivot.add_child(g)
		gun_models.append(g)
	for z in [2, 3, 6]:
		var sc: Node3D = load("res://assets/models/scope_%dx.glb" % z).instantiate()
		sc.visible = false
		gun_pivot.add_child(sc)
		scope_models[z] = sc

	name_label = Label3D.new()
	name_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	name_label.position = Vector3(0, 2.45, 0)
	name_label.font_size = 42
	name_label.outline_size = 10
	name_label.no_depth_test = false
	name_label.fixed_size = false
	name_label.pixel_size = 0.008
	add_child(name_label)

	jet_sound = AudioStreamPlayer3D.new()
	jet_sound.stream = Sfx.get_stream("jet")
	jet_sound.volume_db = -6.0
	jet_sound.unit_size = 6.0
	add_child(jet_sound)

	if not is_multiplayer_authority():
		position = net_pos
		rotation.y = net_yaw
	if is_multiplayer_authority():
		yaw = rotation.y
		net_pos = position
		_reset_loadout()
		protect_t = SPAWN_PROTECT
		protected = true
	if is_bot and is_multiplayer_authority():
		brain = BotBrain.new()
		brain.setup(self, Game.bot_difficulty)
	if is_local_human():
		_setup_camera()
		name_label.visible = false
		hud = world.get_node("HUD")
		hud.bind_player(self)
	else:
		name_label.text = display_name


func _apply_colors() -> void:
	var c: Color = Game.PLAYER_COLORS[color_index % Game.PLAYER_COLORS.size()]
	var m := Game.make_flat_material(c)
	for part in ["Body", "Helmet", "ArmL", "ArmR"]:
		var mi := model.find_child(part, true, false) as MeshInstance3D
		if mi:
			mi.material_override = m


func _setup_camera() -> void:
	camera = Camera3D.new()
	camera.fov = 75.0
	camera.near = 0.05
	camera.current = true
	add_child(camera)
	camera.top_level = true
	_cam_shape = SphereShape3D.new()
	_cam_shape.radius = 0.22
	if Game.autotest == "" and not Game.touch_mode:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


# ================================================================ input

func _unhandled_input(event: InputEvent) -> void:
	if not is_local_human():
		return
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var sens := Game.mouse_sensitivity * (0.55 if Input.is_action_pressed("aim") else 1.0)
		if is_scoped():
			sens = Game.mouse_sensitivity * 0.9 / zoom_for(weapon_index)
		yaw -= event.relative.x * sens
		aim_pitch = clamp(aim_pitch - event.relative.y * sens, -1.35, 1.25)
	elif event is InputEventMouseButton and event.pressed and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED and not Game.touch_mode:
		if not hud.is_paused():
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _human_input() -> Dictionary:
	var paused: bool = hud.is_paused() or (Input.mouse_mode != Input.MOUSE_MODE_CAPTURED and not Game.touch_mode)
	if paused:
		return _empty_input()
	var mv := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var sw := -1
	for i in 3:
		if Input.is_action_just_pressed("weapon_%d" % (i + 1)):
			sw = i
	if Input.is_action_just_pressed("scope_cycle"):
		cycle_scope()
	if Input.is_action_just_pressed("weapon_next"):
		sw = _cycle_weapon(1)
	elif Input.is_action_just_pressed("weapon_prev"):
		sw = _cycle_weapon(-1)
	return {
		"move": mv,
		"jump": Input.is_action_just_pressed("jump"),
		"jet": Input.is_action_pressed("jump"),
		"sprint": Input.is_action_pressed("sprint"),
		"fire": Input.is_action_pressed("fire"),
		"fire_pressed": Input.is_action_just_pressed("fire"),
		"reload": Input.is_action_just_pressed("reload"),
		"grenade": Input.is_action_just_pressed("grenade"),
		"interact": Input.is_action_just_pressed("interact"),
		"switch": sw,
	}


static func _empty_input() -> Dictionary:
	return {"move": Vector2.ZERO, "jump": false, "jet": false, "sprint": false, "fire": false,
		"fire_pressed": false, "reload": false, "grenade": false, "interact": false, "switch": -1}


func _cycle_weapon(dir: int) -> int:
	var i := cur_slot
	for _n in 3:
		i = posmod(i + dir, 3)
		if slots[i] >= 0:
			return i
	return -1


# ---------------------------------------------------------------- inventory / scopes

func owns(id: int) -> bool:
	return slots.has(id)


func select_slot(i: int) -> void:
	if i < 0 or i > 2 or slots[i] < 0:
		return
	cur_slot = i
	weapon_index = slots[i]
	reload_t = 0.0
	fire_cd = max(fire_cd, 0.25)
	scope_vis = zoom_for(weapon_index)


## Zoom levels the weapon can use right now (1 = no scope / over-the-shoulder).
func zoom_options(id: int) -> Array:
	var w: Dictionary = WEAPONS[id]
	var out := [w.base_scope]
	for z in [2, 3, 6]:
		if z > w.base_scope and z <= w.max_scope and scopes.has(z):
			out.append(z)
	return out


func zoom_for(id: int) -> int:
	var opts := zoom_options(id)
	var z: int = scope_pick.get(id, opts[-1])
	return z if opts.has(z) else opts[-1]


func cycle_scope() -> void:
	var opts := zoom_options(weapon_index)
	var i := opts.find(zoom_for(weapon_index))
	scope_pick[weapon_index] = opts[(i + 1) % opts.size()]
	scope_vis = zoom_for(weapon_index)


func is_aiming() -> bool:
	return is_local_human() and Input.is_action_pressed("aim") and not dead


## Looking through a 2x/3x/6x scope (first-person scope view).
func is_scoped() -> bool:
	return is_aiming() and zoom_for(weapon_index) >= 2


# ================================================================ simulation

func _physics_process(delta: float) -> void:
	if not is_multiplayer_authority():
		return
	if not world.map_ready:
		return
	if dead:
		respawn_t -= delta
		if hud:
			hud.set_center_message("Killed by %s\nRespawning in %d..." % [killer_name, ceil(respawn_t)])
		if respawn_t <= 0.0 and not world.match_over:
			_respawn()
		_publish()
		return

	var inp: Dictionary
	if is_bot:
		inp = brain.think(delta)
		yaw = inp.yaw
		aim_pitch = inp.pitch
	elif world.match_over:
		inp = _empty_input()
	else:
		inp = _human_input()
	rotation.y = yaw

	if protect_t > 0.0:
		protect_t -= delta
		protected = protect_t > 0.0
		if inp.fire:
			protect_t = 0.0
			protected = false

	if boost_t > 0.0:
		boost_t -= delta
	if regen_wait > 0.0:
		regen_wait -= delta
	elif health < MAX_HEALTH:
		_regen_acc += (REGEN_RATE + (6.0 if boost_t > 0.0 else 0.0)) * delta
		if _regen_acc >= 1.0:
			health = min(MAX_HEALTH, health + int(_regen_acc))
			_regen_acc -= int(_regen_acc)
	if boost_t > 0.0 and health < MAX_HEALTH and regen_wait > 0.0:
		_regen_acc += 3.0 * delta  # energy drink heals a bit even in combat
		if _regen_acc >= 1.0:
			health = min(MAX_HEALTH, health + int(_regen_acc))
			_regen_acc -= int(_regen_acc)

	_move(inp, delta)
	_weapons(inp, delta)

	if position.y < -25.0:
		_die(display_name, "the void")
	_publish()


func _publish() -> void:
	net_pos = position
	net_yaw = yaw
	net_vel = velocity


func _move(inp: Dictionary, delta: float) -> void:
	var mv: Vector2 = inp.move
	var wish := transform.basis * Vector3(mv.x, 0, mv.y)
	wish.y = 0
	if wish.length() > 1.0:
		wish = wish.normalized()
	var on_floor := is_on_floor()
	var speed := SPRINT_SPEED if (inp.sprint and mv.y < -0.3 and on_floor) else WALK_SPEED
	if boost_t > 0.0:
		speed *= 1.25
	var accel := GROUND_ACCEL if on_floor else AIR_ACCEL
	var hv := Vector2(velocity.x, velocity.z).move_toward(Vector2(wish.x, wish.z) * speed, accel * delta)
	velocity.x = hv.x
	velocity.z = hv.y

	if on_floor:
		fuel = min(FUEL_MAX, fuel + FUEL_REFILL * delta)
		if inp.jump:
			velocity.y = JUMP_VELOCITY
			on_floor = false
	else:
		velocity.y -= GRAVITY * delta

	jetting = false
	if inp.jet and not on_floor and fuel > 0.0:
		velocity.y = min(velocity.y + JET_ACCEL * delta, JET_MAX_UP)
		fuel = max(0.0, fuel - FUEL_DRAIN * delta)
		jetting = true
	move_and_slide()


func _weapons(inp: Dictionary, delta: float) -> void:
	fire_cd -= delta
	grenade_cd -= delta
	if inp.switch >= 0 and inp.switch != cur_slot and slots[inp.switch] >= 0:
		select_slot(inp.switch)
	var w: Dictionary = WEAPONS[weapon_index]

	if reload_t > 0.0:
		reload_t -= delta
		if reload_t <= 0.0:
			_finish_reload()
	elif inp.reload and mag[weapon_index] < w.mag:
		_start_reload()

	var want: bool = inp.fire if w.auto else inp.fire_pressed
	if want and fire_cd <= 0.0 and reload_t <= 0.0:
		if mag[weapon_index] > 0:
			_shoot(w)
		elif not _start_reload():
			fire_cd = 0.3
			world.play_sfx.rpc("empty", global_position)
			# auto-switch to a weapon that still has ammo
			for si in [1, 2, 0]:
				var id := slots[si]
				if id >= 0 and (mag[id] > 0 or reserve[id] != 0):
					select_slot(si)
					break

	if inp.grenade and grenades > 0 and grenade_cd <= 0.0:
		_throw_grenade()

	# swap for the weapon you're standing on (both slots full)
	if pending_node and (not is_instance_valid(pending_node) or not pending_node.available):
		pending_node = null
		pending_swap = ""
	if inp.get("interact", false) and pending_node:
		if try_pickup(pending_swap, true):
			world.pickup_taken.rpc(pending_node.index)
		pending_node = null
		pending_swap = ""


func _start_reload() -> bool:
	var w: Dictionary = WEAPONS[weapon_index]
	if reserve[weapon_index] == 0 or mag[weapon_index] >= w.mag:
		return false
	reload_t = w.reload
	world.play_sfx.rpc("reload", global_position)
	return true


func _finish_reload() -> void:
	var w: Dictionary = WEAPONS[weapon_index]
	var need: int = w.mag - mag[weapon_index]
	if reserve[weapon_index] < 0:
		mag[weapon_index] = w.mag
	else:
		var take: int = min(need, reserve[weapon_index])
		mag[weapon_index] += take
		reserve[weapon_index] -= take


func get_eye() -> Vector3:
	return global_position + Vector3(0, EYE_HEIGHT, 0)


func get_aim_dir() -> Vector3:
	if camera:
		return -camera.global_transform.basis.z
	return (Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, aim_pitch) * Vector3.FORWARD).normalized()


func get_muzzle() -> Vector3:
	var g := gun_models[weapon_index]
	var m := g.find_child("Muzzle", true, false) as Node3D
	return m.global_position if m else get_eye()


func _shoot(w: Dictionary) -> void:
	mag[weapon_index] -= 1
	fire_cd = w.rate
	var space := get_world_3d().direct_space_state
	var aim := get_aim_dir()
	var origin := get_eye()
	if camera:
		origin = camera.global_position + aim * max(0.3, camera.global_position.distance_to(get_eye()) - 0.3)
	var muzzle := get_muzzle()
	var spread: float = w.spread
	if is_scoped():
		spread = w.scoped_spread
	elif is_aiming():
		spread = w.spread * 0.5
	if is_bot:
		spread *= 0.8 if w.name == "Sniper" else 2.0  # bots' misses come from their shaky aim
	if not is_on_floor():
		spread *= 1.3
	# first shot after a short pause is (almost) dead accurate
	var now := Time.get_ticks_msec()
	if w.pellets == 1 and not is_bot and now - _last_shot_ms > 350:
		spread *= 0.25
	_last_shot_ms = now
	var assist: bool = is_local_human() and Game.touch_cfg.get("aim_assist", true)
	var hit_any := false
	shots_fired += 1
	for _p in w.pellets:
		var dir := _spread_dir(aim, spread)
		var to: Vector3 = origin + dir * w.range
		var q := PhysicsRayQueryParameters3D.create(origin, to, 1 | 2, [get_rid()])
		var res := space.intersect_ray(q)
		var end := to
		var hit_player := false
		# aim assist: a bullet that passes just beside an enemy still hits
		if assist and not (res and res.collider.has_method("apply_damage")):
			var mag_t := _assist_target(origin, dir, w.range, 1.0 if w.pellets == 1 else 0.35, res.position.distance_to(origin) if res else w.range)
			if mag_t:
				res = {"position": mag_t.point, "collider": mag_t.node}
		if res:
			end = res.position
			var c = res.collider
			if c != self and c.has_method("apply_damage") and not c.dead:
				var dmg: float = w.damage
				if end.y > c.global_position.y + 1.6:
					dmg *= 1.6  # headshot
				if is_bot and not c.is_bot:
					dmg *= BotBrain.DAMAGE_MULT[brain.diff]  # easier levels: bots hurt you less
				c.apply_damage(int(round(dmg)), String(name), w.name, dir * 2.0)
				hit_player = true
				hit_any = true
		world.show_shot.rpc(muzzle, end, weapon_index if _p == 0 else -1, hit_player)
	if hit_any:
		shots_hit += 1
	if hit_any and hud:
		hud.show_hitmarker()
	if is_local_human():
		var kick: float = w.kick * (0.45 if is_scoped() else 1.0) * (0.65 if Game.touch_mode else 1.0)
		aim_pitch = clamp(aim_pitch + kick, -1.35, 1.25)
		_recoil += kick
		yaw += randf_range(-0.2, 0.2) * kick


## Random direction inside a cone of `s` radians around `aim` (even spread).
func _spread_dir(aim: Vector3, s: float) -> Vector3:
	if s <= 0.0:
		return aim
	var right := aim.cross(Vector3.UP)
	if right.length() < 0.01:
		right = Vector3.RIGHT
	right = right.normalized()
	var up := right.cross(aim).normalized()
	var r := s * sqrt(randf())
	var th := randf() * TAU
	return (aim + right * cos(th) * r + up * sin(th) * r).normalized()


## Closest visible enemy body point within the aim-assist cone of `dir`.
func _assist_target(origin: Vector3, dir: Vector3, max_range: float, strength: float, wall_dist: float) -> Dictionary:
	var cone: float = ASSIST_ANGLE[clamp(Game.bot_difficulty, 0, 2)] * strength * (1.0 if Game.touch_mode else 0.6)
	var best := {}
	var best_ang := cone
	var space := get_world_3d().direct_space_state
	for o in world.players.get_children():
		if o == self or o.dead or o.protected:
			continue
		for h in [1.15, 1.7, 0.6]:
			var pt: Vector3 = o.global_position + Vector3(0, h, 0)
			var v := pt - origin
			var d := v.length()
			if d > max_range or d > wall_dist + 1.0 or d < 0.5:
				continue
			var ang := dir.angle_to(v)
			if ang < best_ang:
				var q := PhysicsRayQueryParameters3D.create(origin, pt, 1)
				if space.intersect_ray(q).is_empty():
					best_ang = ang
					best = {"node": o, "point": pt}
	return best


## Phones: the crosshair slows down and gently follows an enemy you're aiming at.
func _aim_magnet(delta: float) -> void:
	if not Game.touch_mode or not Game.touch_cfg.get("aim_assist", true) or dead or hud.is_paused():
		if hud.touch:
			hud.touch.assist_slow = 1.0
		return
	var cam_pos := camera.global_position
	var dir := -camera.global_transform.basis.z
	var t := _assist_target(cam_pos, dir, 120.0, 3.5, 999.0)
	if hud.touch:
		hud.touch.assist_slow = 0.6 if t else 1.0
	if t and (Input.is_action_pressed("fire") or Input.is_action_pressed("aim")):
		var v: Vector3 = t.point - cam_pos
		var want_yaw := atan2(-v.x, -v.z)
		var want_pitch := atan2(v.y, Vector2(v.x, v.z).length())
		var rate: float = [1.2, 0.8, 0.45][clamp(Game.bot_difficulty, 0, 2)] * delta
		yaw += clamp(wrapf(want_yaw - yaw, -PI, PI), -rate, rate)
		aim_pitch += clamp(want_pitch - aim_pitch, -rate, rate)


func _throw_grenade() -> void:
	grenades -= 1
	grenade_cd = 0.8
	var dir := get_aim_dir()
	var vel := dir * 17.0 + Vector3.UP * 4.0 + velocity * 0.5
	var start := get_eye() + dir * 0.8
	world.throw_grenade.rpc(String(name), start, vel)


# ================================================================ damage

## Called on the shooter's machine. Routes damage to whoever owns this player.
func apply_damage(amount: int, attacker: String, weapon: String, knock := Vector3.ZERO) -> void:
	if dead:
		return
	var owner_id := get_multiplayer_authority()
	if owner_id == multiplayer.get_unique_id():
		_receive_damage(amount, attacker, weapon, knock)
	else:
		_receive_damage.rpc_id(owner_id, amount, attacker, weapon, knock)


@rpc("any_peer", "call_remote", "reliable")
func _receive_damage(amount: int, attacker: String, weapon: String, knock: Vector3) -> void:
	if dead or protected or world.match_over:
		return
	regen_wait = REGEN_DELAY
	if armor > 0:
		var absorbed: int = min(armor, int(amount * 0.5))
		armor -= absorbed
		amount -= absorbed
	health -= amount
	velocity += knock
	if hud:
		hud.flash_damage()
	if brain:
		brain.on_damaged(attacker)
	if health <= 0:
		var killer: Node = world.players.get_node_or_null(attacker)
		_die(killer.display_name if killer else attacker, weapon, attacker)


func _die(by: String, weapon: String, attacker_node := "") -> void:
	if dead:
		return
	dead = true
	health = 0
	jetting = false
	velocity = Vector3.ZERO
	respawn_t = RESPAWN_TIME
	killer_name = by if attacker_node != String(name) else "yourself"
	world.spawn_death_fx.rpc(global_position + Vector3(0, 1, 0), color_index)
	world.report_death.rpc_id(1, String(name), attacker_node, weapon)


func _respawn() -> void:
	position = world.pick_spawn_point(self)
	velocity = Vector3.ZERO
	yaw = randf() * TAU
	aim_pitch = 0.0
	health = MAX_HEALTH
	dead = false
	_reset_loadout()
	protect_t = SPAWN_PROTECT
	protected = true
	if hud:
		hud.set_center_message("")
	if brain:
		brain.reset()


func _reset_loadout() -> void:
	fuel = FUEL_MAX
	for i in WEAPONS.size():
		mag[i] = WEAPONS[i].mag
		reserve[i] = WEAPONS[i].reserve
	slots = [0, 1, -1]
	scopes = [1]
	scope_pick = {}
	armor = 0
	boost_t = 0.0
	regen_wait = 0.0
	select_slot(1)
	grenades = 2
	reload_t = 0.0


## Called by the world when a new round starts (on the owner's machine).
func force_respawn() -> void:
	dead = true
	respawn_t = 0.0
	_respawn()


## Called on the owner's machine when walking over a pickup.
func try_pickup(kind: String, force := false) -> bool:
	if dead:
		return false
	match kind:
		"health":
			if health >= MAX_HEALTH:
				return false
			health = min(MAX_HEALTH, health + 50)
		"medkit":
			if health >= MAX_HEALTH:
				return false
			health = MAX_HEALTH
		"energy":
			if boost_t > 6.0:
				return false
			boost_t = 12.0
			fuel = FUEL_MAX
		"armor":
			if armor >= MAX_ARMOR:
				return false
			armor = MAX_ARMOR
		"ammo":
			var changed := false
			for id in slots:
				if id >= 0 and WEAPONS[id].reserve > 0 and reserve[id] < WEAPONS[id].reserve:
					reserve[id] = WEAPONS[id].reserve
					changed = true
			if not changed:
				return false
		"grenade":
			if grenades >= MAX_GRENADES:
				return false
			grenades = min(MAX_GRENADES, grenades + 2)
		"scope2", "scope3", "scope6":
			var z := int(kind.substr(5))
			if scopes.has(z):
				return false
			scopes.append(z)
			scope_vis = zoom_for(weapon_index)
		_:
			if kind == "shotgun":
				kind = "w_shotgun"
			if not kind.begins_with("w_") or not WEAPON_IDS.has(kind.substr(2)):
				return false
			var id: int = WEAPON_IDS[kind.substr(2)]
			if owns(id):
				if reserve[id] >= WEAPONS[id].reserve:
					return false
				reserve[id] = WEAPONS[id].reserve
			else:
				if slots[1] >= 0 and slots[2] >= 0 and not force:
					pending_swap = kind  # ask first (TAKE button / F key)
					return false
				var si := 1 if slots[1] < 0 else (2 if slots[2] < 0 else (cur_slot if cur_slot > 0 else 1))
				slots[si] = id
				mag[id] = WEAPONS[id].mag
				reserve[id] = WEAPONS[id].reserve
				select_slot(si)
	world.play_sfx.rpc("pickup", global_position)
	return true


# ================================================================ camera (local player)

## Free space (metres) from `from` along `dir`, up to `max_d`.
func _room(from: Vector3, dir: Vector3, max_d: float) -> float:
	var q := PhysicsRayQueryParameters3D.create(from, from + dir * max_d, 1, [get_rid()])
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	return from.distance_to(hit.position) if hit else max_d


## Third-person camera that never ends up inside walls, floors or the player:
## - the over-the-shoulder offset shrinks when a wall is beside you and
##   switches to the other shoulder at corners (like peeking),
## - a sphere is swept from the shoulder back to the camera spot and the
##   camera stops before anything solid,
## - looking up lowers and shortens the camera smoothly instead of digging
##   into the floor, and your own model is hidden if the camera gets close.
func _update_camera(delta: float) -> void:
	var aiming := Input.is_action_pressed("aim") and not dead
	var right := global_transform.basis.x
	var pivot := global_position + Vector3(0, 1.6, 0)
	pivot.y = min(pivot.y, global_position.y + 0.5 + _room(global_position + Vector3(0, 0.5, 0), Vector3.UP, 1.3) - 0.2)

	# shoulder side + offset limited by the wall beside you
	var side := shoulder
	var want_off := 0.55 if aiming else 0.7
	var room_side := _room(pivot, right * side, 1.0)
	var auto: bool = Game.touch_cfg.get("auto_shoulder", true)
	if auto and room_side < 0.5:
		var room_other := _room(pivot, -right * side, 1.0)
		if room_other > room_side + 0.2:
			side = -side
			room_side = room_other
	var off: float = side * clamp(room_side - 0.3, 0.0, want_off)
	_shoulder_x = lerp(_shoulder_x, off, 1.0 - exp(-12.0 * delta))
	var origin := pivot + right * _shoulder_x

	# aim direction and desired camera distance
	var look_basis := Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, aim_pitch)
	var dir := -look_basis.z
	# the camera orbits with a limited pitch: looking up only tilts the view,
	# it doesn't swing the camera under you into the floor
	var orbit_pitch: float = clamp(aim_pitch, -1.2, 0.3)
	var orbit_dir := -(Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, orbit_pitch)).z
	var dist := 2.3 if aiming else 3.8
	var want := origin - orbit_dir * dist

	# sweep a sphere from the shoulder to the wanted spot; stop before walls
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = _cam_shape
	q.transform = Transform3D(Basis(), origin)
	q.motion = want - origin
	q.collision_mask = 1
	q.exclude = [get_rid()]
	var frac := 1.0
	var res := get_world_3d().direct_space_state.cast_motion(q)
	if res.size() > 0:
		frac = res[0]
	var allowed := dist * frac
	# snap in instantly when blocked, ease back out when free
	if allowed < _cam_dist:
		_cam_dist = allowed
	else:
		_cam_dist = lerp(_cam_dist, allowed, 1.0 - exp(-6.0 * delta))
	var cam_pos := origin - orbit_dir * _cam_dist
	var zoom := zoom_for(weapon_index)
	if aiming and zoom >= 2:
		# looking through a scope: first-person view from the eye
		_cam_dist = 0.0
		camera.global_transform = Transform3D(look_basis, get_eye() + dir * 0.25)
		camera.fov = SCOPE_FOV[zoom]
		_hide_self = true
		return
	camera.global_transform = Transform3D(look_basis, cam_pos)
	camera.fov = lerp(camera.fov, SCOPE_FOV[1] if aiming else 75.0, 1.0 - exp(-12.0 * delta))
	# hide yourself when the camera is squeezed against your body or your
	# body would sit on the aiming line (crosshair)
	_hide_self = cam_pos.distance_to(pivot) < 1.1 or cam_pos.distance_to(global_position + Vector3(0, 0.9, 0)) < 0.9
	if not _hide_self:
		for h in [0.4, 0.9, 1.4, 1.8]:
			var body := global_position + Vector3(0, h, 0)
			var along := (body - cam_pos).dot(dir)
			if along > 0.0 and (cam_pos + dir * along).distance_to(body) < (0.7 if aiming else 0.42):
				_hide_self = true
				break


# ================================================================ visuals (all peers)

func _process(delta: float) -> void:
	if not is_multiplayer_authority():
		# smooth remote players toward the replicated state
		if position.distance_to(net_pos) > 6.0:
			position = net_pos
		else:
			position = position.lerp(net_pos, 1.0 - exp(-18.0 * delta))
		rotation.y = lerp_angle(rotation.y, net_yaw, 1.0 - exp(-18.0 * delta))
	collision_layer = 0 if dead else 2

	if is_local_human():
		if hud.touch and not hud.is_paused():
			var look: Vector2 = hud.touch.consume_look()
			yaw -= look.x
			aim_pitch = clamp(aim_pitch - look.y, -1.35, 1.25)
		if Input.is_action_just_pressed("shoulder") and not hud.is_paused():
			shoulder = -shoulder
		# recoil recovers: the crosshair settles back where you were aiming
		if _recoil > 0.0:
			var rec: float = min(_recoil, (0.08 + _recoil * 7.0) * delta)
			aim_pitch -= rec
			_recoil -= rec
		_aim_magnet(delta)
		_update_camera(delta)

	model.visible = not dead and not _hide_self
	if protected and not dead and not _hide_self:
		model.visible = int(Time.get_ticks_msec() / 90) % 2 == 0
	if not is_local_human():
		name_label.text = "%s" % display_name
		name_label.modulate = Game.PLAYER_COLORS[color_index % Game.PLAYER_COLORS.size()].lightened(0.3)
		name_label.visible = not dead

	for i in gun_models.size():
		gun_models[i].visible = i == weapon_index
	for z in scope_models:
		var sc: Node3D = scope_models[z]
		sc.visible = z == scope_vis
		if sc.visible:
			var mount := gun_models[weapon_index].find_child("ScopeMount", true, false) as Node3D
			if mount:
				sc.position = gun_models[weapon_index].position + mount.position
	gun_pivot.rotation.x = aim_pitch

	var v := net_vel if not is_multiplayer_authority() else velocity
	var hspeed := Vector2(v.x, v.z).length()
	var airborne: bool = abs(v.y) > 1.0 or jetting
	_anim_t += delta * (4.0 + hspeed * 1.3)
	if airborne:
		leg_l.rotation.x = lerp(leg_l.rotation.x, 0.35, 0.2)
		leg_r.rotation.x = lerp(leg_r.rotation.x, -0.15, 0.2)
	else:
		var swing: float = sin(_anim_t) * 0.75 * clamp(hspeed / 7.0, 0.0, 1.0)
		leg_l.rotation.x = swing
		leg_r.rotation.x = -swing
	arm_r.rotation.x = PI / 2.0 + aim_pitch
	arm_l.rotation.x = PI / 2.0 + aim_pitch
	arm_l.rotation.z = -0.35
	arm_r.rotation.z = 0.05

	flame.visible = jetting
	if jetting:
		flame.scale = Vector3.ONE * randf_range(0.8, 1.25)
		if not jet_sound.playing:
			jet_sound.play()
	elif jet_sound.playing:
		jet_sound.stop()
