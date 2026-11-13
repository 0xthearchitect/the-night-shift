extends "res://room_view.gd"
# A sala de segurança aprovada (art/concepts/sala_seguranca_320.pxo) a 320x180, mostrada a 2x do ecrã de 640x360.
# O fundo vem de security_room_320.py; aqui escrevem-se as horas, o balão, as respostas e a suspeita,
# tudo a esta escala para não haver dois tamanhos de píxel no mesmo ecrã.
# Diálogo: variante B de art/concepts/dialogo/ (mais ar entre linhas, respostas sem caixa e seta na escolhida).

const BACKGROUND := preload("res://art/gallery_test/security_room.png")
const FONT := preload("res://art/gallery_test/pixel_font.fnt")
const INK := Color("140e1a")
const SHELL := [Color("1b171f"), Color("262430"), Color("34323f"), Color("4a4855"), Color("6a6c7c")]
const PAPER := [Color("6f6a58"), Color("8f8a72"), Color("aaa48a"), Color("c4bea2")]
const GLASS := Color("0a120e")
const RED := Color("b0383c")
const LED := Color("7fe08a")
# As mesmas medidas do security_room_320.py.
const PANEL := 138
const SUSP := Rect2i(236, 8, 81, 26)  # (236, 8) a (316, 33)
const SCREEN := Rect2i(219, 61, 55, 29)  # ecrã do monitor, por dentro do vidro
const BUBBLE_AT := Vector2i(56, 8)
const PAD := 8  # do contorno do balão ao texto
const LEAD := 12  # de linha a linha, nome incluído
const TEXT_W := 160  # o balão acaba antes da placa da suspeita
const ANSWER_X := 12  # o texto das respostas começa depois da seta
const ANSWER_W := 312 - ANSWER_X - 5
const TAIL_X := 88  # por cima do boné do Frank
const MAX_LINES := 2  # com 3, o balão desce até ao boné
const CAP_TOP := 57  # topo do boné: a ponta do balão não lhe toca
const STATIC_FPS := 12.0
# As pessoas, por cima do fundo (security_room_320.py), para estarem vivas: respiram (a cabeça desce 1 px),
# piscam os olhos e mexem a boca. Medidas em píxeis da figura, a contar do canto de cima.
# Cada guarda tem a sua figura a 78 px (art/concepts/src/guards_78.py), todas com a mesma grelha do Frank;
# faces.json diz onde ficam o olho, a cor da pálpebra e a boca de cada um.
const GUARDS := "res://art/gallery_test/sr_guards/"
const HERO := preload("res://art/gallery_test/sr_hero.png")
const GUARD_AT := Vector2(61, 57)  # o Frank aprovado em (70, 57), menos as 9 colunas de folga das figuras
const HERO_AT := Vector2(150, 41)
const GUARD_NECK := 31  # a cabeça são as filas de cima até aqui
const HERO_NECK := 53
const HERO_EYE := Rect2(24, 40, 6, 4)
const HERO_MOUTH := Rect2(23, 48, 5, 2)
const SKIN := Color("f7d3ad")
const CHARS_PER_SEC := 45.0
const HERO_TALK := 0.5  # o protagonista responde antes de o guarda continuar
const MUG := Vector2(282, 86)  # por cima da caneca da secretária
const RADIO_LED := Vector2(294, 79)  # ponta da antena
const MON_LED := Vector2(274, 92)

var _idle := _box(Color.TRANSPARENT, INK)
var _picked := _box(GLASS, LED)
var _static_seed := 0
var _reaction := ""  # "Hm. Okay." ou "...Right.": vai para a linha do nome, para a fala caber em 2 linhas
var _t := 0.0
var _chars := 0.0  # quantas letras da fala já apareceram; negativo enquanto o protagonista ainda fala
var _blink := {"guard": 2.0, "hero": 3.3}  # segundos até ao próximo piscar
var _guard_tex: Texture2D
var _face := {}
var _faces: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(GUARDS + "faces.json"))


func start(guard_name: String, lines: Array) -> void:
	var id := guard_name.to_lower().replace(" ", "_")
	if not _faces.has(id):
		id = "frank"
	_guard_tex = load(GUARDS + id + ".png")
	_face = _faces[id]
	super(guard_name, lines)


func _ready() -> void:
	super()
	_speech.hide()  # o texto vai para o balão, desenhado em _draw
	answers.position = Vector2(4, PANEL + 3)
	answers.size = Vector2(312, 39)
	answers.add_theme_constant_override("separation", 0)


func _process(delta: float) -> void:
	if visible:
		_static_seed = int(Time.get_ticks_msec() / (1000.0 / STATIC_FPS))
		_t += delta
		_chars += delta * CHARS_PER_SEC
		for who in _blink:
			_blink[who] -= delta
			if _blink[who] < -0.12:
				_blink[who] = randf_range(2.5, 5.0)
		queue_redraw()


func _box(fill: Color, edge: Color) -> StyleBox:
	var s: StyleBox = StyleBoxEmpty.new()
	if fill.a > 0.0:
		var flat := StyleBoxFlat.new()
		flat.bg_color = fill
		flat.border_color = edge
		flat.set_border_width_all(1)
		flat.anti_aliasing = false
		s = flat
	s.content_margin_left = ANSWER_X
	s.content_margin_right = 5
	s.content_margin_top = 2
	s.content_margin_bottom = 1
	return s


func _show_line(prefix: String) -> void:
	_reaction = prefix.strip_edges()
	_chars = -HERO_TALK * CHARS_PER_SEC if _reaction else 0.0  # depois de uma resposta, fala primeiro o protagonista
	super("")


func _button(text: String, cb: Callable) -> void:
	super(text, cb)
	var b: Button = answers.get_child(-1)
	b.add_theme_font_override("font", FONT)
	b.add_theme_stylebox_override("normal", _idle)
	# Só a resposta com o foco acende; o rato muda o foco (room_view.gd).
	b.add_theme_stylebox_override("hover", _idle)
	for state in ["pressed", "focus", "hover_pressed"]:
		b.add_theme_stylebox_override(state, _picked)
	b.add_theme_color_override("font_color", PAPER[3])
	b.add_theme_color_override("font_hover_color", PAPER[3])
	for state in ["font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		b.add_theme_color_override(state, LED)
	b.draw.connect(func(): _arrow(b))


func _arrow(b: Button) -> void:
	if b.has_focus():
		for k in 4:
			b.draw_rect(Rect2(4 + k, 3 + k, 1, 7 - 2 * k), LED)


# A letra tem o topo das maiúsculas 7 píxeis acima da linha de base.
func _stamp(x: int, y: int, text: String, col: Color) -> void:
	draw_string(FONT, Vector2(x, y + 7), text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, col)


func width(text: String) -> int:
	return int(FONT.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x) - 1  # sem o espaço depois da última letra


func _stamp_c(x0: int, x1: int, y: int, text: String, col: Color) -> void:
	_stamp((x0 + x1 + 1 - width(text)) / 2, y, text, col)


func _wrap(text: String) -> PackedStringArray:
	var out := PackedStringArray()
	for word in text.split(" "):
		var joined: String = out[-1] + " " + word if out.size() > 0 else word
		if out.size() > 0 and width(joined) <= TEXT_W:
			out[-1] = joined
		else:
			out.append(word)
	return out


# A figura com a cabeça 1 px abaixo enquanto expira; o olho fechado e a boca aberta por cima.
func _person(tex: Texture2D, at: Vector2, neck: int, period: float, eye: Rect2, lid: Color, closed: bool, mouth: Rect2, talking: bool) -> void:
	var w := tex.get_width()
	var bob := 1.0 if fmod(_t, period) > period * 0.55 else 0.0
	draw_texture_rect_region(tex, Rect2(at + Vector2(0, neck), Vector2(w, tex.get_height() - neck)), Rect2(0, neck, w, tex.get_height() - neck))
	draw_texture_rect_region(tex, Rect2(at + Vector2(0, bob), Vector2(w, neck)), Rect2(0, 0, w, neck))
	var head := at + Vector2(0, bob)
	if closed:
		draw_rect(Rect2(head + eye.position, eye.size), lid)
		draw_rect(Rect2(head + eye.position + Vector2(0, eye.size.y - 2), Vector2(eye.size.x, 1)), INK)
	if talking and int(_t * 10.0) % 2 == 0:
		draw_rect(Rect2(head + mouth.position, mouth.size), INK)


func _ambient() -> void:
	# o LED do monitor pisca ao segundo; o rádio dá dois toques de 3 em 3 segundos
	if int(_t) % 2 == 1:
		draw_rect(Rect2(MON_LED, Vector2.ONE), SHELL[2])
	var r := fmod(_t, 3.0)
	if r < 0.1 or (r > 0.25 and r < 0.35):
		draw_rect(Rect2(RADIO_LED, Vector2.ONE), RED)
	# vapor da caneca: três fios que sobem e se desfazem
	for k in 3:
		var life := fmod(_t / 2.4 + k / 3.0, 1.0)
		var y := MUG.y - floorf(life * 10.0)
		var x := MUG.x + roundf(sin(life * TAU + k) * 1.0)
		draw_rect(Rect2(x, y, 1, 1), PAPER[3] if life < 0.4 else PAPER[1] if life < 0.8 else SHELL[3])


func _draw() -> void:
	draw_texture(BACKGROUND, Vector2.ZERO)
	_ambient()
	var guard_talks := _chars >= 0.0 and _chars < _speech.text.length() - _guard_name.length() - 2  # sem o "Frank: "
	var e: Array = _face.eye
	var m: Array = _face.mouth
	_person(_guard_tex, GUARD_AT, GUARD_NECK, 3.2, Rect2(e[0], e[1], e[2], e[3]), Color(_face.lid), _blink.guard < 0.0,
			Rect2(m[0], m[1], m[2], m[3]), guard_talks)
	_person(HERO, HERO_AT, HERO_NECK, 3.7, HERO_EYE, SKIN, _blink.hero < 0.0, HERO_MOUTH, _chars < 0.0)
	# Estática: a conversar, o jogador não vê as câmaras.
	var rng := RandomNumberGenerator.new()
	rng.seed = _static_seed
	for y in SCREEN.size.y:
		for x in SCREEN.size.x:
			draw_rect(Rect2(SCREEN.position + Vector2i(x, y), Vector2.ONE), SHELL[rng.randi_range(0, 3)])
	# As horas são as mesmas da vista das câmaras.
	var clock: Label = owner.get_node("HUD/Monitor")._clock
	var hm := clock.text.left(5)
	if int(clock.text.right(2)) % 2 == 1:  # os dois pontos piscam ao segundo
		hm = hm.replace(":", " ")
	_stamp_c(10, 44, 11, hm, LED)
	# Suspeita
	var inner := Rect2i(SUSP.position + Vector2i(4, 13), Vector2i(SUSP.size.x - 8, SUSP.size.y - 17))
	var fill := int(round(inner.size.x * owner.suspicion / 100.0))
	if fill > 0:
		draw_rect(Rect2(inner.position, Vector2(fill, inner.size.y)), RED)
	_stamp_c(SUSP.position.x + 3, SUSP.end.x - 4, SUSP.position.y + 14, "%d%%" % int(owner.suspicion), PAPER[3])
	# Balão do guarda: nome em cima, fala por baixo. Enquanto o protagonista responde, ainda não há balão.
	if _chars < 0.0:
		return
	var parts := _speech.text.split(": ", true, 1)
	if parts.size() < 2:
		return
	var lines := _wrap(parts[1])
	var who := parts[0].to_upper()
	var widest := width(who + "  " + _reaction) if _reaction else width(who)
	for l in lines:
		widest = maxi(widest, width(l))
	var x0 := BUBBLE_AT.x
	var y0 := BUBBLE_AT.y
	var text_y := y0 + PAD - 3
	var x1 := x0 + 2 * PAD + widest
	var y1 := text_y + LEAD * lines.size() + 8 + PAD - 3
	draw_rect(Rect2i(x0 + 1, y0, x1 - x0 - 1, y1 - y0 + 1), INK)
	draw_rect(Rect2i(x0, y0 + 1, x1 - x0 + 1, y1 - y0 - 1), INK)
	draw_rect(Rect2i(x0 + 1, y0 + 1, x1 - x0 - 1, y1 - y0 - 1), PAPER[3])
	# A ponta encolhe quando o balão cresce, para não tocar no boné.
	var tail := clampi(CAP_TOP - 2 - y1, 0, 5)
	for i in tail:
		var hw := tail - 1 - i
		draw_rect(Rect2i(TAIL_X - hw, y1 + i, hw * 2 + 1, 1), PAPER[3])
		draw_rect(Rect2i(TAIL_X - hw - 1, y1 + i, 1, 1), INK)
		draw_rect(Rect2i(TAIL_X + hw + 1, y1 + i, 1, 1), INK)
	if tail > 0:
		draw_rect(Rect2i(TAIL_X, y1 + tail, 1, 1), INK)
	_stamp(x0 + PAD, text_y, who, RED)
	if _reaction:
		_stamp(x0 + PAD + width(who + "  ") + 1, text_y, _reaction, INK)
	var left := int(maxf(_chars, 0.0))
	for i in lines.size():
		_stamp(x0 + PAD, text_y + LEAD * (i + 1), lines[i].left(left), INK)
		left -= lines[i].length() + 1
