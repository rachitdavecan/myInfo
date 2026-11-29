extends Node
## Tiny sound helper (autoload "Sfx"). Sounds are generated .wav files in
## res://assets/sfx/ (see tools/make_sfx.py).

var _cache := {}


func get_stream(sound: String) -> AudioStream:
	if _cache.has(sound):
		return _cache[sound]
	var path := "res://assets/sfx/%s.wav" % sound
	var s: AudioStream = load(path) if ResourceLoader.exists(path) else null
	if s is AudioStreamWAV and sound == "jet":
		s.loop_mode = AudioStreamWAV.LOOP_FORWARD
		s.loop_begin = 0
		s.loop_end = int(s.get_length() * s.mix_rate)
	_cache[sound] = s
	return s


func play_at(sound: String, pos: Vector3, parent: Node) -> void:
	var s := get_stream(sound)
	if s == null or parent == null:
		return
	var p := AudioStreamPlayer3D.new()
	p.stream = s
	p.unit_size = 8.0
	p.max_distance = 90.0
	p.volume_db = {"explosion": 4.0, "shotgun": 0.0, "pickup": -4.0, "empty": -8.0}.get(sound, -3.0)
	p.pitch_scale = randf_range(0.93, 1.07)
	parent.add_child(p)
	p.global_position = pos
	p.finished.connect(p.queue_free)
	p.play()


func play_ui(sound: String) -> void:
	var s := get_stream(sound)
	if s == null:
		return
	var p := AudioStreamPlayer.new()
	p.stream = s
	add_child(p)
	p.finished.connect(p.queue_free)
	p.play()
