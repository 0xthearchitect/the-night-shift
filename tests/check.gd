extends SceneTree
# godot --headless -s tests/check.gd

const ThiefBot := preload("res://dev/thief_bot.gd")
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
	await process_frame  # o Input só entrega o evento no frame seguinte; os frames de física podem vir antes
	await process_frame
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
	await test_brain_map()
	await test_brain_line_of_sight()
	await test_brain_covers_everything()
	await test_brain_finds_stolen_piece()
	await test_brain_room_visits()
	await test_brain_start_grace()
	await test_brain_drops_pointless_trip()
	await test_one_searcher_per_room()
	await test_territory()
	await test_territory_by_role()
	await test_guards_stay_apart()
	await test_roles_behave_differently()
	await test_role_rules()
	await test_doorman_visits_the_room()
	await test_role_dialogue()
	await test_bot_sees_only_active_camera()
	await test_bot_danger_follows_alert()
	await test_bot_leaves_the_beam()
	await test_bots_win_empty_museum()
	await test_routes_link_the_stops()
	await test_alarm_after_discovery()
	await test_difficulties()
	await test_notice_margin()
	await test_desk_radio()
	await test_reports_wait_their_turn()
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
		check(main.smart_guards or g.global_position == g._point(g._i), gname + " devia retomar a patrulha num ponto da rota")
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
	# Uns segundos de tolerância à porta, e só depois a suspeita começa a subir.
	await game_secs(main.DOOR_GRACE - 0.6)
	check(main.suspicion == 0.0, "nos primeiros segundos à porta o guarda ainda não estranha")
	await game_secs(0.6)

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
	# Passar o rato por cima muda a escolha: só uma resposta fica acesa.
	var bs: Array = main.room_view.answers.get_children()
	bs[-1].mouse_entered.emit()
	await frames(1)
	check(bs[-1].has_focus() and not bs[0].has_focus(), "o rato devia mudar a resposta escolhida")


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
	main._visit_t = 1.0
	btn.pressed.emit()
	check(g1.heading_to_room() and g1.reason == "radio", "o guarda chamado vai à sala")
	check(main._visit_t >= main.VISIT_EVERY.x, "a chamada conta como a visita de rotina")
	check(not btn.visible, "o botão fecha depois de chamar")

	# Um de cada vez.
	main.active_room = main.room_of(g2.global_position)
	await frames(2)
	click_world(g2.global_position)
	check(btn.visible and btn.disabled and btn.text == "Radio busy", "com um guarda chamado, o rádio está ocupado")
	btn.pressed.emit()
	check(not g2.heading_to_room(), "rádio ocupado: o segundo não vai")
	check(main.guard_at_screen(main.get_canvas_transform() * g1.global_position) == null, "só se clica em guardas da câmara ativa")
	main.active_room = main.room_of(g1.global_position)
	check(main.guard_at_screen(main.get_canvas_transform() * (g1.global_position + Vector2(0, -28))) == g1, "clicar na cabeça do guarda também o escolhe")
	check(main.guard_at_screen(main.get_canvas_transform() * (g1.global_position + Vector2(40, 0))) == null, "ao lado do guarda não é o guarda")
	main.active_room = main.room_of(g2.global_position)

	# Chega, pergunta pelo rádio, sai -> rádio livre outra vez.
	sim(g1, func(): return g1.state == g1.State.IN_ROOM)
	var conv: Array = main.conversation(g1)
	check(main.questions.any(func(q): return q.reason == "radio" and q.text == conv[0].text), "chamado pelo rádio: pergunta de rádio")
	check(conv.size() == 1, "chamado pelo rádio: só uma fala")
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
	# O quadro e o cofre estão pendurados na parede (piece_minigame.gd): não têm expositor no chão.
	var t: Node2D = main.targets.filter(func(p): return p.collision_layer != 0)[0]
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
	check(main.targets.all(func(t): return t.title in msg.text), "o balanço da vitória lista as peças")

	# Tecla largada noutro separador: ao perder o foco, o jogo larga-a também.
	Input.action_press("move_left")
	main.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	check(not Input.is_action_pressed("move_left"), "perder o foco tem de largar as direções")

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
	# Tiles: salas todas pintadas, nada fora da grelha, nenhum chão encostado ao vazio (museu fechado).
	var walls: TileMapLayer = main.get_node("Walls")
	var holes := 0
	for r in main.rooms:
		for x in main.ROOM.x:
			for y in main.ROOM.y:
				if walls.get_cell_source_id(r * main.ROOM + Vector2i(x, y)) == -1:
					holes += 1
	check(holes == 0, "%d tiles por pintar dentro das salas" % holes)
	check(walls.get_used_cells().all(func(t): return area.has_point(t)), "tiles pintados fora da grelha")
	var open_edge := []
	for t in walls.get_used_cells():
		if not main.solid.has(t):
			for d in DIRS:
				if walls.get_cell_source_id(t + d) == -1:
					open_edge.append(t)
	check(open_edge.is_empty(), "chão encostado ao vazio (o cúmplice sairia do museu): %s" % [open_edge.slice(0, 5)])
	check(main.rooms.size() >= 2, "o mapa precisa de salas pintadas")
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
		check(r in main.rooms, "nome para um bloco que não é sala: %s" % r)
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

	# Com a direção carregada noutra câmara, a imagem salta para a dele e ele mexe-se.
	x0 = acc.global_position.x
	await frames(10)
	check(main.active_room == main.room_of(acc.global_position), "WASD noutra câmara devia voltar à dele")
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


# --- IA dos guardas (guard_brain.gd). Os testes dizem respeito ao museu, onde ela está ligada.
func sim_shift(seconds: float, each_tick := Callable()) -> void:
	var dt := 1.0 / 20.0
	for i in int(seconds / dt):
		main._physics_process(dt)
		for g in main.get_node("Guards").get_children():
			g._physics_process(dt)
		if each_tick.is_valid() and each_tick.call():
			return
		if main.room_phase == "waiting":
			main.guard_leaves()


func test_brain_map() -> void:
	await fresh()
	var b: RefCounted = main.brain
	check(b != null, "o museu devia ter a IA ligada")
	var covered := {}
	for v in b.vantages:
		check(b.kind[v] != b.PIECE and not main.astar.is_point_solid(b.tiles[v]), "vigia %s não é pisável" % b.tiles[v])
		for j in b.view(v):
			covered[j] = true
	for i in b.tiles.size():
		check(covered.has(i), "nenhuma vigia vê o tile %s" % b.tiles[i])
	# Poucos sítios: se isto crescer, os guardas voltam a parar em todo o lado.
	check(b.vantages.size() < b.tiles.size() / 15, "demasiadas vigias: %d" % b.vantages.size())
	for p in main.get_node("Pieces").get_children():
		check(b.kind[b.tile_index(p.global_position)] == b.PIECE, "%s devia contar como peça" % p.title)


# A memória dos guardas tem de bater certo com o que a lanterna vê mesmo.
func test_brain_line_of_sight() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var b: RefCounted = main.brain
	var g: Node2D = main.get_node("Guards").get_child(0)
	var space: PhysicsDirectSpaceState2D = main.get_world_2d().direct_space_state
	var total := 0
	var wrong := 0
	for v in b.vantages:
		g.global_position = b.center[v]
		var a: Vector2i = b.tiles[v]
		var visible_from := {}
		for j in b.view(v):
			visible_from[j] = true
		for dx in range(-5, 6):
			for dy in range(-5, 6):
				var j: int = b.index.get(a + Vector2i(dx, dy), -1)
				if j < 0 or j == v or dx * dx + dy * dy >= 36:
					continue
				total += 1
				if (g._ray(space, b.center[j]) == b.center[j]) != visible_from.has(j):
					wrong += 1
	check(total > 5000, "amostra pequena demais: %d" % total)
	check(float(wrong) / total < 0.02, "memória e lanterna discordam em %d de %d" % [wrong, total])


func test_brain_covers_everything() -> void:
	await fresh()
	acc.global_position = Vector2(-1000, -1000)
	main._visit_t = INF
	var b: RefCounted = main.brain
	var guards: Array = main.get_node("Guards").get_children()
	var at: Dictionary = {}
	await sim_shift(900.0, func():
		for g in guards:
			at[main.tile_of(g.global_position)] = true
		return false)
	for t in at:
		check(not main.solid.has(t), "um guarda pisou a parede %s" % t)
	var never := 0
	for i in b.tiles.size():
		if b.seen_at[i] < 0.0:
			never += 1
	check(never == 0, "%d tiles sem nenhum olhar em 15 minutos" % never)
	# As funções especializadas deixam cantos para os outros, mas sem ninguém ficar esquecido.
	var late := 0
	for i in b.tiles.size():
		if b.staleness(i) > 2.5:
			late += 1
	check(late < b.tiles.size() / 50, "%d tiles muito fora do prazo" % late)


func test_brain_finds_stolen_piece() -> void:
	await fresh()
	acc.global_position = Vector2(-1000, -1000)
	main._visit_t = INF
	var p: Node2D = main.targets[0]
	p.stolen = true
	await sim_shift(main.brain.revisit[main.brain.tile_index(p.global_position)] * 3.0, func(): return p.discovered)
	check(p.discovered, "ninguém reparou que %s desapareceu" % p.title)
	check(main.alert > 0.0, "a descoberta devia subir o alerta")


func test_brain_room_visits() -> void:
	await fresh()
	acc.global_position = Vector2(-1000, -1000)
	main._visit_t = INF
	await sim_shift(10.0)
	# Todos a meio de uma viagem, nenhum parado: ainda assim alguém tem de ir.
	for o in main.get_node("Guards").get_children():
		o.goal = 0
		o._travel(main.path_to(o.global_position, main.brain.tiles[0]))
	main.send_visit()
	var gs: Array = main.get_node("Guards").get_children().filter(func(g): return g.heading_to_room())
	check(gs.size() == 1, "um guarda a meio de uma ronda também devia poder ir à sala")
	if gs.is_empty():
		return
	var g: Node2D = gs[0]
	check(g.goal == -1, "quem vai à sala larga a vigia")
	await sim_shift(120.0, func(): return g.state == g.State.IN_ROOM)
	check(g.state == g.State.IN_ROOM, "%s não chegou à sala" % g.guard_name)
	main.guard_leaves()
	await sim_shift(5.0)
	check(g.state != g.State.IN_ROOM and g.goal >= 0, "%s devia retomar a ronda ao sair da sala" % g.guard_name)


# O cúmplice parado no início tem de ter tempo para o jogador perceber o que está a acontecer.
func test_brain_start_grace() -> void:
	for run in 5:
		await fresh()
		main._visit_t = INF
		await sim_shift(90.0, func(): return main.over)
		check(not main.over, "cúmplice apanhado parado nos primeiros 90 s")


func test_brain_drops_pointless_trip() -> void:
	await fresh()
	acc.global_position = Vector2(-1000, -1000)
	var b: RefCounted = main.brain
	var g: Node2D = main.get_node("Guards").get_child(0)
	await sim_shift(5.0, func(): return g.goal >= 0 and g._route.size() > 3)
	check(g.goal >= 0 and g._route.size() > 3, "%s devia estar a caminho de uma vigia" % g.guard_name)
	var goal: int = g.goal
	for j in b.view(goal):
		b.seen_at[j] = b.now
	await sim_shift(1.0)
	check(g.goal != goal or g._route.is_empty(), "%s continuou a viagem para uma vigia já vista" % g.guard_name)


# Em cada sala basta um guarda a revistar: o outro vai ser útil noutro lado.
func test_one_searcher_per_room() -> void:
	await fresh()
	acc.global_position = Vector2(-1000, -1000)
	main._visit_t = INF
	var b: RefCounted = main.brain
	var guards: Array = main.get_node("Guards").get_children()
	var by_role := func(r): return guards.filter(func(g): return g.role == r)[0]
	var vault := Vector2i(2, 0)
	var in_vault: Array = Array(b.vantages).filter(func(v): return main.room_of(b.center[v]) == vault)
	var a: Node2D = by_role.call("balanced")
	var other: Node2D = by_role.call("inspector")
	var runner: Node2D = by_role.call("runner")
	var doorman: Node2D = by_role.call("doorman")
	# A sala está muito atrasada: sem a regra, era para lá que ele ia.
	for i in b.tiles.size():
		b.seen_at[i] = b.now - 1000.0 if main.room_of(b.center[i]) == vault else b.now
	for g in guards:
		g.goal = -1
	check(main.room_of(b.center[b.pick(other)]) == vault, "sem dono, a sala atrasada devia ser a escolhida")
	a.goal = in_vault[0]
	check(b.claimed(vault, other), "com um guarda a caminho, a sala tem dono")
	check(not b.claimed(vault, a), "não se bloqueia a si próprio")
	var chosen: int = b.pick(other)
	check(chosen < 0 or main.room_of(b.center[chosen]) != vault, "o segundo guarda devia procurar noutro sítio")
	check(not b.claimed(vault, doorman), "o doorman não fica de fora dos postos")
	# Quem já ia a caminho desiste assim que a sala ganha dono.
	runner.goal = b.hubs[vault]
	check(b.pointless(runner), "o runner devia mudar de destino")
	a.goal = -1
	check(not b.claimed(vault, other), "sem ninguém a caminho, a sala fica livre")
	check(not b.pointless(runner), "com a sala livre, o runner pode continuar")
	# Um turno inteiro: nunca dois de revista na mesma sala, e ninguém fica lá para sempre.
	await fresh()
	acc.global_position = Vector2(-1000, -1000)
	main._visit_t = INF
	b = main.brain
	guards = main.get_node("Guards").get_children()
	var stuck := {}
	var worst := [0.0]
	await sim_shift(600.0, func():
		var holders := {}
		for g in guards:
			if g.goal >= 0 and g.role in ["balanced", "inspector"]:
				var r: Vector2i = main.room_of(b.center[g.goal])
				check(not holders.has(r), "dois guardas de revista em %s" % main.room_names[r])
				holders[r] = true
				# A sala sem saída é onde um guarda preso bloquearia mais.
				if main.doors.filter(func(d): return r in d).size() == 1:
					stuck[g] = stuck.get(g, 0.0) + 0.05
					worst[0] = maxf(worst[0], stuck[g])
					continue
			stuck[g] = 0.0
		return false)
	check(worst[0] < 240.0, "um guarda ficou %d s preso numa sala sem saída" % worst[0])


# Uma sala atrasada chama o guarda mais perto, não todos.
func test_territory() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var b: RefCounted = main.brain
	var guards: Array = main.get_node("Guards").get_children()
	var balanced: Array = guards.filter(func(g): return g.role == "balanced")
	var a: Node2D = balanced[0]
	var c: Node2D = balanced[1]
	var put := func(g: Node2D, r: Vector2i):
		g.global_position = b.center[b.hubs[r]]
		g.goal = -1
	var dock := Vector2i(5, 2)
	var modern := Vector2i(4, 2)
	var grand := Vector2i(3, 2)
	var storage := Vector2i(0, 1)
	var egypt := Vector2i(1, 1)
	check(b.hops[dock][modern] == 1 and b.hops[dock][grand] == 2 and b.hops[storage][dock] > 2, "contagem de portas errada")
	# Os outros ficam longe, num canto: só contam estes dois.
	for g in guards:
		if g != a and g != c:
			g.state = g.State.IN_ROOM
	put.call(a, storage)
	put.call(c, dock)
	var mine: Dictionary = b.territory(a)
	check(mine.has(storage) and mine.has(egypt), "as salas perto são dele")
	check(not mine.has(dock) and not mine.has(modern), "a Loading Dock está mais perto do outro")
	check(b.territory(c).has(dock) and not b.territory(c).has(storage), "e o outro tem o seu lado")
	# Conta para onde o outro já vai, não onde ele está agora.
	c.goal = b.hubs[egypt]
	check(not b.territory(a).has(modern) or b.hops[storage][modern] <= b.hops[egypt][modern], "mede a partir do destino do outro")
	check(not b.territory(a).has(egypt) or b.hops[storage][egypt] <= 0, "o destino do outro deixa de ser território")
	c.goal = -1
	# Quem está dentro da sala de segurança não ocupa território.
	c.state = c.State.IN_ROOM
	check(b.territory(a).has(dock), "com o outro na sala de segurança, o território é todo dele")
	c.state = c.State.PATROL
	# A sala mais atrasada do museu fica para quem está perto dela.
	b.now = 5000.0
	for i in b.tiles.size():
		b.seen_at[i] = b.now - (2000.0 if main.room_of(b.center[i]) == dock else 200.0)
	var chosen: int = b.pick(a)
	check(chosen >= 0 and mine.has(main.room_of(b.center[chosen])), "o guarda longe devia ficar no seu lado, foi para %s" % main.room_names.get(main.room_of(b.center[chosen]), "?"))
	chosen = b.pick(c)
	check(chosen >= 0 and main.room_of(b.center[chosen]) == dock, "o guarda perto é que vai à sala atrasada")
	# Sem trabalho no território, ajuda onde houver.
	for i in b.tiles.size():
		b.seen_at[i] = b.now - (2000.0 if main.room_of(b.center[i]) == dock else 0.0)
	chosen = b.pick(a)
	check(chosen >= 0 and main.room_of(b.center[chosen]) == dock, "sem trabalho no território devia ir ajudar")


# Funções com sítio certo para ir, e o corredor, que usa as salas em vez das vigias.
func test_territory_by_role() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var b: RefCounted = main.brain
	var guards: Array = main.get_node("Guards").get_children()
	var by_role := func(r): return guards.filter(func(g): return g.role == r)[0]
	var other: Node2D = by_role.call("balanced")
	var put := func(g: Node2D, r: Vector2i):
		g.global_position = b.center[b.hubs[r]]
		g.goal = -1
		g.state = g.State.PATROL
	for g in guards:
		g.state = g.State.IN_ROOM
		g.goal = -1
	b.now = 5000.0
	# O porteiro vai para o posto mesmo com outro guarda mais perto dele.
	var doorman: Node2D = by_role.call("doorman")
	var post_room: Vector2i = b.post_rooms[1]
	put.call(doorman, b.post_rooms[0])
	put.call(other, post_room)
	doorman.post = 1
	doorman.post_since = b.now
	for i in b.tiles.size():
		b.seen_at[i] = 0.0
	check(not b.territory(doorman).has(post_room), "o posto devia estar no lado do outro, para o teste valer")
	var chosen: int = b.pick(doorman)
	check(chosen >= 0 and main.room_of(b.center[chosen]) == post_room, "o porteiro devia ir para o posto")
	doorman.state = doorman.State.IN_ROOM
	# O detalhista vai às peças-alvo mesmo que estejam do lado de outro guarda.
	var inspector: Node2D = by_role.call("inspector")
	var piece_room: Vector2i = main.room_of(main.targets[0].global_position)
	var far_room: Vector2i = main.rooms[0]
	for r in main.rooms:
		if b.hops[piece_room][r] > b.hops[piece_room][far_room]:
			far_room = r
	put.call(inspector, far_room)
	put.call(other, piece_room)
	for i in b.tiles.size():
		# Também tem trabalho no lado dele: tem de preferir a peça.
		b.seen_at[i] = b.now - (1000.0 if b.valuable.has(i) and main.room_of(b.center[i]) == piece_room else 300.0)
	check(not b.territory(inspector).has(piece_room), "a peça devia estar no lado do outro, para o teste valer")
	chosen = b.pick(inspector)
	check(chosen >= 0 and main.room_of(b.center[chosen]) == piece_room, "o detalhista devia ir à peça-alvo")
	inspector.state = inspector.State.IN_ROOM
	# O corredor respeita o território: a sala mais atrasada do outro lado não o chama.
	var runner: Node2D = by_role.call("runner")
	var storage := Vector2i(0, 1)
	var dock := Vector2i(5, 2)
	put.call(runner, storage)
	put.call(other, dock)
	for i in b.tiles.size():
		b.seen_at[i] = b.now - (4000.0 if main.room_of(b.center[i]) == dock else 100.0)
	chosen = b.pick(runner)
	check(chosen >= 0 and b.territory(runner).has(main.room_of(b.center[chosen])), "o corredor devia ficar no seu lado")
	# Encurralado na sala dele, ainda assim tem de sair.
	put.call(other, Vector2i(1, 1))
	check(b.territory(runner).keys() == [storage], "o corredor devia ficar só com a sala dele, para o teste valer")
	chosen = b.pick(runner)
	check(chosen >= 0 and main.room_of(b.center[chosen]) != storage, "sem território para onde ir, o corredor não pode ficar parado")


# O que o jogador sente: o museu nunca fica com um canto cheio de guardas e o resto vazio.
func test_guards_stay_apart() -> void:
	await fresh()
	acc.global_position = Vector2(-1000, -1000)
	main._visit_t = INF
	var stats: RefCounted = preload("res://dev/patrol_stats.gd").new(main.brain)
	var guards: Array = main.get_node("Guards").get_children()
	await sim_shift(900.0, func():
		stats.sample_guards(guards, 0.05)
		return false)
	check(stats.same_room(3) < 0.05, "3+ guardas na mesma sala %d%% do tempo" % (stats.same_room(3) * 100))
	check(stats.crowded(5) < 0.14, "5+ guardas juntos %d%% do tempo" % (stats.crowded(5) * 100))
	check(stats.shared_search == 0.0, "dois a revistar a mesma sala durante %.1f s" % stats.shared_search)


func test_roles_behave_differently() -> void:
	await fresh()
	acc.global_position = Vector2(-1000, -1000)
	main._visit_t = INF
	var stats: RefCounted = preload("res://dev/patrol_stats.gd").new(main.brain)
	var guards: Array = main.get_node("Guards").get_children()
	await sim_shift(600.0, func():
		stats.sample_guards(guards, 0.05)
		return false)
	var avg := func(role: String, data: Dictionary) -> float:
		var some: Array = guards.filter(func(g): return g.role == role)
		check(not some.is_empty(), "o museu devia ter um guarda " + role)
		var total := 0.0
		for g in some:
			total += float(data.get(g, 0))
		return total / maxi(some.size(), 1)
	var rooms_runner: float = avg.call("runner", stats.rooms_entered)
	var rooms_balanced: float = avg.call("balanced", stats.rooms_entered)
	check(rooms_runner > rooms_balanced * 1.5, "runner %d salas contra %d" % [rooms_runner, rooms_balanced])
	var value_inspector: float = avg.call("inspector", stats.at_value)
	var value_balanced: float = avg.call("balanced", stats.at_value)
	check(value_inspector > value_balanced * 2.0, "inspector %d s junto às peças-alvo contra %d" % [value_inspector, value_balanced])
	var post_doorman: float = avg.call("doorman", stats.at_post)
	check(post_doorman > 600.0 * 0.5, "doorman só %d s nos postos em 600" % post_doorman)
	var doorman: Node2D = guards.filter(func(g): return g.role == "doorman")[0]
	check(doorman.goal < 0 or main.room_of(main.brain.center[doorman.goal]) in main.brain.post_rooms, "o doorman só devia ir para os postos")
	check(doorman.post_since > 0.0, "o doorman devia trocar de posto")
	check(doorman.speed < guards.filter(func(g): return g.role == "runner")[0].speed, "o runner é o mais rápido")
	# Peças à vista dos dois: os tiles especiais existem mesmo.
	check(main.brain.valuable.size() > 10 and main.brain.posts.size() > 10, "tiles especiais vazios")
	for p in main.targets:
		check(main.brain.valuable.has(main.brain.tile_index(p.global_position)), "%s devia contar como peça-alvo" % p.title)


# Regras que só se veem com tudo em atraso: cada função reage à mesma situação à sua maneira.
func test_role_rules() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var b: RefCounted = main.brain
	var guards: Array = main.get_node("Guards").get_children()
	var by_role := func(r): return guards.filter(func(g): return g.role == r)[0]
	var runner: Node2D = by_role.call("runner")
	var balanced: Node2D = by_role.call("balanced")
	var doorman: Node2D = by_role.call("doorman")
	for g in guards:
		g.goal = -1
	b.now = 5000.0
	# O runner não para a varrer; os outros param.
	check(b.stale_dir(runner) == Vector2.ZERO, "o runner não devia varrer")
	check(b.stale_dir(balanced) != Vector2.ZERO, "o equilibrado devia varrer")
	# O destino do runner não conta como visto: ele passa sem olhar para os lados.
	for i in b.tiles.size():
		b.seen_at[i] = b.now
	var v: int = b.vantages[0]
	for j in b.view(v):
		b.seen_at[j] = 0.0
	runner.goal = v
	var chosen: int = b.pick(balanced)
	check(chosen >= 0 and b.view(chosen).has(b.view(v)[0]), "o destino do runner não devia tirar trabalho aos outros")
	runner.goal = -1
	# O doorman fica no posto atual, mesmo com o outro em atraso.
	check(b.post_rooms.size() >= 2, "o museu devia ter pelo menos 2 postos")
	doorman.post = 0
	doorman.post_since = b.now
	for i in b.tiles.size():
		b.seen_at[i] = 0.0
	chosen = b.pick(doorman)
	check(chosen >= 0 and main.room_of(b.center[chosen]) == b.post_rooms[0], "o doorman devia ficar no posto atual")
	# Passado o tempo, muda.
	doorman.post_since = b.now - b.tune.post_time - 1.0
	chosen = b.pick(doorman)
	check(doorman.post == 1 and doorman.post_since == b.now, "o doorman devia trocar de posto")
	check(chosen >= 0 and main.room_of(b.center[chosen]) == b.post_rooms[1], "o doorman devia ir para o posto seguinte")


func test_doorman_visits_the_room() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var guards: Array = main.get_node("Guards").get_children()
	var doorman: Node2D = guards.filter(func(g): return g.role == "doorman")[0]
	var count := 0
	for i in 200:
		for g in guards:
			g.reason = ""
			g.state = g.State.PATROL
		main.send_visit()
		if doorman.heading_to_room():
			count += 1
	# 70%, mais a parte dele quando a escolha cai em qualquer um.
	check(count > 120, "o doorman só foi à sala %d vezes em 200" % count)
	check(count < 200, "os outros também têm de visitar a sala")


func test_role_dialogue() -> void:
	await fresh()
	var g: Node2D = main.get_node("Guards").get_child(0)
	var with_role: Array = main.questions.filter(func(q): return q.has("role"))
	for role in ["runner", "inspector", "doorman"]:
		check(with_role.any(func(q): return q.role == role), "falta fala do " + role)
	for role in main.brain.ROLE_NAMES:
		g.role = role
		for q in main._lines("small_talk", g):
			check(q.get("role", role) == role, "%s disse uma fala que não é dele: %s" % [role, q.text])
		check(not main._lines("visit", g).is_empty(), "%s sem falas de visita" % role)
	g.role = "runner"
	check(main._lines("small_talk", g).any(func(q): return q.get("role", "") == "runner"), "o runner devia poder dizer as dele")
	check(main._lines("small_talk", g).any(func(q): return not q.has("role")), "as falas gerais continuam")


# --- Os ladrões automáticos (dev/thief_bot.gd) e o que os guardas aprenderam com eles
func a_guard_in_the_open(g: Node2D) -> Vector2:
	var b: RefCounted = main.brain
	var reach := floori(g.sight() / main.TILE)
	while reach * main.TILE >= g.sight():
		reach -= 1
	for t: Vector2i in b.tiles:
		var far: Vector2i = t + Vector2i.RIGHT * reach
		if b.index.has(far) and b._clear(t, far) and not main.astar.is_point_solid(far):
			g.global_position = main.tile_center(t)
			g.facing = Vector2.RIGHT
			return main.tile_center(far)
	check(false, "não há nenhuma linha aberta tão comprida")
	return Vector2.ZERO


func test_bot_sees_only_active_camera() -> void:
	await fresh()
	guards_off()
	var g: Node2D = main.get_node("Guards").get_child(0)
	var there: Vector2i = main.room_of(g.global_position)
	var elsewhere: Vector2i = main.rooms.filter(func(r): return r != there)[0]
	var bot: RefCounted = ThiefBot.new(main, "mestre")
	main.active_room = elsewhere
	bot._look(0.05)
	check(not bot.known.has(g), "o bot não devia ver um guarda fora da câmara ativa")
	main.active_room = there
	bot._look(0.05)
	check(bot.known.has(g), "o bot devia ver o guarda da câmara ativa")
	main.active_room = elsewhere
	var cheat: RefCounted = ThiefBot.new(main, "oraculo")
	cheat._look(0.05)
	check(cheat.known.has(g), "o oráculo vê todos")


func test_bot_danger_follows_alert() -> void:
	await fresh()
	guards_off()
	var g: Node2D = main.get_node("Guards").get_child(0)
	main.alert = 3.0
	var far: Vector2 = a_guard_in_the_open(g)
	check(g.global_position.distance_to(far) > g.view_range, "o teste precisa de um tile para lá do alcance sem alerta")
	var bot: RefCounted = ThiefBot.new(main, "mestre")
	main.active_room = main.room_of(g.global_position)
	bot._look(0.05)
	check(bot._danger_tiles().has(main.tile_of(far)), "em alerta a lanterna chega mais longe e o bot tem de contar com isso")


func test_bot_leaves_the_beam() -> void:
	await fresh()
	guards_off()
	var g: Node2D = main.get_node("Guards").get_child(0)
	var far: Vector2 = a_guard_in_the_open(g)
	acc.global_position = g.global_position.lerp(far, 0.5)
	var start: Vector2 = acc.global_position
	var bot: RefCounted = ThiefBot.new(main, "oraculo")
	bot._look(0.05)
	check(bot._danger_tiles().has(main.tile_of(start)), "o teste precisa do bot dentro do feixe")
	for i in 120:
		bot.tick(0.05)
	check(acc.global_position != start, "o bot devia fugir do feixe")
	check(not bot._danger_tiles().has(main.tile_of(acc.global_position)), "o bot devia acabar fora do feixe")


func test_bots_win_empty_museum() -> void:
	for bot_level: String in ThiefBot.LEVELS:
		await fresh()
		guards_off()
		for g: Node2D in main.get_node("Guards").get_children():
			g.hide()
		var bot: RefCounted = ThiefBot.new(main, bot_level)
		var t := 0.0
		while not main.over and t < 400.0:
			bot.tick(0.05)
			main._physics_process(0.05)
			main._process(0.05)
			t += 0.05
		var state := "%s acc=%s route=%d goal=%s blocked=%s phase=%s found=%d stolen=%d rooms=%d" % [bot.doing, main.tile_of(acc.global_position), bot._route.size(), bot._goal, bot._blocked, main.room_phase, bot._found.size(), bot._stolen_count(), bot._rooms_left.size()]
		check("HEIST" in main.get_node("HUD/Msg").text, "%s devia ganhar num museu sem guardas: %s" % [bot_level, state])


func test_routes_link_the_stops() -> void:
	await fresh()
	guards_off()
	var b: RefCounted = main.brain
	check(b.routes.has(b.index[main.entrance]) and b.routes.has(b.index[main.exit]), "a entrada e a saída fazem parte dos caminhos")
	for point: Vector2 in main.astar.get_point_path(main.entrance, main.exit):
		check(b.routes.has(b.tile_index(point)), "falta um tile do caminho entre a entrada e a saída")
	check(b.routes.size() < b.tiles.size() / 3, "os caminhos deviam ser poucos tiles, não o museu todo")


func test_alarm_after_discovery() -> void:
	await fresh()
	guards_off()
	var b: RefCounted = main.brain
	var doorman: Node2D = main.get_node("Guards").get_children().filter(func(g): return g.role == "doorman")[0]
	b.now = 1000.0
	for i in b.tiles.size():
		b.seen_at[i] = b.now
	var way_out: int = b.post_rooms.find(main.room_of(main.tile_center(main.exit)))
	doorman.post = (way_out + 1) % b.post_rooms.size()
	var target: int = b.valuable.keys()[0]
	var route: int = b.routes.keys()[0]
	b.tune.alarm = 0.0
	b.on_discovery()
	check(b.staleness(target) == 0.0, "com o alarme a zero nada muda")
	check(doorman.post != way_out, "com o alarme a zero o porteiro fica onde está")
	b.tune.alarm = 1.0
	b.on_discovery()
	check(b.staleness(target) >= 1.0, "as outras peças devem ficar urgentes")
	check(b.staleness(route) >= 1.0, "os caminhos para a saída devem ficar urgentes")
	check(doorman.post == way_out, "o porteiro deve ir para a saída")
	check(doorman.post_since == b.now, "o porteiro deve ficar o turno inteiro na saída")
	# E é o jogo que avisa o cérebro, quando um guarda dá pela falta de uma peça.
	for i in b.tiles.size():
		b.seen_at[i] = b.now
	var p: Node2D = main.targets[0]
	main.steal(p)
	main.discover(p, doorman)
	check(b.staleness(target) >= 1.0, "a descoberta devia soar o alarme")


func test_difficulties() -> void:
	var levels: Dictionary = load("res://main.gd").DIFFICULTIES
	await fresh()
	var full_guards: int = main.get_node("Guards").get_child_count()
	var full_speed: float = main.brain.tune.speed
	check(main.targets.size() == main.objective_count, "sem dificuldade a cena fica como está")
	for name: String in levels:
		var d: Dictionary = levels[name]
		main.free()
		main = load(level).instantiate()
		main.difficulty = name
		root.add_child(main)
		acc = main.accomplice
		await frames(2)
		var names: Array = main.get_node("Guards").get_children().map(func(g): return g.guard_name)
		check(names.size() == mini(d.guards, full_guards), "%s: %d guardas em vez de %d" % [name, names.size(), d.guards])
		check(main.get_node("Reserve").get_child_count() == d.reserve, "%s: reforços errados" % name)
		check(main.targets.size() == d.pieces, "%s: %d peças em vez de %d" % [name, main.targets.size(), d.pieces])
		check(is_equal_approx(main.brain.tune.speed, full_speed * d.speed), "%s: velocidade errada" % name)
		check(main.brain.tune.notice == d.notice, "%s: margem errada" % name)
		for a: Node2D in main.targets:
			var hops: Dictionary = main.room_hops(main.room_of(a.global_position))
			for b: Node2D in main.targets:
				if a != b:
					check(hops[main.room_of(b.global_position)] >= d.apart, "%s: duas peças-alvo perto demais" % name)
		check(is_equal_approx(main.get_node("Guards").get_child(0).speed, main.brain.tune.speed * main.brain.tune.roles[main.get_node("Guards").get_child(0).role].speed), "%s: os guardas não receberam a velocidade" % name)
		# As funções todas ficam enquanto houver guardas para elas: quem sai primeiro são os equilibrados.
		if d.guards >= 4:
			for role in ["balanced", "inspector", "doorman", "runner"]:
				check(main.get_node("Guards").get_children().any(func(g): return g.role == role), "%s: ficou sem %s" % [name, role])
	main.free()
	main = null
	await fresh()


func test_notice_margin() -> void:
	await fresh()
	guards_off()
	var g: Node2D = main.get_node("Guards").get_child(0)
	var far: Vector2 = a_guard_in_the_open(g)
	acc.global_position = g.global_position.lerp(far, 0.5)
	var dt := 1.0 / Engine.physics_ticks_per_second
	main.brain.tune.notice = 0.5
	for i in int(0.4 / dt):
		g._look()
	check(not main.over, "com 0.5 s de margem, 0.4 s no feixe ainda não é captura")
	acc.global_position = Vector2(-1000, -1000)
	for i in int(0.4 / dt):
		g._look()
	check(g.noticing < 0.001, "fora do feixe a margem recupera")
	acc.global_position = g.global_position.lerp(far, 0.5)
	for i in int(0.6 / dt):
		g._look()
	check(main.over, "0.6 s seguidos no feixe é captura")
	# Enquanto desconfia, para e vira a lanterna para onde o viu.
	await fresh()
	g = main.get_node("Guards").get_child(0)
	for o in main.get_node("Guards").get_children():
		if o != g:
			o.process_mode = Node.PROCESS_MODE_DISABLED
	main.brain.tune.notice = 5.0
	far = a_guard_in_the_open(g)
	var side: Vector2 = g.global_position + Vector2(far.x - g.global_position.x, 0).normalized().rotated(0.5) * 40.0
	acc.global_position = side
	g.noticing = 0.01
	g._suspect = side
	var from: Vector2 = g.global_position
	for i in 20:
		g._physics_process(dt)
	check(g.global_position == from, "a desconfiar, o guarda não anda")
	check(absf(g.facing.angle_to(side - g.global_position)) < 0.05, "a desconfiar, o guarda vira-se para onde o viu")
	await fresh()
	guards_off()
	g = main.get_node("Guards").get_child(0)
	far = a_guard_in_the_open(g)
	acc.global_position = g.global_position.lerp(far, 0.5)
	g._look()
	check(main.over, "sem margem a captura é na hora")


func test_desk_radio() -> void:
	await fresh()
	guards_off()
	var monitor: Control = main.get_node("HUD/Monitor")
	monitor._process(0.1)
	check(monitor._radio_text.text == "", "rádio livre: visor apagado")
	var g: Node2D = main.get_node("Guards").get_child(0)
	g.go_to_room("radio")
	monitor._process(0.1)
	check(g.guard_name.to_upper() in monitor._radio_text.text, "o visor do rádio devia dizer quem foi chamado")
	g.return_to_patrol()
	monitor._process(0.1)
	check(monitor._radio_text.text == "", "depois de ele sair, o visor apaga-se")


func test_reports_wait_their_turn() -> void:
	await fresh()
	guards_off()
	var gs: Array = main.get_node("Guards").get_children()
	var a: Node2D = gs[0]
	var b: Node2D = gs[1]
	var c: Node2D = gs[2]
	a.reason = "visit"
	main.guard_at_door(a)
	b.reason = "discovery"
	main.guard_at_door(b)
	c.reason = "visit"
	main.guard_at_door(c)
	check(main.room_guard == a, "o primeiro a chegar entra")
	check(b.state == b.State.IN_ROOM and b.reason == "discovery", "quem traz uma descoberta espera à porta")
	check(c.reason == "" and c.state != c.State.IN_ROOM, "uma visita de rotina com a sala ocupada segue caminho")
	main.guard_leaves()
	check(main.room_guard == b and main.room_phase == "knock", "a seguir entra quem esperava, a bater à porta")
	# E vai a correr contar.
	var p: float = b.speed
	b.reason = "discovery"
	var from: Vector2 = b.global_position
	b.state = b.State.TRAVEL
	b._step(from + Vector2(1000, 0), 0.1)
	check(absf(b.global_position.distance_to(from) - p * b.HURRY * 0.1) < 0.01, "com uma descoberta o guarda vai mais depressa: %s em vez de %s (alerta %s)" % [b.global_position.distance_to(from), p * b.HURRY * 0.1, main.alert])
