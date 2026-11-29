extends Node2D
# A guard. Walks a round (fixed points, or spots picked by guard_brain.gd) and goes to the security room and back when needed.
# What the flashlight lights up is exactly what the guard sees.

const HURRY := 1.6  # running to the room after noticing a piece is gone
const RAYS := 16
const TURN_STIFF := 9.0  # the flashlight speeds up and slows down like a spring, it never snaps

enum State { PATROL, TRAVEL, IN_ROOM }

const ROLE_COLOR := {"balanced": Color(0.25, 0.4, 0.9), "runner": Color(0.94, 0.8, 0.18), "inspector": Color(0.7, 0.35, 0.9), "doorman": Color(0.15, 0.7, 0.6)}

@export var guard_name := "Guard"
@export_enum("balanced", "runner", "inspector", "doorman") var role := "balanced"  # changes how the round is picked
@export var patrol: PackedVector2Array  # in tiles
@export var speed := 40.0
@export var pause := 1.0
@export var view_range := 96.0
@export var fov_deg := 70.0
@export var turn_speed := 150.0  # degrees per second

var goal := -1  # the spot they're heading to, picked by guard_brain.gd
var post := 0  # which post the doorman is at
var post_since := 0.0
var noticing := 0.0  # seconds with the partner in the light; drops when they lose them
var _suspect := Vector2.ZERO
var fresh := 0  # tiles that needed seeing and just got lit

var facing := Vector2.DOWN  # this is what they see
var _aim := Vector2.DOWN
var _spin := 0.0
var _walked := false
var state := State.PATROL
var reason := ""  # "visit", "radio" or "discovery"; empty on the way back to the round
var found_piece := ""  # so they can bring it up in the conversation
var _i := 0
var _wait := 0.0
var _route := PackedVector2Array()
var _cone := PackedVector2Array()


func _ready() -> void:
	global_position = _point(0)
	_aim = facing


func _point(i: int) -> Vector2:
	return (patrol[i] + Vector2(0.5, 0.5)) * owner.TILE


func heading_to_room() -> bool:
	return state == State.TRAVEL and reason != ""


# Reserve guards come in through the main entrance and start their round.
func arrive_as_reinforcement() -> void:
	global_position = owner.tile_center(owner.entrance)
	_i = 0
	return_to_patrol()


func go_to_room(why: String) -> void:
	var route: PackedVector2Array = owner.path_to(global_position, owner.security_door)
	if route.is_empty():
		push_error("%s: no path to the security room" % name)
		return
	reason = why
	goal = -1
	_travel(route)


func return_to_patrol() -> void:
	reason = ""
	show()
	_travel(PackedVector2Array() if owner.smart_guards else owner.path_to(global_position, Vector2i(patrol[_i])))


func enter_room() -> void:
	state = State.IN_ROOM
	hide()


func leave_room() -> void:
	global_position = owner.tile_center(owner.security_door)
	facing = Vector2.UP
	_aim = facing
	_spin = 0.0
	return_to_patrol()


func _travel(route: PackedVector2Array) -> void:
	state = State.TRAVEL
	_route = route
	_wait = 0.0


func _physics_process(delta: float) -> void:
	if owner.over or state == State.IN_ROOM:
		return
	_walked = false
	if noticing > 0.0:  # saw something: stop and point the light there until sure
		_aim = global_position.direction_to(_suspect)
		_swing(delta, 2.0)
		if visible:
			_look()
		return
	if _wait > 0.0:
		_wait -= delta
	elif state == State.PATROL:
		if owner.smart_guards:
			_watch(delta)
		elif _step(_point(_i), delta):
			_i = (_i + 1) % patrol.size()
			_aim = global_position.direction_to(_point(_i))
			_wait = pause / (1.0 + owner.alert * owner.ALERT_PAUSE)
	else:
		if not _route.is_empty() and _step(_route[0], delta):
			_route.remove_at(0)
			if goal >= 0 and owner.brain.pointless(self):
				_route.clear()  # someone else is already going, or they've seen it
		if _route.is_empty():
			if reason != "":
				owner.guard_at_door(self)
			else:
				state = State.PATROL
	_swing(delta, 2.0 if _walked else 1.0)
	if visible:
		_look()


# Sweep what's still unseen from here, then pick the next spot.
func _watch(delta: float) -> void:
	var look: Vector2 = owner.brain.stale_dir(self)
	if look != Vector2.ZERO:
		_aim = look
		return
	goal = owner.brain.pick(self)
	if goal >= 0:
		_travel(owner.path_to(global_position, owner.brain.tiles[goal]))
	_wait = pause / (1.0 + owner.alert * owner.ALERT_PAUSE)


# true once at `target`
func _step(target: Vector2, delta: float) -> bool:
	var sp: float = speed * (1.0 + owner.alert * owner.ALERT_SPEED)
	if reason == "discovery":
		sp *= HURRY
	var to := target - global_position
	if to.length() <= sp * delta:
		global_position = target
		return true
	_aim = to.normalized()
	_walked = true
	global_position += _aim * sp * delta
	return false


# The flashlight is a spring with no bounce, capped by turn_speed
# (twice that while walking or suspicious).
func _swing(delta: float, fast: float) -> void:
	var w := TURN_STIFF * fast
	var top := deg_to_rad(turn_speed) * fast
	_spin = clampf(_spin + (facing.angle_to(_aim) * w * w - 2.0 * w * _spin) * delta, -top, top)
	facing = facing.rotated(_spin * delta)


func sight() -> float:
	return view_range * (1.0 + owner.alert * owner.ALERT_SIGHT)


# In the flashlight's light with no wall in between?
func sees(p: Vector2, space: PhysicsDirectSpaceState2D) -> bool:
	var d := p - global_position
	return d.length() < sight() and absf(facing.angle_to(d)) < deg_to_rad(fov_deg) / 2.0 \
			and _ray(space, p) == p


func _look() -> void:
	var space := get_world_2d().direct_space_state
	var half := deg_to_rad(fov_deg) / 2.0
	_cone = PackedVector2Array([Vector2.ZERO])
	for k in RAYS + 1:
		var end := global_position + facing.rotated(lerpf(-half, half, float(k) / RAYS)) * sight()
		_cone.append(_ray(space, end) - global_position)
	queue_redraw()
	if owner.brain:
		fresh = owner.brain.see(global_position, facing, half)

	# A moment in the light still lets you get away. tune.notice = 0 catches instantly.
	var dt := get_physics_process_delta_time()
	if sees(owner.accomplice.global_position, space):
		noticing += dt
		_suspect = owner.accomplice.global_position
		if noticing >= (owner.brain.tune.notice if owner.brain else 0.0):
			owner.caught()
			return
	else:
		noticing = maxf(noticing - dt, 0.0)
	for p: Node2D in owner.targets:
		if p.stolen and not p.discovered and sees(p.global_position, space):
			owner.discover(p, self)


# Where the ray hits a wall, or the target if it hits nothing.
func _ray(space: PhysicsDirectSpaceState2D, to: Vector2) -> Vector2:
	var hit := space.intersect_ray(PhysicsRayQueryParameters2D.create(global_position, to, 1))
	return hit.position if not hit.is_empty() else to


func _draw() -> void:
	var c := Color(1, 0.95, 0.6, 0.25)
	for k in range(1, _cone.size() - 1):
		draw_primitive([Vector2.ZERO, _cone[k], _cone[k + 1]], [c, c, c], [])
	draw_circle(Vector2.ZERO, 5, ROLE_COLOR[role])
	draw_line(Vector2.ZERO, facing * 7, Color.WHITE, 2)
	draw_notice(Vector2(0, -8))


# The "?" over their head while they're not sure.
func draw_notice(at: Vector2) -> void:
	if noticing > 0.0 and not owner.over:
		outlined(self, at + Vector2(-2, 0), "?", Color(1, 0.85, 0.2))


# Yellow with a dark 1 px outline so it reads over the flashlight and any floor.
static func outlined(item: CanvasItem, at: Vector2, text: String, color: Color) -> void:
	var font := ThemeDB.fallback_font
	for d in [Vector2(-1, -1), Vector2(0, -1), Vector2(1, -1), Vector2(-1, 0), Vector2(1, 0), Vector2(-1, 1), Vector2(0, 1), Vector2(1, 1)]:
		item.draw_string(font, at + d, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color("140e1a"))
	item.draw_string(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, color)
