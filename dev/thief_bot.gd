extends RefCounted
# Um jogador automático. Só sabe o que um jogador real sabe: vê os guardas da câmara ativa, enquanto
# olha para outra sala o cúmplice fica parado, e tem de procurar as peças pelas câmaras.
# Únicas exceções: o "oraculo" vê tudo, para medir o limite; e o tempo de reação é o de cada nível.

const SPEED := 70.0  # igual ao accomplice.gd
const STEAL_TIME := 1.75
const WARN_WAIT := 1.5
const REACH := 11  # tiles: lanterna em alerta máximo mais margem
const ESCAPE_TILES := 16
const RADIO_AFTER := 2.0  # segundos encravado até chamar o guarda que tapa o caminho
const DOOR_PATIENCE := 3.0  # quanto deixa o guarda à espera se outro vem aí

const LEVELS := {
	# Vai a direito e nem olha. Se os guardas o apanham, é porque estavam no caminho.
	"burro": {"plan": false, "eyes": false, "think": 0.0, "margin": 0.0, "predict": 0.0, "ahead": 0, "circle": false, "hides": false, "scout": false, "tour": false, "memory": 0.0, "patient": false, "radio": false, "oracle": false, "camera_time": 3.0, "read_time": 4.0, "answer": 0.3, "door_delay": 8.0},
	# Vê o guarda na sala dele e pára. Não foge, não planeia, entra nas salas às cegas.
	"novato": {"plan": false, "eyes": true, "think": 0.5, "margin": 0.0, "predict": 0.0, "ahead": 1, "circle": false, "hides": false, "scout": false, "tour": false, "memory": 0.0, "patient": false, "radio": false, "oracle": false, "camera_time": 2.5, "read_time": 3.5, "answer": 0.5, "door_delay": 4.0},
	# Dá margem, foge para fora do feixe e espreita a sala seguinte antes de entrar.
	"cauteloso": {"plan": false, "eyes": true, "think": 0.3, "margin": 16.0, "predict": 1.0, "ahead": 3, "circle": false, "hides": true, "scout": true, "tour": false, "memory": 4.0, "patient": false, "radio": false, "oracle": false, "camera_time": 2.0, "read_time": 3.0, "answer": 0.75, "door_delay": 2.0},
	# Prevê o guarda, respeita quem está a varrer, escolhe a melhor ordem e só rouba com tempo.
	"profissional": {"plan": true, "eyes": true, "think": 0.25, "margin": 24.0, "predict": 2.0, "ahead": 8, "circle": true, "hides": true, "scout": true, "tour": true, "memory": 8.0, "patient": true, "radio": false, "oracle": false, "camera_time": 1.5, "read_time": 2.5, "answer": 0.9, "door_delay": 0.5},
	# Tudo o que o profissional faz, e ainda usa o rádio para tirar guardas do caminho.
	"mestre": {"plan": true, "eyes": true, "think": 0.2, "margin": 24.0, "predict": 2.5, "ahead": 10, "circle": true, "hides": true, "scout": true, "tour": true, "memory": 12.0, "patient": true, "radio": true, "oracle": false, "camera_time": 1.2, "read_time": 2.0, "answer": 1.0, "door_delay": 0.2},
	# Batota: vê todos os guardas sempre. Diz-nos se os guardas ainda deixam algum caminho.
	"oraculo": {"plan": true, "eyes": true, "think": 0.15, "margin": 24.0, "predict": 3.0, "ahead": 6, "circle": true, "hides": true, "scout": false, "tour": true, "memory": 0.0, "patient": true, "radio": true, "oracle": true, "camera_time": 0.0, "read_time": 2.0, "answer": 1.0, "door_delay": 0.0},
}

# Mãos para os mini-jogos (levels/museum_minijogos.tscn): quanto menos, mais tempo e mais erros (barulho).
const HANDS := {"burro": 0.3, "novato": 0.5, "cauteloso": 0.75, "profissional": 0.9, "mestre": 0.95, "oraculo": 1.0}
const CARRY_SPEED := 0.55  # igual ao piece_minigame.gd
const PICK_UP := 1.0  # segundos a apanhar a escultura que caiu

var main: Node2D
var acc: Node2D
var skill: Dictionary
var hands := 0.0
var plain := false  # as peças dos mini-jogos roubam-se como as outras, para comparar
var lies := true  # --lies=0: o mesmo ladrão sem mandar os guardas, para medir quanto vale
var radio_calls := 0
var doing := "a procurar as peças"  # só para o laboratório mostrar
var known := {}  # guarda -> {pos, vel, facing, t}
var _found := {}  # peças que já viu nas câmaras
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
var _need := STEAL_TIME  # quanto dura o roubo em curso
var _fail_at: Array = []  # instantes (em _steal_t) em que o mini-jogo falha e faz barulho
var _mini_left := {}  # peça -> segundos que faltavam quando largou: o que está feito fica
var _carrying: Node2D = null
var _pickup_t := 0.0
var _code_seen := false
var _console_t := 0.0
var _console_for: Node2D = null
var _door_t := 0.0
var _read_t := 0.0
var _scout_t := 0.0
var _scouted := {}  # sala -> quando a viu
var _now := 0.0
var _last_pos := {}
var _grid: AStarGrid2D = null  # o mapa do planeador: zonas perigosas ficam bloqueadas, sem mexer no A* dos guardas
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
	for t: Node2D in main.targets:  # o papel com o código está numa câmara: basta tê-la visto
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
	if _console_t > 0.0:  # na consola: o feed está tapado e o cúmplice fica onde está
		if main.room_phase != "":
			_console_t = 0.0  # vem aí alguém: fecha antes que veja
			main.console_open = false
			return
		_console_t -= delta
		doing = "na consola do alarme"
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
		doing = "a apanhar a escultura"
		if _pickup_t <= 0.0:
			_carrying.loose = false
		return
	if _stealing:  # continua mesmo a olhar para outro lado, como o roubo real
		if skill.plan and _danger_tiles().has(main.tile_of(acc.global_position)):
			if _kind(_stealing) != "":
				_mini_left[_stealing] = _need - _steal_t
				_leave_spot()
			_stealing = null  # larga a tecla: o tempo perdido é melhor que ser visto
			return
		_steal_t += delta
		doing = "a roubar" if _kind(_stealing) in ["", "alarm", "carry"] else "num mini-jogo"
		while not _fail_at.is_empty() and _steal_t >= _fail_at[0]:
			_fail_at.pop_front()
			main.noise(acc.global_position)
		if _steal_t >= _need:
			_finish(_stealing)
		return
	if _dark() and not skill.plan and not skill.oracle:
		doing = "à espera da luz"
		return
	if _scout_t > 0.0:
		_scout_t -= delta
		doing = "a espreitar a sala seguinte"
		if _scout_t <= 0.0 or main.danger:
			_watch_thief()
		return
	if not _rooms_left.is_empty() and _found.size() + _stolen_count() < main.targets.size():
		_search_cameras(delta)
		return
	_watch_thief()
	_act(delta)


# Virar as costas com um guarda a chegar é o que mais apanha cúmplices.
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


# --- O que vê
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
	if _dark() and skill.plan:  # sabe que às escuras os guardas param: o que viu continua certo
		for rec: Dictionary in known.values():
			rec.t = _now
			rec.vel = Vector2.ZERO
	_forget()


# Imprevistos (levels/museum_imprevistos.tscn): sem luz não há câmaras; a avariada só mostra a imagem aos soluços.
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


# --- O que decide
func _act(delta: float) -> void:
	var target: Variant = _next_target()
	var at_goal: Vector2i
	if target == null:
		at_goal = main.exit
	else:
		var k := _kind(target)
		if k == "alarm" and target.armed and main.room_phase == "":
			if not _code_seen:  # o código está num papel noutra sala: vai vê-lo à câmara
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
		doing = "a fugir do feixe"
		_walk(delta)
	elif _blocked:
		doing = "à espera"
		_blocked_t += delta
		_maybe_radio()
	else:
		doing = "a caminho" if target == null or at_goal == _goal else doing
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
		# Mantém o esconderijo enquanto servir: mudar a cada instante é ficar no mesmo sítio.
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


# --- O planeador: marca onde os guardas vão poder ver e passa por fora disso.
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
	# O guarda bate à porta: 3 s para deixar o cúmplice abrigado antes de virar as costas.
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
	# O primeiro ponto é o tile onde já está. Mas no tile do destino é preciso chegar ao centro:
	# sem isso fica à beira da peça, sem alcance para a roubar.
	if _route.size() > 1:
		_route.remove_at(0)
	_blocked = false
	_goal = at_goal
	if skill.scout:
		_maybe_scout()


# Tudo o que os guardas conhecidos podem iluminar nos próximos segundos.
# any_side: conta tudo o que têm à vista, para onde quer que estejam virados. now: só o instante atual.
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


# Como o brain.view(), mas com alcance para a lanterna em alerta máximo.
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


# [posição, para onde olha, pode olhar para qualquer lado]
func _predict(g: Node2D, rec: Dictionary) -> Array:
	var age: float = minf(_now - rec.t, 2.0)  # depois disso, a última posição vale tanto como adivinhar
	var out := []
	var steps := 1 + int(skill.predict / 0.5)
	if skill.oracle and not g._route.is_empty():  # batota: conhece o caminho do guarda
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


# O caminho mais curto até um sítio seguro, sem atravessar o feixe. Prefere ficar atrás de uma parede
# a ficar apenas nas costas do guarda; se não houver nenhum perto, serve o que houver.
func _escape(danger: Dictionary) -> Array:
	var way := _search_escape(danger, _danger_tiles(false, true))
	# Já dentro do feixe e cercado por ele: correr através dele é melhor que ficar.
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


# Sem caminho seguro: espera num canto abrigado em vez de no meio do corredor.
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


# Sem o primeiro ponto: é o tile onde já está, e voltar a ele a cada novo caminho é não sair do sítio.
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
	if _carrying and randf() < _carrying.BOT_FALL * (1.0 - hands) * delta:  # balançou demais: caiu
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


# Prestes a passar uma porta: olha primeiro para o outro lado. O cúmplice fica parado enquanto olha.
func _maybe_scout() -> void:
	var here: Vector2i = main.room_of(acc.global_position)
	# O guarda vê 6 tiles: espreitar só à porta já é tarde.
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
				return true  # está a varrer: pode virar-se a qualquer momento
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
		left = left.filter(func(p): return _kind(p) != "carry")  # com a escultura nos braços não se rouba mais nada
	if left.is_empty():
		return null
	if skill.tour:
		if _order.is_empty() or _order[0].stolen or not _order.all(func(p): return left.has(p)) or _order.size() != left.size():
			_order = _best_order(left)
		return _order[0]
	var here: Vector2 = acc.global_position
	left.sort_custom(func(a, b): return here.distance_squared_to(a.global_position) < here.distance_squared_to(b.global_position))
	return left[0]


# Passa por todas as peças e acaba na saída pelo caminho mais curto.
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
	if _mini_left.has(target):  # retoma: só falta o resto, com os erros na mesma proporção
		var f: float = _mini_left[target] / _need
		_need = _mini_left[target]
		_fail_at = _fail_at.map(func(x): return x * f)
	if "stand" in target and k in ["canvas", "safe", "glass", "swap"]:
		acc.global_position = target.global_position + target.stand


# O sítio do mini-jogo não é o centro de um tile: volta ao centro e esquece a rota velha,
# senão a linha reta até ao ponto seguinte entra no pedestal e daí já não há caminho.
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
	if k == "carry":  # agora vai nos braços até à saída
		_carrying = p
		p.stolen = true
		p.loose = false
	else:
		if k == "swap":
			p.discovered = true  # o saco ficou no lugar do ovo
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


# --- A sala de segurança
func _talk(delta: float) -> void:
	doing = "a falar com o guarda"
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
	# "Onde está X?": só acerta quem o viu mesmo. Não há batota com a posição real.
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


# Mentiras (levels/museum_mentiras.tscn): uma resposta que manda o guarda a uma sala é uma ordem.
# Manda-o para longe do cúmplice, mas nunca atrás de uma segunda sombra enquanto outro ainda procura a primeira.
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
	# "Onde está X?": a verdade, se a sabe e o manda para longe; senão, a sala mais longe.
	for g: Node2D in known:
		if g.guard_name == orders[0][2].name:
			var truth := "On %s." % main.cam_label(main.room_of(known[g].pos))
			var right := orders.filter(func(a): return a[0] == truth)
			if right and far.call(right[0]) >= 2:
				return truth
	orders.sort_custom(func(a, b): return far.call(a) > far.call(b))
	return orders[0][0]
