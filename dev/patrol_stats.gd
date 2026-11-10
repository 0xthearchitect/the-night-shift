extends RefCounted
# Mede a cobertura dos guardas. Usado pelo laboratório (guard_lab.gd) e por tests/guard_sim.gd.

const USEFUL_WINDOW := 1.0

var brain: RefCounted
var since := 0.0
var worst := PackedFloat64Array()  # maior tempo sem ser visto, por tile
var walking := {}  # guarda -> [segundos úteis, segundos em serviço]
var rooms_entered := {}  # guarda -> nº de salas em que entrou
var last_room := {}
var shared_search := 0.0  # segundos com dois guardas a revistar a mesma sala
var at_post := {}  # guarda -> segundos em salas com entrada, saída ou sala de segurança
var at_value := {}  # guarda -> segundos à vista das peças-alvo
var total_t := 0.0
var same_room_t := {}  # n -> segundos com n guardas ou mais na mesma sala
var crowd_t := {}  # n -> segundos com n guardas ou mais numa sala e nas vizinhas
var quiet_since := {}  # sala -> quando deixou de ter um guarda perto
var quiet_worst := 0.0  # maior tempo de uma sala sem nenhum guarda nela nem na porta ao lado
var quiet_rooms := 0.0  # soma de salas sem guarda perto, por segundo


func _init(b: RefCounted) -> void:
	brain = b
	reset()


func reset() -> void:
	since = brain.now
	worst.resize(brain.tiles.size())
	worst.fill(0.0)
	walking.clear()
	rooms_entered.clear()
	last_room.clear()
	shared_search = 0.0
	at_post.clear()
	at_value.clear()
	total_t = 0.0
	same_room_t.clear()
	crowd_t.clear()
	quiet_since.clear()
	quiet_worst = 0.0
	quiet_rooms = 0.0


func sample_guards(guards: Array, delta: float) -> void:
	var main: Node2D = brain.main
	var post_rooms := [main.room_of(main.tile_center(main.entrance)), main.room_of(main.tile_center(main.exit)), main.room_of(main.tile_center(main.security_door))]
	var searching := {}
	for g: Node2D in guards:
		var r: Vector2i = main.room_of(g.global_position)
		if g.state != g.State.IN_ROOM:
			if last_room.get(g, r) != r:
				rooms_entered[g] = rooms_entered.get(g, 0) + 1
			last_room[g] = r
		if r in post_rooms:
			at_post[g] = at_post.get(g, 0.0) + delta
		if brain.valuable.has(brain.tile_index(g.global_position)):
			at_value[g] = at_value.get(g, 0.0) + delta
		if g.goal >= 0 and g.role in ["balanced", "inspector"] and main.room_of(brain.center[g.goal]) == r:
			if searching.has(r):
				shared_search += delta
			searching[r] = true
		if g.state != g.State.IN_ROOM and not g.heading_to_room():
			var w: Array = walking.get_or_add(g, [0.0, 0.0, -INF])
			if g.fresh > 0:
				w[2] = brain.now
			# Um tile novo entra no feixe de tempos a tempos: a andar, conta como útil até USEFUL_WINDOW depois.
			w[0] += delta if brain.now - w[2] < USEFUL_WINDOW else 0.0
			w[1] += delta
	_sample_spread(guards, delta)


func _sample_spread(guards: Array, delta: float) -> void:
	var main: Node2D = brain.main
	var at := []
	for g: Node2D in guards:
		if g.state != g.State.IN_ROOM:
			at.append(main.room_of(g.global_position))
	var peak := 0
	total_t += delta
	var in_room := {}
	for a: Vector2i in at:
		in_room[a] = in_room.get(a, 0) + 1
	for n in range(2, (in_room.values().max() if in_room else 0) + 1):
		same_room_t[n] = same_room_t.get(n, 0.0) + delta
	for r: Vector2i in main.rooms:
		var near := 0
		for a: Vector2i in at:
			if brain.hops[r].get(a, 99) <= 1:
				near += 1
		peak = maxi(peak, near)
		if near > 0:
			quiet_since.erase(r)
		else:
			quiet_worst = maxf(quiet_worst, brain.now - quiet_since.get_or_add(r, brain.now))
			quiet_rooms += delta
	for n in range(2, peak + 1):
		crowd_t[n] = crowd_t.get(n, 0.0) + delta


func same_room(n: int) -> float:
	return same_room_t.get(n, 0.0) / total_t if total_t > 0.0 else 0.0


func crowded(n: int) -> float:
	return crowd_t.get(n, 0.0) / total_t if total_t > 0.0 else 0.0


func sample_ages() -> void:
	for i in worst.size():
		worst[i] = maxf(worst[i], brain.now - maxf(brain.seen_at[i], since))


func useful(g: Node2D) -> float:
	var w: Array = walking.get(g, [0.0, 0.0])
	return w[0] / w[1] if w[1] > 0.0 else 0.0


func useful_all() -> float:
	var a := 0.0
	var b := 0.0
	for w: Array in walking.values():
		a += w[0]
		b += w[1]
	return a / b if b > 0.0 else 0.0


# Para cada tipo de tile (FLOOR, DOOR, PIECE): pior espera, espera média e tiles nunca vistos.
func summary() -> Dictionary:
	var out := {"kinds": [], "overdue": 0, "oldest": 0, "oldest_age": -1.0, "value_worst": 0.0, "post_worst": 0.0}
	for k in 3:
		out.kinds.append({"worst": 0.0, "sum": 0.0, "count": 0, "never": 0})
	for i in worst.size():
		var k: Dictionary = out.kinds[brain.kind[i]]
		k.worst = maxf(k.worst, worst[i])
		k.sum += worst[i]
		k.count += 1
		if brain.valuable.has(i):
			out.value_worst = maxf(out.value_worst, worst[i])
		if brain.posts.has(i):
			out.post_worst = maxf(out.post_worst, worst[i])
		if brain.seen_at[i] < since:
			k.never += 1
		var age: float = brain.now - brain.seen_at[i]
		if age > brain.revisit[i]:
			out.overdue += 1
		if age > out.oldest_age:
			out.oldest_age = age
			out.oldest = i
	return out


# Liga/desliga a IA a meio do jogo.
static func set_smart(main: Node2D, on: bool) -> void:
	main.smart_guards = on
	for g: Node2D in main.get_node("Guards").get_children():
		g.goal = -1
		if g.state != g.State.IN_ROOM and not g.heading_to_room():
			g.return_to_patrol()
