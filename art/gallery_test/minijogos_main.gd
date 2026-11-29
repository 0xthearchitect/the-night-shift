extends "res://main.gd"
# Mini-games on top of the rules. In the test copy the objectives are always the six mini-game pieces.
# Also the alarm console ([C]): it covers the feed while open, and a guard who walks in sees it.

const NOISE_REACH := 240.0
const FEED := Rect2(12, 12, 480, 270)
const FONT := preload("res://art/gallery_test/pixel_font.fnt")
const CONSOLE_CAUGHT := 25.0
const SFX_KEY := preload("res://audio/mg_key.wav")
const SFX_BEEP := preload("res://audio/mg_beep.wav")
const SFX_OK := preload("res://audio/mg_ok.wav")

# Each mini-game's level (ideia.md, section 15); 0 = no mini-game.
const TIER := {"glass": 1, "carry": 2, "canvas": 2, "swap": 2, "safe": 3, "alarm": 3}
# Per difficulty, the levels each listed piece can have (one list per piece).
const SLOTS := {
	"Like Taking Candy from a Baby": [[0, 1]],
	"Just Another Tuesday": [[1, 2], [0, 1, 2]],
	"High Risk, High Reward": [[3], [1, 2], [0, 1, 2, 3]],
	"You're Gonna Need a Lawyer": [[1, 2, 3], [1, 2, 3], [1, 2, 3]],
}

var minis: Array = []  # the tournament picks which pieces go in (by type)
@export var all_minis := false  # test copy: objectives are always the six mini-game pieces
var console_open := false
var _typed := ""
var _console := Control.new()
var _console_sfx := AudioStreamPlayer.new()


func _ready() -> void:
	if not InputMap.has_action("let_go"):
		InputMap.add_action("let_go")
		var q := InputEventKey.new()
		q.physical_keycode = KEY_Q
		InputMap.action_add_event("let_go", q)
	super()
	_console.hide()
	_console.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_console.draw.connect(_draw_console)
	$HUD.add_child(_console)
	add_child(_console_sfx)


func _pick_targets(apart: int) -> Array:
	if all_minis or minis:
		return $Pieces.get_children().filter(func(p): return "kind" in p and (minis.is_empty() or p.kind in minis))
	if not SLOTS.has(difficulty):
		return super(apart)
	# Each piece rolls its level first, then a piece of that level, far from the others.
	var by_tier := {}
	for p: Node2D in $Pieces.get_children():
		by_tier.get_or_add(TIER.get(p.get("kind"), 0) if "kind" in p else 0, []).append(p)
	for attempt in 50:
		var chosen := []
		for slot: Array in SLOTS[difficulty]:
			var pool: Array = by_tier.get(slot.pick_random(), []).filter(func(p):
				var hops := room_hops(room_of(p.global_position))
				return p not in chosen and chosen.all(func(c): return hops.get(room_of(c.global_position), 99) >= apart))
			if pool.is_empty():
				break
			chosen.append(pool.pick_random())
		if chosen.size() == SLOTS[difficulty].size():
			return chosen
	return _pick_targets(apart - 1)  # no pieces that far apart, settle for closer ones


func _alarmed() -> Node2D:
	for t in targets:
		if t.get("kind") == "alarm":
			return t
	return null


# After letting go ([Q]) your partner stays at the mini-game spot and can pick it up again from there. The sandbag and a dropped sculpture count too.
func piece_near(p: Vector2) -> Node2D:
	for t in targets:
		if "kind" in t:
			for q: Vector2 in t.reach_points():
				if q.distance_to(p) <= STEAL_REACH:
					return t
	return super(p)


# A sculpture lying on the floor hasn't been stolen yet.
func all_stolen() -> bool:
	return targets.all(func(t): return t.stolen and not t.get("loose"))


# Wall pieces take no floor, so the floor in front of them is still a path for the guards.
func _build_nav() -> void:
	super()
	for p: Node2D in $Pieces.get_children():
		if "kind" in p and p.kind in ["canvas", "safe"] and not solid.has(tile_of(p.global_position)):
			astar.set_point_solid(tile_of(p.global_position), false)


func unwatched_acc() -> bool:
	return super() or console_open


# A noise: the nearest guard on patrol comes to look.
func noise(at: Vector2) -> void:
	var best: Node2D = null
	for g: Node2D in $Guards.get_children():
		if g.visible and g.state == g.State.PATROL and g.global_position.distance_to(at) < NOISE_REACH \
				and (best == null or g.global_position.distance_to(at) < best.global_position.distance_to(at)):
			best = g
	if best:
		best.goal = -1
		best._travel(path_to(best.global_position, tile_of(at)))


func _process(delta: float) -> void:
	super(delta)
	if console_open and (room_phase == "talking" or over):  # the guard walked in and saw the console open
		_close_console()
		if not over:
			add_suspicion(CONSOLE_CAUGHT)
			news("They saw the alarm console open!")


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and not over:
		var alarmed := _alarmed()
		if e.keycode == KEY_C and alarmed and room_phase != "talking":
			if console_open:
				_close_console()
			else:
				console_open = true
				_typed = ""
				map.hide()
				_console.show()
				_console.queue_redraw()
			get_viewport().set_input_as_handled()
			return
		if console_open:
			var digit := -1
			if e.keycode >= KEY_0 and e.keycode <= KEY_9:
				digit = e.keycode - KEY_0
			elif e.keycode >= KEY_KP_0 and e.keycode <= KEY_KP_9:
				digit = e.keycode - KEY_KP_0
			if digit >= 0 and alarmed.armed:
				_typed += str(digit)
				_play(SFX_KEY)
				if _typed.length() == 4:
					if _typed == alarmed.code:
						alarmed.disarm()
						_play(SFX_OK)
					else:
						_play(SFX_BEEP)
						alarmed._fail("ALARM!", "beep", alarmed.global_position)
						news("Wrong code: the alarm went off in %s!" % room_names.get(room_of(alarmed.global_position), "a room"))
					_typed = ""
			elif e.keycode == KEY_BACKSPACE:
				_typed = _typed.left(-1)
			_console.queue_redraw()
			get_viewport().set_input_as_handled()
			return
	super(e)


func _close_console() -> void:
	console_open = false
	_console.hide()


func _play(s: AudioStream) -> void:
	_console_sfx.stream = s
	_console_sfx.play()


# The console over the feed, styled like the monitor's plates.
func _draw_console() -> void:
	var c := _console
	var alarmed := _alarmed()
	var ink := Color("0a120e")
	var lit := Color("7fe08a")
	var dim := Color("3f7a4a")
	c.draw_rect(FEED, ink)
	var box := Rect2(FEED.position + Vector2(120, 70), Vector2(240, 130))
	c.draw_rect(box, lit, false, 1.0)
	var room: String = room_names.get(room_of(alarmed.global_position), "?")
	var lines := [
		["ALARM CONSOLE", lit],
		["ZONE  " + room.to_upper(), dim],
		["CASE  " + alarmed.title.to_upper(), dim],
		["STATUS  " + ("ARMED" if alarmed.armed else "OFF"), Color("e4686c") if alarmed.armed else lit],
		["", lit],
		["CODE  " + " ".join(Array((_typed + "____").left(4).split(""))), lit],
	]
	for i in lines.size():
		var text: String = lines[i][0]
		var w := FONT.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
		c.draw_string(FONT, Vector2(box.get_center().x - floorf(w / 2), box.position.y + 20 + i * 14), text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, lines[i][1])
	var keys := "[0-9] code   [C] close" if alarmed.armed else "[C] close"
	var kw := FONT.get_string_size(keys, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
	c.draw_string(FONT, Vector2(box.get_center().x - floorf(kw / 2), box.end.y - 8), keys, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, dim)
