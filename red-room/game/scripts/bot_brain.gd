extends RefCounted
## AI for bots. Runs on the host only. Produces the same input dictionary a
## human produces, plus "yaw" and "pitch".

# difficulty tables: easy, normal, hard
const AIM_SPEED := [2.2, 3.6, 6.0]       # radians / second
const AIM_ERROR := [0.10, 0.055, 0.025]  # radians of wobble
const REACTION := [0.9, 0.5, 0.25]       # seconds before first shot
const FIRE_CONE := [0.16, 0.11, 0.07]

var p                       # the player node we drive
var diff := 1
var target: Node3D = null
var target_visible := false
var retarget_t := 0.0
var strafe_dir := 1.0
var strafe_t := 0.0
var goal := Vector3.ZERO
var has_goal := false
var stuck_t := 0.0
var last_pos := Vector3.ZERO
var unstick_t := 0.0
var jet_t := 0.0
var react_t := 0.0
var cur_yaw := 0.0
var cur_pitch := 0.0
var wobble_t := 0.0
var revenge := ""


func setup(player, difficulty: int) -> void:
	p = player
	diff = clamp(difficulty, 0, 2)
	reset()


func reset() -> void:
	target = null
	has_goal = false
	cur_yaw = p.yaw
	cur_pitch = 0.0
	react_t = REACTION[diff]
	last_pos = p.global_position


func on_damaged(attacker: String) -> void:
	revenge = attacker
	retarget_t = 0.0


func _can_see(from: Vector3, to: Vector3) -> bool:
	var q := PhysicsRayQueryParameters3D.create(from, to, 1)
	return p.get_world_3d().direct_space_state.intersect_ray(q).is_empty()


func _pick_target() -> void:
	var best: Node3D = null
	var best_score := INF
	var eye: Vector3 = p.get_eye()
	for o in p.world.players.get_children():
		if o == p or o.dead or o.protected:
			continue
		var d := eye.distance_to(o.get_eye())
		var vis := _can_see(eye, o.get_eye())
		var score := d
		if not vis:
			score += 60.0
		if String(o.name) == revenge:
			score -= 25.0
		if score < best_score:
			best_score = score
			best = o
	var was: Node3D = target
	target = best
	target_visible = target != null and _can_see(eye, target.get_eye())
	if target != was:
		react_t = REACTION[diff]


func _blocked_ahead(dir: Vector3) -> bool:
	var from: Vector3 = p.global_position + Vector3(0, 0.6, 0)
	var q := PhysicsRayQueryParameters3D.create(from, from + dir * 2.2, 1)
	return not p.get_world_3d().direct_space_state.intersect_ray(q).is_empty()


func _yaw_to(v: Vector3) -> float:
	return atan2(-v.x, -v.z)


func think(delta: float) -> Dictionary:
	var inp := {"move": Vector2.ZERO, "jump": false, "jet": false, "sprint": false, "fire": false,
		"fire_pressed": false, "reload": false, "grenade": false, "switch": -1, "yaw": cur_yaw, "pitch": cur_pitch}
	if p.world.match_over:
		return inp

	retarget_t -= delta
	if retarget_t <= 0.0 or (target and target.dead):
		retarget_t = 0.4
		_pick_target()

	var pos: Vector3 = p.global_position
	var want_yaw := cur_yaw
	var want_pitch := 0.0
	var move := Vector2.ZERO
	var want_jet := false
	var dist := 999.0

	var low_health: bool = p.health < 40
	if target and (target_visible or not low_health):
		var to: Vector3 = target.global_position - pos
		dist = to.length()
		var aim_point: Vector3 = target.global_position + Vector3(0, 1.15, 0) + target.net_vel * 0.12
		var aim_vec: Vector3 = aim_point - p.get_eye()
		want_yaw = _yaw_to(aim_vec)
		want_pitch = atan2(aim_vec.y, Vector2(aim_vec.x, aim_vec.z).length())
		if target_visible:
			strafe_t -= delta
			if strafe_t <= 0.0:
				strafe_t = randf_range(0.8, 2.2)
				strafe_dir = -strafe_dir if randf() < 0.7 else strafe_dir
			move.x = strafe_dir
			if dist > 20.0:
				move.y = -1.0
			elif dist < 8.0:
				move.y = 0.8
			if randf() < 0.01 and p.fuel > 50.0:
				jet_t = randf_range(0.3, 0.9)  # dodge hop
			if to.y > 2.5:
				want_jet = true
		else:
			move.y = -1.0
			if to.y > 1.5:
				want_jet = true
	else:
		# wander between waypoints (or head for health)
		if not has_goal or Vector2(goal.x - pos.x, goal.z - pos.z).length() < 2.0:
			goal = p.world.health_goal(pos) if low_health else p.world.random_waypoint()
			has_goal = true
		var to_goal := goal - pos
		want_yaw = _yaw_to(to_goal)
		move.y = -1.0
		if to_goal.y > 1.0:
			want_jet = true

	# turn toward the desired aim with limited speed + wobble
	wobble_t += delta
	var err: float = AIM_ERROR[diff]
	var step: float = AIM_SPEED[diff] * delta
	var dy := wrapf(want_yaw - cur_yaw, -PI, PI)
	cur_yaw += clamp(dy, -step, step)
	cur_pitch += clamp(want_pitch - cur_pitch, -step, step)
	var out_yaw := cur_yaw + sin(wobble_t * 2.3) * err
	var out_pitch := cur_pitch + cos(wobble_t * 1.7) * err * 0.6

	# obstacles and getting stuck
	var fwd := Basis(Vector3.UP, cur_yaw) * Vector3.FORWARD
	if move.y < 0.0 and _blocked_ahead(fwd):
		want_jet = true
	stuck_t += delta
	if stuck_t > 1.0:
		var moved := Vector2(pos.x - last_pos.x, pos.z - last_pos.z).length()
		if move != Vector2.ZERO and moved < 0.4:
			unstick_t = 1.0
			strafe_dir = -strafe_dir
		last_pos = pos
		stuck_t = 0.0
	if unstick_t > 0.0:
		unstick_t -= delta
		want_jet = true
		move.x = strafe_dir

	if jet_t > 0.0:
		jet_t -= delta
		want_jet = true
	if want_jet and p.fuel < 8.0:
		want_jet = false
	if want_jet and p.is_on_floor():
		inp.jump = true
	inp.jet = want_jet

	# weapons
	if target and target_visible and not target.dead:
		react_t -= delta
		var best := 1
		if p.has_weapon[2] and dist < 14.0 and (p.mag[2] > 0 or p.reserve[2] > 0):
			best = 2
		elif p.mag[1] == 0 and p.reserve[1] == 0:
			best = 0
		if best != p.weapon_index:
			inp.switch = best
		var aim_off: float = abs(wrapf(want_yaw - cur_yaw, -PI, PI)) + abs(want_pitch - cur_pitch)
		var rng: float = p.WEAPONS[p.weapon_index].range
		if react_t <= 0.0 and aim_off < FIRE_CONE[diff] and dist < rng:
			inp.fire = true
			inp.fire_pressed = randf() < 0.5
		if p.grenades > 0 and dist > 9.0 and dist < 22.0 and randf() < 0.004 * (diff + 1):
			inp.grenade = true
	elif p.mag[p.weapon_index] < p.WEAPONS[p.weapon_index].mag / 2:
		inp.reload = true

	inp.move = move.limit_length(1.0)
	inp.yaw = out_yaw
	inp.pitch = clamp(out_pitch, -1.3, 1.2)
	return inp
