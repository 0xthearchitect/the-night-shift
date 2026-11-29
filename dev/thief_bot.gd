extends RefCounted
# A bot player. It only knows what a real player knows: it sees the guards on the active camera, the partner
# stands still while it looks at another room, and it has to find the pieces through the cameras.
# The only exceptions: the "oraculo" sees everything, to measure the ceiling, and each level has its own reaction time.

const SPEED := 70.0  # same as accomplice.gd
const STEAL_TIME := 1.75
const WARN_WAIT := 1.5
const REACH := 11  # tiles: flashlight at full alert plus a margin
const ESCAPE_TILES := 16
const RADIO_AFTER := 2.0  # seconds stuck before calling away the guard in the way
const DOOR_PATIENCE := 3.0  # how long it leaves the guard waiting if another one is coming

const LEVELS := {
	# Walks straight and doesn't look. If the guards catch it, they were just in the way.
	"burro": {"plan": false, "eyes": false, "think": 0.0, "margin": 0.0, "predict": 0.0, "ahead": 0, "circle": false, "hides": false, "scout": false, "tour": false, "memory": 0.0, "patient": false, "radio": false, "oracle": false, "camera_time": 3.0, "read_time": 4.0, "answer": 0.3, "door_delay": 8.0},
	# Sees the guard in its room and stops. Doesn't run, doesn't plan, walks into rooms blind.
	"novato": {"plan": false, "eyes": true, "think": 0.5, "margin": 0.0, "predict": 0.0, "ahead": 1, "circle": false, "hides": false, "scout": false, "tour": false, "memory": 0.0, "patient": false, "radio": false, "oracle": false, "camera_time": 2.5, "read_time": 3.5, "answer": 0.5, "door_delay": 4.0},
	# Keeps a margin, gets out of the light and peeks into the next room before going in.
	"cauteloso": {"plan": false, "eyes": true, "think": 0.3, "margin": 16.0, "predict": 1.0, "ahead": 3, "circle": false, "hides": true, "scout": true, "tour": false, "memory": 4.0, "patient": false, "radio": false, "oracle": false, "camera_time": 2.0, "read_time": 3.0, "answer": 0.75, "door_delay": 2.0},
	# Predicts guards, respects whoever is sweeping, picks the best order and only steals with time to spare.
	"profissional": {"plan": true, "eyes": true, "think": 0.25, "margin": 24.0, "predict": 2.0, "ahead": 8, "circle": true, "hides": true, "scout": true, "tour": true, "memory": 8.0, "patient": true, "radio": false, "oracle": false, "camera_time": 1.5, "read_time": 2.5, "answer": 0.9, "door_delay": 0.5},
	# Everything the profissional does, plus the radio to pull guards out of the way.
	"mestre": {"plan": true, "eyes": true, "think": 0.2, "margin": 24.0, "predict": 2.5, "ahead": 10, "circle": true, "hides": true, "scout": true, "tour": true, "memory": 12.0, "patient": true, "radio": true, "oracle": false, "camera_time": 1.2, "read_time": 2.0, "answer": 1.0, "door_delay": 0.2},
	# Cheats: always sees every guard. Tells us whether the guards still leave any way through.
	"oraculo": {"plan": true, "eyes": true, "think": 0.15, "margin": 24.0, "predict": 3.0, "ahead": 6, "circle": true, "hides": true, "scout": false, "tour": true, "memory": 0.0, "patient": true, "radio": true, "oracle": true, "camera_time": 0.0, "read_time": 2.0, "answer": 1.0, "door_delay": 0.0},
}

# Hands for the mini-games (levels/museum_minijogos.tscn): lower means slower and more mistakes (noise).
const HANDS := {"burro": 0.3, "novato": 0.5, "cauteloso": 0.75, "profissional": 0.9, "mestre": 0.95, "oraculo": 1.0}
const CARRY_SPEED := 0.55  # same as piece_minigame.gd
const PICK_UP := 1.0  # seconds to pick up a dropped sculpture

var main: Node2D
var acc: Node2D
var skill: Dictionary
var hands := 0.0
var plain := false  # mini-game pieces get stolen like the others, for comparison
var lies := true  # --lies=0: same thief without sending guards away, to measure what lying is worth
var radio_calls := 0
var doing := "looking for the pieces"  # only so the lab can show it
var known := {}  # guard -> {pos, vel, facing, t}
var _found := {}  # pieces it has already seen on camera
var _rooms_left: Array = []
var _camera_t := 0.0
var _route := PackedVector2Array()
var _goal := Vector2i(-1, -1)
var _order: Array = []
var _think_t := 0.0
var _blocked := false
var _blocked_t := 0.0
var _hide_goal := Vector2i(-1, -1)
var _stealing: Node2D = null
var _steal_t := 0.0
var _need := STEAL_TIME  # how long the current theft takes
var _fail_at: Array = []  # moments (in _steal_t) when the mini-game fails and makes noise
var _mini_left := {}  # piece -> seconds left when it let go; what's done stays done
var _carrying: Node2D = null
var _pickup_t := 0.0
var _code_seen := false
var _console_t := 0.0
var _console_for: Node2D = null
var _door_t := 0.0
var _read_t := 0.0
var _scout_t := 0.0
var _scouted := {}  # room -> when it last saw it
var _now := 0.0
var _last_pos := {}
var _grid: AStarGrid2D = null  # the planner's map: dangerous areas get blocked without touching the guards' A*
var _blocked_tiles: Array[Vector2i] = []
var _reach_cache := {}


func _init(game: Node2D, level: String) -> void:
	main = game
	acc = game.accomplice
	skill = LEVELS[level]
	hands = HANDS[level]
	acc.set_physics_process(false)
	if skill.plan:
		_grid = AStarGrid2D.new()
		_grid.region = main.astar.region
		_grid.cell_size = main.astar.cell_size
		_grid.offset = main.astar.offset
		_grid.diagonal_mode = main.astar.diagonal_mode
		_grid.update()
		for x in main.astar.region.size.x:
			for y in main.astar.region.size.y:
				if main.astar.is_point_solid(Vector2i(x, y)):
					_grid.set_point_solid(Vector2i(x, y))
	_rooms_left = main.rooms.duplicate()
	if skill.oracle:
		for p in main.targets:
			_found[p] = true
		_rooms_left.clear()


func tick(delta: float) -> void:
	if main.over:
		return
	_now += delta
	_look(delta)
	for t: Node2D in main.targets:  # the note with the code is on a camera, seeing it once is enough
		if _kind(t) == "alarm" and main.active_room == main.room_of(t.note_at):
			_code_seen = true
	if main.room_phase == "talking":
		_talk(delta)
		return
	if main.room_phase == "waiting":
		_door_t += delta
		if _door_t >= skill.door_delay and not (skill.plan and _door_t < DOOR_PATIENCE and _someone_close()):
			_door_t = 0.0
			_read_t = 0.0
			main.turn_around()
			return
	else:
		_door_t = 0.0
	if _console_t > 0.0:  # at the console the feed is covered and the partner stays put
		if main.room_phase != "":
			_console_t = 0.0  # someone's coming, close it before they see
			main.console_open = false
			return
		_console_t -= delta
		doing = "at the alarm console"
		if _console_t <= 0.0:
			main.console_open = false
			var alarmed := _console_for
			if randf() < alarmed.BOT_WRONG_CODE * (1.0 - hands):
				main.noise(alarmed.global_position)
			else:
				alarmed.disarm()
		return
	if _pickup_t > 0.0:
		_pickup_t -= delta
		doing = "picking up the sculpture"
		if _pickup_t <= 0.0:
			_carrying.loose = false
		return
	if _stealing:  # keeps going even while looking elsewhere, like the real theft
		if skill.plan and _danger_tiles().has(main.tile_of(acc.global_position)):
			if _kind(_stealing) != "":
				_mini_left[_stealing] = _need - _steal_t
				_leave_spot()
			_stealing = null  # lets go of the key: losing time beats being seen
			return
		_steal_t += delta
		doing = "stealing" if _kind(_stealing) in ["", "alarm", "carry"] else "in a mini-game"
		while not _fail_at.is_empty() and _steal_t >= _fail_at[0]:
			_fail_at.pop_front()
			main.noise(acc.global_position)
		if _steal_t >= _need:
			_finish(_stealing)
		return
	if _dark() and not skill.plan and not skill.oracle:
		doing = "waiting for the light"
		return
	if _scout_t > 0.0:
		_scout_t -= delta
		doing = "peeking into the next room"
		if _scout_t <= 0.0 or main.danger:
			_watch_thief()
		return
	if not _rooms_left.is_empty() and _found.size() + _stolen_count() < main.targets.size():
		_search_cameras(delta)
		return
	_watch_thief()
	_act(delta)


# Turning your back as a guard arrives is what gets partners caught most.
func _someone_close() -> bool:
	for rec: Dictionary in known.values():
		if rec.pos.distance_to(acc.global_position) < 240.0 and main.room_of(rec.pos) == main.room_of(acc.global_position):
			return true
	return false


func _stolen_count() -> int:
	return main.targets.filter(func(t): return t.stolen).size()


func _watch_thief() -> void:
	var r: Vector2i = main.room_of(acc.global_position)
	if main.active_room != r:
		main.active_room = r


# What it sees.
func _look(delta: float) -> void:
	if main.room_phase == "talking":
		_forget()
		return
	var blind := _blind()
	for g: Node2D in main.get_node("Guards").get_children():
		if g.visible and (skill.oracle or (not blind and main.room_of(g.global_position) == main.active_room)):
			var last: Vector2 = _last_pos.get(g, g.global_position)
			known[g] = {"pos": g.global_position, "vel": (g.global_position - last) / maxf(delta, 0.001), "facing": g.facing, "t": _now, "sight": g.sight(), "fov": deg_to_rad(g.fov_deg)}
			_last_pos[g] = g.global_position
		else:
			_last_pos.erase(g)
	for p: Node2D in main.targets:
		if not p.stolen and not blind and main.room_of(p.global_position) == main.active_room:
			_found[p] = true
	if _dark() and skill.plan:  # it knows guards stop in the dark, so what it saw is still right
		for rec: Dictionary in known.values():
			rec.t = _now
			rec.vel = Vector2.ZERO
	_forget()


# Surprises (levels/museum_imprevistos.tscn): no power means no cameras; the broken one only shows in fits.
func _dark() -> bool:
	return "blackout" in main and main.blackout > 0.0


func _blind() -> bool:
	if skill.oracle:
		return false
	return _dark() or ("broken_room" in main and main.active_room == main.broken_room and fmod(_now, 1.0) >= 0.25)


func _forget() -> void:
	for g: Node2D in known.keys():
		if _now - known[g].t > skill.memory + 0.25 or not g.visible:
			known.erase(g)


func _search_cameras(delta: float) -> void:
	_camera_t -= delta
	if _camera_t > 0.0:
		return
	main.active_room = _rooms_left.pop_front()
	_camera_t = skill.camera_time


# What it decides.
func _act(delta: float) -> void:
	var target: Variant = _next_target()
	var at_goal: Vector2i
	if target == null:
		at_goal = main.exit
	else:
		var k := _kind(target)
		if k == "alarm" and target.armed and main.room_phase == "":
			if not _code_seen:  # the code is on a note in another room, go look at it on camera
				main.active_room = main.room_of(target.note_at)
				_scout_t = skill.camera_time
				return
			if not _in_danger(acc.global_position, 3.0) and not (skill.plan and _danger_tiles().has(main.tile_of(acc.global_position))):
				main.console_open = true
				_console_for = target
				_console_t = target.BOT_TYPE * (2.0 - hands)
				return
		if k == "swap" and not target._bag_taken:
			if acc.global_position.distance_to(target.global_position + target.bag) <= main.STEAL_REACH:
				target._bag_taken = true
				return
			at_goal = _walkable(main.tile_of(target.global_position + target.bag))
		else:
			if _can_steal(target):
				_start(target)
				return
			at_goal = _spot_next_to(target)
	_think_t -= delta
	if _think_t <= 0.0:
		_think_t = skill.think
		_think(at_goal)
	if _hide_goal.x >= 0:
		doing = "getting out of the beam"
		_walk(delta)
	elif _blocked:
		doing = "waiting"
		_blocked_t += delta
		_maybe_radio()
	else:
		doing = "on the way" if target == null or at_goal == _goal else doing
		_blocked_t = 0.0
		_walk(delta)


func _think(at_goal: Vector2i) -> void:
	if skill.plan:
		_think_plan(at_goal)
		return
	if not skill.eyes:
		_set_route(at_goal)
		return
	var here: Vector2 = acc.global_position
	if skill.hides and _in_danger(here, skill.predict):
		# Keeps the hiding spot while it works: switching every moment means staying in the same place.
		if _hide_goal.x < 0 or _route.is_empty() or _in_danger(main.tile_center(_hide_goal), skill.predict):
			var spot := _find_hide()
			if spot.x >= 0:
				_hide_goal = spot
				_route = _route_to(spot)
				_goal = Vector2i(-1, -1)
		_blocked = false
		if _hide_goal.x >= 0:
			return
		_blocked = true
		return
	_hide_goal = Vector2i(-1, -1)
	_set_route(at_goal)
	_blocked = false
	for k in mini(skill.ahead, _route.size()):
		if _in_danger(_route[k], skill.predict * (k + 1) / maxf(skill.ahead, 1)):
			_blocked = true
			return
	if skill.scout and not _route.is_empty():
		_maybe_scout()


# The planner: marks where guards will be able to see and goes around it.
func _think_plan(at_goal: Vector2i) -> void:
	var danger := _danger_tiles()
	var here: Vector2i = main.tile_of(acc.global_position)
	if danger.has(here):
		var way_out := _escape(danger)
		_hide_goal = way_out[-1] if not way_out.is_empty() else Vector2i(-1, -1)
		_route = PackedVector2Array()
		for t: Vector2i in way_out:
			_route.append(main.tile_center(t))
		_blocked = way_out.is_empty()
		return
	_hide_goal = Vector2i(-1, -1)
	for t in _blocked_tiles:
		_grid.set_point_solid(t, false)
	_blocked_tiles.clear()
	for t: Vector2i in danger:
		if _grid.is_in_boundsv(t) and not _grid.is_point_solid(t):
			_grid.set_point_solid(t)
			_blocked_tiles.append(t)
	# A guard knocks: 3 s to get the partner under cover before turning around.
	if main.room_phase == "knock" or main.room_phase == "waiting":
		_blocked = true
		_route = PackedVector2Array()
		_go_to_nook(danger)
		return
	var goal_blocked: bool = _grid.is_point_solid(at_goal)
	_route = PackedVector2Array() if goal_blocked else _grid.get_point_path(here, at_goal)
	if _route.is_empty():
		_blocked = true
		_go_to_nook(danger)
		return
	# The first point is the tile it's already on. But on the target tile it has to reach the centre,
	# otherwise it stops at the edge of the piece, out of reach to steal it.
	if _route.size() > 1:
		_route.remove_at(0)
	_blocked = false
	_goal = at_goal
	if skill.scout:
		_maybe_scout()


# Everything the known guards can light in the next few seconds.
# any_side counts everything in view whichever way they face. now is just this instant.
func _danger_tiles(any_side := false, now := false) -> Dictionary:
	var brain: RefCounted = main.brain
	var out := {}
	for g: Node2D in known:
		var rec: Dictionary = known[g]
		var half: float = PI if any_side else rec.fov / 2.0 + skill.margin / 96.0
		var preds: Array = _predict(g, rec)
		for pred: Array in preds.slice(0, 1) if now else preds:
			var i: int = brain.tile_index(pred[0])
			if i < 0:
				continue
			for j: int in _reach(i):
				var to: Vector2 = brain.center[j] - pred[0]
				if to.length() < rec.sight + skill.margin and (pred[2] or to == Vector2.ZERO or absf(pred[1].angle_to(to)) < half):
					out[brain.tiles[j]] = true
	return out


# Like brain.view(), but with the reach of a flashlight at full alert.
func _reach(i: int) -> Array:
	if _reach_cache.has(i):
		return _reach_cache[i]
	var brain: RefCounted = main.brain
	var from: Vector2i = brain.tiles[i]
	var out := []
	for dx in range(-REACH, REACH + 1):
		for dy in range(-REACH, REACH + 1):
			var t: Vector2i = from + Vector2i(dx, dy)
			var j: int = brain.index.get(t, -1)
			if j >= 0 and brain._clear(from, t):
				out.append(j)
	_reach_cache[i] = out
	return out


# [position, facing, can face any way]
func _predict(g: Node2D, rec: Dictionary) -> Array:
	var age: float = minf(_now - rec.t, 2.0)  # after this, the last known position is as good as a guess
	var out := []
	var steps := 1 + int(skill.predict / 0.5)
	if skill.oracle and not g._route.is_empty():  # cheating: knows the guard's path
		var at: Vector2 = g.global_position
		var left: PackedVector2Array = g._route
		var k := 0
		for s in steps:
			var budget: float = g.speed * 0.5
			while budget > 0.0 and k < left.size():
				var to: Vector2 = left[k] - at
				if to.length() <= budget:
					budget -= to.length()
					at = left[k]
					k += 1
				else:
					at += to.normalized() * budget
					budget = 0.0
			out.append([at, (left[mini(k, left.size() - 1)] - at).normalized() if k < left.size() else g.facing, k >= left.size()])
		return out
	var still: bool = rec.vel.length_squared() < 1.0
	for s in steps:
		var at: Vector2 = rec.pos + rec.vel * (age + s * 0.5)
		out.append([at, rec.vel.normalized() if not still else rec.facing, still and skill.circle])
	return out


# The shortest way to a safe spot without crossing the light. Prefers being behind a wall
# over just being behind the guard's back; if there's nothing close, whatever there is.
func _escape(danger: Dictionary) -> Array:
	var way := _search_escape(danger, _danger_tiles(false, true))
	# Already in the light and boxed in by it: running through beats staying.
	return way if not way.is_empty() else _search_escape(danger, {})


func _search_escape(danger: Dictionary, lit: Dictionary) -> Array:
	var start: Vector2i = main.tile_of(acc.global_position)
	var open := _danger_tiles(true)
	var came := {start: start}
	var dist := {start: 0}
	var todo: Array[Vector2i] = [start]
	var behind := Vector2i(-1, -1)
	while todo:
		var t: Vector2i = todo.pop_front()
		if not danger.has(t):
			if not open.has(t):
				return _path_back(t, start, came)
			if behind.x < 0:
				behind = t
		if dist[t] >= ESCAPE_TILES:
			continue
		for step in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			var n: Vector2i = t + step
			if not came.has(n) and not lit.has(n) and _grid.is_in_boundsv(n) and not main.astar.is_point_solid(n):
				came[n] = t
				dist[n] = dist[t] + 1
				todo.append(n)
	return _path_back(behind, start, came) if behind.x >= 0 else []


func _path_back(t: Vector2i, start: Vector2i, came: Dictionary) -> Array:
	var path := []
	while t != start:
		path.push_front(t)
		t = came[t]
	return path


# No safe path: wait in a sheltered corner rather than in the middle of the corridor.
func _go_to_nook(danger: Dictionary) -> void:
	var brain: RefCounted = main.brain
	var from: Vector2i = main.tile_of(acc.global_position)
	var here_i: int = brain.tile_index(acc.global_position)
	var best := Vector2i(-1, -1)
	var best_view: int = brain.view(here_i).size() if here_i >= 0 else 9999
	for dx in range(-8, 9):
		for dy in range(-8, 9):
			var t: Vector2i = from + Vector2i(dx, dy)
			var i: int = brain.index.get(t, -1)
			if i >= 0 and not danger.has(t) and not main.astar.is_point_solid(t):
				var size: int = brain.view(i).size() + absi(dx) + absi(dy)
				if size + 10 < best_view:
					best_view = size
					best = t
	if best.x >= 0:
		var route: PackedVector2Array = _grid.get_point_path(from, best)
		if route.size() > 1:
			route.remove_at(0)
			_route = route
			_blocked = false


func _set_route(at_goal: Vector2i) -> void:
	if at_goal != _goal or _route.is_empty():
		_goal = at_goal
		_route = _route_to(at_goal)


# Drop the first point: it's the tile it's already on, and going back to it on every new path means never moving.
func _route_to(t: Vector2i) -> PackedVector2Array:
	var route: PackedVector2Array = main.path_to(acc.global_position, t)
	if not route.is_empty():
		route.remove_at(0)
	return route


func _walk(delta: float) -> void:
	if _route.is_empty():
		_hide_goal = Vector2i(-1, -1)
		return
	if main.room_phase == "waiting":
		main.guiding = true
	var move := SPEED * delta * (CARRY_SPEED if _carrying else 1.0)
	if _carrying and randf() < _carrying.BOT_FALL * (1.0 - hands) * delta:  # swayed too much, it fell
		_carrying.loose = true
		_carrying._drop = acc.global_position - _carrying.global_position
		main.noise(acc.global_position)
		_pickup_t = PICK_UP
		return
	while move > 0.0 and not _route.is_empty():
		var to: Vector2 = _route[0] - acc.global_position
		if to.length() <= move:
			acc.global_position = _route[0]
			move -= to.length()
			_route.remove_at(0)
		else:
			acc.global_position += to.normalized() * move
			move = 0.0
	_watch_thief()


# About to go through a door: look at the other side first. The partner stands still while it looks.
func _maybe_scout() -> void:
	var here: Vector2i = main.room_of(acc.global_position)
	# Guards see 6 tiles, peeking only at the door is already too late.
	for k in mini(maxi(skill.ahead, 4), _route.size()):
		var r: Vector2i = main.room_of(_route[k])
		if r != here:
			if _now - _scouted.get(r, -INF) > 3.0:
				_scouted[r] = _now
				main.active_room = r
				_scout_t = skill.camera_time
				_blocked = true
			return


func _maybe_radio() -> void:
	if not skill.radio or _blocked_t < RADIO_AFTER or main.radio_busy():
		return
	for g: Node2D in known:
		if main.room_of(g.global_position) == main.active_room and main.can_call(g):
			main.radio_pick = g
			main.call_radio()
			radio_calls += 1
			_blocked_t = 0.0
			return


func _in_danger(p: Vector2, horizon: float) -> bool:
	for rec: Dictionary in known.values():
		var age: float = _now - rec.t
		var reach: float = rec.sight + skill.margin
		var steps := 1 + int(horizon / 0.5)
		for s in steps:
			var at: Vector2 = rec.pos + rec.vel * (age + s * 0.5)
			var to := p - at
			if to.length() >= reach or not _line_clear(at, p):
				continue
			var still: bool = rec.vel.length_squared() < 1.0
			if skill.circle and still:
				return true  # it's sweeping, it can turn around at any moment
			var facing: Vector2 = rec.vel.normalized() if not still else rec.facing
			if absf(facing.angle_to(to)) < rec.fov / 2.0 + skill.margin / 96.0:
				return true
	return false


func _line_clear(a: Vector2, b: Vector2) -> bool:
	return main.brain._clear(main.tile_of(a), main.tile_of(b))


func _find_hide() -> Vector2i:
	var from: Vector2i = main.tile_of(acc.global_position)
	var best := Vector2i(-1, -1)
	var best_d := INF
	for dx in range(-9, 10):
		for dy in range(-9, 10):
			var t: Vector2i = from + Vector2i(dx, dy)
			if main.brain.tile_index(main.tile_center(t)) < 0 or main.astar.is_point_solid(t):
				continue
			var d: float = Vector2(dx, dy).length()
			if d < best_d and not _in_danger(main.tile_center(t), skill.predict):
				best = t
				best_d = d
	return best


func _next_target() -> Variant:
	var left: Array = _found.keys().filter(func(p): return not p.stolen)
	if left.size() > 1:
		left = left.filter(func(p): return _kind(p) != "carry")  # with a sculpture in its arms nothing else gets stolen
	if left.is_empty():
		return null
	if skill.tour:
		if _order.is_empty() or _order[0].stolen or not _order.all(func(p): return left.has(p)) or _order.size() != left.size():
			_order = _best_order(left)
		return _order[0]
	var here: Vector2 = acc.global_position
	left.sort_custom(func(a, b): return here.distance_squared_to(a.global_position) < here.distance_squared_to(b.global_position))
	return left[0]


# Goes past every piece and ends at the exit, shortest way.
func _best_order(left: Array) -> Array:
	var best: Array = left
	var best_len := INF
	for perm in _perms(left):
		var total := 0.0
		var from: Vector2 = acc.global_position
		for p: Node2D in perm:
			total += _path_len(from, _spot_next_to(p))
			from = p.global_position
		total += _path_len(from, main.exit)
		if total < best_len:
			best_len = total
			best = perm
	return best


func _perms(items: Array) -> Array:
	if items.size() <= 1:
		return [items]
	var out := []
	for i in items.size():
		var rest := items.duplicate()
		rest.remove_at(i)
		for p in _perms(rest):
			out.append([items[i]] + p)
	return out


func _path_len(from: Vector2, to: Vector2i) -> float:
	var route: PackedVector2Array = main.astar.get_point_path(_walkable(main.tile_of(from)), to)
	var total := 0.0
	for k in range(1, route.size()):
		total += route[k - 1].distance_to(route[k])
	return total


func _walkable(t: Vector2i) -> Vector2i:
	if not main.astar.is_point_solid(t):
		return t
	for step in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
		if not main.astar.is_point_solid(t + step):
			return t + step
	return t


func _spot_next_to(piece: Node2D) -> Vector2i:
	return _walkable(main.tile_of(piece.global_position))


func _kind(p: Node2D) -> String:
	return "" if plain or not "kind" in p else p.kind


func _start(target: Node2D) -> void:
	_stealing = target
	_steal_t = 0.0
	_need = STEAL_TIME
	_fail_at = []
	var k := _kind(target)
	if k == "":
		return
	var plan: Dictionary = target.bot_try(hands)
	_need = plan.time
	_fail_at = plan.fails
	if _mini_left.has(target):  # picking it up again: only the rest is left, mistakes in the same proportion
		var f: float = _mini_left[target] / _need
		_need = _mini_left[target]
		_fail_at = _fail_at.map(func(x): return x * f)
	if "stand" in target and k in ["canvas", "safe", "glass", "swap"]:
		acc.global_position = target.global_position + target.stand


# The mini-game spot isn't a tile centre: go back to the centre and forget the old route,
# or the straight line to the next point goes into the plinth and there's no path from there.
func _leave_spot() -> void:
	var t: Vector2i = main.tile_of(acc.global_position)
	if not main.astar.is_point_solid(t):
		acc.global_position = main.tile_center(t)
	_route = PackedVector2Array()
	_goal = Vector2i(-1, -1)


func _finish(p: Node2D) -> void:
	var k := _kind(p)
	_mini_left.erase(p)
	if k != "":
		_leave_spot()
	if k == "carry":  # now it's carried in its arms to the exit
		_carrying = p
		p.stolen = true
		p.loose = false
	else:
		if k == "swap":
			p.discovered = true  # the sandbag is where the egg was
		main.steal(p)
	_found.erase(p)
	_stealing = null
	_order.clear()
	_goal = Vector2i(-1, -1)


func _can_steal(target: Node2D) -> bool:
	if _kind(target) != "":
		if main.piece_near(acc.global_position) != target or _kind(target) == "alarm" and target.armed:
			return false
	elif acc.global_position.distance_to(target.global_position) > main.STEAL_REACH:
		return false
	if skill.plan:
		return not _danger_tiles().has(main.tile_of(acc.global_position))
	return not (skill.patient and _in_danger(acc.global_position, STEAL_TIME))


# The security room.
func _talk(delta: float) -> void:
	doing = "talking to the guard"
	_read_t += delta
	if _read_t < skill.read_time:
		return
	_read_t = 0.0
	var view: Control = main.room_view
	var buttons: Array = view.answers.get_children().filter(func(b): return not b.is_queued_for_deletion())
	if buttons.is_empty():
		return
	if view._k >= view._lines.size():
		buttons[0].pressed.emit()
		return
	var line: Dictionary = view._lines[view._k]
	var pick: String = _answer_for(line)
	for b: Button in buttons:
		if b.text == pick:
			b.pressed.emit()
			return


func _answer_for(line: Dictionary) -> String:
	var answers: Array = line.answers
	if skill.plan and lies:
		var lie := _lie_for(answers)
		if lie != "":
			return lie
	# "Where's X?": only right if it really saw them. No cheating with the real position.
	for g: Node2D in known:
		if g.guard_name in line.text and line.text.begins_with("Have you seen"):
			return "On %s." % main.cam_label(main.room_of(known[g].pos))
	if line.text.begins_with("Have you seen") or randf() >= skill.answer:
		return answers.pick_random()[0]
	var best: Array = answers[0]
	for a: Array in answers:
		if a[1] < best[1]:
			best = a
	return best[0]


# Lies (levels/museum_mentiras.tscn): an answer that sends the guard to a room is an order.
# Send them away from the partner, but never after a second shadow while another guard is still chasing the first.
func _lie_for(answers: Array) -> String:
	var orders := answers.filter(func(a): return a.size() > 2 and a[2] is Dictionary)
	if orders.is_empty():
		return ""
	var hops: Dictionary = main.room_hops(main.room_of(acc.global_position))
	var far := func(a): return hops.get(a[2].room, 0)
	if orders[0][2].what == "shadow":
		if main._sent.values().any(func(o): return o.what == "shadow"):
			return ""
		return orders[0][0]
	# "Where's X?": the truth if it knows and that sends them far away; otherwise the furthest room.
	for g: Node2D in known:
		if g.guard_name == orders[0][2].name:
			var truth := "On %s." % main.cam_label(main.room_of(known[g].pos))
			var right := orders.filter(func(a): return a[0] == truth)
			if right and far.call(right[0]) >= 2:
				return truth
	orders.sort_custom(func(a, b): return far.call(a) > far.call(b))
	return orders[0][0]
