extends Area3D
## Health / ammo / grenade / shotgun pickup. Exists on every peer; the
## player's owner decides if it was taken and tells everyone.

const RESPAWN := {"health": 15.0, "ammo": 12.0, "grenade": 18.0, "shotgun": 25.0}

var kind := "health"
var index := 0
var available := true
var _respawn_t := 0.0
var _model: Node3D
var _t := 0.0


func _ready() -> void:
	collision_layer = 0
	collision_mask = 2
	monitoring = true
	var cs := CollisionShape3D.new()
	var sh := SphereShape3D.new()
	sh.radius = 1.0
	cs.shape = sh
	cs.position = Vector3(0, 0.7, 0)
	add_child(cs)
	var path := "res://assets/models/pickup_%s.glb" % kind
	if ResourceLoader.exists(path):
		_model = load(path).instantiate()
	else:
		_model = Node3D.new()
	add_child(_model)
	var glow := OmniLight3D.new()
	glow.light_color = {"health": Color(1, 0.3, 0.3), "ammo": Color(1, 0.85, 0.3),
		"grenade": Color(0.5, 1, 0.4), "shotgun": Color(1, 0.6, 0.3)}.get(kind, Color.WHITE)
	glow.light_energy = 1.2
	glow.omni_range = 3.0
	glow.position = Vector3(0, 0.8, 0)
	_model.add_child(glow)
	_t = randf() * 10.0
	body_entered.connect(_on_body_entered)


func _process(delta: float) -> void:
	_t += delta
	if not available:
		_respawn_t -= delta
		if _respawn_t <= 0.0:
			available = true
			_model.visible = true
			for b in get_overlapping_bodies():
				_on_body_entered(b)
	_model.rotation.y = _t * 1.5
	_model.position.y = 0.25 + sin(_t * 2.5) * 0.12


func _on_body_entered(body: Node) -> void:
	if not available or not body.has_method("try_pickup") or not body.is_multiplayer_authority():
		return
	if body.try_pickup(kind):
		get_tree().get_first_node_in_group("world").pickup_taken.rpc(index)


func take() -> void:
	available = false
	_model.visible = false
	_respawn_t = RESPAWN.get(kind, 15.0)
