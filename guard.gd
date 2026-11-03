extends Node2D
# Guarda: patrulha por pontos e, quando precisa, vai à sala de segurança pelo A* e volta.
# A lanterna desenhada é exatamente o que ele vê.

const RAYS := 16

enum State { PATROL, TRAVEL, IN_ROOM }

@export var guard_name := "Guard"
@export var patrol: PackedVector2Array  # pontos em tiles globais
@export var speed := 40.0
@export var pause := 1.0
@export var view_range := 96.0
@export var fov_deg := 70.0

var facing := Vector2.DOWN
var state := State.PATROL
var reason := ""  # porque vai à sala ("visit", "radio", "discovery"); vazio = a voltar à patrulha
var found_piece := ""  # peça desaparecida que descobriu (para o diálogo)
var _i := 0
var _wait := 0.0
var _route := PackedVector2Array()
var _cone := PackedVector2Array()


func _ready() -> void:
	global_position = _point(0)


func _point(i: int) -> Vector2:
	return (patrol[i] + Vector2(0.5, 0.5)) * owner.TILE


func heading_to_room() -> bool:
	return state == State.TRAVEL and reason != ""


# Guarda em reserva entra pela entrada principal e começa a patrulha.
func arrive_as_reinforcement() -> void:
	global_position = owner.tile_center(owner.entrance)
	_i = 0
	return_to_patrol()


func go_to_room(why: String) -> void:
	var route: PackedVector2Array = owner.path_to(global_position, owner.security_door)
	if route.is_empty():
		push_error("%s: sem caminho para a sala de segurança" % name)
		return
	reason = why
	_travel(route)


func return_to_patrol() -> void:
	reason = ""
	show()
	_travel(owner.path_to(global_position, Vector2i(patrol[_i])))


func enter_room() -> void:
	state = State.IN_ROOM
	hide()


func leave_room() -> void:
	global_position = owner.tile_center(owner.security_door)
	facing = Vector2.UP
	return_to_patrol()


func _travel(route: PackedVector2Array) -> void:
	state = State.TRAVEL
	_route = route
	_wait = 0.0


func _physics_process(delta: float) -> void:
	if owner.over or state == State.IN_ROOM:
		return
	if _wait > 0.0:
		_wait -= delta
	elif state == State.PATROL:
		if _step(_point(_i), delta):
			_i = (_i + 1) % patrol.size()
			facing = global_position.direction_to(_point(_i))
			_wait = pause / (1.0 + owner.alert * owner.ALERT_PAUSE)
	else:
		if not _route.is_empty() and _step(_route[0], delta):
			_route.remove_at(0)
		if _route.is_empty():
			if reason != "":
				owner.guard_at_door(self)
			else:
				state = State.PATROL
	if visible:
		_look()


# Avança para `target`; devolve true quando lá chega.
func _step(target: Vector2, delta: float) -> bool:
	var sp: float = speed * (1.0 + owner.alert * owner.ALERT_SPEED)
	var to := target - global_position
	if to.length() <= sp * delta:
		global_position = target
		return true
	facing = to.normalized()
	global_position += facing * sp * delta
	return false


func sight() -> float:
	return view_range * (1.0 + owner.alert * owner.ALERT_SIGHT)


# Está no feixe da lanterna, sem parede pelo meio?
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

	if sees(owner.accomplice.global_position, space):
		owner.caught()
		return
	for p: Node2D in owner.targets:
		if p.stolen and not p.discovered and sees(p.global_position, space):
			owner.discover(p, self)


# Devolve onde o raio bate numa parede, ou o destino se não bater em nada.
func _ray(space: PhysicsDirectSpaceState2D, to: Vector2) -> Vector2:
	var hit := space.intersect_ray(PhysicsRayQueryParameters2D.create(global_position, to, 1))
	return hit.position if not hit.is_empty() else to


func _draw() -> void:
	var c := Color(1, 0.95, 0.6, 0.25)
	for k in range(1, _cone.size() - 1):
		draw_primitive([Vector2.ZERO, _cone[k], _cone[k + 1]], [c, c, c], [])
	draw_circle(Vector2.ZERO, 5, Color(0.25, 0.4, 0.9))
	draw_line(Vector2.ZERO, facing * 7, Color.WHITE, 2)
