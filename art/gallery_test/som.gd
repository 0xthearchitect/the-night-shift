extends Node
# Sound. A node that watches the state of the night and plays what's happening.
# It doesn't touch the rules. Music from tools/music.py, effects from tools/game_sounds.py.
# Footsteps come through the active camera's mic, so you only hear whoever is in the room on screen.

const LOOP := {"night": 9.6, "tense": 7.742, "title": 5.714}  # loop_offset as printed by tools/music.py
const TENSE_RATIO := 100.0 / 124.0  # the tense track has the same bars, just faster
const TENSE_ON := 0.75  # alert: the tense track kicks in; it drops to a discovery's floor (0.5) and the night track comes back
const TENSE_OFF := 0.6
const FADE := 1.5
const HEART_FROM := 70.0  # suspicion where the heartbeat starts
const STEP_EVERY := 14.0  # pixels between a guard's steps
const SNEAK_EVERY := 12.0
# Each guard's voice pitch (the speech blips): Big Tony low, Pearl high.
const VOICE := {"Frank": 1.0, "Dolores": 1.25, "Big Tony": 0.7, "Marge": 1.15, "Walt": 0.85, "Gus": 0.92,
	"Pearl": 1.4, "Rookie": 1.1, "Night Owl": 0.8}

var main: Node2D
var _music := {}  # name -> AudioStreamPlayer
var _playing := ""
var _room := AudioStreamPlayer.new()
var _static := AudioStreamPlayer.new()
var _first := true
var _last := {}  # what we saw last frame
var _walked := {}  # node -> pixels walked since the last step
var _heart_t := 0.0
var _chars := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS  # the title and night picker run with the game paused
	main = get_parent()
	for name in ["night", "tense", "title"]:
		var s: AudioStreamOggVorbis = load("res://audio/music_%s.ogg" % name)
		s.loop = true
		s.loop_offset = LOOP[name]
		_music[name] = _player(s, -8.0)
	_room.stream = _looped("sfx_room")
	_room.volume_db = -22.0
	_static.stream = _looped("sfx_static")
	_static.volume_db = -20.0
	for p in [_room, _static]:
		add_child(p)
	get_tree().node_added.connect(func(n):  # every button that shows up (the security room answers) clicks
		if n is BaseButton:
			n.pressed.connect(sfx.bind("sfx_click", -8.0)))


func _player(s: AudioStream, db: float) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.stream = s
	p.volume_db = db
	add_child(p)
	return p


func _looped(name: String) -> AudioStreamWAV:
	var s: AudioStreamWAV = load("res://audio/%s.wav" % name).duplicate()
	s.loop_mode = AudioStreamWAV.LOOP_FORWARD
	s.loop_end = s.get_length() * s.mix_rate
	return s


func sfx(name: String, db := 0.0, pitch := 1.0) -> void:
	if not is_inside_tree():  # the key that changes scene still lands here
		return
	var p := _player(load("res://audio/%s.%s" % [name, "ogg" if name.begins_with("music_") else "wav"]), db)
	p.pitch_scale = pitch
	p.finished.connect(p.queue_free)
	p.play()


# Music swap with a fade; tense and night jump to each other on the same bar.
func music(name: String) -> void:
	if name == _playing:
		return
	var from: AudioStreamPlayer = _music.get(_playing)
	var to: AudioStreamPlayer = _music.get(name)
	var at := 0.0
	if from and from.playing and name in ["night", "tense"] and _playing in ["night", "tense"]:
		at = from.get_playback_position() * (TENSE_RATIO if name == "tense" else 1.0 / TENSE_RATIO)
	_playing = name
	if from:
		var tw := create_tween()
		tw.tween_property(from, "volume_db", -60.0, FADE)
		tw.tween_callback(from.stop)
	if to:
		to.volume_db = -60.0 if from else -8.0
		to.play(at)
		if from:
			create_tween().tween_property(to, "volume_db", -8.0, FADE)


func _input(e: InputEvent) -> void:
	# Monitor menus (title and night picker) are drawn by hand, no buttons.
	if get_tree().paused and e is InputEventKey and e.pressed and not e.echo \
			and (e.is_action("move_up") or e.is_action("move_down") or e.is_action("ui_up") or e.is_action("ui_down") \
			or e.is_action("move_left") or e.is_action("move_right") or e.is_action("ui_left") or e.is_action("ui_right") \
			or e.is_action("ui_accept") or e.is_action("interact")):
		sfx("sfx_click", -8.0)


func _process(delta: float) -> void:
	if get_tree().paused and main.difficulty == "":
		music("title")
		return
	if not main.is_node_ready():
		return
	if _first:
		_first = false
		_room.play()
		music("night")
		_last = _state()
		return
	var now := _state()
	_events(now)
	_last = now
	if main.over:
		return
	if main.alert >= TENSE_ON:
		music("tense")
	elif main.alert <= TENSE_OFF:
		music("night")
	var blind: bool = main.get("blackout") > 0.0 or (main.active_room == main.get("broken_room") and main.room_phase != "talking")
	if blind != _static.playing:
		if blind:
			_static.play()
		else:
			_static.stop()
	_heart(delta)
	_steps()
	_voice()


func _state() -> Dictionary:
	return {
		"room": main.active_room, "phase": main.room_phase, "found": main.discoveries, "over": main.over,
		"guards": main.get_node("Guards").get_child_count(), "stolen": main.targets.filter(func(t): return t.stolen),
		"radio": main.radio_busy(), "blackout": main.get("blackout") > 0.0,
	}


func _events(now: Dictionary) -> void:
	if now.over and not _last.over:
		_end()
		return
	if now.room != _last.room and not now.over:
		sfx("sfx_cam", -12.0)
	if _last.phase == "knock" and now.phase == "waiting":
		sfx("sfx_door_open", -4.0)  # the knock already plays on the monitor; once it's done, they come in
	if now.phase == "talking" and _last.phase != "talking":
		sfx("sfx_chair", -6.0)
	if _last.phase in ["waiting", "talking"] and now.phase in ["", "knock"]:
		sfx("sfx_door_close", -4.0)
	if now.found > _last.found:
		sfx("sfx_alarm", -8.0)
	if now.guards > _last.guards:
		sfx("sfx_reinforce", -6.0)
	if now.radio and not _last.radio:
		sfx("sfx_radio", -4.0)
	for p: Node2D in now.stolen:
		if p not in _last.stolen and p.get("kind") == null:  # pieces with a mini-game have their own sounds
			sfx("sfx_steal", -4.0)
	if now.blackout != _last.blackout:
		sfx("sfx_power_down" if now.blackout else "sfx_power_up", -4.0)


func _end() -> void:
	music("")
	_room.stop()
	_static.stop()
	var text: String = main.get_node("HUD/Msg").text
	sfx("music_win" if text.begins_with("HEIST") else "music_empty" if text.begins_with("EMPTY") else "music_busted", -4.0)


func _heart(delta: float) -> void:
	if main.suspicion < HEART_FROM:
		_heart_t = 0.0
		return
	_heart_t -= delta
	if _heart_t <= 0.0:
		var k: float = (main.suspicion - HEART_FROM) / (100.0 - HEART_FROM)
		_heart_t = lerpf(1.0, 0.5, k)
		sfx("sfx_heartbeat", lerpf(-14.0, -6.0, k))


# Footsteps of whoever is on the active camera: shoes for guards, sneakers for your partner.
func _steps() -> void:
	var hearing: bool = main.room_phase != "talking"
	var walkers: Array = main.get_node("Guards").get_children().filter(func(g): return g.visible)
	walkers.append(main.accomplice)
	for w: Node2D in walkers:
		var was: Vector2 = _walked.get(w, [w.global_position, 0.0])[0]
		var dist: float = _walked.get(w, [was, 0.0])[1] + w.global_position.distance_to(was)
		var sneak: bool = w == main.accomplice
		if dist >= (SNEAK_EVERY if sneak else STEP_EVERY):
			dist = 0.0
			if hearing and main.room_of(w.global_position) == main.active_room:
				sfx("sfx_%s%d" % ["sneak" if sneak else "step", randi_range(1, 3)], -16.0 if sneak else -12.0, randf_range(0.93, 1.07))
		_walked[w] = [w.global_position, dist]


# The guard's line appears letter by letter in the bubble (room_view_320.gd): one syllable every two letters.
func _voice() -> void:
	var rv: Control = main.room_view
	if not rv.visible or rv.get("_chars") == null:
		_chars = 0
		return
	var c := int(rv._chars)
	if c < _chars:
		_chars = 0  # new line
	var talks: bool = rv._chars < rv._speech.text.length() - rv._guard_name.length() - 2  # same as the mouth in room_view_320.gd
	if talks and c >= _chars + 2:
		_chars = c
		sfx("sfx_blip", -10.0, VOICE.get(rv._guard_name, 1.0) * randf_range(0.95, 1.05))
