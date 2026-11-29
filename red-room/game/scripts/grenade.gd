extends RigidBody3D
## Thrown grenade. Simulated on every peer; only the thrower's machine
## applies damage when it explodes.

const FUSE := 2.2
const RADIUS := 6.5
const MAX_DAMAGE := 110.0

var owner_name := ""
var _t := 0.0


func _ready() -> void:
	collision_layer = 4
	collision_mask = 1
	mass = 0.6
	continuous_cd = true
	var pm := PhysicsMaterial.new()
	pm.bounce = 0.35
	pm.friction = 0.8
	physics_material_override = pm
	var cs := CollisionShape3D.new()
	var sh := SphereShape3D.new()
	sh.radius = 0.15
	cs.shape = sh
	add_child(cs)
	add_child(load("res://assets/models/grenade.glb").instantiate())
	angular_velocity = Vector3(randf_range(-8, 8), randf_range(-8, 8), randf_range(-8, 8))


func _physics_process(delta: float) -> void:
	_t += delta
	if _t >= FUSE:
		_explode()


func _explode() -> void:
	var world := get_tree().get_first_node_in_group("world")
	var pos := global_position
	world.explosion_fx(pos)
	var thrower: Node = world.players.get_node_or_null(owner_name)
	if thrower and thrower.is_multiplayer_authority():
		var space := get_world_3d().direct_space_state
		for p in world.players.get_children():
			if p.dead:
				continue
			var target: Vector3 = p.global_position + Vector3(0, 1.0, 0)
			var d := pos.distance_to(target)
			if d > RADIUS:
				continue
			var q := PhysicsRayQueryParameters3D.create(pos + Vector3(0, 0.3, 0), target, 1)
			if not space.intersect_ray(q).is_empty():
				continue  # behind cover
			var dmg := MAX_DAMAGE * (1.0 - d / RADIUS) + 10.0
			if p == thrower:
				dmg *= 0.5
			var knock := (target - pos).normalized() * (12.0 * (1.0 - d / RADIUS)) + Vector3.UP * 4.0
			p.apply_damage(int(dmg), owner_name, "Grenade", knock)
	queue_free()
