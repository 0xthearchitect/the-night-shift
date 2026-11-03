extends Node2D
# Regras do jogo. O mapa vem da cena do nível (levels/*.tscn).

const TILE := 16
const ROOM := Vector2i(30, 17)  # tamanho de um bloco em tiles = 480x272 px; o ecrã tem 480x270 (4x exato em 1080p), corta 1 px de parede em cima e em baixo
# O mapa: cada cena em levels/ herda main.tscn e preenche isto (mais Pieces, Guards, Reserve e a posição do Accomplice).
@export var grid := Vector2i(1, 1)
@export var doors: Array = []  # [bloco, bloco]; o primeiro fica sempre à esquerda/acima do segundo
@export var obstacles: Dictionary = {}  # bloco -> [Rect2i em tiles locais]: paredes interiores (tapam a visão)
@export var exit := Vector2i.ZERO  # saída de serviço (tile global)
@export var security_door := Vector2i.ZERO  # porta da sala de segurança (tile junto a uma parede de baixo)
@export var entrance := Vector2i.ZERO  # entrada principal: por onde chegam os reforços
@export var room_names: Dictionary = {}  # bloco -> nome da sala (no mapa e no HUD); opcional
const EXIT_REACH := 12.0
const STEAL_REACH := 18.0
const WARN_DIST := 120.0  # guarda a esta distância (e no mesmo bloco ou num ligado por porta) -> aviso

# Sala de segurança. ponytail: valores a afinar a jogar
const KNOCK_TIME := 3.0  # "knock, knock" -> o guarda entra
const IGNORE_RATE := 4.0  # suspeita/s com um guarda à espera e o jogador nas câmaras
const TALK_RATE := 10.0  # suspeita/s extra enquanto guia o cúmplice ("fala sozinho")
const VISIT_EVERY := Vector2(40, 70)  # segundos entre visitas de rotina
const WHERE_RIGHT := -5.0
const WHERE_WRONG := 15.0

# Alerta. ponytail: valores a afinar a jogar
const DISCOVERY_SUSPICION := 5.0
const ALERT_SPEED := 0.15  # +15% velocidade por nível de alerta
const ALERT_SIGHT := 0.10  # +10% alcance da lanterna por nível
const ALERT_PAUSE := 0.30  # pausas mais curtas
const ALERT_FLOOR := 0.5  # cada descoberta deixa este mínimo para sempre
const CALM_TIME := 30.0  # segundos sem incidentes até o alerta começar a descer
const ALERT_DECAY := 0.02  # nível/s a descer depois disso

var solid := {}  # Vector2i (tile global) -> true
var astar := AStarGrid2D.new()
var room_guard: Node2D = null  # guarda à porta ou dentro da sala de segurança
var room_phase := ""  # "" | "knock" | "waiting" | "talking"
var suspicion := 0.0
var guiding := false  # o cúmplice foi mexido pelo jogador no último frame
var questions: Array = (JSON.parse_string(FileAccess.get_file_as_string("res://dialogue.json")) as Dictionary).questions
var alert := 0.0
var discoveries := 0
var _calm_t := 0.0
var _knock_t := 0.0
var _visit_t := randf_range(VISIT_EVERY.x, VISIT_EVERY.y)
var danger := false
var over := false
var active_room := Vector2i.ZERO:
	set(r):
		active_room = r
		$Camera2D.position = (Vector2(r) + Vector2(0.5, 0.5)) * Vector2(ROOM * TILE)
		$HUD/Cam.text = "%s   [Tab] map  [L] list  [WASD] move  [E] steal  [Click] radio" % cam_label(r)
		$HUD/Radio.hide()

@export var objective_count := 3  # ponytail: fixo até haver dificuldades

var targets: Array[Node2D] = []

@onready var accomplice: CharacterBody2D = $Accomplice
@onready var map: Control = $HUD/Map
@onready var room_view: Control = $HUD/RoomView


func _ready() -> void:
	_build_walls()
	_build_nav()
	$HUD/Radio.pressed.connect(call_radio)
	active_room = room_of(accomplice.global_position)
	var pool := $Pieces.get_children()
	pool.shuffle()
	for p in pool.slice(0, mini(objective_count, pool.size())):
		p.target = true
		targets.append(p)
	_update_objectives()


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


# Caminho (centros de tiles) que contorna paredes e expositores.
func path_to(from: Vector2, to: Vector2i) -> PackedVector2Array:
	return astar.get_point_path(tile_of(from), to)


# Um guarda chegou à porta da sala de segurança.
func guard_at_door(g: Node2D) -> void:
	if room_guard:
		g.return_to_patrol()  # já está alguém a tratar do assunto: segue caminho
	else:
		room_guard = g
		g.enter_room()
		room_phase = "knock"
		_knock_t = KNOCK_TIME


func guard_leaves() -> void:
	room_guard.leave_room()
	room_guard = null
	room_phase = ""


# --- Rádio: clicar num guarda visível na câmara ativa e chamá-lo à sala. Um de cada vez.
var radio_pick: Node2D = null


func radio_busy() -> bool:
	return $Guards.get_children().any(func(g): return g.reason == "radio")


func can_call(g: Node2D) -> bool:
	return not radio_busy() and g.state != g.State.IN_ROOM and not g.heading_to_room()


func guard_at_screen(screen: Vector2) -> Node2D:
	var world := get_canvas_transform().affine_inverse() * screen
	for g: Node2D in $Guards.get_children():
		if g.visible and room_of(g.global_position) == active_room and g.global_position.distance_to(world) <= 10.0:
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
	$HUD/Radio.hide()


# Um guarda iluminou um expositor vazio.
func discover(p: Node2D, g: Node2D) -> void:
	p.discovered = true
	discoveries += 1
	alert += 1.0
	_calm_t = 0.0
	add_suspicion(DISCOVERY_SUSPICION)
	news("%s noticed: %s is missing!" % [g.guard_name, p.title])
	g.found_piece = p.title
	if g.heading_to_room():
		g.reason = "discovery"  # já ia à sala: agora é para falar disto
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
	active_room = room_of(accomplice.global_position)  # volta à câmara do cúmplice


# 1 pergunta do motivo da visita + 1 "onde está X?" (estado real do museu) ou conversa.
func conversation(g: Node2D) -> Array:
	var lines := []
	var own := questions.filter(func(q): return q.reason == g.reason)
	if own.is_empty():
		own = questions.filter(func(q): return q.reason == "visit")
	lines.append(_fill(own.pick_random(), g))
	var others := $Guards.get_children().filter(func(o): return o != g and o.visible)
	if others and randf() < 0.6:
		lines.append(where_is(others.pick_random()))
	else:
		lines.append(_fill(questions.filter(func(q): return q.reason == "small_talk").pick_random(), g))
	return lines


func where_is(o: Node2D) -> Dictionary:
	var right := room_of(o.global_position)
	var rooms := []
	for x in grid.x:
		for y in grid.y:
			if Vector2i(x, y) != right:
				rooms.append(Vector2i(x, y))
	rooms.shuffle()
	var ans := [["On %s." % cam_label(right), WHERE_RIGHT]]
	for r in rooms.slice(0, 2):
		ans.append(["On %s." % cam_label(r), WHERE_WRONG])
	return {"text": "Have you seen %s? Not answering the radio." % o.guard_name, "answers": ans}


func _fill(q: Dictionary, g: Node2D) -> Dictionary:
	return {"text": q.text.format({"piece": g.found_piece}), "answers": q.answers}


# Mesmo bloco ou blocos com porta entre eles.
func linked(a: Vector2i, b: Vector2i) -> bool:
	return a == b or [a, b] in doors or [b, a] in doors


func unwatched_acc() -> bool:
	return map.visible or room_phase == "talking" or room_of(accomplice.global_position) != active_room


func _physics_process(delta: float) -> void:
	if over:
		return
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
		"waiting":
			add_suspicion((IGNORE_RATE + (TALK_RATE if guiding else 0.0)) * delta)
	guiding = false
	var door := {"knock": "*knock knock*", "waiting": "A guard is waiting.  [Space] turn around"}
	$HUD/Door.text = door.get(room_phase, "")


# Visita de rotina: um guarda a patrulhar vai à sala, se ninguém já lá estiver ou a caminho.
func send_visit() -> void:
	var gs := $Guards.get_children()
	if room_guard or gs.any(func(g): return g.heading_to_room()):
		return
	var free := gs.filter(func(g): return g.state == g.State.PATROL)
	if free:
		free.pick_random().go_to_room("visit")


func exit_pos() -> Vector2:
	return (Vector2(exit) + Vector2(0.5, 0.5)) * TILE


func _process(_delta: float) -> void:
	if not over:
		var at_exit := accomplice.global_position.distance_to(exit_pos()) <= EXIT_REACH
		if at_exit and all_stolen():
			_end("HEIST COMPLETE!")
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
	# Com o mapa aberto, o aviso é o bloco vermelho; virado para o guarda, o jogador está cego.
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
	return r.y * grid.x + r.x + 1


# Com um guarda na sala (à porta ou dentro), ele ouve o alerta pelo rádio: apanham os dois.
func caught() -> void:
	if room_guard:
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
	active_room = room_of(accomplice.global_position)  # mostra onde foi apanhado
	$HUD/Msg.text = text + "\n[R] restart"


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_R:
		get_tree().reload_current_scene()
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


func _build_walls() -> void:
	for rx in grid.x:
		for ry in grid.y:
			var o := Vector2i(rx, ry) * ROOM
			for x in ROOM.x:
				solid[o + Vector2i(x, 0)] = true
				solid[o + Vector2i(x, ROOM.y - 1)] = true
			for y in ROOM.y:
				solid[o + Vector2i(0, y)] = true
				solid[o + Vector2i(ROOM.x - 1, y)] = true
			for r: Rect2i in obstacles.get(Vector2i(rx, ry), []):
				for x in r.size.x:
					for y in r.size.y:
						solid[o + r.position + Vector2i(x, y)] = true
	# Cada porta abre 3 tiles no meio da parede dupla entre os dois blocos.
	for d in doors:
		var a: Vector2i = d[0]
		var b: Vector2i = d[1]
		for k in range(-1, 2):
			if a.y == b.y:
				var t := Vector2i(b.x * ROOM.x, a.y * ROOM.y + ROOM.y / 2 + k)
				solid.erase(t)
				solid.erase(t - Vector2i(1, 0))
			else:
				var t := Vector2i(a.x * ROOM.x + ROOM.x / 2 + k, b.y * ROOM.y)
				solid.erase(t)
				solid.erase(t - Vector2i(0, 1))
	# ponytail: uma colisão por tile; trocar por TileMapLayer quando houver tileset
	var body := StaticBody2D.new()
	var shape := RectangleShape2D.new()
	shape.size = Vector2(TILE, TILE)
	for t: Vector2i in solid:
		var s := CollisionShape2D.new()
		s.shape = shape
		s.position = (Vector2(t) + Vector2(0.5, 0.5)) * TILE
		body.add_child(s)
	add_child(body)


func _build_nav() -> void:
	astar.region = Rect2i(Vector2i.ZERO, grid * ROOM)
	astar.cell_size = Vector2(TILE, TILE)
	astar.offset = Vector2(TILE, TILE) / 2  # pontos no centro dos tiles
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES  # nunca corta esquinas
	astar.update()
	for t: Vector2i in solid:
		astar.set_point_solid(t)
	for p: Node2D in $Pieces.get_children():
		astar.set_point_solid(tile_of(p.global_position))


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, Vector2(grid * ROOM * TILE)), Color(0.32, 0.27, 0.22))
	for t: Vector2i in solid:
		draw_rect(Rect2(Vector2(t) * TILE, Vector2(TILE, TILE)), Color(0.13, 0.11, 0.1))
	draw_rect(Rect2(Vector2(exit) * TILE, Vector2(TILE, TILE)), Color(0.2, 0.6, 0.25))
	draw_string(ThemeDB.fallback_font, Vector2(exit) * TILE + Vector2(-8, -3), "EXIT", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(0.4, 1, 0.4))
	draw_rect(Rect2(Vector2(entrance) * TILE, Vector2(TILE, TILE)), Color(0.7, 0.6, 0.3))
	draw_string(ThemeDB.fallback_font, Vector2(entrance) * TILE + Vector2(-16, -3), "ENTRANCE", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(0.9, 0.8, 0.4))
	draw_rect(Rect2(Vector2(security_door) * TILE + Vector2(0, 10), Vector2(TILE, 6)), Color(0.3, 0.4, 0.8))
	draw_string(ThemeDB.fallback_font, Vector2(security_door) * TILE + Vector2(-14, 6), "SECURITY", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(0.5, 0.6, 1))
