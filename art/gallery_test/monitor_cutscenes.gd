extends "res://art/gallery_test/monitor_imprevistos.gd"
# The game's cutscenes. The intro plays between START SHIFT and the lamp, only the first time
# the game opens; each ending plays before the end card. Main scene only, tests and bots never see them.

const Cutscene := preload("res://art/gallery_test/cutscene.gd")
const GUARDS := "res://art/gallery_test/sr_guards/"
const GUARD_AT := Vector2(61, 57)  # same as in the security room
const CAUGHT_AT := Vector2(50, 57)
const TORCH := ["Frank", "Gus", "Pearl", "Big Tony", "Night Owl"]  # who holds the flashlight in their hand (guards_78.py); the others carry something else
const END_WAIT := 1.2  # seconds watching on camera what just happened
const INTRO := [
	{"tex": "intro_museum", "text": ["Fourteen rooms full of treasure.", "Two thieves. One of them is you."]},
	{"tex": "intro_plan", "text": ["The plan: your partner grabs the list.", "You watch the cameras and keep them out of sight."], "sfx": "sfx_steal"},
	{"tex": "intro_asleep", "clock": "01:38", "text": ["01:38 AM. Barry Doze, night watch.", "Sleeping on the job. Somebody should report that."], "sfx": "sfx_door_open"},
	{"tex": "intro_locker", "clock": "01:41", "text": ["01:41 AM.", "Somebody's shift just ended early."], "sfx": "mg_locker"},
	{"tex": "intro_badge", "text": ["New shirt. New badge. New shift.", "Nobody ever looks at the photo."], "sfx": "sfx_steal"},
	{"tex": "intro_storage", "text": ["01:46 AM. Your partner drops into Storage.", "They can't see the guards coming. You can."], "sfx": "sfx_sneak1"},
	{"tex": "intro_desk", "clock": "01:47", "text": ["01:47 AM. Your partner is inside.", "You are the night watch now. Act like it."], "sfx": "sfx_chair"},
]
static var intro_seen := false
var playing: Control = null
var _ended := false


func play(frames: Array, after: Callable) -> void:
	var layer := CanvasLayer.new()  # above the HUD, which is shifted on the title screen
	layer.layer = owner.get_node("HUD").layer + 1
	playing = Cutscene.new()
	playing.som = owner.get_node_or_null("Som")
	playing.frames = frames
	playing.finished.connect(func():
		playing = null
		layer.queue_free()
		after.call())
	layer.add_child(playing)
	add_child(layer)


func _start_shift(levels: Dictionary, done: Callable, t: Control) -> void:
	if intro_seen:
		super(levels, done, t)
		return
	intro_seen = true
	play(INTRO, _to_desk.bind(levels, done, t))


func _to_desk(levels: Dictionary, done: Callable, t: Control) -> void:
	super._start_shift(levels, done, t)


func _process(delta: float) -> void:
	super(delta)
	if owner.over and not _ended and get_tree().current_scene == owner:
		_ended = true
		_card.hide()  # the card comes after the cutscene
		var frames := ending(owner.get_node("HUD/Msg").text)
		await get_tree().create_timer(END_WAIT).timeout
		if is_inside_tree():  # [R] during that second already restarted the night
			play(frames, _card.show)


func _face(g: Node2D) -> Texture2D:
	var id: String = g.guard_name.to_lower().replace(" ", "_") if g else "frank"
	return load(GUARDS + (id if ResourceLoader.exists(GUARDS + id + ".png") else "frank") + ".png")


func ending(text: String) -> Array:
	var main: Node2D = owner
	var now: String = _clock.text.left(5)
	var guards: Array = main.get_node("Guards").get_children()
	if text.begins_with("HEIST"):
		var franks := guards.filter(func(g): return g.guard_name == "Frank")
		var who: Node2D = franks[0] if franks else guards[0]
		var n: int = main.targets.size()
		return [
			{"tex": "win_van", "text": ["%s AM. Out through the Loading Dock." % now, "Nothing to see here. Definitely just flowers."]},
			{"tex": "win_found", "clock": "06:00", "guard": _face(who), "at": GUARD_AT, "music": "title", "sfx": "sfx_door_open",
				"text": ["06:00 AM. Shift change.", "%s finds the real night watch." % who.guard_name]},
			{"tex": "win_paper", "sfx": "sfx_steal", "pieces": main.targets.map(func(p): return p.art),
				"text": ["%d %s gone. The suspect wore a badge." % [n, "piece" if n == 1 else "pieces"], "Nobody looked at the photo."]},
		]
	if text.begins_with("EMPTY"):
		var at: Vector2 = main.accomplice.global_position
		guards = guards.filter(func(g): return g.guard_name in TORCH)
		guards.sort_custom(func(a, b): return a.global_position.distance_to(at) < b.global_position.distance_to(at))
		return [
			{"tex": "empty_caught", "guard": _face(guards[0] if guards else null), "at": CAUGHT_AT, "text": ["%s AM. They got your partner." % now, "The radio goes quiet."]},
			{"tex": "empty_leaving", "clock": now, "music": "title", "sfx": "sfx_door_open",
				"text": ["You take off the headset and clock out.", "Nobody asks the night watch any questions."]},
			{"tex": "empty_bus", "text": ["06:00 AM. Empty pockets.", "Same shift tomorrow?"]},
		]
	var scene := {"tex": "busted_alarm", "clock": now, "sfx": "sfx_alarm"}
	var who: Node2D = main.room_guard
	if "locker" in text:
		scene.tex = "busted_barry"
		scene.text = ["%s AM. The real night watch is awake." % now, "And Barry wants the shirt back."]
	else:
		scene.guard = _face(who)
		scene.at = GUARD_AT
		var called: String = who.guard_name if who else "Frank"
		scene.text = ["%s AM. The radio crackles: they got your partner." % now, "%s looks at you. Then at the badge." % called] if "partner" in text \
				else ["%s AM. Your cover is blown." % now, "%s finally looks at the photo." % called]
	return [scene, {"tex": "busted_mugshots", "music": "title", "sfx": "sfx_cam", "text": ["Two new photos.", "Everybody looks at these."]}]


# Test copy only (levels/museum_cutscenes.tscn, test_keys): F5 win, F6 busted, F7 empty pockets, F8 Barry breaks out of the locker.
func _unhandled_input(e: InputEvent) -> void:
	super(e)  # Godot doesn't call the parent's on its own, and that's where the camera keys get their clicks
	if owner.test_keys and not owner.over and e is InputEventKey and e.pressed and not e.echo and e.keycode >= KEY_F5 and e.keycode <= KEY_F8:
		owner._end(["HEIST COMPLETE!\nTest", "BUSTED!\nYour cover is blown.", "EMPTY POCKETS\nYour partner was caught. You slip away with nothing.",
				"BUSTED!\nThe real night guard broke out of the locker."][e.keycode - KEY_F5])
