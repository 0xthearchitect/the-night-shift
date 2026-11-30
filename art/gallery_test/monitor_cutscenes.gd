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
		var text: String = owner.get_node("HUD/Msg").text
		var frames := ending(text)
		await get_tree().create_timer(END_WAIT).timeout
		if is_inside_tree():  # [R] during that second already restarted the night
			play(frames, _after_win if text.begins_with("HEIST") else _card.show)


# A win: the credits the first time, then the score screen instead of the card.
func _after_win() -> void:
	var settings := get_node_or_null("/root/Settings")
	if settings and not settings.finished:
		settings.finished = true
		settings.save()
		_over_feed(Roll.new(credits())).finished.connect(score)
	else:
		score()


func _over_feed(c: Control) -> Control:
	var layer := CanvasLayer.new()
	layer.layer = owner.get_node("HUD").layer + 1
	c.position = FEED.position + owner.get_node("HUD").offset
	c.size = FEED.size
	c.tree_exited.connect(layer.queue_free)
	layer.add_child(c)
	add_child(layer)
	return c


func score() -> void:
	var s := Score.new()
	s.main = owner
	s.levels = {"PLAY AGAIN": {}, "TITLE": {}}
	s.done = func(name: String):
		var Main: GDScript = load("res://main.gd")
		if name == "TITLE":
			Main.picked = ""
			Main.titled = false
		get_tree().reload_current_scene()
	_over_feed(s)


# CREDITS on the title: the same roll, then back to the menu.
func roll_credits(t: Control) -> void:
	t.blank = true
	t.queue_redraw()
	_over_feed(Roll.new(credits())).finished.connect(func():
		t.blank = false
		t.queue_redraw())


func credits() -> Array:
	var cast := ["Big Tony", "Dolores", "Frank", "Gus", "Marge", "Night Owl", "Pearl", "Rookie", "Walt"]  # all nine, easier nights send some home
	var lines := [["LOGO"], [], ["a game by", STAMPED], ["TheArchitect", LIT], [], [], ["STARRING", STAMPED],
			["You, as the night watch", OSD], ["Your partner, as the one with the bag", OSD], [], ["THE NIGHT WATCH", STAMPED]]
	for i in range(0, cast.size(), 3):
		lines.append(["  ·  ".join(cast.slice(i, i + 3)), OSD])
	lines += [["and Barry Doze, asleep in the locker", OSD], [], [],
			["Made for GitHub Game Off 2026", OSD], ["Theme: SHIFT", OSD], [], ["Made with Godot", OSD], [],
			["INSTRUMENTS", STAMPED], ["FluidR3 GM soundfont by Frank Wen", OSD], [], [], [], ["Thanks for playing!", LIT]]
	return lines


# Credits rolling up the monitor. Any key or click skips them.
class Roll extends Control:
	signal finished
	const SPEED := 22.0
	const LINE := 14
	const HOLD := 2.5  # seconds on "Thanks for playing!" before the score
	var lines: Array
	var _y := 0.0
	var _hold := HOLD
	var _age := 0.0  # the key that opened the credits mustn't close them too

	func _init(l: Array) -> void:
		lines = l

	func _ready() -> void:
		process_mode = Node.PROCESS_MODE_ALWAYS
		mouse_filter = Control.MOUSE_FILTER_STOP
		clip_contents = true  # lines scroll off at the glass, not over the bezel
		_y = size.y

	func _height() -> float:
		return lines.reduce(func(h, l): return h + (LOGO.get_height() + 14 if l and l[0] == "LOGO" else LINE), 0.0)

	func _process(delta: float) -> void:
		_age += delta
		var end := floorf(size.y / 2) - _height() + LINE  # the last line sits in the middle
		if _y > end:
			_y = maxf(_y - SPEED * delta, end)
		else:
			_hold -= delta
			if _hold <= 0.0:
				_finish()
		queue_redraw()

	func _input(e: InputEvent) -> void:
		if _age > 0.3 and ((e is InputEventKey and e.pressed and not e.echo) or (e is InputEventMouseButton and e.pressed)):
			get_viewport().set_input_as_handled()  # or the menu underneath picks the same key up
			_finish()

	func _finish() -> void:
		if is_queued_for_deletion():
			return
		finished.emit()
		queue_free()

	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.04, 0.07, 0.055, 0.9))
		var y := floorf(_y)
		for l: Array in lines:
			if l and l[0] == "LOGO":
				draw_texture(LOGO, Vector2(floorf((size.x - (LOGO.get_width() - 1)) / 2), y))
				y += LOGO.get_height() + 14
				continue
			if l and y > -LINE and y < size.y + LINE:
				var w := FONT.get_string_size(l[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
				draw_string(FONT, Vector2(floorf((size.x - w) / 2), y + 8), l[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 8, l[1])
			y += LINE


# After a win: how it went, the best time on every difficulty, and where to go next.
class Score extends Picker:
	const TABLE_Y := 116
	var main: Node2D

	func _ready() -> void:
		super()
		pick = 0
		rows_y = 214.0

	func _row(label: String, value: String, y: float, col: Color, value_col := Color.TRANSPARENT) -> void:
		_text(label, Vector2(110, y), col)
		_text(value, Vector2(size.x - 110 - _width(value), y), value_col if value_col.a > 0 else col)

	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.04, 0.07, 0.055, 0.9))
		var title := "HEIST COMPLETE!"
		var tw := _width(title, 3)
		var tx := floorf((size.x - tw) / 2)
		_text(title, Vector2(tx + 1, 31), INK, 3)
		_text(title, Vector2(tx, 30), LIT, 3)
		draw_rect(Rect2(tx, 37, tw, 1), LIT)
		var t: int = main.won.get("time", int(main.elapsed))
		var time := "%d:%02d" % [t / 60, t % 60]
		_row("TIME", ("NEW BEST!   " if main.won.get("new_best", false) else "") + time, 58, OSD, LIT if main.won.get("new_best", false) else OSD)
		_row("PIECES", "%d" % main.targets.size(), 72, OSD)
		_row("SUSPICION", "%d%%" % roundi(main.suspicion), 86, OSD)
		_text("BEST TIMES", Vector2(110, TABLE_Y - 6), STAMPED)
		draw_rect(Rect2(110, TABLE_Y - 3, size.x - 220, 1), KEY_OFF)
		var settings := main.get_node_or_null("/root/Settings")
		var names: Array = main.DIFFICULTIES.keys()
		for i in names.size():
			var best: int = settings.best.get(names[i], -1) if settings else -1
			var col := LIT if names[i] == main.difficulty else OSD.darkened(0.35)
			_row(names[i], "%d:%02d" % [best / 60, best % 60] if best >= 0 else "--:--", TABLE_Y + 10 + i * 12, col)
		var keys_names: Array = levels.keys()
		for i in keys_names.size():
			var y := rows_y + i * ROW
			var on := i == pick
			var x := floorf((size.x - _width("PLAY AGAIN")) / 2)
			if on:
				for k in 4:
					draw_rect(Rect2(x - 9 + k, y - 7 + k, 1, 7 - 2 * k), LIT)
			_text(keys_names[i], Vector2(x, y), LIT if on else OSD.darkened(0.35))
		var keys := "[W/S] choose     [Enter] select"
		_text(keys, Vector2(floorf((size.x - _width(keys)) / 2), size.y - 10), STAMPED)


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
			{"tex": "win_paper", "sfx": "sfx_steal", "pieces": main.targets.map(func(p): return p.canvas if p.get("kind") == "canvas" else p.art),  # a painting's art is a placeholder bust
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
