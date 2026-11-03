extends SceneTree
# godot --headless -s tests/check.gd

const DEV := "res://levels/dev.tscn"
const MUSEUM := "res://levels/museum.tscn"

var level := DEV
var main: Node2D
var acc: CharacterBody2D
var failures := 0


# assert() dentro de corrotinas só aborta a função atual; isto conta as falhas.
func check(cond: bool, msg := "") -> void:
	if not cond:
		failures += 1
		push_error("FALHOU: " + msg)
		print_stack()


func frames(n: int) -> void:
	for i in n:
		await physics_frame


func fresh() -> void:
	if main:
		main.free()
	main = load(level).instantiate()
	root.add_child(main)
	acc = main.accomplice
	await frames(2)


func all_guards() -> Array:
	return main.get_node("Guards").get_children() + main.get_node("Reserve").get_children()


func guards_off() -> void:
	for g in main.get_node("Guards").get_children():
		g.process_mode = Node.PROCESS_MODE_DISABLED


# Evento pelo pipeline normal (chega ao _unhandled_input).
func press(action: String) -> void:
	var e := InputEventAction.new()
	e.action = action
	e.pressed = true
	Input.parse_input_event(e)
	await frames(2)


func tap(action: String) -> void:
	Input.action_press(action)
	await frames(1)
	Input.action_release(action)
	await frames(1)


func click_cam(r: Vector2i) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = MOUSE_BUTTON_LEFT
	e.pressed = true
	e.position = main.map.cell(r).get_center()
	main.map._gui_input(e)


func put_acc(p: Vector2) -> void:
	acc.global_position = p
	main.active_room = main.room_of(p)


func _init() -> void:
	await test_museum()
	await test_map()
	await test_objectives()
	await test_steal()
	await test_caught_while_stealing()
	await test_detection()
	await test_reachable()
	await test_patrol_paths()
	await test_piece_is_solid()
	await test_exit()
	await test_warning()
	await test_guard_to_room()
	await test_second_guard_moves_on()
	await test_dialogue_data()
	await test_room_flow()
	await test_endings()
	await test_enter_answers()
	await test_visits()
	await test_radio()
	await test_world_runs_while_talking()
	await test_discovery()
	await test_discovery_needs_line_of_sight()
	await test_alert_decay()
	await test_reinforcements()
	await test_pieces_seen()
	await test_start_safe()
	# O museu grande: só os testes que validam o mapa (os outros usam sítios do mapa dev).
	level = MUSEUM
	await test_level()
	await test_reachable()
	await test_patrol_paths()
	await test_piece_is_solid()
	await test_guard_to_room()
	await test_reinforcements()
	await test_pieces_seen()
	await test_start_safe()
	await test_coverage()
	print("OK" if failures == 0 else "FAILED: %d" % failures)
	quit(1 if failures else 0)


func tile(p: Vector2) -> Vector2i:
	return Vector2i((p / main.TILE).floor())


const DIRS := [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]


func piece_rects() -> Array[Rect2]:
	var out: Array[Rect2] = []
	for p in main.get_node("Pieces").get_children():
		out.append(Rect2(p.global_position - p.SIZE / 2, p.SIZE))
	return out


# Um corpo de meio-tamanho `half` em `p` toca em parede ou expositor?
func blocked(p: Vector2, half: float) -> bool:
	var box := Rect2(p - Vector2(half, half), Vector2(half, half) * 2)
	for c in [box.position, box.end, Vector2(box.position.x, box.end.y), Vector2(box.end.x, box.position.y)]:
		if main.solid.has(tile(c)):
			return true
	return piece_rects().any(func(r: Rect2): return r.intersects(box))


# Posição livre encostada a uma peça (o expositor é sólido, não se pode estar em cima).
func beside(piece: Node2D) -> Vector2:
	for d in DIRS:
		var p: Vector2 = piece.global_position + Vector2(d) * 13
		if not blocked(p, 5):
			return p
	check(false, "peça sem lado livre: " + piece.title)
	return piece.global_position


# BFS pelos tiles livres: tudo o que importa tem de ser alcançável a pé desde o início.
func test_reachable() -> void:
	await fresh()
	var piece_tiles := {}
	for p in main.get_node("Pieces").get_children():
		piece_tiles[tile(p.global_position)] = true
	var start := tile(acc.global_position)
	var seen := {start: true}
	var queue: Array[Vector2i] = [start]
	while queue:
		var t: Vector2i = queue.pop_front()
		for d in DIRS:
			var n: Vector2i = t + d
			if not seen.has(n) and not main.solid.has(n) and not piece_tiles.has(n) \
					and Rect2i(Vector2i.ZERO, main.grid * main.ROOM).has_point(n):
				seen[n] = true
				queue.append(n)
	check(seen.has(main.exit), "saída inalcançável")
	check(seen.has(main.entrance), "entrada inalcançável")
	check(seen.has(main.security_door), "porta da sala de segurança inalcançável")
	for p in main.get_node("Pieces").get_children():
		var t := tile(p.global_position)
		check(DIRS.any(func(d): return seen.has(t + d)), "peça inalcançável: " + p.title)
	for g in all_guards():
		for w in g.patrol:
			check(seen.has(Vector2i(w)), "ponto de patrulha inalcançável: %s %s" % [g.name, w])


# Cada troço de cada patrulha: o guarda (raio 5) nunca toca em parede nem expositor.
func test_patrol_paths() -> void:
	await fresh()
	for g in all_guards():
		var n: int = g.patrol.size()
		for i in n:
			var a: Vector2 = g._point(i)
			var b: Vector2 = g._point((i + 1) % n)
			var steps := ceili(a.distance_to(b) / 2.0)
			for s in steps + 1:
				var p := a.lerp(b, float(s) / maxi(steps, 1))
				if blocked(p, 5):
					check(false, "%s atravessa parede/expositor entre %s e %s (em %s)" % [g.name, g.patrol[i], g.patrol[(i + 1) % n], p])
					break


# Simula um guarda à mão (rápido e determinista) até `done` ser verdade.
# Em cada passo confirma que não está a tocar em parede nem expositor.
func sim(g: Node2D, done: Callable, max_steps := 20000) -> bool:
	for i in max_steps:
		g._physics_process(1.0 / 60.0)
		if g.visible and blocked(g.global_position, 5):
			check(false, "%s atravessou parede/expositor em %s" % [g.name, g.global_position])
			return false
		if done.call():
			return true
	return false


func names(parent: String) -> Array:
	return main.get_node(parent).get_children().map(func(n): return n.name)


func test_guard_to_room() -> void:
	await fresh()
	for gname in names("Guards"):
		await fresh()
		guards_off()
		acc.global_position = Vector2(-1000, -1000)  # fora do mapa: ninguém o vê
		var g: Node2D = main.get_node("Guards/" + gname)
		await frames(1)
		g.go_to_room("visit")
		check(g.heading_to_room(), gname + " devia ir para a sala")
		var arrived := sim(g, func(): return g.state == g.State.IN_ROOM)
		check(arrived, gname + " não chegou à sala")
		check(main.room_guard == g and not g.visible, gname + " devia estar dentro da sala")
		check(main.tile_of(g.global_position) == main.security_door, gname + " entrou fora da porta")

		# Escondido na sala: não vê nem conta para o aviso.
		acc.global_position = g.global_position + g.facing * 20
		g._physics_process(1.0 / 60.0)
		check(not main.over, gname + " dentro da sala não pode ver o cúmplice")
		acc.global_position = Vector2(-1000, -1000)

		main.guard_leaves()
		check(main.room_guard == null and g.visible)
		var back := sim(g, func(): return g.state == g.State.PATROL)
		check(back, gname + " não voltou à patrulha")
		check(g.global_position == g._point(g._i), gname + " devia retomar a patrulha num ponto da rota")
		check(sim(g, func(): return false, 600) == false and not main.over, gname + " a patrulhar depois de voltar")


func test_second_guard_moves_on() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var g1: Node2D = main.get_node("Guards/Guard1")
	var g2: Node2D = main.get_node("Guards/Guard2")
	await frames(1)
	g1.go_to_room("visit")
	sim(g1, func(): return g1.state == g1.State.IN_ROOM)
	g2.go_to_room("visit")
	var turned_back := sim(g2, func(): return g2.state == g2.State.TRAVEL and not g2.heading_to_room())
	check(turned_back, "o segundo guarda devia seguir caminho")
	check(main.room_guard == g1 and g2.visible, "o primeiro fica na sala, o segundo continua no museu")
	check(sim(g2, func(): return g2.state == g2.State.PATROL), "o segundo devia voltar à patrulha")


# Espera `secs` de tempo de jogo. Cada tick de física = 1/60 s exato (time_scale dava resultados instáveis).
func game_secs(secs: float) -> void:
	await frames(ceili(secs * 60.0))


func answer(pick_best: bool) -> float:
	var rv: Control = main.room_view
	var line: Dictionary = rv._lines[rv._k]
	var best: Array = line.answers[0]
	for a in line.answers:
		if (a[1] < best[1]) == pick_best and a[1] != best[1]:
			best = a
	for b in rv.answers.get_children():
		if b.text == best[0]:
			b.pressed.emit()
			return best[1]
	check(false, "botão da resposta não encontrado: " + best[0])
	return 0.0


func test_dialogue_data() -> void:
	await fresh()
	var qs: Array = main.questions
	for reason in ["visit", "radio", "discovery", "small_talk"]:
		check(qs.any(func(q): return q.reason == reason), "dialogue.json sem perguntas de " + reason)
	for q in qs:
		check(q.answers.size() >= 2, "pergunta com menos de 2 respostas: " + q.text)
		check(q.answers.all(func(a): return a[0] is String and (a[1] is float or a[1] is int)), "resposta mal formada: " + q.text)
		check(q.answers.any(func(a): return a[1] <= 0), "pergunta sem resposta convincente: " + q.text)
	# "Onde está X?": a resposta certa é a câmara onde X está agora.
	var g2: Node2D = main.get_node("Guards/Guard2")
	var w: Dictionary = main.where_is(g2)
	var right := "On %s." % main.cam_label(main.room_of(g2.global_position))
	check(w.answers.filter(func(a): return a[0] == right and a[1] < 0).size() == 1, "onde-está: falta a resposta certa")
	check(w.answers.filter(func(a): return a[1] > 0).size() == 2, "onde-está: devia ter 2 erradas")
	var g1: Node2D = main.get_node("Guards/Guard1")
	g1.reason = "visit"
	var conv: Array = main.conversation(g1)
	check(conv.size() == 2, "conversa devia ter 2 perguntas")
	check(qs.any(func(q): return q.reason == "visit" and q.text == conv[0].text), "1ª pergunta devia ser do motivo da visita")
	g1.reason = "discovery"
	g1.found_piece = "Ruby Scarab"
	check("Ruby Scarab" in main.conversation(g1)[0].text, "{piece} devia ser substituído")
	# Nomes como "The Golden Duck" não podem dar "the The".
	for p in main.get_node("Pieces").get_children():
		g1.found_piece = p.title
		for q in main.questions.filter(func(q): return q.reason == "discovery"):
			var txt: String = main._fill(q, g1).text
			check(not "the the" in txt.to_lower(), "texto com 'the the': " + txt)
	g1.reason = ""
	check(main.conversation(g1).size() == 2, "motivo desconhecido: usa perguntas de visita, mas tem 2 perguntas")


func test_room_flow() -> void:
	await fresh()
	guards_off()
	var g: Node2D = main.get_node("Guards/Guard1")
	var door: Label = main.get_node("HUD/Door")
	g.reason = "visit"
	main.guard_at_door(g)
	await frames(1)
	check(main.room_phase == "knock" and door.text == "*knock knock*", "devia bater à porta")
	await press("turn_around")
	check(main.room_phase == "knock", "durante o knock ainda não se vira")
	await game_secs(2.5)
	check(main.room_phase == "knock" and main.suspicion == 0.0, "os 3 s do knock não dão suspeita")
	await game_secs(0.7)
	check(main.room_phase == "waiting" and "[Space]" in door.text, "depois do knock o guarda espera")

	# Ignorar sobe a suspeita; guiar o cúmplice ao mesmo tempo sobe mais depressa.
	var s0: float = main.suspicion
	await game_secs(1.0)
	var idle_rate: float = main.suspicion - s0
	check(idle_rate > main.IGNORE_RATE * 0.7 and idle_rate < main.IGNORE_RATE * 1.3, "ignorar: ~%s/s, deu %s" % [main.IGNORE_RATE, idle_rate])
	Input.action_press("move_up")
	s0 = main.suspicion
	await game_secs(1.0)
	Input.action_release("move_up")
	var talk_rate: float = main.suspicion - s0
	check(talk_rate > idle_rate + main.TALK_RATE * 0.7, "falar sozinho devia somar ~%s/s, deu %s" % [main.TALK_RATE, talk_rate - idle_rate])

	# Virar: cego, cúmplice parado, sem mapa nem aviso, suspeita parada.
	await press("turn_around")
	check(main.room_phase == "talking" and main.room_view.visible, "Space devia virar para o guarda")
	# Carregar outra vez em Space (para virar) não pode escolher a resposta selecionada.
	await frames(2)
	var k0: int = main.room_view._k
	var sp := InputEventKey.new()
	sp.keycode = KEY_SPACE
	sp.physical_keycode = KEY_SPACE
	sp.pressed = true
	Input.parse_input_event(sp)
	await frames(2)
	sp = sp.duplicate()
	sp.pressed = false
	Input.parse_input_event(sp)
	await frames(2)
	check(main.room_view.get_viewport().gui_get_focus_owner() != null, "teste: a resposta devia estar selecionada")
	check(main.room_view._k == k0, "Space a meio da conversa escolheu uma resposta")
	var p0 := acc.global_position
	Input.action_press("move_right")
	await frames(10)
	Input.action_release("move_right")
	check(acc.global_position == p0, "a conversar, o cúmplice não se mexe")
	await press("cctv_map")
	check(not main.map.visible, "a conversar não se abre o mapa")
	s0 = main.suspicion
	await game_secs(1.0)
	check(main.suspicion == s0, "a conversar, a suspeita não sobe por ignorar")

	# Respostas convincentes baixam, as más sobem.
	s0 = main.suspicion
	var d1 := answer(true)
	check(is_equal_approx(main.suspicion, clampf(s0 + d1, 0, 100)), "resposta devia mudar a suspeita em %s" % d1)
	s0 = main.suspicion
	var d2 := answer(false)
	check(d2 > 0 and is_equal_approx(main.suspicion, s0 + d2), "resposta má devia subir a suspeita")
	check(main.room_view.answers.get_child_count() == 1, "no fim só há [Continue]")
	main.room_view.answers.get_child(0).pressed.emit()
	await frames(2)
	check(not main.room_view.visible and main.room_phase == "" and main.room_guard == null, "fim da conversa")
	check(g.visible and g.state == g.State.TRAVEL and not g.heading_to_room(), "o guarda sai e volta à patrulha")
	check(main.active_room == main.room_of(acc.global_position), "volta à câmara do cúmplice")
	check(main.get_node("HUD/Door").text == "")


# A conversar, setas + Enter escolhem a resposta (o Space não, ver test_room_flow).
func test_enter_answers() -> void:
	await fresh()
	guards_off()
	main.guard_at_door(main.get_node("Guards/Guard1"))
	main.room_phase = "waiting"
	main.turn_around()
	await frames(2)
	for down in [true, false]:
		var e := InputEventKey.new()
		e.keycode = KEY_ENTER
		e.physical_keycode = KEY_ENTER
		e.pressed = down
		Input.parse_input_event(e)
		await frames(2)
	check(main.room_view._k == 1, "Enter devia escolher a resposta selecionada")


func test_endings() -> void:
	var msg := func(): return main.get_node("HUD/Msg").text
	await fresh()
	guards_off()
	main.caught()
	check("EMPTY POCKETS" in msg.call(), "sem guarda na sala: Empty Pockets")

	await fresh()
	guards_off()
	main.guard_at_door(main.get_node("Guards/Guard1"))
	main.caught()
	check("BUSTED" in msg.call(), "guarda à porta: Busted")

	await fresh()
	guards_off()
	main.guard_at_door(main.get_node("Guards/Guard1"))
	main.room_phase = "waiting"
	main.turn_around()
	main.caught()
	check("BUSTED" in msg.call() and not main.room_view.visible, "a conversar: Busted, e mostra a captura")

	await fresh()
	guards_off()
	main.add_suspicion(150)
	check(main.over and "cover is blown" in msg.call() and main.suspicion == 100.0, "suspeita a 100%: Busted")


func test_visits() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var gs := main.get_node("Guards").get_children()
	main.send_visit()
	check(gs.filter(func(g): return g.heading_to_room()).size() == 1, "uma visita = um guarda a caminho")
	main.send_visit()
	check(gs.filter(func(g): return g.heading_to_room()).size() == 1, "não manda outro enquanto um vai a caminho")
	var g: Node2D = gs.filter(func(g): return g.heading_to_room())[0]
	sim(g, func(): return g.state == g.State.IN_ROOM)
	main.send_visit()
	check(gs.filter(func(o): return o.heading_to_room()).size() == 0, "não manda outro com a sala ocupada")
	# O temporizador dispara sozinho.
	await fresh()
	main._visit_t = 0.01
	await frames(3)
	check(main.get_node("Guards").get_children().any(func(o): return o.heading_to_room()), "o temporizador devia mandar uma visita")


func click_world(p: Vector2) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = MOUSE_BUTTON_LEFT
	e.pressed = true
	e.position = main.get_canvas_transform() * p
	main._unhandled_input(e)


func test_radio() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var g1: Node2D = main.get_node("Guards/Guard1")
	var g2: Node2D = main.get_node("Guards/Guard2")
	var btn: Button = main.get_node("HUD/Radio")
	main.active_room = main.room_of(g1.global_position)
	await frames(2)  # a câmara atualiza a transformação do ecrã

	click_world(g1.global_position + Vector2(30, 0))
	check(not btn.visible, "clicar no vazio não abre o rádio")
	click_world(g1.global_position + Vector2(3, 2))
	check(btn.visible and not btn.disabled and "Frank" in btn.text, "clicar no guarda abre o botão de rádio")
	click_world(g1.global_position + Vector2(40, 40))
	check(not btn.visible, "clicar fora fecha o botão")
	click_world(g1.global_position)
	btn.pressed.emit()
	check(g1.heading_to_room() and g1.reason == "radio", "o guarda chamado vai à sala")
	check(not btn.visible, "o botão fecha depois de chamar")

	# Um de cada vez.
	main.active_room = main.room_of(g2.global_position)
	await frames(2)
	click_world(g2.global_position)
	check(btn.visible and btn.disabled and btn.text == "Radio busy", "com um guarda chamado, o rádio está ocupado")
	btn.pressed.emit()
	check(not g2.heading_to_room(), "rádio ocupado: o segundo não vai")
	check(main.guard_at_screen(main.get_canvas_transform() * g1.global_position) == null, "só se clica em guardas da câmara ativa")

	# Chega, pergunta pelo rádio, sai -> rádio livre outra vez.
	sim(g1, func(): return g1.state == g1.State.IN_ROOM)
	var conv: Array = main.conversation(g1)
	check(main.questions.any(func(q): return q.reason == "radio" and q.text == conv[0].text), "chamado pelo rádio: pergunta de rádio")
	check(main.radio_busy(), "ocupado enquanto ele está na sala")
	main.guard_leaves()
	check(not main.radio_busy(), "depois de sair, o rádio fica livre")
	click_world(g2.global_position)
	check(btn.visible and not btn.disabled, "rádio livre: já se pode chamar outro")

	# Com o mapa aberto ou a conversar, cliques não chamam ninguém.
	btn.hide()
	await press("cctv_map")
	click_world(g2.global_position)
	check(not btn.visible, "com o mapa aberto não se usa o rádio")
	await press("cctv_map")
	main.guard_at_door(g1)
	main.room_phase = "waiting"
	main.turn_around()
	click_world(g2.global_position)
	check(not btn.visible, "a conversar não se usa o rádio")


# Põe o guarda a 40 px da peça, virado para ela, do lado de dentro do bloco.
func face_piece(g: Node2D, p: Node2D) -> void:
	var c: Vector2 = (Vector2(main.room_of(p.global_position)) + Vector2(0.5, 0.5)) * Vector2(main.ROOM * main.TILE)
	var dir := p.global_position.direction_to(c)
	g.global_position = p.global_position + dir * 40
	g.facing = -dir


func test_discovery() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var t: Node2D = main.targets[0]
	var other: Node2D = main.targets[1]
	var g: Node2D = main.get_node("Guards/Guard1")
	var n_guards: int = main.get_node("Guards").get_child_count()

	face_piece(g, other)
	g._look()
	check(not other.discovered and main.discoveries == 0, "expositor cheio não é descoberta")

	main.steal(t)
	face_piece(g, t)
	g._look()
	check(t.discovered and main.discoveries == 1, "guarda devia descobrir o expositor vazio")
	check(is_equal_approx(main.suspicion, main.DISCOVERY_SUSPICION), "descoberta sobe a suspeita")
	check(main.alert == 1.0, "descoberta sobe o alerta")
	check(g.heading_to_room() and g.reason == "discovery" and g.found_piece == t.title, "quem descobre vai à sala falar disso")
	check(t.title in main.conversation(g)[0].text, "a conversa fala da peça")
	check(main.get_node("HUD/News").visible and t.title in main.get_node("HUD/News").text, "aviso de descoberta no ecrã")
	check(main.get_node("Guards").get_child_count() == n_guards + 1, "chega um reforço")
	var r: Node2D = main.get_node("Guards").get_child(n_guards)
	check(r.visible and r.state == r.State.TRAVEL and main.tile_of(r.global_position) == main.entrance, "o reforço entra pela entrada principal")
	g._look()
	check(main.discoveries == 1, "a mesma peça não se descobre duas vezes")

	# Alerta: mais rápido e mais longe.
	check(is_equal_approx(g.sight(), g.view_range * (1.0 + main.ALERT_SIGHT)), "alerta aumenta o alcance")
	var g3: Node2D = main.get_node("Guards/Guard3")
	var p0: Vector2 = g3.global_position
	g3._step(p0 + Vector2(10000, 0), 1.0)  # destino longe: anda exatamente 1 s
	check(is_equal_approx(p0.distance_to(g3.global_position), g3.speed * (1.0 + main.ALERT_SPEED)), "alerta aumenta a velocidade")

	# Esgotar a reserva não dá erro.
	for k in 3:
		var pc: Node2D = main.targets[min(k + 1, main.targets.size() - 1)]
		pc.stolen = true
		pc.discovered = false
		main.discover(pc, main.get_node("Guards/Guard2"))
	check(main.get_node("Reserve").get_child_count() == 0, "reserva esgotada")
	check(main.alert == 4.0)


func test_discovery_needs_line_of_sight() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var clown: Node2D = main.get_node("Pieces/SadClown")  # bloco 02, encostado à parede de baixo
	if not clown in main.targets:
		main.targets.append(clown)
		clown.target = true
	main.steal(clown)
	var g: Node2D = main.get_node("Guards/Guard1")
	g.global_position = main.tile_center(Vector2i(45, 18))  # bloco 05, do outro lado da parede
	g.facing = Vector2.UP
	check(g.global_position.distance_to(clown.global_position) < g.sight(), "teste: a peça tem de estar ao alcance")
	g._look()
	check(not clown.discovered, "a parede tapa a lanterna: sem descoberta")


func test_alert_decay() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	main.alert = 2.0
	main.discoveries = 1
	await game_secs(1.0)
	check(main.alert == 2.0, "antes de CALM_TIME o alerta não desce")
	main._calm_t = main.CALM_TIME + 1.0
	await game_secs(1.0)
	check(main.alert < 2.0 and main.alert > 2.0 - main.ALERT_DECAY * 1.5, "depois de calmo, desce devagar")
	main.alert = main.ALERT_FLOOR + 0.01
	await game_secs(2.0)
	check(is_equal_approx(main.alert, main.ALERT_FLOOR), "nunca desce abaixo do mínimo deixado pelas descobertas")


func test_reinforcements() -> void:
	await fresh()
	for rname in names("Reserve"):
		await fresh()
		guards_off()
		acc.global_position = Vector2(-1000, -1000)
		var r: Node2D = main.get_node("Reserve/" + rname)
		r.reparent(main.get_node("Guards"))
		r.process_mode = Node.PROCESS_MODE_DISABLED  # simulado à mão
		r.arrive_as_reinforcement()
		check(sim(r, func(): return r.state == r.State.PATROL), rname + " não chegou à patrulha desde a entrada")
		check(sim(r, func(): return false, 900) == false and not main.over, rname + " a patrulhar")
		r.go_to_room("visit")
		check(sim(r, func(): return r.state == r.State.IN_ROOM), rname + " não chega à sala de segurança")


# Durante a conversa o museu continua: um guarda que passe pelo cúmplice apanha-o -> Busted.
func test_world_runs_while_talking() -> void:
	await fresh()
	var frank: Node2D = main.get_node("Guards/Guard1")
	var dolores: Node2D = main.get_node("Guards/Guard2")
	acc.global_position = main.tile_center(Vector2i(75, 20))  # no caminho da Dolores (75,4)->(75,25)
	main.guard_at_door(frank)
	main.room_phase = "waiting"
	main.turn_around()
	var d0: Vector2 = dolores.global_position
	for i in 60 * 30:
		await physics_frame
		if main.over:
			break
	check(dolores.global_position != d0, "a conversar, os outros guardas continuam a patrulhar")
	check(main.over and "BUSTED" in main.get_node("HUD/Msg").text, "apanhado durante a conversa devia dar Busted")
	check(not main.room_view.visible, "a captura fecha a vista da sala para se ver o que aconteceu")


func test_piece_is_solid() -> void:
	await fresh()
	guards_off()
	var t: Node2D = main.targets[0]
	var side := beside(t)
	put_acc(side)
	var dir := side.direction_to(t.global_position)
	Input.action_press("move_right" if dir.x > 0.5 else "move_left" if dir.x < -0.5 else "move_down" if dir.y > 0 else "move_up")
	await frames(30)
	for a in ["move_right", "move_left", "move_down", "move_up"]:
		Input.action_release(a)
	var still_same_side: bool = (acc.global_position - t.global_position).dot(side - t.global_position) > 0
	check(still_same_side and acc.global_position.distance_to(t.global_position) >= 11.5, "cúmplice atravessou o expositor")
	check(main.piece_near(acc.global_position) == t, "encostado ao expositor ainda chega para roubar")


func test_exit() -> void:
	await fresh()
	guards_off()
	var msg: Label = main.get_node("HUD/Msg")
	put_acc(main.exit_pos())
	await frames(2)
	check(not main.over, "sem peças a saída não termina o assalto")
	check(msg.text == "Steal everything first", "devia avisar que faltam peças")
	main.active_room = Vector2i(0, 0)
	await frames(2)
	check(msg.text == "", "aviso da saída não pode ficar preso noutra câmara")

	put_acc(main.exit_pos() + Vector2(-60, 0))
	for t in main.targets:
		main.steal(t)
	await frames(2)
	check(not main.over, "longe da saída ainda não ganhou")
	# Andar até à saída com as teclas, não por teletransporte.
	Input.action_press("move_right")
	await frames(60)
	Input.action_release("move_right")
	check(main.over and "HEIST COMPLETE" in msg.text, "devia ganhar ao chegar à saída")

	# Depois de ganhar, um guarda já não apanha.
	var g: Node2D = main.get_node("Guards/Guard1")
	g.global_position = acc.global_position + Vector2(-30, 0)
	g.facing = Vector2.RIGHT
	g._look()
	check("HEIST COMPLETE" in msg.text, "captura depois da vitória não pode contar")


func test_warning() -> void:
	await fresh()
	guards_off()
	var g: Node2D = main.get_node("Guards/Guard1")
	var spot: Vector2 = Vector2(40.5, 15.5) * main.TILE  # bloco 02, junto à parede de baixo
	put_acc(spot)
	g.global_position = spot + Vector2(0, -60)
	await frames(2)
	check(not main.danger, "a ver o cúmplice não há aviso")

	main.active_room = Vector2i(2, 1)
	await frames(2)
	check(main.danger, "guarda perto e cúmplice noutra câmara: aviso")
	check("CAM 02" in main.get_node("HUD/Warn").text, "aviso devia dizer a câmara do cúmplice")

	g.global_position = spot + Vector2(0, -(main.WARN_DIST + 10))
	await frames(2)
	check(not main.danger, "guarda longe: sem aviso")

	# Bloco 05 fica por baixo do 02 mas sem porta: perto, mas do outro lado da parede.
	g.global_position = Vector2(40.5, 18.5) * main.TILE
	check(main.room_of(g.global_position) == Vector2i(1, 1))
	await frames(2)
	check(not main.danger, "guarda atrás da parede, sem porta: sem aviso")

	# Bloco 01 tem porta para o 02: perto e ligado -> aviso.
	put_acc(Vector2(31.5, 8.5) * main.TILE)
	main.active_room = Vector2i(2, 1)
	g.global_position = Vector2(27.5, 8.5) * main.TILE
	check(main.room_of(g.global_position) == Vector2i(0, 0))
	await frames(2)
	check(main.danger, "guarda no bloco ao lado, com porta: aviso")
	put_acc(spot)

	g.global_position = spot + Vector2(0, -60)
	main.active_room = main.room_of(spot)
	await press("cctv_map")
	check(main.danger, "mapa aberto também conta como não estar a ver")
	await press("cctv_map")
	await frames(2)
	check(not main.danger)

	main.caught()
	main.active_room = Vector2i(2, 1)  # força "não estar a ver" depois do fim
	await frames(2)
	check(not main.danger and not main.get_node("HUD/Warn").visible, "depois de acabar não há aviso")


func test_museum() -> void:
	await fresh()
	check(main.room_of(Vector2(500, 10)) == Vector2i(1, 0))
	check(not main.solid.has(Vector2i(30, 8)), "porta (0,0)-(1,0) devia estar aberta")
	check(main.solid.has(Vector2i(30, 2)), "parede devia existir")
	# As portas deduzidas dos tiles são as do protótipo.
	var expected := [[Vector2i(0, 0), Vector2i(1, 0)], [Vector2i(1, 0), Vector2i(2, 0)], [Vector2i(0, 0), Vector2i(0, 1)],
			[Vector2i(2, 0), Vector2i(2, 1)], [Vector2i(0, 1), Vector2i(1, 1)], [Vector2i(1, 1), Vector2i(2, 1)]]
	check(main.doors.size() == expected.size() and expected.all(func(d): return d in main.doors), "portas deduzidas erradas: %s" % [main.doors])
	await test_level()


# Validações de qualquer mapa.
func test_level() -> void:
	await fresh()
	var area := Rect2i(Vector2i.ZERO, main.grid * main.ROOM)
	for d in main.doors:
		check(d[0] in [d[1] + Vector2i.LEFT, d[1] + Vector2i.UP], "porta %s: o 1º bloco tem de estar à esquerda/acima do 2º" % [d])
	# Tiles: tudo pintado, nada fora da grelha, contorno do museu fechado.
	var walls: TileMapLayer = main.get_node("Walls")
	var holes := 0
	for x in area.size.x:
		for y in area.size.y:
			if walls.get_cell_source_id(Vector2i(x, y)) == -1:
				holes += 1
	check(holes == 0, "%d tiles por pintar dentro do museu" % holes)
	check(walls.get_used_cells().all(func(t): return area.has_point(t)), "tiles pintados fora da grelha")
	var open_edge := []
	for x in area.size.x:
		for t in [Vector2i(x, 0), Vector2i(x, area.size.y - 1)]:
			if not main.solid.has(t):
				open_edge.append(t)
	for y in area.size.y:
		for t in [Vector2i(0, y), Vector2i(area.size.x - 1, y)]:
			if not main.solid.has(t):
				open_edge.append(t)
	check(open_edge.is_empty(), "o contorno do museu tem aberturas: %s" % [open_edge])
	for t in [main.exit, main.security_door, main.entrance]:
		check(area.has_point(t) and not main.solid.has(t), "saída/entrada/sala dentro de parede ou fora do mapa: %s" % t)
	check(main.solid.has(main.security_door + Vector2i.DOWN), "a porta da sala de segurança tem de estar junto a uma parede de baixo")
	var seen_titles := {}
	for p in main.get_node("Pieces").get_children():
		check(not main.solid.has(tile(p.global_position)), "peça dentro de parede: " + p.title)
		check(not seen_titles.has(p.title), "título repetido: " + p.title)
		seen_titles[p.title] = true
	check(main.get_node("Pieces").get_child_count() >= main.objective_count, "peças a menos para os objetivos")
	# Nomes das salas: cabem na célula do mapa e o HUD não pisa a barra de suspeita.
	var font: Font = main.map.get_theme_default_font()
	var hud_room: float = main.get_node("HUD/SuspicionLabel").position.x
	for r in main.room_names:
		check(Rect2i(Vector2i.ZERO, main.grid).has_point(r), "nome de sala num bloco fora da grelha: %s" % r)
		check(font.get_string_size(main.map.title(r), HORIZONTAL_ALIGNMENT_LEFT, -1, main.map.NAME_SIZE).x <= main.map.CELL.x - 6, "nome não cabe no mapa: " + main.map.title(r))
		main.active_room = r
		var cam: Label = main.get_node("HUD/Cam")
		check(cam.position.x + font.get_string_size(cam.text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x < hud_room - 4, "texto da câmara pisa a suspeita: " + cam.text)
	await frames(30)
	check(not main.over, "não devia ser apanhado no início")


# Pontos ao longo da patrulha, virados para onde o guarda anda: [posição, direção].
func patrol_samples(g: Node2D) -> Array:
	var out := []
	var n: int = g.patrol.size()
	for i in n:
		var a: Vector2 = g._point(i)
		var b: Vector2 = g._point((i + 1) % n)
		for s in ceili(a.distance_to(b) / 8.0):
			out.append([a.lerp(b, s * 8.0 / a.distance_to(b)), a.direction_to(b)])
	return out


# Cada peça é vista por alguma patrulha: senão, roubá-la nunca seria descoberto.
func test_pieces_seen() -> void:
	await fresh()
	guards_off()
	var space: PhysicsDirectSpaceState2D = main.get_world_2d().direct_space_state
	var samples := {}
	for g in main.get_node("Guards").get_children():
		samples[g] = patrol_samples(g)
	for p in main.get_node("Pieces").get_children():
		var seen := false
		for g in samples:
			for s in samples[g]:
				g.global_position = s[0]
				g.facing = s[1]
				if g.sees(p.global_position, space):
					seen = true
					break
			if seen:
				break
		check(seen, "%s: nenhuma patrulha vê a peça %s em %s" % [level.get_file(), p.title, tile(p.global_position)])


# Cada bloco tem pelo menos 2 guardas a patrulhar: um ir à sala de segurança nunca deixa uma zona vazia.
func test_coverage() -> void:
	await fresh()
	var count := {}
	for g in main.get_node("Guards").get_children():
		var rooms := {}
		for s in patrol_samples(g):
			rooms[main.room_of(s[0])] = true
		for r in rooms:
			count[r] = count.get(r, 0) + 1
	for x in main.grid.x:
		for y in main.grid.y:
			check(count.get(Vector2i(x, y), 0) >= 2, "bloco CAM %02d patrulhado por %d guarda(s)" % [main.cam_number(Vector2i(x, y)), count.get(Vector2i(x, y), 0)])


# Cúmplice parado no sítio inicial (sem visitas à sala): ninguém o vê durante 2 min.
func test_start_safe() -> void:
	await fresh()
	guards_off()
	main._visit_t = INF
	var gs := main.get_node("Guards").get_children()
	for i in 120 * 60:
		for g in gs:
			g._physics_process(1.0 / 60.0)
		if main.over:
			break
	check(not main.over, "o cúmplice é apanhado parado no início: " + main.get_node("HUD/Msg").text)


func test_map() -> void:
	await fresh()
	await frames(60)  # os guardas começam com 1 s de pausa no primeiro ponto
	var g1: Node2D = main.get_node("Guards/Guard1")
	Input.action_press("move_right")
	var x0 := acc.global_position.x
	await frames(10)
	check(acc.global_position.x > x0, "cúmplice devia mexer-se")

	await press("cctv_map")
	check(main.map.visible, "Tab devia abrir o mapa")
	x0 = acc.global_position.x
	var gp := g1.global_position
	await frames(30)
	check(acc.global_position.x == x0, "com o mapa aberto o cúmplice não se mexe")
	check(g1.global_position != gp, "guardas continuam com o mapa aberto")
	check(main.map.cell(Vector2i(0, 0)).has_point(main.map.to_map(acc.global_position)), "ponto do cúmplice no bloco certo")
	await press("cctv_map")
	check(not main.map.visible, "Tab devia fechar o mapa")

	await press("cctv_map")
	click_cam(Vector2i(2, 1))
	check(main.active_room == Vector2i(2, 1), "clique devia trocar para a câmara 06")
	check(not main.map.visible, "clique devia fechar o mapa")

	x0 = acc.global_position.x
	await frames(10)
	check(acc.global_position.x == x0, "noutra câmara o cúmplice não se mexe")
	await press("cctv_map")
	click_cam(Vector2i(0, 0))
	await frames(10)
	check(acc.global_position.x > x0, "de volta à câmara dele, mexe-se outra vez")
	Input.action_release("move_right")


func test_objectives() -> void:
	await fresh()
	var pieces := main.get_node("Pieces").get_children()
	check(main.targets.size() == mini(main.objective_count, pieces.size()), "nº de objetivos errado")
	var seen := {}
	for t in main.targets:
		check(t.target and not t.stolen)
		check(not seen.has(t), "objetivo repetido")
		seen[t] = true
		check(("[ ] " + t.title) in main.get_node("HUD/Objectives").text, "lista sem " + t.title)
	check(pieces.filter(func(p): return not p.target).size() == pieces.size() - main.targets.size())
	var list: Label = main.get_node("HUD/Objectives")
	check(not list.visible, "a lista começa fechada")
	await press("objectives")
	check(list.visible, "L devia mostrar a lista")
	await press("objectives")
	check(not list.visible, "L devia esconder a lista")


func test_steal() -> void:
	await fresh()
	guards_off()
	var t: Node2D = main.targets[0]
	put_acc(beside(t))
	await tap("interact")
	check(acc.stealing == t, "E perto do alvo devia começar o roubo")

	# Imóvel durante o roubo, e o roubo continua mesmo noutra câmara.
	Input.action_press("move_right")
	var p0 := acc.global_position
	await frames(20)
	check(acc.global_position == p0, "imóvel durante o roubo")
	main.active_room = Vector2i(2, 1) if main.room_of(p0) != Vector2i(2, 1) else Vector2i(0, 0)
	await frames(90)  # total ~1.83 s a 60 Hz
	check(t.stolen, "roubo devia terminar mesmo noutra câmara")
	check(acc.stealing == null)
	check(("[x] " + t.title) in main.get_node("HUD/Objectives").text, "objetivo devia ficar marcado")
	check(not main.over, "roubar não dispara alarme")
	Input.action_release("move_right")

	# Não começa cedo demais: 1.75 s mínimo.
	var t2: Node2D = main.targets[1]
	put_acc(beside(t2))
	await tap("interact")
	await frames(90)  # ~1.5 s
	check(not t2.stolen, "roubo não pode acabar antes de 1.75 s")
	await frames(30)
	check(t2.stolen)

	# E num alvo já roubado, numa peça que não é alvo, ou longe: nada.
	put_acc(beside(t))
	await tap("interact")
	check(acc.stealing == null, "alvo já roubado não se rouba outra vez")
	var other: Node2D = main.get_node("Pieces").get_children().filter(func(p): return not p.target)[0]
	put_acc(beside(other))
	await tap("interact")
	check(acc.stealing == null and not other.stolen, "peça fora da lista não se rouba")
	check(main.piece_near(main.targets[2].global_position + Vector2(main.STEAL_REACH + 1, 0)) == null)

	# E com o mapa aberto: nada.
	put_acc(beside(main.targets[2]))
	await press("cctv_map")
	await tap("interact")
	check(acc.stealing == null, "com o mapa aberto não se rouba")
	await press("cctv_map")

	check(not main.all_stolen())
	await tap("interact")
	await frames(110)
	check(main.all_stolen(), "todos os objetivos roubados")


func test_caught_while_stealing() -> void:
	await fresh()
	guards_off()
	var t: Node2D = main.targets[0]
	put_acc(beside(t))
	await tap("interact")
	await frames(10)
	var g: Node2D = main.get_node("Guards/Guard1")
	var room_center := (Vector2(main.room_of(acc.global_position)) + Vector2(0.5, 0.5)) * Vector2(main.ROOM * main.TILE)
	var dir := acc.global_position.direction_to(room_center)
	g.global_position = acc.global_position + dir * 40
	g.facing = -dir
	g._look()
	check(main.over, "guarda devia apanhar durante o roubo")
	await frames(120)
	check(not t.stolen, "roubo interrompido pela captura")


func test_detection() -> void:
	await fresh()
	var g1: Node2D = main.get_node("Guards/Guard1")
	put_acc(g1.global_position - g1.facing * 40)
	await frames(2)
	check(not main.over, "guarda não devia ver para trás")
	await press("cctv_map")
	acc.global_position = g1.global_position + g1.facing * 40
	await frames(2)
	check(main.over, "guarda devia ver o cúmplice à frente")
	check(main.active_room == main.room_of(acc.global_position), "câmara salta para a captura")
	check(not main.map.visible, "captura fecha o mapa")
	await press("cctv_map")
	check(not main.map.visible, "depois de apanhado o mapa não abre")
