extends Node3D
## Cinematic camera for recording trailers/reels (started with -- --trailer).
## Bots fight on their own; this picks the most exciting bot and cuts
## between camera angles exactly on the music's bar lines.
## Timing uses the frame counter, so slow motion doesn't shift the cuts.

const FPS := 30.0
const BPM := 128.0
const PREROLL := 6.0                      # seconds of match before the reel starts
const BAR := 4.0 * 60.0 / BPM             # 1.875 s
const LENGTH_BARS := 16                   # 30 s reel

# shot for each bar of the reel (after the 2-bar intro)
const SHOTS := ["chase", "fly", "side", "orbit", "chase", "low", "side", "chase",
	"orbit", "fly", "chase", "side", "orbit", "chase"]

var world: Node
var cam: Camera3D
var frame := 0
var focus: Node3D = null
var shot := "intro"
var shot_t := 0.0
var slowmo_frames := 0
var _cur_pos := Vector3.ZERO
var _cur_look := Vector3.ZERO
var _orbit_dir := 1.0
var _side := 1.0


func _ready() -> void:
	world = get_parent()
	cam = Camera3D.new()
	cam.fov = 88.0
	cam.current = true
	add_child(cam)
	_cur_pos = Vector3(-30, 20, -18)
	_cur_look = Vector3(0, 6, 0)


func reel_time() -> float:
	return frame / FPS - PREROLL


func _process(_delta: float) -> void:
	frame += 1
	var t := reel_time()
	if t >= LENGTH_BARS * BAR + 0.5:
		get_tree().quit()
		return

	# pick shot for this bar
	var bar := int(floor(t / BAR))
	var want: String = "intro" if t < 2.0 * BAR else SHOTS[clamp(bar - 2, 0, SHOTS.size() - 1)]
	if t < 0.0:
		want = "chase"
	if want != shot or (t >= 0.0 and int(floor((t - 1.0 / FPS) / BAR)) != bar):
		_cut(want)

	# slow motion after a nearby explosion
	if slowmo_frames > 0:
		slowmo_frames -= 1
		Engine.time_scale = 0.35 if slowmo_frames > 0 else 1.0

	shot_t += 1.0 / FPS
	_update_camera(t)


func _cut(new_shot: String) -> void:
	shot = new_shot
	shot_t = 0.0
	_orbit_dir = -_orbit_dir
	_side = -_side
	focus = _pick_focus()
	var target := _desired()
	_cur_pos = target[0]
	_cur_look = target[1]


func _bots() -> Array:
	return world.players.get_children().filter(func(p): return not p.dead)


func _pick_focus() -> Node3D:
	var best: Node3D = null
	var best_s := -INF
	for p in _bots():
		var s := randf() * 2.0
		if p.brain and p.brain.target and p.brain.target_visible:
			s += 12.0 - min(p.global_position.distance_to(p.brain.target.global_position), 40.0) * 0.25
		else:
			s -= 6.0
		if p.jetting or p.global_position.y > 4.0:
			s += 3.0 if shot == "fly" else 1.0
		if p == focus:
			s -= 2.0
		if s > best_s:
			best_s = s
			best = p
	return best


func notify_explosion(pos: Vector3) -> void:
	if focus and is_instance_valid(focus) and pos.distance_to(focus.global_position) < 14.0 and reel_time() > 2.0 * BAR:
		slowmo_frames = int(FPS * 0.9)


## Returns [camera position, look-at point] for the current shot.
func _desired() -> Array:
	var t := reel_time()
	if shot == "intro":
		# slow crane: high corner -> pushing toward the tower
		var k: float = clamp((t + 0.5) / (2.0 * BAR), 0.0, 1.0)
		k = k * k * (3.0 - 2.0 * k)
		var p := Vector3(-34, 21, -20).lerp(Vector3(-14, 11, -9), k)
		return [p, Vector3(0, 8 - 2 * k, 0)]
	if focus == null or not is_instance_valid(focus) or focus.dead:
		focus = _pick_focus()
	if focus == null:
		return [Vector3(0, 20, -20), Vector3.ZERO]
	var fp: Vector3 = focus.global_position
	var yaw: float = focus.rotation.y
	var fwd := Basis(Vector3.UP, yaw) * Vector3.FORWARD
	var right := Basis(Vector3.UP, yaw) * Vector3.RIGHT
	var head := fp + Vector3(0, 1.5, 0)
	var enemy: Vector3 = head + fwd * 8.0
	if focus.brain and focus.brain.target and is_instance_valid(focus.brain.target):
		enemy = focus.brain.target.global_position + Vector3(0, 1.2, 0)
	var mode := shot
	if mode == "fly" and not (focus.jetting or focus.net_vel.y > 1.0 or fp.y > 2.0):
		mode = "chase"
	match mode:
		"chase":
			return [fp + right * 0.9 + Vector3.UP * 2.2 - fwd * 3.6, head.lerp(enemy, 0.5)]
		"side":
			return [fp + right * 5.0 * _side + Vector3.UP * 1.6 + fwd * 1.0, head.lerp(enemy, 0.25)]
		"fly":
			return [fp - fwd * 2.5 + right * 2.0 * _side + Vector3(0, -1.2, 0), head + Vector3(0, 1.5, 0)]
		"low":
			return [fp + fwd * 3.2 + right * 1.6 + Vector3(0, 0.9, 0), head]
		"orbit":
			var a := shot_t * 0.55 * _orbit_dir + yaw
			var mid := head.lerp(enemy, 0.35)
			return [mid + Vector3(sin(a) * 7.5, 3.0, cos(a) * 7.5), mid]
		"top":
			var mid2 := head.lerp(enemy, 0.5)
			return [mid2 + Vector3(-10.0 * _side, 13.0, -8.0), mid2]
	return [fp + Vector3(0, 3, 5), head]


func _update_camera(_t: float) -> void:
	var d := _desired()
	var p: Vector3 = d[0]
	var look: Vector3 = d[1]
	var s := 0.12 if shot != "intro" else 0.5
	_cur_pos = _cur_pos.lerp(p, s)
	_cur_look = _cur_look.lerp(look, s * 1.3)
	# keep the (smoothed) camera out of walls: pull it in toward the subject
	var space := get_world_3d().direct_space_state
	var q := PhysicsRayQueryParameters3D.create(_cur_look, _cur_pos, 1)
	var hit := space.intersect_ray(q)
	if hit:
		_cur_pos = hit.position + (_cur_look - _cur_pos).normalized() * 0.8
	if _cur_pos.distance_to(_cur_look) > 0.2:
		cam.look_at_from_position(_cur_pos, _cur_look, Vector3.UP)
