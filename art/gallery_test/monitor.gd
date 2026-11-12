extends Control
# A sala de segurança à volta da imagem: o jogo corre a 640x360 (3x exato em 1080p)
# e a sala ocupa só o buraco de 480x270 do monitor. O HUD passa a ser objetos da secretária.
# Só muda o que se vê; as regras continuam no main.gd.
# As posições têm de bater certo com a grelha de tools/monitor_frame.py.

const FRAME := preload("res://art/gallery_test/monitor_frame.png")
const FONT := preload("res://art/gallery_test/pixel_font.fnt")
const SCREEN := Vector2i(640, 360)
const FEED := Rect2(12, 12, 480, 270)
const MARGIN := 6  # do texto à borda do ecrã, igual nos quatro cantos
const TEXT_H := 10  # 7 de maiúscula e 2 de perna, mais 1 de folga
const CAP := 7
const INK := Color("140e1a")
const OSD := Color("dcebe0")
const TITLE := Color("6a6c7c")
const STAMPED := Color("aaa48a")
const LIT := Color("7fe08a")
const KEY_OFF := Color("34323f")
const KEYS := Rect2(FEED.position.x, 309, FEED.size.x, 13)
const KEY_GAP := 2
const SUSPICION_AT := Vector2(514, 109)
const NOISE_TIME := 0.18  # dura o salto de câmara, curto para não tapar quem está a fugir
const SHIFT_STARTS_AT := 6420.0  # 01:47:00
const RADIO_SCREEN := Rect2(598, 268, 25, 9)  # o visor do walkie-talkie desenhado na moldura
const RADIO_LED := Vector2(620, 209)  # ponta da antena
const RADIO_SCROLL := 18.0  # píxeis/s do letreiro
const DOOR := Rect2(508, 140, 127, 39)  # o painel da porta, igual ao de tools/monitor_frame.py
const CLIP_TEXT := Rect2(516, 17, 112, 76)  # o papel da prancheta, por dentro da margem
const BOX := 7  # a caixa de cada objetivo: da altura de uma maiúscula
const DONE := Color("6f6a58")  # o papel à sombra: um objetivo cumprido apaga-se
const GOLD := Color("d9ab3e")
const ALARM := Color("e4686c")  # o vermelho do REC, mais claro para se ler no vidro
const KNOCK := preload("res://audio/knock.wav")

var _room := Vector2i(-1, -1)
var _noise := 0.0
var _t := 0.0
var _radio_view := Control.new()
var _radio_text := Label.new()
var _radio_x := 0.0
var _cam := _label(Rect2(FEED.position + Vector2(MARGIN, MARGIN), Vector2(300, TEXT_H)), OSD)
var _rec := _label(Rect2(FEED.end.x - MARGIN - 40, FEED.position.y + MARGIN, 40, TEXT_H), OSD)
var _clock := _label(Rect2(FEED.end.x - MARGIN - 60, FEED.end.y - MARGIN - CAP, 60, TEXT_H), OSD)
var _quiet := _label(Rect2(FEED.position.x + 4, 328, FEED.size.x - 8, TEXT_H), Color("3c5a48"))
var _crt := ColorRect.new()
var _card := Control.new()  # o fim da noite, por cima do ruído
var _knock := AudioStreamPlayer.new()
var _phase := ""


func _label(r: Rect2, col: Color) -> Label:
	var l := Label.new()
	l.position = r.position
	l.size = r.size
	l.add_theme_color_override("font_color", col)
	return l


func _place(path: String, r: Rect2) -> Control:
	var c: Control = owner.get_node("HUD/" + path)
	c.set_anchors_preset(Control.PRESET_TOP_LEFT)
	c.grow_horizontal = Control.GROW_DIRECTION_END
	c.grow_vertical = Control.GROW_DIRECTION_END
	c.position = r.position
	c.size = r.size
	return c


func _flat(fill: Color, border := Color.TRANSPARENT) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = fill
	s.anti_aliasing = false
	if border.a > 0.0:
		s.set_border_width_all(1)
		s.border_color = border
	s.set_content_margin_all(3)
	s.content_margin_top = 2  # a maiúscula ocupa 7 dos 10 de cima: assim fica centrada
	s.content_margin_bottom = 1
	return s


# Uma só letra e nada de cantos arredondados, também nos botões do Godot.
func _pixel_theme() -> void:
	var font: FontFile = FONT
	font.fixed_size_scale_mode = TextServer.FIXED_SIZE_SCALE_INTEGER_ONLY
	ThemeDB.fallback_font = FONT
	var t := ThemeDB.get_default_theme()
	t.default_font = FONT
	t.default_font_size = 8
	var off := _flat(Color("262430"), INK)
	var on := _flat(Color("4a4855"), LIT)
	for st: String in ["normal", "disabled"]:
		t.set_stylebox(st, "Button", off)
	for st: String in ["pressed", "focus"]:
		t.set_stylebox(st, "Button", on)
	t.set_stylebox("hover", "Button", _flat(Color("34323f"), Color("6a6c7c")))


func _ready() -> void:
	_pixel_theme()
	var win := get_window()
	win.content_scale_size = SCREEN
	if DisplayServer.get_name() != "headless":
		win.mode = Window.MODE_FULLSCREEN  # a 1440x810 só cabia a 2x
	owner.get_node("Camera2D").offset = Vector2(SCREEN) / 2.0 - FEED.get_center()

	_crt.position = FEED.position
	_crt.size = FEED.size
	_crt.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_crt.material = ShaderMaterial.new()
	_crt.material.shader = preload("res://art/gallery_test/crt.gdshader")
	add_child(_crt)
	_card.position = FEED.position
	_card.size = FEED.size
	_card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_card.draw.connect(_draw_card)
	add_child(_card)
	_knock.stream = KNOCK
	add_child(_knock)
	_rec.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_clock.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_quiet.text = "NO NEW REPORTS"
	for l: Label in [_cam, _rec, _clock, _quiet]:
		add_child(l)

	_radio_view.position = RADIO_SCREEN.position
	_radio_view.size = RADIO_SCREEN.size
	_radio_view.clip_contents = true
	_radio_view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_radio_view.add_child(_radio_text)
	_radio_text.add_theme_color_override("font_color", LIT)
	add_child(_radio_view)

	owner.get_node("HUD/Cam").hide()
	owner.markers = false
	owner.queue_redraw()
	_place("Map", FEED)
	var msg: Label = _place("Msg", FEED)
	msg.add_theme_font_size_override("font_size", 8)  # o mesmo píxel do resto do ecrã: destaca-se pela placa
	var plate := _flat(Color("0a120e"), LIT)
	plate.content_margin_left = 8
	plate.content_margin_right = 8
	plate.content_margin_top = 5
	plate.content_margin_bottom = 5
	msg.add_theme_stylebox_override("normal", plate)
	_place("Warn", Rect2(FEED.position.x + MARGIN, FEED.end.y - MARGIN - CAP, 300, TEXT_H))
	_place("News", Rect2(FEED.position.x + 4, 328, FEED.size.x - 8, TEXT_H))
	owner.get_node("HUD/Objectives").hide()  # a lista é desenhada na prancheta, em _draw_list
	var title: Label = _place("SuspicionLabel", Rect2(SUSPICION_AT, Vector2(114, TEXT_H)))
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	title.add_theme_color_override("font_color", TITLE)
	var bar: ProgressBar = _place("Suspicion", Rect2(SUSPICION_AT + Vector2(0, 9), Vector2(114, 11)))
	var empty := _flat(Color("0a120e"), INK)
	empty.set_content_margin_all(0)  # com margem, a barra crescia para lá da placa
	bar.add_theme_stylebox_override("background", empty)
	var fill := _flat(Color("b0383c"))
	fill.set_content_margin_all(0)  # com margem, a barra nunca chegava a 0
	bar.add_theme_stylebox_override("fill", fill)
	bar.size.y = 11  # só agora: com o estilo antigo o mínimo era maior e o Godot não encolhe sozinho
	var door: Label = _place("Door", Rect2(514, 154, 114, 22))
	door.add_theme_constant_override("line_spacing", 1)
	door.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	door.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	# Virado para o guarda já não se olha para o monitor: a sala de 320x180 enche o ecrã a 2x.
	var talk: Control = _place("RoomView", Rect2(Vector2.ZERO, Vector2(SCREEN) / 2))
	talk.scale = Vector2(2, 2)
	# por cima de tudo o que é das câmaras (notícias, avisos, porta): a conversar não se vê o monitor
	talk.get_parent().move_child.call_deferred(talk, -1)


func _process(delta: float) -> void:
	var main: Node2D = owner
	if main.active_room != _room:
		_room = main.active_room
		_noise = 1.0
		_cam.text = main.cam_label(_room).to_upper()
	_noise = maxf(move_toward(_noise, 0.0, delta / NOISE_TIME), 0.3 if main.over else 0.0)  # no fim, a imagem fica com ruído
	_crt.material.set_shader_parameter("noise", _noise)
	_t += delta
	var s := int(SHIFT_STARTS_AT + _t)
	_clock.text = "%02d:%02d:%02d" % [s / 3600 % 24, s / 60 % 60, s % 60]
	_rec.text = "REC"
	var msg: Label = main.get_node("HUD/Msg")
	msg.visible = msg.text != "" and not main.over  # o fim é o cartão, desenhado em _draw_card
	_card.queue_redraw()
	msg.size = Vector2.ZERO  # encolhe até à placa caber no texto
	msg.position = (FEED.get_center() - msg.size / 2).floor()
	_quiet.visible = not main.get_node("HUD/News").visible
	if main.room_phase != _phase:
		if main.room_phase == "knock":
			_knock.play()
		_phase = main.room_phase
	var door: Label = main.get_node("HUD/Door")
	door.add_theme_color_override("font_color", {"knock": GOLD, "waiting": OSD}.get(_phase, TITLE))
	if _phase == "":
		door.text = "Nobody at the door."
	# a conversar, a suspeita está na placa da parede da sala
	for path in ["HUD/SuspicionLabel", "HUD/Suspicion"]:
		main.get_node(path).visible = not main.room_view.visible
	_show_radio(delta)
	queue_redraw()


# O walkie-talkie da secretária diz quem foi chamado, num letreiro que passa no visor.
func _show_radio(delta: float) -> void:
	var main: Node2D = owner
	var called: Array = main.get_node("Guards").get_children().filter(func(g): return g.reason == "radio")
	var text := ""
	if not called.is_empty():
		var g: Node2D = called[0]
		text = ("%s IS HERE" if g.state == g.State.IN_ROOM else "CALLED %s") % g.guard_name.to_upper()
	if text != _radio_text.text:
		_radio_text.text = text
		_radio_text.size = Vector2.ZERO
		_radio_x = RADIO_SCREEN.size.x
	_radio_x -= RADIO_SCROLL * delta
	if _radio_x < -_radio_text.size.x:
		_radio_x = RADIO_SCREEN.size.x
	_radio_text.position = Vector2(floorf(_radio_x), 0)


func _unhandled_key_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_F11:
		var win := get_window()
		win.mode = Window.MODE_WINDOWED if win.mode == Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN


func _draw() -> void:
	var main: Node2D = owner
	draw_texture(FRAME, Vector2.ZERO)
	if _radio_text.text != "" and int(_t * 3.0) % 2 == 0:  # a antena pisca enquanto o rádio está ocupado
		draw_rect(Rect2(RADIO_LED, Vector2(1, 2)), Color("b0383c"))
	if int(_t * 2.0) % 2 == 0:  # luz do REC, à esquerda da palavra e centrada com ela
		var rec_w := FONT.get_string_size("REC", HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
		draw_rect(Rect2(FEED.end.x - MARGIN - rec_w - 5, FEED.position.y + MARGIN + 2, 3, 3), Color("b0383c"))
	# Painel da porta: âmbar enquanto batem, vermelho a piscar enquanto o guarda espera e a suspeita sobe
	if _phase == "knock" or (_phase == "waiting" and int(_t * 4.0) % 2 == 0):
		_frame_rect(DOOR.grow(-1), GOLD if _phase == "knock" else ALARM)
	if not main.room_view.visible:  # a lista está na prancheta: só se tapa quando o jogador se vira
		_draw_list()
	var theirs: Vector2i = main.room_of(main.accomplice.global_position)
	var n: int = main.rooms.size()
	var w := floori((KEYS.size.x + KEY_GAP) / n) - KEY_GAP
	var x0 := KEYS.position.x + floori((KEYS.size.x - (w + KEY_GAP) * n + KEY_GAP) / 2)  # as sobras dividem-se pelos dois lados
	for i in n:
		var r: Vector2i = main.rooms[i]
		var at := Vector2(x0 + i * (w + KEY_GAP), KEYS.position.y)
		var on: bool = r == main.active_room
		draw_rect(Rect2(at, Vector2(w, KEYS.size.y)), INK)
		draw_rect(Rect2(at + Vector2.ONE, Vector2(w - 2, KEYS.size.y - 2)), LIT if on else KEY_OFF)
		var label := "%02d" % (i + 1)
		var tw := FONT.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x - 1
		draw_string(FONT, at + Vector2(floorf((w - tw) / 2.0), 10), label, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, INK if on else OSD)
		if r == theirs:  # onde está o colega, mesmo a olhar para outra câmara
			draw_rect(Rect2(at + Vector2(1, 1), Vector2(3, 3)), Color(1, 0.55, 0.15))


func _frame_rect(r: Rect2, col: Color) -> void:
	draw_rect(Rect2(r.position, Vector2(r.size.x, 1)), col)
	draw_rect(Rect2(r.position + Vector2(0, r.size.y - 1), Vector2(r.size.x, 1)), col)
	draw_rect(Rect2(r.position, Vector2(1, r.size.y)), col)
	draw_rect(Rect2(r.position + Vector2(r.size.x - 1, 0), Vector2(1, r.size.y)), col)


func _wrap(text: String, max_w: float) -> PackedStringArray:
	var out := PackedStringArray()
	for word in text.split(" "):
		var joined: String = out[-1] + " " + word if out.size() > 0 else word
		if out.size() > 0 and FONT.get_string_size(joined, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x <= max_w:
			out[-1] = joined
		else:
			out.append(word)
	return out


# Prancheta: uma caixa por peça e o nome ao lado, com a segunda linha alinhada pelo nome.
# Uma peça roubada leva uma cruz na caixa e fica riscada e apagada.
func _draw_list() -> void:
	var line := FONT.get_height(8) + 1
	var y := CLIP_TEXT.position.y + FONT.get_ascent(8)
	var x := CLIP_TEXT.position.x
	draw_string(FONT, Vector2(x, y), "OBJECTIVES", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, INK)
	var name_x := x + BOX + 4
	for t: Node2D in owner.targets:
		y += line
		var top := y - CAP
		_frame_rect(Rect2(x, top, BOX, BOX), INK)
		if t.stolen:
			for k in range(1, BOX - 1):
				draw_rect(Rect2(x + k, top + k, 1, 1), INK)
				draw_rect(Rect2(x + BOX - 1 - k, top + k, 1, 1), INK)
		var col := DONE if t.stolen else INK
		var rows := _wrap(t.title, CLIP_TEXT.end.x - name_x)
		for i in rows.size():
			if i > 0:
				y += line
			draw_string(FONT, Vector2(name_x, y), rows[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 8, col)
			if t.stolen:
				var w := FONT.get_string_size(rows[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
				draw_rect(Rect2(name_x, y - 3, w - 1, 1), DONE)


# O fim da noite: a imagem fica com ruído e o resultado aparece numa placa do monitor,
# com o título na cor do resultado. Tudo à mesma escala do resto do ecrã.
func _draw_card() -> void:
	var main: Node2D = owner
	if not main.over:
		return
	var lines: PackedStringArray = main.get_node("HUD/Msg").text.split("\n")
	var won := lines[0].begins_with("HEIST")
	var accent := LIT if won else ALARM
	var line := FONT.get_height(8) + 3
	var w := 0.0
	for l in lines:
		w = maxf(w, FONT.get_string_size(l, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x)
	var plate := Vector2(floorf(w) + 24, line * lines.size() + 14)
	var at := ((FEED.size - plate) / 2).floor()
	_card.draw_rect(Rect2(at, plate), Color("0a120e"))
	for r in [Rect2(at, Vector2(plate.x, 1)), Rect2(at + Vector2(0, plate.y - 1), Vector2(plate.x, 1)),
			Rect2(at, Vector2(1, plate.y)), Rect2(at + Vector2(plate.x - 1, 0), Vector2(1, plate.y))]:
		_card.draw_rect(r, accent)
	for i in lines.size():
		var tw := FONT.get_string_size(lines[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
		var col := accent if i == 0 else STAMPED if i == lines.size() - 1 else OSD
		var pos := Vector2(at.x + floorf((plate.x - tw) / 2), at.y + 7 + FONT.get_ascent(8) + i * line)
		_card.draw_string(FONT, pos, lines[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 8, col)


# Sem ecrã de título à parte: o próprio monitor arranca com o nome do jogo e a escolha da noite,
# por cima de ruído, com a secretária já à volta. As opções escolhem-se com o teclado ou com o rato.
class Picker extends Control:
	const ROW := 16
	var levels: Dictionary
	var done: Callable
	var pick := 1  # "Just Another Tuesday", como antes
	var rows_y := 0.0

	func _ready() -> void:
		process_mode = Node.PROCESS_MODE_ALWAYS
		mouse_filter = Control.MOUSE_FILTER_STOP
		rows_y = 146.0

	func _row_at(p: Vector2) -> int:
		var i := floori((p.y - rows_y + ROW - 4) / ROW)
		return i if i >= 0 and i < levels.size() and p.x > 60 and p.x < size.x - 60 else -1

	func _gui_input(e: InputEvent) -> void:
		if e is InputEventMouseMotion and _row_at(e.position) >= 0:
			pick = _row_at(e.position)
			queue_redraw()
		elif e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT and _row_at(e.position) >= 0:
			done.call(levels.keys()[_row_at(e.position)])

	func _input(e: InputEvent) -> void:
		if not (e is InputEventKey and e.pressed):
			return
		if e.is_action("move_up") or e.is_action("ui_up"):
			pick = posmod(pick - 1, levels.size())
		elif e.is_action("move_down") or e.is_action("ui_down"):
			pick = posmod(pick + 1, levels.size())
		elif not e.echo and (e.is_action("ui_accept") or e.is_action("interact")):
			done.call(levels.keys()[pick])
		queue_redraw()

	func _text(t: String, at: Vector2, col: Color, spacing := 0) -> void:
		var x := at.x
		for ch in t:
			draw_string(FONT, Vector2(x, at.y), ch, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, col)
			x += FONT.get_string_size(ch, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x + spacing

	func _width(t: String, spacing := 0) -> float:
		return FONT.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x + spacing * (t.length() - 1)

	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.04, 0.07, 0.055, 0.82))  # o ruído do ecrã vê-se por baixo
		var title := "THE NIGHT SHIFT"
		var tw := _width(title, 3)  # o título destaca-se pelo espaçamento, não por um píxel maior
		var tx := floorf((size.x - tw) / 2)
		_text(title, Vector2(tx + 1, 76), INK, 3)
		_text(title, Vector2(tx, 75), LIT, 3)
		draw_rect(Rect2(tx, 82, tw, 1), LIT)
		var sub := "VIGIL SECURITY  ·  CCTV ROOM"
		_text(sub, Vector2(floorf((size.x - _width(sub)) / 2), 96), STAMPED)
		var ask := "HOW HARD IS TONIGHT?"
		_text(ask, Vector2(floorf((size.x - _width(ask)) / 2), 126), OSD)
		var names: Array = levels.keys()
		var left := 84.0
		var right := size.x - 84.0
		for i in names.size():
			var lv: Dictionary = levels[names[i]]
			var y := rows_y + i * ROW
			var on := i == pick
			var col := LIT if on else OSD.darkened(0.35)
			if on:  # a letra não tem ">": um triângulo de 4 px, centrado na maiúscula
				for k in 4:
					draw_rect(Rect2(left - 9 + k, y - 7 + k, 1, 7 - 2 * k), LIT)
			_text(names[i], Vector2(left, y), col)
			var info := "%d %s · %d guards" % [lv.pieces, "piece" if lv.pieces == 1 else "pieces", lv.guards]
			_text(info, Vector2(right - _width(info), y), LIT if on else TITLE)
		var keys := "[W/S] choose     [Enter] start"
		_text(keys, Vector2(floorf((size.x - _width(keys)) / 2), size.y - 16), STAMPED)


func pick_difficulty(levels: Dictionary, done: Callable) -> void:
	var p := Picker.new()
	p.levels = levels
	p.done = done
	p.position = FEED.position
	p.size = FEED.size
	add_child(p)
	_crt.material.set_shader_parameter("noise", 1.0)  # sem imagem: só ruído por baixo
	for l: Label in [_cam, _rec, _clock]:
		l.hide()
