extends RefCounted
# Memória partilhada dos guardas: quando foi visto cada tile e de onde vale a pena olhar a seguir.
# Só sabe o que as lanternas iluminaram; nunca sabe onde está o cúmplice.

enum { FLOOR, DOOR, PIECE }
const REVISIT_KEY := ["revisit_floor", "revisit_door", "revisit_piece"]
const CANDIDATE_STEP := 3  # 1 candidato a vigia em cada 3 tiles: muito mais rápido e quase as mesmas vigias
const TUNING_FILE := "res://guard_tuning.json"
const ROLE_NAMES := ["balanced", "runner", "inspector", "doorman"]

# Afina-se em dev/guard_lab.tscn, que grava em guard_tuning.json.
var tune := {
	"revisit_piece": 90.0,  # segundos até uma peça voltar a precisar de ser vista
	"revisit_door": 150.0,
	"revisit_floor": 240.0,
	"stale_at": 0.2,  # abaixo desta fração do tempo acima, o tile não justifica parar nem desviar
	"urgency": 5.0,  # quanto mais alto, mais um único tile atrasado pesa contra muitos meio vistos
	"walk_cost": 1.0,  # quanto pesa a distância na escolha da próxima vigia
	"stop_cost": 2.0,  # segundos que qualquer paragem custa, mesmo ao lado
	"speed": 40.0,
	"view_range": 96.0,
	"fov_deg": 70.0,
	"pause": 0.4,
	"turn_speed": 150.0,  # graus/s a varrer com a lanterna
	"alarm": 1.0,  # a que ponto a descoberta de um roubo torna urgentes as outras peças e a saída
	"post_time": 75.0,  # segundos que o doorman fica em cada posto antes de trocar
	"roster": {},  # guarda -> função escolhida no laboratório; manda mais do que a cena
	# floor..post: multiplicam a urgência desse tipo de tile. O resto multiplica os valores gerais acima.
	"roles": {
		"balanced": {"floor": 1.0, "door": 1.0, "piece": 1.0, "value": 1.0, "post": 1.0, "stale": 1.0, "walk": 1.0, "stop": 1.0, "speed": 1.0, "turn": 1.0, "wait": 1.0, "fov": 1.0},
		# Corre de sala em sala em linha reta; vê pouco para os lados e nunca para a varrer.
		"runner": {"floor": 1.0, "door": 1.0, "piece": 1.0, "value": 1.0, "post": 1.0, "stale": 1.0, "walk": 1.0, "stop": 1.0, "speed": 1.35, "turn": 1.0, "wait": 0.0, "fov": 0.8},
		# Lento e minucioso, sempre à volta das peças que o jogador quer roubar.
		"inspector": {"floor": 0.6, "door": 0.5, "piece": 1.0, "value": 6.0, "post": 0.6, "stale": 0.5, "walk": 2.5, "stop": 0.5, "speed": 0.8, "turn": 0.7, "wait": 1.5, "fov": 1.15},
		# Plantado na entrada, na saída e à porta da sala de segurança.
		"doorman": {"floor": 0.0, "door": 0.0, "piece": 0.0, "value": 0.0, "post": 6.0, "stale": 1.0, "walk": 0.5, "stop": 1.0, "speed": 0.9, "turn": 0.5, "wait": 4.0, "fov": 1.0},
	},
}

var main: Node2D
var now := 0.0
var tiles: Array[Vector2i] = []  # o que o cúmplice pisa, mais os expositores
var index := {}  # Vector2i -> posição em tiles
var center := PackedVector2Array()
var kind := PackedByteArray()
var seen_at := PackedFloat64Array()
var revisit := PackedFloat64Array()
var vantages := PackedInt32Array()  # o menor conjunto de sítios de onde se vê tudo
var hubs := {}  # sala -> o tile mais central: é por aqui que passa o "runner"
var hops := {}  # sala -> {sala -> quantas portas até lá}
var valuable := {}  # tiles à vista das peças que o jogador quer roubar
var posts := {}  # tiles à vista da entrada, da saída e da porta da sala de segurança
var post_rooms: Array[Vector2i] = []
var _mult := {}  # função -> urgência por tile
var routes := {}  # tiles nos caminhos entre entrada, peças e saída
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


# Função a função: um ficheiro antigo não apaga valores novos.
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
		var dist := {start: 0}
		var todo: Array[Vector2i] = [start]
		while todo:
			var r: Vector2i = todo.pop_front()
			for d: Array in main.doors:
				if r in d:
					var n: Vector2i = d[0] if d[1] == r else d[1]
					if not dist.has(n):
						dist[n] = dist[r] + 1
						todo.append(n)
		hops[start] = dist


func _add(t: Vector2i, k: int) -> void:
	index[t] = tiles.size()
	tiles.append(t)
	center.append(main.tile_center(t))
	kind.append(k)
	seen_at.append(0.0)
	revisit.append(0.0)


# Cada sala começa com a memória numa idade diferente, para cada noite não ser igual.
# A sala do cúmplice acabou de ser vista: dá tempo ao jogador para começar.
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


# Os corredores por onde um ladrão tem mesmo de passar: entre a entrada, as peças valiosas e a saída.
# Sabê-lo não é batota: qualquer segurança sabe onde estão as peças e por onde se sai.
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


# Linha entre centros de tiles, tile a tile, sem falhar nenhum que atravesse.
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
		if side == 0:  # passa exatamente numa esquina: a lanterna não passa se uma das paredes lá estiver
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


# Tudo o que a lanterna pode apanhar a partir deste tile, seja para que lado estiver virada.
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


# Cobertura gananciosa: é por isto que ninguém entra num canto que já se vê da porta.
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
	# Nichos que nenhum candidato apanha: a vigia é o próprio tile.
	for i in tiles.size():
		if not covered.has(i) and kind[i] != PIECE:
			vantages.append(i)
			for j in view(i):
				covered[j] = true


func tile_index(p: Vector2) -> int:
	return index.get(main.tile_of(p), -1)


# Deram pela falta de uma peça: as outras e os caminhos para a saída passam a ser o mais urgente.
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


# Regista o que o feixe apanha. Devolve quantos tiles precisavam mesmo de ser vistos.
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


# Para onde rodar a lanterna: o tile por ver mais perto do feixe. ZERO = já não há nada a ver daqui.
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
		if j != i and staleness(j) * m[j] >= limit:  # o próprio tile não tem direção
			var to := center[j] - p
			var angle := absf(g.facing.angle_to(to))
			if angle < best_angle:
				best_angle = angle
				best = to.normalized()
	return best


# Cresce mais depressa do que o tempo: um único canto muito atrasado acaba por valer mais do que uma sala meio vista.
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


# A vigia com mais para ver por segundo gasto. -1 se não houver nada que valha a pena.
func pick(g: Node2D) -> int:
	if g.role == "runner":
		return _pick_hub(g)
	if g.role == "doorman":
		_next_post(g)
	var taken := {}
	for o: Node2D in main.get_node("Guards").get_children():
		if o != g and o.goal >= 0 and o.role != "runner":  # o runner passa sem varrer: não conta como visto
			for j in view(o.goal):
				taken[j] = true
	# O detalhista segue as peças-alvo onde quer que estejam, por isso não fica preso a um território.
	var scored := _candidates(g, taken, {} if g.role == "inspector" else territory(g))
	if scored.is_empty():
		scored = _candidates(g, taken, {})  # nada a fazer no território: ajuda onde houver trabalho
	if scored.is_empty():
		return -1
	scored.sort_custom(func(a, b): return a[0] > b[0])
	# A linha reta engana com paredes pelo meio: os melhores confirmam-se com o caminho real.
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


# As salas deste guarda: aquelas de que nenhum outro está mais perto (contando para onde ele já vai).
# É isto que os mantém espalhados: uma sala atrasada chama o guarda mais próximo, não todos.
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


# O "runner" ignora os cantos: vai para a sala cujo centro está há mais tempo sem ninguém.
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


# Sala com um guarda a caminho para a revistar: um segundo só repetia o trabalho.
# Quem não revista (runner, doorman) não fica com a sala, e o doorman entra na mesma: é lá o posto dele.
func claimed(room: Vector2i, g: Node2D) -> bool:
	if g.role == "doorman":
		return false
	for o: Node2D in main.get_node("Guards").get_children():
		if o != g and o.goal >= 0 and o.role in ["balanced", "inspector"] and main.room_of(center[o.goal]) == room:
			return true
	return false


# Vale a pena continuar a viagem até à vigia atual?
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
