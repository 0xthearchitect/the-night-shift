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
	for st: String in ["hover", "pressed", "focus"]:
		t.set_stylebox(st, "Button", on)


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
	_rec.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_clock.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_quiet.text = "NO NEW REPORTS"
	for l: Label in [_cam, _rec, _clock, _quiet]:
		add_child(l)
	var help := _label(Rect2(FEED.position.x, 345, FEED.size.x, TEXT_H), STAMPED)
	help.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	help.text = "[Tab] map     [WASD] move     [E] steal     [Click] radio"
	add_child(help)

	_radio_view.position = RADIO_SCREEN.position
	_radio_view.size = RADIO_SCREEN.size
	_radio_view.clip_contents = true
	_radio_view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_radio_view.add_child(_radio_text)
	_radio_text.add_theme_color_override("font_color", LIT)
	add_child(_radio_view)

	owner.get_node("HUD/Cam").hide()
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
	var list: Label = _place("Objectives", Rect2(516, 17, 112, 76))
	list.add_theme_color_override("font_color", INK)
	list.add_theme_constant_override("line_spacing", 1)
	list.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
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
	_noise = move_toward(_noise, 0.0, delta / NOISE_TIME)
	_crt.material.set_shader_parameter("noise", _noise)
	_t += delta
	var s := int(SHIFT_STARTS_AT + _t)
	_clock.text = "%02d:%02d:%02d" % [s / 3600 % 24, s / 60 % 60, s % 60]
	_rec.text = "REC"
	var msg: Label = main.get_node("HUD/Msg")
	msg.visible = msg.text != ""
	msg.size = Vector2.ZERO  # encolhe até à placa caber no texto
	msg.position = (FEED.get_center() - msg.size / 2).floor()
	_quiet.visible = not main.get_node("HUD/News").visible
	# A lista está na prancheta: não abre nem fecha, só se tapa quando o jogador se vira.
	var list: Label = main.get_node("HUD/Objectives")
	list.visible = not main.room_view.visible
	list.text = list.text.replace("  [L]", "")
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
