extends SceneTree
# godot --headless -s tests/gallery_monitor.gd
# A moldura não pode esconder a sala nem desalinhar os cliques do rádio.


func _init() -> void:
	var main: Node2D = load("res://levels/museum_gallery_test.tscn").instantiate()
	root.add_child(main)
	await process_frame
	var mon: Control = main.get_node("HUD/Monitor")
	assert(root.content_scale_size == Vector2i(640, 360))

	var frame: Image = mon.FRAME.get_image()
	assert(frame.get_size() == Vector2i(640, 360))
	var feed: Rect2 = mon.FEED
	assert(frame.get_pixelv(feed.get_center()).a == 0.0, "o centro do ecrã tem de deixar ver a sala")
	assert(frame.get_pixelv(feed.position + Vector2(20, 1)).a == 0.0, "a borda de cima também")
	assert(frame.get_pixelv(feed.end - Vector2(20, 1)).a == 0.0, "e a de baixo")
	assert(frame.get_pixelv(feed.position - Vector2(1, 1)).a == 1.0, "fora do ecrã é opaco")
	assert(frame.get_pixel(600, 200).a == 1.0)

	for r: Vector2i in main.rooms:
		main.active_room = r
		await process_frame
		var centre: Vector2 = main.get_canvas_transform() * main.get_node("Camera2D").position
		assert(centre == feed.get_center(), "a sala %s ficou fora do monitor: %s" % [r, centre])

	var g: Node2D = main.get_node("Guards").get_child(0)
	main.active_room = main.room_of(g.global_position)
	await process_frame
	assert(main.guard_at_screen(main.get_canvas_transform() * g.global_position) == g, "clique do rádio desalinhado")

	assert(main.map.get_rect() == feed, "o mapa é o software do monitor")
	var talk: Control = main.room_view
	assert(talk.size * talk.scale == Vector2(640, 360), "virado para o guarda, a sala enche o ecrã")
	# A letra é nossa: um carácter em falta seria um buraco no texto do jogo.
	var used: String = FileAccess.get_file_as_string("res://dialogue.json")
	var known: Array = (JSON.parse_string(used) as Dictionary).questions
	var texts := PackedStringArray(main.room_names.values())
	for q: Dictionary in known:
		texts.append(q.text)
		for a: Array in q.answers:
			texts.append(a[0])
	for p: Node2D in main.get_node("Pieces").get_children():
		texts.append(p.title)
	for text in texts:
		for c in text.replace("{piece}", ""):
			assert(mon.FONT.has_char(c.unicode_at(0)), "falta '%s' na letra (em \"%s\")" % [c, text])

	# Nenhum nome pode sair da sua célula no mapa.
	for r: Vector2i in main.rooms:
		for line in main.map._lines(main.room_names.get(r, ""), mon.FONT, main.map.CELL.x - 8):
			var w: float = mon.FONT.get_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
			assert(w <= main.map.CELL.x - 2, "'%s' não cabe no mapa" % line)

	# As três peças com os nomes mais compridos têm de caber na prancheta.
	var titles: Array = main.get_node("Pieces").get_children().map(func(p): return p.title)
	titles.sort_custom(func(a, b): return a.length() > b.length())
	var list: Label = main.get_node("HUD/Objectives")
	list.text = "OBJECTIVES\n[ ] %s\n[ ] %s\n[ ] %s" % titles.slice(0, 3)
	await process_frame
	assert(list.get_line_count() * list.get_line_height() + (list.get_line_count() - 1) <= list.size.y, "os objetivos saem da prancheta")
	assert(main.get_node("HUD/Suspicion").size.y <= 11, "a barra saiu da placa")
	# A mensagem final mais comprida tem de caber no ecrã da câmara.
	var msg: Label = main.get_node("HUD/Msg")
	msg.text = "BUSTED!\nYour partner was caught while a guard was with you.\n[R] restart"
	await process_frame
	await process_frame
	assert(mon.FEED.encloses(msg.get_global_rect()), "a mensagem final sai do ecrã")
	# Cada fala do guarda cabe em 2 linhas no balão da sala de segurança, senão tapa o boné do Frank;
	# a reação ("Hm. Okay.") vai na linha do nome. E cada resposta cabe numa linha.
	var rv = main.room_view
	var longest_piece: String = titles[0]
	var longest_name: String = ""
	for guard in main.get_node("Guards").get_children() + main.get_node("Reserve").get_children():
		if guard.guard_name.length() > longest_name.length():
			longest_name = guard.guard_name
	var said: Array = main.questions.map(func(q): return q.text.format({"piece": longest_piece}))
	said.append("Have you seen %s? Not answering the radio." % longest_name)
	said.append("Alright. Back to my rounds.")
	for text: String in said:
		assert(rv._wrap(text).size() <= rv.MAX_LINES, "não cabe no balão: " + text)
	assert(rv.width(longest_name.to_upper() + "  ...Right.") <= rv.TEXT_W, "nome e reação não cabem numa linha")
	for q in main.questions:
		for a in q.answers:
			assert(rv.width(a[0]) <= rv.ANSWER_W, "resposta não cabe numa linha: " + a[0])
	# Clicar numa tecla da consola muda de câmara, como no mapa.
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	click.position = mon._key_rect(main.rooms.size() - 1).get_center()
	mon._unhandled_input(click)
	assert(main.active_room == main.rooms[-1], "a tecla da câmara não respondeu ao clique")
	print("GALLERY MONITOR OK")
	quit()
