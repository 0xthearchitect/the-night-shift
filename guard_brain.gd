extends RefCounted
# The guards' shared memory: when each tile was last seen and where it's worth looking next.
# It only knows what the flashlights have lit. It never knows where your partner is.

enum { FLOOR, DOOR, PIECE }
const REVISIT_KEY := ["revisit_floor", "revisit_door", "revisit_piece"]
const CANDIDATE_STEP := 3  # one candidate every 3 tiles is much faster and barely changes the result
const TUNING_FILE := "res://guard_tuning.json"
const ROLE_NAMES := ["balanced", "runner", "inspector", "doorman"]

# Tuned in dev/guard_lab.tscn, which saves to guard_tuning.json.
var tune := {
	"revisit_piece": 90.0,  # seconds until a piece needs checking again
	"revisit_door": 150.0,
	"revisit_floor": 240.0,
	"stale_at": 0.2,  # below this (as a fraction of the time above) it's not worth stopping or a detour
	"urgency": 5.0,  # the higher it is, the more one very overdue tile outweighs lots of half-seen ones
	"walk_cost": 1.0,
	"stop_cost": 2.0,  # every stop costs this much, even right next door
	"speed": 40.0,
	"view_range": 96.0,
	"fov_deg": 70.0,
	"pause": 0.4,
	"turn_speed": 150.0,  # degrees per second
	"notice": 0.0,  # seconds in the light before you're caught
	"alarm": 1.0,  # how much a discovered theft makes the other pieces and the exit urgent
	"post_time": 75.0,  # how long the doorman stays at each post
	"roster": {},  # each guard's role as picked in the lab, overrides the scene
	# floor through post multiply the urgency of that kind of tile. The rest multiply the general values above.
	"roles": {
		"balanced": {"floor": 1.0, "door": 1.0, "piece": 1.0, "value": 1.0, "post": 1.0, "stale": 1.0, "walk": 1.0, "stop": 1.0, "speed": 1.0, "turn": 1.0, "wait": 1.0, "fov": 1.0},
		# Goes room to room in straight lines. Sees little to the sides and never stops to sweep.
		"runner": {"floor": 1.0, "door": 1.0, "piece": 1.0, "value": 1.0, "post": 1.0, "stale": 1.0, "walk": 1.0, "stop": 1.0, "speed": 1.35, "turn": 1.0, "wait": 0.0, "fov": 0.8},
		# Slow and thorough, always around the listed pieces.
		"inspector": {"floor": 0.6, "door": 0.5, "piece": 1.0, "value": 6.0, "post": 0.6, "stale": 0.5, "walk": 2.5, "stop": 0.5, "speed": 0.8, "turn": 0.7, "wait": 1.5, "fov": 1.15},
		# Parked at the entrance, the exit and the security room door.
		"doorman": {"floor": 0.0, "door": 0.0, "piece": 0.0, "value": 0.0, "post": 6.0, "stale": 1.0, "walk": 0.5, "stop": 1.0, "speed": 0.9, "turn": 0.5, "wait": 4.0, "fov": 1.0},
	},
}

var main: Node2D
var now := 0.0
var tiles: Array[Vector2i] = []  # where your partner can walk, plus the display cases
var index := {}
var center := PackedVector2Array()
var kind := PackedByteArray()
var seen_at := PackedFloat64Array()
var revisit := PackedFloat64Array()
var vantages := PackedInt32Array()  # the fewest spots from which everything can be seen
var hubs := {}  # the most central tile of each room, where the runner goes through
var hops := {}  # how many doors from each room to every other
var valuable := {}  # tiles that can see the listed pieces
var posts := {}  # tiles that can see the entrance, the exit and the security room door
var post_rooms: Array[Vector2i] = []
var _mult := {}
var routes := {}  # tiles on the way between the entrance, the pieces and the exit
var _views := {}
var _view_range := 0.0
var _wall := PackedByteArray()
var _size := Vector2i.ZERO


func _init(game: Node2D) -> void:
	main = game
	if FileAccess.file_exists(TUNING_FILE):
		_load_tuning(JSON.parse_string(FileAccess.get_file_as_string(TUNING_FILE)))
	_read_map()
	_read_rooms()
	_read_hops()
	apply_tune()
	_shuffle_memory()


# One by one, so an old file doesn't wipe values added since.
func _load_tuning(saved: Dictionary) -> void:
	var saved_roles: Dictionary = saved.get("roles", {})
	saved.erase("roles")
	tune.merge(saved, true)
	for name: String in saved_roles:
		tune.roles[name].merge(saved_roles[name], true)


func _read_map() -> void:
	_size = main.grid * main.ROOM
	_wall.resize(_size.x * _size.y)
	for t: Vector2i in main.solid:
		_wall[t.x + t.y * _size.x] = 1
	var pieces := {}
	for p: Node2D in main.get_node("Pieces").get_children():
		pieces[main.tile_of(p.global_position)] = true
	var todo: Array[Vector2i] = [main.tile_of(main.accomplice.global_position)]
	var done := {todo[0]: true}
	while todo:
		var t: Vector2i = todo.pop_back()
		var on_border: bool = t.x % main.ROOM.x in [0, main.ROOM.x - 1] or t.y % main.ROOM.y in [0, main.ROOM.y - 1]
		_add(t, DOOR if on_border else FLOOR)
		for step in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			var n: Vector2i = t + step
			if not done.has(n) and not main.solid.has(n) and not pieces.has(n):
				done[n] = true
				todo.append(n)
	for t: Vector2i in pieces:
		_add(t, PIECE)


func _read_rooms() -> void:
	var best := {}
	for i in tiles.size():
		if kind[i] != PIECE:
			var r: Vector2i = main.room_of(center[i])
			var d := center[i].distance_squared_to((Vector2(r) + Vector2(0.5, 0.5)) * Vector2(main.ROOM * main.TILE))
			if d < best.get(r, INF):
				best[r] = d
				hubs[r] = i


func _read_hops() -> void:
	for start: Vector2i in main.rooms:
		hops[start] = main.room_hops(start)


func _add(t: Vector2i, k: int) -> void:
	index[t] = tiles.size()
	tiles.append(t)
	center.append(main.tile_center(t))
	kind.append(k)
	seen_at.append(0.0)
	revisit.append(0.0)


# Each room starts with its memory at a different age, or every night would play the same.
# The partner's room counts as just seen, so the player has time to get going.
func _shuffle_memory() -> void:
	var start: Vector2i = main.room_of(main.accomplice.global_position)
	var room_age := {}
	for i in tiles.size():
		var r: Vector2i = main.room_of(center[i])
		if not room_age.has(r):
			room_age[r] = randf()
		seen_at[i] = 0.0 if r == start else -room_age[r] * revisit[i]


func apply_tune() -> void:
	for i in tiles.size():
		revisit[i] = tune[REVISIT_KEY[kind[i]]]
	for g: Node2D in main.get_node("Guards").get_children() + main.get_node("Reserve").get_children():
		g.role = tune.roster.get(g.guard_name, g.role)
		var r: Dictionary = tune.roles[g.role]
		g.view_range = tune.view_range
		g.speed = tune.speed * r.speed
		g.fov_deg = tune.fov_deg * r.fov
		g.pause = tune.pause * r.wait
		g.turn_speed = tune.turn_speed * r.turn
	if _view_range != tune.view_range:
		_view_range = tune.view_range
		_views.clear()
		_build_vantages()
	_read_special_tiles()
	for name: String in tune.roles:
		var r: Dictionary = tune.roles[name]
		var by_kind: Array = [r.floor, r.door, r.piece]
		var m := PackedFloat32Array()
		m.resize(tiles.size())
		for i in tiles.size():
			m[i] = maxf(by_kind[kind[i]], maxf(r.value if valuable.has(i) else 0.0, r.post if posts.has(i) else 0.0))
		_mult[name] = m


func _read_special_tiles() -> void:
	_read_routes()
	valuable.clear()
	posts.clear()
	post_rooms.clear()
	for p: Node2D in main.targets:
		for j in view(tile_index(p.global_position)):
			valuable[j] = true
	for t: Vector2i in [main.entrance, main.exit, main.security_door]:
		if index.has(t):
			for j in view(index[t]):
				posts[j] = true
			if not main.room_of(center[index[t]]) in post_rooms:
				post_rooms.append(main.room_of(center[index[t]]))


# The corridors a thief really has to use: between the entrance, the pieces and the exit.
# Not cheating. Any guard knows where the pieces are and where the way out is.
func _read_routes() -> void:
	routes.clear()
	var stops: Array[Vector2i] = [main.entrance, main.exit]
	for p: Node2D in main.targets:
		var t: Vector2i = main.tile_of(p.global_position)
		if not main.astar.is_point_solid(t):
			stops.append(t)
		else:
			for step in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
				if not main.astar.is_point_solid(t + step):
					stops.append(t + step)
					break
	for a in stops.size():
		for b in range(a + 1, stops.size()):
			for point: Vector2 in main.astar.get_point_path(stops[a], stops[b]):
				var i := tile_index(point)
				if i >= 0:
					routes[i] = true


# Every tile on a line between two centres, without skipping any.
func _clear(a: Vector2i, b: Vector2i) -> bool:
	var nx := absi(b.x - a.x)
	var ny := absi(b.y - a.y)
	var sx := signi(b.x - a.x)
	var sy := signi(b.y - a.y)
	var w := _size.x
	var at := a.x + a.y * w
	var ix := 0
	var iy := 0
	while ix < nx or iy < ny:
		var side := (1 + 2 * ix) * ny - (1 + 2 * iy) * nx
		if side == 0:  # goes right through the corner, and if either wall is there the light doesn't get through
			if _wall[at + sx] or _wall[at + sy * w]:
				return false
			at += sx + sy * w
			ix += 1
			iy += 1
		elif side < 0:
			at += sx
			ix += 1
		else:
			at += sy * w
			iy += 1
		if _wall[at]:
			return false
	return true


# Everything the flashlight can reach from this tile, whichever way it faces.
func view(i: int) -> PackedInt32Array:
	if _views.has(i):
		return _views[i]
	var out := PackedInt32Array()
	var a := tiles[i]
	var r: float = _view_range / main.TILE
	var reach := floori(r)
	for dx in range(-reach, reach + 1):
		for dy in range(-reach, reach + 1):
			if dx * dx + dy * dy < r * r:
				var j: int = index.get(a + Vector2i(dx, dy), -1)
				if j >= 0 and _clear(a, tiles[j]):
					out.append(j)
	_views[i] = out
	return out


# Always take the spot that sees the most of what's left. That's why nobody walks into a corner you can see from the door.
func _build_vantages() -> void:
	vantages = PackedInt32Array()
	var candidates := PackedInt32Array()
	var gain := PackedInt32Array()
	gain.resize(tiles.size())
	var watchers := {}
	for i in tiles.size():
		var t := tiles[i]
		if kind[i] != PIECE and t.x % CANDIDATE_STEP == 0 and t.y % CANDIDATE_STEP == 0:
			candidates.append(i)
			gain[i] = view(i).size()
			for j in view(i):
				if not watchers.has(j):
					watchers[j] = PackedInt32Array()
				watchers[j].append(i)
	var covered := {}
	while true:
		var best := -1
		for c in candidates:
			if gain[c] > 0 and (best < 0 or gain[c] > gain[best]):
				best = c
		if best < 0:
			break
		vantages.append(best)
		for j in view(best):
			if not covered.has(j):
				covered[j] = true
				for c in watchers[j]:
					gain[c] -= 1
	# For nooks no candidate can see, the spot is the tile itself.
	for i in tiles.size():
		if not covered.has(i) and kind[i] != PIECE:
			vantages.append(i)
			for j in view(i):
				covered[j] = true


func tile_index(p: Vector2) -> int:
	return index.get(main.tile_of(p), -1)


# A piece is gone. The other pieces and the way to the exit jump ahead of everything.
func on_discovery() -> void:
	if tune.alarm <= 0.0:
		return
	for i: int in valuable.keys() + routes.keys():
		seen_at[i] = minf(seen_at[i], now - revisit[i] * tune.alarm)
	var way_out := post_rooms.find(main.room_of(main.tile_center(main.exit)))
	for g: Node2D in main.get_node("Guards").get_children():
		if g.role == "doorman" and way_out >= 0:
			g.post = way_out
			g.post_since = now
			g.goal = -1
			g._route.clear()


func staleness(i: int) -> float:
	return (now - seen_at[i]) / revisit[i]


# Marks what the light hit and returns how many of those tiles really needed seeing.
func see(p: Vector2, dir: Vector2, half_angle: float) -> int:
	var i := tile_index(p)
	if i < 0:
		return 0
	var cos_half := cos(half_angle)
	var useful := 0
	for j in view(i):
		var to := center[j] - p
		if dir.dot(to) >= cos_half * to.length():
			if staleness(j) >= tune.stale_at:
				useful += 1
			seen_at[j] = now
	return useful


# Where to turn the flashlight: the unseen tile closest to the light. ZERO means nothing left to see from here.
func stale_dir(g: Node2D) -> Vector2:
	var p: Vector2 = g.global_position
	var i := tile_index(p)
	if i < 0 or g.role == "runner":
		return Vector2.ZERO
	var m: PackedFloat32Array = _mult[g.role]
	var limit: float = tune.stale_at * tune.roles[g.role].stale
	var best := Vector2.ZERO
	var best_angle := INF
	for j in view(i):
		if j != i and staleness(j) * m[j] >= limit:  # the tile itself has no direction
			var to := center[j] - p
			var angle := absf(g.facing.angle_to(to))
			if angle < best_angle:
				best_angle = angle
				best = to.normalized()
	return best


# Grows faster than time, so one long-forgotten corner ends up worth more than a half-seen room.
func worth(v: int, g: Node2D, taken := {}) -> float:
	var total := 0.0
	var m: PackedFloat32Array = _mult[g.role]
	var limit: float = tune.stale_at * tune.roles[g.role].stale
	var urgency: float = tune.urgency
	for j in view(v):
		var s := staleness(j) * m[j]
		if s >= limit and not taken.has(j):
			total += pow(s, urgency)
	return total


# The spot with the most to see per second spent, or -1 if none is worth it.
func pick(g: Node2D) -> int:
	if g.role == "runner":
		return _pick_hub(g)
	if g.role == "doorman":
		_next_post(g)
	var taken := {}
	for o: Node2D in main.get_node("Guards").get_children():
		if o != g and o.goal >= 0 and o.role != "runner":  # the runner walks past without sweeping, so it doesn't count
			for j in view(o.goal):
				taken[j] = true
	# The inspector follows the listed pieces wherever they are, so they're not tied to a territory.
	var scored := _candidates(g, taken, {} if g.role == "inspector" else territory(g))
	if scored.is_empty():
		scored = _candidates(g, taken, {})  # nothing to do in their own territory, so go help where there's work
	if scored.is_empty():
		return -1
	scored.sort_custom(func(a, b): return a[0] > b[0])
	# Straight lines lie when there are walls in the way, so the best ones get checked against the real path.
	var best := -1
	var best_score := -1.0
	for c in scored.slice(0, 6):
		var length := _route_length(g, c[1])
		var score := _score(c[2], length, g)
		if length >= 0.0 and score > best_score:
			best_score = score
			best = c[1]
	return best


func _candidates(g: Node2D, taken: Dictionary, region: Dictionary) -> Array:
	var scored := []
	for v in vantages:
		var room: Vector2i = main.room_of(center[v])
		if claimed(room, g) or (g.role == "doorman" and room != post_rooms[g.post]):
			continue
		if not region.is_empty() and not region.has(room):
			continue
		var gain := worth(v, g, taken)
		if gain > 0.0:
			scored.append([_score(gain, g.global_position.distance_to(center[v]), g), v, gain])
	return scored


# This guard's rooms are the ones no other guard is closer to, counting where everyone is already headed.
# That's what spreads them out: a forgotten room calls the nearest guard, not all of them.
func territory(g: Node2D) -> Dictionary:
	var mine: Dictionary = hops[main.room_of(g.global_position)]
	var others := []
	for o: Node2D in main.get_node("Guards").get_children():
		if o != g and o.state != o.State.IN_ROOM:
			others.append(hops[main.room_of(center[o.goal]) if o.goal >= 0 else main.room_of(o.global_position)])
	var out := {}
	for r: Vector2i in main.rooms:
		var d: int = mine.get(r, 99)
		if others.all(func(h): return h.get(r, 99) >= d):
			out[r] = true
	return out


func _next_post(g: Node2D) -> void:
	if now - g.post_since >= tune.post_time:
		g.post = (g.post + 1) % post_rooms.size()
		g.post_since = now


# The runner ignores corners. They go to the room whose centre has gone longest without anyone.
func _pick_hub(g: Node2D) -> int:
	var best := _best_hub(g, territory(g))
	return best if best >= 0 else _best_hub(g, {})


func _best_hub(g: Node2D, region: Dictionary) -> int:
	var best := -1
	var best_score := -1.0
	for r: Vector2i in hubs:
		var hub: int = hubs[r]
		if claimed(r, g) or (not region.is_empty() and not region.has(r)) or main.get_node("Guards").get_children().any(func(o): return o != g and o.goal == hub):
			continue
		var length := _route_length(g, hub)
		var score := _score(now - seen_at[hub], length, g)
		if length > 0.0 and score > best_score:
			best_score = score
			best = hub
	return best


# If a guard is already on the way to search a room, a second one would only repeat the work.
# Guards who don't search (runner and doorman) don't claim the room, and the doorman goes in anyway since that's their post.
func claimed(room: Vector2i, g: Node2D) -> bool:
	if g.role == "doorman":
		return false
	for o: Node2D in main.get_node("Guards").get_children():
		if o != g and o.goal >= 0 and o.role in ["balanced", "inspector"] and main.room_of(center[o.goal]) == room:
			return true
	return false


# Still worth going to the spot they picked?
func pointless(g: Node2D) -> bool:
	if claimed(main.room_of(center[g.goal]), g):
		return true
	return g.role != "runner" and worth(g.goal, g) <= 0.0


func _route_length(g: Node2D, v: int) -> float:
	var route: PackedVector2Array = main.path_to(g.global_position, tiles[v])
	if route.is_empty():
		return -1.0
	var length := 0.0
	for k in range(1, route.size()):
		length += route[k - 1].distance_to(route[k])
	return length


func _score(gain: float, distance: float, g: Node2D) -> float:
	var r: Dictionary = tune.roles[g.role]
	return gain / (tune.stop_cost * r.stop + tune.walk_cost * r.walk * distance / g.speed)
