extends "res://art/gallery_test/imprevistos_main.gd"
# Cópia de teste da ideia 1 (ideia.md, secção 15): as mentiras mudam o museu.
# Uma resposta que aponta um sítio é uma ordem: o guarda vai lá ao sair da sala de segurança.
# Se não havia nada, lembra-se, e na visita seguinte pede contas. Duas "sombras" ao mesmo tempo em sítios
# diferentes: os guardas comparam as histórias pelo rádio.

const WHERE_LIE := 4.0  # "onde está X?" errado: custa pouco agora, cobra-se quando ele lá chegar e não o vir
const CONTRADICTION := 10.0
# Falas novas, com {cam} = a sala mais longe do cúmplice: é para lá que interessa mandar o guarda.
const SEND_LINES := [
	{"reason": "visit", "text": "Anything I should look at on my round?", "answers": [
		["Something moved on {cam}. Take a look.", -2, "send"], ["All clear. Carry on.", -3], ["Look at? Me? Nothing. Why?", 10]]},
	{"reason": "discovery", "text": "{piece} is gone. Did the cameras catch anything?", "answers": [
		["I saw a shadow on {cam}. Check there!", -2, "send"], ["Nothing. Not a thing.", 8], ["Which cameras?", 14]]},
	{"reason": "small_talk", "text": "Anything worth a second look tonight?", "answers": [
		["Check {cam}. Something's off there.", -1, "send"], ["Nope. Dead quiet.", -3], ["Define 'worth'.", 9]]},
]
# Quando a ordem deu em nada: na visita seguinte, a primeira coisa que ele diz. Nenhuma resposta sai de graça.
const DOUBT := {
	"shadow": {"text": "Nothing on {cam}. What did you actually see?", "answers": [
		["Must've been a reflection. Sorry.", 6], ["It moved, I swear!", 12], ["Did you even look properly?", 15]]},
	"colleague": {"text": "{name} wasn't on {cam}. Why did you say that?", "answers": [
		["Must've moved on before you got there.", 5], ["That's what the camera showed!", 10], ["Are you checking up on me?", 15]]},
}

var _far := Vector2i.ZERO  # para onde apontam as falas com {cam}, nesta conversa
var _orders := {}  # guarda na sala -> ordem que leva quando sair
var _sent := {}  # guarda a caminho -> ordem
var _doubts := {}  # guarda -> ordem que deu em nada
var lies_told := 0  # para o torneio
var contradictions := 0


# Conversa: se ficou alguma coisa por explicar, é por aí que ele começa.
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


# "Onde está X?": a sala que se disser é para onde ele vai procurar o colega.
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
		for g: Node2D in _sent:  # outro guarda ainda anda atrás de outra sombra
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
	g.goal = -1  # o guard_brain não lhe tira a viagem: foi uma ordem
	g._travel(route)
	_sent[g] = order


# O chão livre mais perto do meio da sala.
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
			_sent.erase(g)  # foi chamado para outra coisa: a ordem fica esquecida
		elif g.state == g.State.PATROL:
			var order: Dictionary = _sent[g]
			_sent.erase(g)
			if order.lie and room_of(g.global_position) == order.room:
				_doubts[g] = order
				news("%s found nothing on %s." % [g.guard_name, cam_label(order.room)])
