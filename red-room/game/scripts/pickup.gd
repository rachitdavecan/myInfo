extends Area3D
## Health / ammo / grenade / shotgun pickup. Exists on every peer; the
## player's owner decides if it was taken and tells everyone.

const RESPAWN := {"health": 15.0, "ammo": 12.0, "grenade": 18.0, "medkit": 30.0, "energy": 25.0,
	"armor": 30.0, "scope2": 20.0, "scope3": 25.0, "scope6": 35.0}
const GLOW := {"health": Color(1, 0.3, 0.3), "medkit": Color(1, 0.2, 0.2), "ammo": Color(1, 0.85, 0.3),
	"grenade": Color(0.5, 1, 0.4), "energy": Color(0.3, 0.6, 1.0), "armor": Color(0.4, 0.6, 1.0),
	"scope2": Color(0.4, 1.0, 0.5), "scope3": Color(1.0, 0.75, 0.3), "scope6": Color(1.0, 0.35, 0.35)}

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
	if kind == "shotgun":
		kind = "w_shotgun"
	_model = Node3D.new()
	add_child(_model)
	var path := "res://assets/models/pickup_%s.glb" % kind
	var scale_up := 1.0
	if kind.begins_with("w_"):
		path = "res://assets/models/%s.glb" % kind.substr(2)
		scale_up = 1.7
	elif kind.begins_with("scope"):
		path = "res://assets/models/scope_%sx.glb" % kind.substr(5)
		scale_up = 3.0
	if ResourceLoader.exists(path):
		var m: Node3D = load(path).instantiate()
		m.scale = Vector3.ONE * scale_up
		m.position.y = 0.35 if scale_up > 1.0 else 0.0
		_model.add_child(m)
	if scale_up > 1.0:
		# glowing ring + label so weapons and scopes are easy to spot
		var ring := MeshInstance3D.new()
		var tm := TorusMesh.new()
		tm.inner_radius = 0.55
		tm.outer_radius = 0.7
		tm.rings = 16
		tm.ring_segments = 6
		ring.mesh = tm
		ring.material_override = Game.make_flat_material(Color(1, 0.8, 0.3) if kind.begins_with("w_") else GLOW.get(kind, Color.WHITE), 1.5)
		ring.position.y = 0.05
		add_child(ring)
		var lab := Label3D.new()
		lab.text = (kind.substr(2).to_upper() if kind.begins_with("w_") else kind.substr(5) + "x SCOPE")
		lab.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		lab.font_size = 36
		lab.outline_size = 8
		lab.pixel_size = 0.008
		lab.position.y = 1.35
		_model.add_child(lab)
	var glow := OmniLight3D.new()
	glow.light_color = GLOW.get(kind, Color(1, 0.75, 0.4))
	glow.light_energy = 1.2
	glow.omni_range = 3.0
	glow.position = Vector3(0, 0.8, 0)
	_model.add_child(glow)
	_t = randf() * 10.0
	body_entered.connect(_on_body_entered)
	body_exited.connect(_on_body_exited)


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
	elif body.pending_swap == kind and not body.is_bot:
		body.pending_node = self


func _on_body_exited(body: Node) -> void:
	if "pending_node" in body and body.pending_node == self:
		body.pending_node = null
		body.pending_swap = ""


func take() -> void:
	available = false
	_model.visible = false
	_respawn_t = RESPAWN.get(kind, 25.0)
