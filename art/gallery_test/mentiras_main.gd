extends "res://art/gallery_test/imprevistos_main.gd"
# Test copy of the lies idea (ideia.md, section 15): your lies change the museum.
# An answer that points somewhere is an order: the guard goes there when they leave the security room.
# If there was nothing there, they remember and ask you about it on the next visit. Two "shadows" at once in
# different places and the guards compare stories on the radio.

const WHERE_LIE := 4.0  # a wrong "where's X?" costs little now, you pay when they get there and X isn't there
const CONTRADICTION := 10.0
# New lines. {cam} is the room furthest from your partner, which is where you want the guard to go.
const SEND_LINES := [
	{"reason": "visit", "text": "Anything I should look at on my round?", "answers": [
		["Something moved on {cam}. Take a look.", -2, "send"], ["All clear. Carry on.", -3], ["Look at? Me? Nothing. Why?", 10]]},
	{"reason": "discovery", "text": "{piece} is gone. Did the cameras catch anything?", "answers": [
		["I saw a shadow on {cam}. Check there!", -2, "send"], ["Nothing. Not a thing.", 8], ["Which cameras?", 14]]},
	{"reason": "small_talk", "text": "Anything worth a second look tonight?", "answers": [
		["Check {cam}. Something's off there.", -1, "send"], ["Nope. Dead quiet.", -3], ["Define 'worth'.", 9]]},
]
# When the order came to nothing, it's the first thing they say next visit. No answer is free.
const DOUBT := {
	"shadow": {"text": "Nothing on {cam}. What did you actually see?", "answers": [
		["Must've been a reflection. Sorry.", 6], ["It moved, I swear!", 12], ["Did you even look properly?", 15]]},
	"colleague": {"text": "{name} wasn't on {cam}. Why did you say that?", "answers": [
		["Must've moved on before you got there.", 5], ["That's what the camera showed!", 10], ["Are you checking up on me?", 15]]},
}

var _far := Vector2i.ZERO  # where the {cam} lines point, this conversation
var _orders := {}  # guard in the room -> the order they take with them
var _sent := {}  # guard on the way -> order
var _doubts := {}  # guard -> order that came to nothing
var lies_told := 0  # for the tournament
var contradictions := 0


# If something was left unexplained, that's how they start.
func conversation(g: Node2D) -> Array:
	var here := room_of(accomplice.global_position)
	var hops := room_hops(here)
	_far = rooms.reduce(func(a, r): return r if hops.get(r, 0) > hops.get(a, 0) else a, here)
	var lines := super(g)
	if _doubts.has(g):
		var o: Dictionary = _doubts[g]
		_doubts.erase(g)
		var q: Dictionary = DOUBT[o.what]
		lines.push_front({"text": q.text.format({"cam": cam_label(o.room), "name": o.get("name", "")}), "answers": q.answers})
	return lines


func _lines(why: String, g: Node2D) -> Array:
	return super(why, g) + SEND_LINES.filter(func(q): return q.reason == why)


func _fill(q: Dictionary, g: Node2D) -> Dictionary:
	var out := super(q, g)
	out.answers = q.answers.map(func(a):
		if a.size() < 3:
			return a
		var order := {"room": _far, "lie": room_of(accomplice.global_position) != _far, "what": "shadow"}
		return [a[0].format({"cam": cam_label(_far)}), a[1], order])
	return out


# "Where's X?": whatever room you say is where they go looking for their colleague.
func where_is(o: Node2D) -> Dictionary:
	var q := super(o)
	var right := room_of(o.global_position)
	q.answers = q.answers.map(func(a):
		var r: Vector2i = rooms.filter(func(x): return a[0] == "On %s." % cam_label(x))[0]
		return [a[0], a[1] if r == right else WHERE_LIE, {"room": r, "lie": r != right, "what": "colleague", "name": o.guard_name}])
	return q


func answered(order: Dictionary) -> void:
	if not room_guard:
		return
	if order.what == "shadow":
		for g: Node2D in _sent:  # another guard is still chasing a different shadow
			if _sent[g].what == "shadow" and _sent[g].room != order.room:
				add_suspicion(CONTRADICTION)
				contradictions += 1
				news("%s and %s compared notes on the radio: two different shadows?" % [g.guard_name, room_guard.guard_name])
				break
	_orders[room_guard] = order
	if order.lie:
		lies_told += 1


func guard_leaves() -> void:
	var g := room_guard
	super()
	if not _orders.has(g):
		return
	var order: Dictionary = _orders[g]
	_orders.erase(g)
	var route := path_to(g.global_position, _spot(order.room))
	if route.is_empty():
		return
	g.goal = -1  # guard_brain can't take the trip away, it was an order
	g._travel(route)
	_sent[g] = order


# The free floor tile closest to the middle of the room.
func _spot(r: Vector2i) -> Vector2i:
	var mid := r * ROOM + ROOM / 2
	var best := mid
	var best_d := INF
	for x in ROOM.x:
		for y in ROOM.y:
			var t := r * ROOM + Vector2i(x, y)
			if not solid.has(t) and not astar.is_point_solid(t) and Vector2(t - mid).length() < best_d:
				best = t
				best_d = Vector2(t - mid).length()
	return best


func _physics_process(delta: float) -> void:
	super(delta)
	for g: Node2D in _sent.keys():
		if g.reason != "" or g.state == g.State.IN_ROOM:
			_sent.erase(g)  # they were called for something else, the order is forgotten
		elif g.state == g.State.PATROL:
			var order: Dictionary = _sent[g]
			_sent.erase(g)
			if order.lie and room_of(g.global_position) == order.room:
				_doubts[g] = order
				news("%s found nothing on %s." % [g.guard_name, cam_label(order.room)])
