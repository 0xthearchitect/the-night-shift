extends Node2D
# The game rules. Each level's map comes from its scene in levels/.

const TILE := 16
const ROOM := Vector2i(30, 17)  # 30x17 tiles is 480x272 px. The screen is 270 tall, so we lose 1 px of wall top and bottom.
# Each scene in levels/ inherits main.tscn, paints its walls on the "Walls" TileMapLayer
# and fills in these fields, plus the pieces, the guards and where the partner starts.
@export var grid := Vector2i(1, 1)
@export var exit := Vector2i.ZERO  # the service door, in tiles
@export var security_door := Vector2i.ZERO  # against a bottom wall
@export var entrance := Vector2i.ZERO  # reinforcements come in here
@export var room_names: Dictionary = {}
var markers := true  # the EXIT, ENTRANCE and SECURITY labels; the monitor turns them off since the museum art already has them
const EXIT_REACH := 12.0
const STEAL_REACH := 18.0
const WARN_DIST := 120.0

# Security room. These numbers are still eyeballed, they need tuning by playing.
const KNOCK_TIME := 3.0
const IGNORE_RATE := 3.0  # suspicion per second while you leave the guard waiting
const TALK_RATE := 7.0  # and this on top if you keep moving your partner in front of them
const DOOR_GRACE := 2.0  # how long the guard takes to find anything odd
const VISIT_EVERY := Vector2(30, 55)
const DOORMAN_VISITS := 0.7
const WHERE_RIGHT := -5.0
const WHERE_WRONG := 15.0

# Alert. Eyeballed too.
const DISCOVERY_SUSPICION := 5.0
const ALERT_SPEED := 0.15  # +15% speed per level
const ALERT_SIGHT := 0.10  # +10% flashlight reach
const ALERT_PAUSE := 0.30
const ALERT_FLOOR := 0.5  # once a theft is found, the alert never drops below this
const CALM_TIME := 30.0  # quiet seconds before it starts going down
const ALERT_DECAY := 0.02

var solid := {}  # tiles with collision
var rooms: Array[Vector2i] = []  # the camera number is the order they show up in
var door_mid := {}  # middle of each door opening, in pixels
var doors: Array = []  # the first block of each pair is the left or top one
var astar := AStarGrid2D.new()
var room_guard: Node2D = null  # whoever is at the door or already inside
var room_phase := ""
var suspicion := 0.0
var guiding := false  # the player moved the partner this frame
var questions: Array = (JSON.parse_string(FileAccess.get_file_as_string("res://dialogue.json")) as Dictionary).questions
var alert := 0.0
var discoveries := 0
var _calm_t := 0.0
var _knock_t := 0.0
var _waiting_t := 0.0
var _door_queue: Array[Node2D] = []
var _visit_t := randf_range(VISIT_EVERY.x, VISIT_EVERY.y)
var danger := false
var over := false
var elapsed := 0.0  # shown in the end-of-night summary
var won := {}  # time and whether it beat the record, for the score screen
var active_room := Vector2i.ZERO:
	set(r):
		active_room = r
		$Camera2D.position = (Vector2(r) + Vector2(0.5, 0.5)) * Vector2(ROOM * TILE)
		$HUD/Cam.text = "%s   [Tab] map  [L] list  [WASD] move  [E] steal  [Click] guard" % cam_label(r)
		$HUD/Radio.hide()

@export var objective_count := 3  # the chosen difficulty overrides this
# apart is the minimum number of doors between the rooms of two listed pieces (1 just means different rooms).
# Same museum and same AI every time. Only the number of pieces, guards and pressure changes.
# The numbers came out of the thief bot tournaments (python3 dev/tournament.py --difficulty=...).
const DIFFICULTIES := {
	"Like Taking Candy from a Baby": {"pieces": 1, "apart": 0, "guards": 4, "reserve": 0, "speed": 0.8, "sight": 0.85, "notice": 0.3},
	"Just Another Tuesday": {"pieces": 2, "apart": 1, "guards": 5, "reserve": 1, "speed": 0.9, "sight": 0.9, "notice": 0.2},
	"High Risk, High Reward": {"pieces": 3, "apart": 2, "guards": 5, "reserve": 1, "speed": 0.9, "sight": 0.9, "notice": 0.1},
	"You're Gonna Need a Lawyer": {"pieces": 3, "apart": 2, "guards": 6, "reserve": 2, "speed": 1.0, "sight": 1.0, "notice": 0.0},
}
const LEAVE_FIRST := ["Pearl", "Walt", "Marge", "Gus"]  # with fewer guards, these stay home
static var picked := ""  # survives pressing [R]
static var titled := false  # only when the game opens, or [Esc] at the end of the night
var difficulty := ""  # empty in tests and in the AI lab
@export var smart_guards := false  # false on the tutorial map, which has fixed patrols
var brain: RefCounted = null
var on_caught := Callable()  # the AI lab counts the catch instead of ending the night

var targets: Array[Node2D] = []

@onready var accomplice: CharacterBody2D = $Accomplice
@onready var map: Control = $HUD/Map
@onready var room_view: Control = $HUD/RoomView


func _ready() -> void:
	if difficulty == "":
		difficulty = picked
	if difficulty == "" and get_tree().current_scene == self:
		_pick_difficulty()
		return
	_read_walls()
	_build_nav()
	var level: Dictionary = DIFFICULTIES.get(difficulty, {})
	if level:
		objective_count = level.pieces
		_trim($Guards, level.guards)
		_trim($Reserve, level.reserve)
	$HUD/Radio.pressed.connect(call_radio)
	active_room = room_of(accomplice.global_position)
	for p: Node2D in _pick_targets(level.get("apart", 0)):
		p.target = true
		targets.append(p)
	_update_objectives()
	if smart_guards:
		brain = preload("res://guard_brain.gd").new(self)
	if level:
		_scale_guards(level.speed, level.sight, level.notice)


# Random pieces, but spread out, so you have to cross the museum.
func _pick_targets(apart: int) -> Array:
	var pool := $Pieces.get_children()
	var count := mini(objective_count, pool.size())
	for attempt in 30:
		pool.shuffle()
		var chosen := []
		for p: Node2D in pool:
			var hops := room_hops(room_of(p.global_position))
			if chosen.size() < count and chosen.all(func(c): return hops.get(room_of(c.global_position), 99) >= apart):
				chosen.append(p)
		if chosen.size() == count:
			return chosen
	return _pick_targets(apart - 1)  # no pieces that far apart, settle for closer ones


# How many doors from room `start` to every other room.
func room_hops(start: Vector2i) -> Dictionary:
	var dist := {start: 0}
	var todo: Array[Vector2i] = [start]
	while todo:
		var r: Vector2i = todo.pop_front()
		for d: Array in doors:
			if r in d:
				var n: Vector2i = d[0] if d[1] == r else d[1]
				if not dist.has(n):
					dist[n] = dist[r] + 1
					todo.append(n)
	return dist


func _trim(group: Node, keep: int) -> void:
	var order := func(g: Node) -> int:
		var k := LEAVE_FIRST.find(g.guard_name)
		return k if k >= 0 else LEAVE_FIRST.size()
	var out: Array = group.get_children()
	out.sort_custom(func(a, b): return order.call(a) < order.call(b))
	for g: Node in out.slice(0, maxi(out.size() - keep, 0)):
		group.remove_child(g)
		g.queue_free()


func _scale_guards(speed: float, sight: float, notice: float) -> void:
	if brain:
		brain.tune.notice = notice
		brain.tune.speed *= speed
		brain.tune.view_range *= sight
		brain.apply_tune()
		return
	for g: Node2D in $Guards.get_children() + $Reserve.get_children():
		g.speed *= speed
		g.view_range *= sight


# The title and the night picker show up over the paused game. Picking restarts the night.
func _pick_difficulty() -> void:
	get_tree().paused = true
	var monitor := get_node_or_null("HUD/Monitor")
	if monitor and monitor.has_method("pick_difficulty"):  # in the museum the monitor asks itself
		var start := func(name: String):
			picked = name
			get_tree().paused = false
			get_tree().reload_current_scene()
		if titled:
			monitor.pick_difficulty(DIFFICULTIES, start)
		else:
			titled = true
			monitor.title(DIFFICULTIES, start)
		return
	var screen := ColorRect.new()
	screen.color = Color(0.02, 0.04, 0.03, 0.92)
	screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	screen.process_mode = Node.PROCESS_MODE_ALWAYS
	$HUD.add_child(screen)
	var box := VBoxContainer.new()
	box.set_anchors_preset(Control.PRESET_CENTER)
	box.grow_horizontal = Control.GROW_DIRECTION_BOTH
	box.grow_vertical = Control.GROW_DIRECTION_BOTH
	box.add_theme_constant_override("separation", 6)
	screen.add_child(box)
	var title := Label.new()
	title.text = "HOW HARD IS TONIGHT?"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(title)
	for name: String in DIFFICULTIES:
		var level: Dictionary = DIFFICULTIES[name]
		var b := Button.new()
		b.text = "%s\n%d %s, %d guards" % [name, level.pieces, "piece" if level.pieces == 1 else "pieces", level.guards]
		b.pressed.connect(func():
			picked = name
			get_tree().paused = false
			get_tree().reload_current_scene())
		box.add_child(b)
	box.get_child(2).grab_focus.call_deferred()


func piece_near(p: Vector2) -> Node2D:
	for t in targets:
		if not t.stolen and t.global_position.distance_to(p) <= STEAL_REACH:
			return t
	return null


func steal(piece: Node2D) -> void:
	piece.stolen = true
	_update_objectives()


func all_stolen() -> bool:
	return targets.all(func(t): return t.stolen)


func tile_of(p: Vector2) -> Vector2i:
	return Vector2i((p / TILE).floor())


func tile_center(t: Vector2i) -> Vector2:
	return (Vector2(t) + Vector2(0.5, 0.5)) * TILE


func path_to(from: Vector2, to: Vector2i) -> PackedVector2Array:
	return astar.get_point_path(tile_of(from), to)


func guard_at_door(g: Node2D) -> void:
	if room_guard and g.reason == "visit":
		g.return_to_patrol()  # just a routine round and the room's taken
	elif room_guard:
		# If they're here about a theft or were called on the radio, they wait at the door for their turn.
		g.enter_room()
		_door_queue.append(g)
	else:
		room_guard = g
		g.enter_room()
		room_phase = "knock"
		_knock_t = KNOCK_TIME


func guard_leaves() -> void:
	room_guard.leave_room()
	room_guard = null
	room_phase = ""
	if not _door_queue.is_empty():
		guard_at_door(_door_queue.pop_front())


# Radio: click a guard on the camera you're watching and they come to the room. One at a time.
var radio_pick: Node2D = null
const GUARD_CLICK := Rect2(-12, -38, 24, 48)


func radio_busy() -> bool:
	return $Guards.get_children().any(func(g): return g.reason == "radio")


func can_call(g: Node2D) -> bool:
	return not radio_busy() and g.state != g.State.IN_ROOM and not g.heading_to_room()


func guard_at_screen(screen: Vector2) -> Node2D:
	var world := get_canvas_transform().affine_inverse() * screen
	for g: Node2D in $Guards.get_children():
		# A guard's origin is at their feet, so count the whole sprite upwards.
		if g.visible and room_of(g.global_position) == active_room and GUARD_CLICK.has_point(world - g.global_position):
			return g
	return null


func pick_radio(g: Node2D, screen: Vector2) -> void:
	radio_pick = g
	var b: Button = $HUD/Radio
	b.visible = g != null
	if g:
		b.position = (screen + Vector2(8, -8)).clamp(Vector2.ZERO, get_viewport_rect().size - b.size)
		b.disabled = not can_call(g)
		b.text = "Call %s on radio" % g.guard_name if not b.disabled else "Radio busy"


func call_radio() -> void:
	if radio_pick and can_call(radio_pick):
		radio_pick.go_to_room("radio")
		_visit_t = randf_range(VISIT_EVERY.x, VISIT_EVERY.y)  # the call counts as the routine visit, so you pick the time
	$HUD/Radio.hide()


func discover(p: Node2D, g: Node2D) -> void:
	p.discovered = true
	discoveries += 1
	alert += 1.0
	_calm_t = 0.0
	add_suspicion(DISCOVERY_SUSPICION)
	if brain:
		brain.on_discovery()
	news("%s noticed: %s is missing!" % [g.guard_name, p.title])
	g.found_piece = p.title
	if g.heading_to_room():
		g.reason = "discovery"  # they were coming anyway, now it's to talk about this
	elif g.state != g.State.IN_ROOM:
		g.go_to_room("discovery")
	var reserve := $Reserve.get_children()
	if reserve:
		var r: Node2D = reserve[0]
		r.reparent($Guards)
		r.arrive_as_reinforcement()


func news(text: String) -> void:
	$HUD/News.text = text
	$HUD/News.show()
	get_tree().create_timer(4.0).timeout.connect(func(): if $HUD/News.text == text: $HUD/News.hide())


func add_suspicion(x: float) -> void:
	suspicion = clampf(suspicion + x, 0.0, 100.0)
	$HUD/Suspicion.value = suspicion
	if suspicion >= 100.0:
		_end("BUSTED!\nYour cover is blown.")


func turn_around() -> void:
	room_phase = "talking"
	map.hide()
	$HUD/Radio.hide()
	room_view.start(room_guard.guard_name, conversation(room_guard))


func end_talk() -> void:
	room_view.hide()
	guard_leaves()
	active_room = room_of(accomplice.global_position)


# One question about why they're here, then either where someone is (for real, from the museum's state) or small talk.
func conversation(g: Node2D) -> Array:
	var lines := []
	var own := _lines(g.reason, g)
	if own.is_empty():
		own = _lines("visit", g)
	lines.append(_fill(own.pick_random(), g))
	if g.reason == "radio":
		return lines  # they were called, they just want to know what's going on
	var others := $Guards.get_children().filter(func(o): return o != g and o.visible)
	if others and randf() < 0.6:
		lines.append(where_is(others.pick_random()))
	else:
		lines.append(_fill(_lines("small_talk", g).pick_random(), g))
	return lines


# Lines tagged with "role" only come from that kind of guard.
func _lines(why: String, g: Node2D) -> Array:
	return questions.filter(func(q): return q.reason == why and q.get("role", g.role) == g.role)


func where_is(o: Node2D) -> Dictionary:
	var right := room_of(o.global_position)
	var wrong := rooms.filter(func(r): return r != right)
	wrong.shuffle()
	var ans := [["On %s." % cam_label(right), WHERE_RIGHT]]
	for r in wrong.slice(0, 2):
		ans.append(["On %s." % cam_label(r), WHERE_WRONG])
	return {"text": "Have you seen %s? Not answering the radio." % o.guard_name, "answers": ans}


func _fill(q: Dictionary, g: Node2D) -> Dictionary:
	return {"text": q.text.format({"piece": g.found_piece}), "answers": q.answers}


func linked(a: Vector2i, b: Vector2i) -> bool:
	return a == b or [a, b] in doors or [b, a] in doors


func unwatched_acc() -> bool:
	return map.visible or room_phase == "talking" or room_of(accomplice.global_position) != active_room


func _physics_process(delta: float) -> void:
	if over:
		return
	elapsed += delta
	if brain:
		brain.now += delta
	_visit_t -= delta
	_calm_t += delta
	if _calm_t > CALM_TIME:
		alert = maxf(alert - ALERT_DECAY * delta, discoveries * ALERT_FLOOR)
	if _visit_t <= 0.0:
		_visit_t = randf_range(VISIT_EVERY.x, VISIT_EVERY.y)
		send_visit()
	match room_phase:
		"knock":
			_knock_t -= delta
			if _knock_t <= 0.0:
				room_phase = "waiting"
				_waiting_t = 0.0
		"waiting":
			_waiting_t += delta
			if _waiting_t > DOOR_GRACE:
				add_suspicion((IGNORE_RATE + (TALK_RATE if guiding else 0.0)) * delta)
	guiding = false
	var door := {"knock": "*knock knock*", "waiting": "A guard is waiting.  [Space] turn around"}
	$HUD/Door.text = door.get(room_phase, "")


# Routine visit: a guard on his round drops by the room, if nobody's there or on the way.
func send_visit() -> void:
	var gs := $Guards.get_children()
	if room_guard or gs.any(func(g): return g.heading_to_room()):
		return
	var free := gs.filter(func(g): return g.state == g.State.PATROL or g.goal >= 0)
	if free:
		# The doorman keeps an eye on the room, so it's nearly always them.
		var posted := free.filter(func(g): return g.role == "doorman")
		(posted if posted and randf() < DOORMAN_VISITS else free).pick_random().go_to_room("visit")


func exit_pos() -> Vector2:
	return (Vector2(exit) + Vector2(0.5, 0.5)) * TILE


func _process(_delta: float) -> void:
	if not over:
		var at_exit := accomplice.global_position.distance_to(exit_pos()) <= EXIT_REACH
		if at_exit and all_stolen():
			var t := int(elapsed)
			var haul := "\n".join(targets.map(func(p): return p.title))
			var record := _record(t)
			won = {"time": t, "new_best": record.begins_with("\nNEW")}
			_end("HEIST COMPLETE!\n%s\n%d:%02d  ·  %s%s" % [haul, t / 60, t % 60, difficulty if difficulty else "Custom", record])
		else:
			$HUD/Msg.text = "Steal everything first" if at_exit and not unwatched_acc() else ""

	danger = false
	if not over and unwatched_acc():
		var acc_room := room_of(accomplice.global_position)
		for g: Node2D in $Guards.get_children():
			if g.visible and linked(room_of(g.global_position), acc_room) \
					and g.global_position.distance_to(accomplice.global_position) < WARN_DIST:
				danger = true
	var blink := danger and Time.get_ticks_msec() % 500 < 300
	# With the map open the warning is the red block. Turned to the guard, you can't see the cameras.
	$HUD/Warn.visible = blink and not map.visible and room_phase != "talking"
	$HUD/Warn.text = "! GUARD NEAR %s" % cam_label(room_of(accomplice.global_position))
	map.blink = blink


func _update_objectives() -> void:
	var lines := PackedStringArray(["OBJECTIVES  [L]"])
	for t in targets:
		lines.append(("[x] " if t.stolen else "[ ] ") + t.title)
	$HUD/Objectives.text = "\n".join(lines)


func room_of(p: Vector2) -> Vector2i:
	return Vector2i((p / Vector2(ROOM * TILE)).floor())


func cam_label(r: Vector2i) -> String:
	var label := "CAM %02d" % cam_number(r)
	return label + " · " + room_names[r] if room_names.has(r) else label


func cam_number(r: Vector2i) -> int:
	return rooms.find(r) + 1


# If a guard is with you, they hear the alert on the radio and you're both caught.
func caught() -> void:
	if on_caught.is_valid():
		on_caught.call()
	elif room_guard:
		_end("BUSTED!\nYour partner was caught while a guard was with you.")
	else:
		_end("EMPTY POCKETS\nYour partner was caught. You slip away with nothing.")


func _end(text: String) -> void:
	if over:
		return
	over = true
	map.hide()
	room_view.hide()
	$HUD/Radio.hide()
	active_room = room_of(accomplice.global_position)  # so you see where your partner got caught
	$HUD/Msg.text = text + "\n[R] restart   [D] difficulty   [Esc] title"


# Best time per difficulty, kept with the settings. Real nights only, so tests and bots never touch the file.
func _record(t: int) -> String:
	var settings := get_node_or_null("/root/Settings")
	if not settings or difficulty == "" or get_tree().current_scene != self:
		return ""
	var old: int = settings.best.get(difficulty, -1)
	if old != -1 and old <= t:
		return "\nBEST %d:%02d" % [old / 60, old % 60]
	settings.best[difficulty] = t
	settings.save()
	return "\nNEW BEST TIME!"


# If you let go of a key in another tab the game never finds out, and the partner kept walking on their own.
func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		for a in InputMap.get_actions():
			Input.action_release(a)
		_pause()  # and nobody gets caught while you're in another tab


# Real game only: tests and the AI lab run main.gd without a night picked or as a child scene.
func _pause() -> void:
	var monitor := get_node_or_null("HUD/Monitor")
	if is_inside_tree() and not over and not get_tree().paused and difficulty != "" \
			and get_tree().current_scene == self and monitor and monitor.has_method("pause_menu"):
		monitor.pause_menu()


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_R:
		get_tree().reload_current_scene()
	elif e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_D and over:
		picked = ""
		get_tree().reload_current_scene()
	elif e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_ESCAPE and over:
		picked = ""
		titled = false
		get_tree().reload_current_scene()
	elif e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_ESCAPE:
		_pause()
		get_viewport().set_input_as_handled()
	elif e.is_action_pressed("turn_around") and room_phase == "waiting" and not over:
		turn_around()
	elif e.is_action_pressed("cctv_map") and not over and room_phase != "talking":
		map.visible = not map.visible
		map.queue_redraw()
		$HUD/Radio.hide()
	elif e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT \
			and not over and room_phase != "talking" and not map.visible:
		pick_radio(guard_at_screen(e.position), e.position)
	elif e.is_action_pressed("objectives"):
		$HUD/Objectives.visible = not $HUD/Objectives.visible


func _read_walls() -> void:
	var walls: TileMapLayer = $Walls
	# Tiles with collision are walls. So are the unpainted ones between rooms.
	for x in grid.x * ROOM.x:
		for y in grid.y * ROOM.y:
			var t := Vector2i(x, y)
			var d := walls.get_cell_tile_data(t)
			if d == null or d.get_collision_polygons_count(0) > 0:
				solid[t] = true
			elif not Vector2i(x / ROOM.x, y / ROOM.y) in rooms:
				rooms.append(Vector2i(x / ROOM.x, y / ROOM.y))
	rooms.sort_custom(func(a, b): return a.y < b.y or (a.y == b.y and a.x < b.x))
	# There's a door wherever two free tiles face each other across the double wall between two blocks.
	for a in rooms:
		for step in [Vector2i.RIGHT, Vector2i.DOWN]:
			var b: Vector2i = a + step
			if not b in rooms:
				continue
			var along := Vector2i(step.y, step.x)
			var first: Vector2i = b * ROOM  # first tile of block b next to the wall
			var gap := []
			for k in (ROOM.y if step == Vector2i.RIGHT else ROOM.x):
				var t: Vector2i = first + along * k
				if not solid.has(t) and not solid.has(t - step):
					gap.append(k)
			if not gap.is_empty():
				doors.append([a, b])
				door_mid[[a, b]] = Vector2(first * TILE) + Vector2(along) * (gap[0] + gap[-1] + 1) * TILE / 2.0


func _build_nav() -> void:
	astar.region = Rect2i(Vector2i.ZERO, grid * ROOM)
	astar.cell_size = Vector2(TILE, TILE)
	astar.offset = Vector2(TILE, TILE) / 2
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES  # never cuts corners
	astar.update()
	for t: Vector2i in solid:
		astar.set_point_solid(t)
	for p: Node2D in $Pieces.get_children():
		astar.set_point_solid(tile_of(p.global_position))


func _draw() -> void:
	if not markers:
		return
	draw_rect(Rect2(Vector2(exit) * TILE, Vector2(TILE, TILE)), Color(0.2, 0.6, 0.25))
	draw_string(ThemeDB.fallback_font, Vector2(exit) * TILE + Vector2(-8, -3), "EXIT", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(0.4, 1, 0.4))
	draw_rect(Rect2(Vector2(entrance) * TILE, Vector2(TILE, TILE)), Color(0.7, 0.6, 0.3))
	draw_string(ThemeDB.fallback_font, Vector2(entrance) * TILE + Vector2(-16, -3), "ENTRANCE", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(0.9, 0.8, 0.4))
	draw_rect(Rect2(Vector2(security_door) * TILE + Vector2(0, 10), Vector2(TILE, 6)), Color(0.3, 0.4, 0.8))
	draw_string(ThemeDB.fallback_font, Vector2(security_door) * TILE + Vector2(-14, 6), "SECURITY", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(0.5, 0.6, 1))
