extends "res://art/gallery_test/piece_lit.gd"
# Teste dos mini-jogos na sala: a peça não sai numa barra de 1,75 s, joga-se ali, à vista da câmara.
#   canvas: cortar a tela pela moldura com a lâmina        safe: rodar o disco do cofre até ao click, três vezes
#   carry:  escultura pesada e instável, levada nos braços  glass: três cortes no vidro da redoma, no tempo certo
#   swap:   trocar o ovo pelo saco de areia sem o sensor dar por isso
#   alarm:  vitrine com alarme; quem o desliga é o jogador, na consola ([C]), com o código escondido nas câmaras
# Falhar faz barulho (o guarda mais perto vem ver); [Q] larga a meio e o que já está feito fica.

@export_enum("canvas", "safe", "carry", "glass", "swap", "alarm") var kind := "canvas"
@export var canvas: Texture2D
@export var stand := Vector2.ZERO  # onde o cúmplice fica a jogar, a partir da peça
@export var bag := Vector2.ZERO  # swap: onde está o saco de areia, a partir da peça
@export var note_at := Vector2.ZERO  # alarm: o papel com o código, em coordenadas do mundo

const G := preload("res://guard.gd")
const LIT := Color("7fe08a")
const LIT_DIM := Color("3f7a4a")
const ALARM := Color("e4686c")
const ALARM_DIM := Color("5a1e22")
const OSD := Color("dcebe0")
const SLIT := Color("2f1c15")
const LINEN := [Color("dcd2b8"), Color("c9bea3")]
const GOLD := [Color("f4dc80"), Color("9a6f22")]
const GLASS := Color(0.78, 0.92, 0.96, 0.55)
const GLASS_HI := Color(0.95, 1.0, 1.0, 0.85)
const PEDESTAL := 21  # linhas do pedestal no fundo da arte de cada peça
const SHOUT := 1.2
const SFX := {
	"tick": preload("res://audio/mg_tick.wav"), "click": preload("res://audio/mg_click.wav"),
	"clunk": preload("res://audio/mg_clunk.wav"), "crash": preload("res://audio/mg_crash.wav"),
	"rip": preload("res://audio/mg_rip.wav"), "tink": preload("res://audio/mg_tink.wav"),
	"pop": preload("res://audio/mg_pop.wav"), "beep": preload("res://audio/mg_beep.wav"),
	"key": preload("res://audio/mg_key.wav"), "vault": preload("res://audio/mg_vault.wav"),
}
const SACK := [".kkkkkkkkkk.", "kcccccccccck", "kcccccccccCk", "kCcccccccCCk", ".kkkkkkkkkk."]  # saco de areia deitado
const SACK_COL := {"k": Color("15131e"), "c": Color("d8b77a"), "C": Color("a3804a"), "t": Color("9a6f22")}
# algarismos de 3x5 para o papel do código no quadro de cortiça
const DIGITS := ["111101101101111", "010110010010111", "111001111100111", "111001111001111", "101101111001001",
		"111100111001111", "111100111101111", "111001001001001", "111101111101111", "111101111001111"]

# canvas
const CANVAS := Rect2i(-13, -42, 26, 18)  # a tela por dentro da moldura da parede
const CUT_SPEED := 14.0  # px/s
const SLIP := 0.3  # segundos a forçar a lâmina para o lado errado até rasgar
# safe
const DIAL := Vector2(0, -40)  # o disco, no meio da porta redonda (o centro da porta em art/concepts/src/vault.py)
# a porta, desenhada como em vault_door() de art/concepts/src/vault.py, para a poder rodar e abrir
const VAULT_R := 21
const STEEL := [Color("b8bcc6"), Color("8a8f9c"), Color("5c606c"), Color("3a3d47")]  # steel2, steel, steel3, steel4
const GOLD_D := Color("d9ab3e")
const GOLD_2 := Color("f4dc80")
const GOLD_3 := Color("9a6f22")
const GOLD_4 := Color("5f4216")
const VAULT_IN := [Color("1f1d26"), Color("16151c")]
const CUSHION := Color("6e1424")
const SPIN_TIME := 0.6  # a roda dá meia volta
const SWING_TIME := 0.9  # e a porta abre
const SWING_MAX := 1.36  # 78 graus: fica aberta de lado
const NUMBERS := 20
const TURN := 0.16  # segundos por número com A/D carregado
# carry
const CARRY_SPEED := 0.55
const SWAY_K := 36.0  # mola da inclinação (1/s²)
const SWAY_DAMP := 2.4
const SWAY_KICK := 0.15  # quanto um arranque, uma paragem ou uma volta empurram a escultura
const SWAY_FALL := 2.6  # px de inclinação: cai (um zigue-zague no ritmo dela chega a 2,9; uma volta só, a 1,6)
# glass
const GLASS_C := Vector2(0, -21)  # o centro do círculo na redoma
const GLASS_R := 5.0
const GLASS_REV := 1.4  # segundos por volta da lâmina
const GLASS_WIN := 0.7  # parte de cada terço que conta como acerto
# swap
const SWAP_TIME := 2.5  # segundos de E carregado com a agulha no verde
const NEEDLE_MAX := 5.5
const NEEDLE_GREEN := 2.0
const NEEDLE_JITTER := 80.0
const NEEDLE_PUSH := 7.0

var _shout := ""
var _shout_t := 0.0
var _sfx := AudioStreamPlayer.new()
var _held := Node2D.new()  # o que vai nos braços do cúmplice (escultura ou saco), por cima dele
# canvas
var _path: Array[Vector2i] = []
var _dirs: Array[Vector2] = []
var _cut := 0.0
var _slip := 0.0
# safe
var _combo: Array[int] = []
var _dial := 0
var _open := 0
var _turn_t := 0.0
var _anim := -1.0  # segundos desde que abriu; -1 = fechado
var _latches := {}
# carry
var loose := false  # caiu ou foi pousada fora do pedestal
var _drop := Vector2.ZERO
var _sway := 0.0
var _sway_v := 0.0
var _last_v := Vector2.ZERO
# glass
var _blade := 0.0  # 0..1, uma volta
var _hits := 0
# swap
var _bag_taken := false
var _needle := 0.0
var _needle_v := 0.0
var _swap := 0.0
# alarm
var code := ""
var armed := true


func _ready() -> void:
	super()
	add_child(_sfx)
	_held.z_index = 3
	_held.hide()
	_held.draw.connect(_draw_held)
	add_child(_held)
	if kind in ["canvas", "safe"]:
		collision_layer = 0  # está na parede: não há expositor no chão
	var w := CANVAS.size.x
	var h := CANVAS.size.y
	for i in w:
		_add(Vector2i(i, 0), Vector2.RIGHT)
	for j in range(1, h):
		_add(Vector2i(w - 1, j), Vector2.DOWN)
	for i in range(w - 2, -1, -1):
		_add(Vector2i(i, h - 1), Vector2.LEFT)
	for j in range(h - 2, 0, -1):
		_add(Vector2i(0, j), Vector2.UP)
	for k in 3:
		var n := randi() % NUMBERS
		while n == (_combo[-1] if _combo else 0):
			n = randi() % NUMBERS
		_combo.append(n)
	for k in 4:
		code += str(randi() % 10)
	for k in 12:
		var a := k * PI / 6.0
		_latches[Vector2i(roundi(cos(a) * (VAULT_R - 1)), roundi(sin(a) * (VAULT_R - 1)))] = true


func _add(p: Vector2i, d: Vector2) -> void:
	_path.append(CANVAS.position + p)
	_dirs.append(d)


func _acc() -> Node2D:
	return owner.accomplice


func _sound(name: String, at := global_position) -> void:
	if owner.room_of(at) == owner.active_room and not owner.map.visible:  # só se ouve pela câmara dessa sala
		_sfx.stream = SFX[name]
		_sfx.play()


func _fail(what: String, sound: String, at := Vector2.INF) -> void:
	_shout = what
	_shout_t = SHOUT
	at = _acc().global_position if at == Vector2.INF else at
	_sound(sound, at)
	owner.noise(at)


# ---------- o que o cúmplice e o main.gd de teste perguntam ----------

func is_mini() -> bool:
	return kind in ["canvas", "safe", "glass", "swap"]


func reach_points() -> Array:
	if kind == "carry":
		return [global_position + _drop] if loose else [] if stolen else [global_position]
	if stolen:
		return []
	var pts := [global_position, global_position + stand]
	if kind == "swap" and not _bag_taken:
		pts.append(global_position + bag)
	return pts


# E perto da peça. Devolve true se começa um mini-jogo (ou o roubo normal, no alarme desligado).
func begin(acc: Node2D) -> bool:
	match kind:
		"carry":
			acc.carrying = self
			stolen = true
			loose = false
			_sway = 0.0
			_sway_v = 0.0
			_last_v = Vector2.ZERO
			_held.show()
			return false
		"alarm":
			if armed:
				_fail("ALARM!", "beep", global_position)
				owner.news("The %s is alarmed. Staff pin the codes on their noticeboard. Console: [C]" % title)
			return not armed
		"swap":
			if not _bag_taken:
				if acc.global_position.distance_to(global_position + bag) <= owner.STEAL_REACH:
					_bag_taken = true
					_held.show()
				else:
					owner.news("The pedestal weighs the egg. There are sandbags by the T. rex.")
				return false
	acc.global_position = global_position + stand
	return true


# Um passo do mini-jogo; devolve true quando a peça sai.
func play(delta: float) -> bool:
	var dir := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	if dir != Vector2.ZERO or Input.is_action_pressed("interact"):
		owner.guiding = true
	match kind:
		"canvas":
			return _play_canvas(delta, dir)
		"safe":
			return _play_safe(delta, dir)
		"glass":
			return _play_glass(delta)
		"swap":
			return _play_swap(delta, dir)
	return false


func _play_canvas(delta: float, dir: Vector2) -> bool:
	if not Input.is_action_pressed("interact") or dir == Vector2.ZERO:
		_slip = maxf(_slip - delta, 0.0)
	elif dir.dot(_dirs[mini(int(_cut), _path.size() - 1)]) > 0.7:
		_cut += CUT_SPEED * delta
	else:
		_slip += delta
		if _slip >= SLIP:
			_slip = 0.0
			_fail("rrrip!", "rip")
	return _cut >= _path.size()


func _play_safe(delta: float, dir: Vector2) -> bool:
	var turn := int(signf(dir.x))
	if turn == 0:
		_turn_t = 0.0
	else:
		_turn_t -= delta
		if _turn_t <= 0.0:
			_dial = posmod(_dial + turn, NUMBERS)
			_turn_t = TURN
			_sound("click" if _dial == _combo[_open] else "tick")
	if Input.is_action_just_pressed("interact"):
		if _dial == _combo[_open]:
			_open += 1
			_sound("key")
		else:
			_fail("clunk!", "clunk")
	if _open >= _combo.size():
		_anim = 0.0
		_sound("vault")
		return true
	return false


func _play_glass(delta: float) -> bool:
	_blade = fmod(_blade + delta / GLASS_REV, 1.0)
	if Input.is_action_just_pressed("interact"):
		var into := _blade * 3.0 - _hits  # 0..1 dentro do terço que falta cortar
		if into >= (1.0 - GLASS_WIN) / 2.0 and into <= (1.0 + GLASS_WIN) / 2.0:
			_hits += 1
			_sound("key")
			if _hits == 3:
				_sound("pop")
		else:
			_fail("tink!", "tink")
	return _hits >= 3


func _play_swap(delta: float, dir: Vector2) -> bool:
	if Input.is_action_pressed("interact"):  # a mexer no ovo e no saco: o sensor sente tudo
		_needle_v += (randf_range(-1.0, 1.0) * NEEDLE_JITTER - _needle_v * 1.5) * delta
		_needle += (_needle_v + dir.x * NEEDLE_PUSH) * delta
		if absf(_needle) <= NEEDLE_GREEN:
			_swap += delta / SWAP_TIME
		if absf(_needle) > NEEDLE_MAX:
			_fail("beep beep!", "beep")
			_needle = 0.0
			_needle_v = 0.0
			_swap = 0.0
	# Largar o E não acalma o sensor: a agulha fica onde está e continua a fugir ao voltar a segurar.
	if _swap >= 1.0:
		discovered = true  # o saco ficou no lugar do ovo: quem passa não dá pela falta
		_held.hide()
		return true
	return false


# carry: a escultura balança com cada arranque, paragem e volta; se inclina demais, cai.
func wobble(delta: float, v: Vector2) -> bool:
	var kick := (v - _last_v)
	_last_v = v
	_sway_v += -(kick.x + kick.y * 0.6) * SWAY_KICK
	_sway_v += (-_sway * SWAY_K - _sway_v * SWAY_DAMP) * delta
	_sway += _sway_v * delta
	if absf(_sway) > SWAY_FALL:
		put_down(_acc().global_position)
		_fail("crash!", "crash")
		return false
	return true


func put_down(at: Vector2) -> void:
	loose = true
	_drop = at - global_position
	_held.hide()
	_acc().carrying = null


# ---------- desenho ----------

func _process(delta: float) -> void:
	_shout_t = maxf(_shout_t - delta, 0.0)
	if _anim >= 0.0:
		_anim += delta
	if _held.visible:
		_held.global_position = _acc().global_position
		_held.queue_redraw()
	queue_redraw()


func _obj_rect() -> Rect2:
	return Rect2(0, 0, art.get_width(), art.get_height() - PEDESTAL)


func _draw() -> void:
	match kind:
		"canvas":
			_draw_canvas()
		"safe":
			if _anim >= 0.0:
				_draw_vault()
			else:
				_draw_dial()
		"carry":
			draw_texture(art_empty if stolen else art, _art_at(art_empty if stolen else art))
			if loose:
				draw_texture_rect_region(art, Rect2(_drop + Vector2(-art.get_width() / 2.0, 5 - _obj_rect().size.y), _obj_rect().size), _obj_rect())
		"swap":
			draw_texture(art_empty if stolen else art, _art_at(art_empty if stolen else art))
			_draw_sack(self, bag + Vector2(-6, 0))  # a pilha ao pé do T. rex: leva-se o de cima
			_draw_sack(self, bag + Vector2(5, 0))
			if stolen:
				_draw_sack(self, Vector2(0, -13))
			elif not _bag_taken:
				_draw_sack(self, bag + Vector2(0, -4))
		"glass":
			draw_texture(art_empty if stolen else art, _art_at(art_empty if stolen else art))
			_draw_dome()
		"alarm":
			draw_texture(art_empty if stolen else art, _art_at(art_empty if stolen else art))
			_draw_note()
	_title_node.queue_redraw()


func _art_at(tex: Texture2D) -> Vector2:
	return Vector2(-tex.get_width() / 2.0, 8.0 - tex.get_height())


func _draw_canvas() -> void:
	if stolen:
		draw_rect(Rect2(CANVAS), SLIT)  # a moldura vazia
		return
	var top_done := _cut >= CANVAS.size.x
	draw_texture(canvas, Vector2(CANVAS.position) + Vector2(0, 1 if top_done else 0))
	if top_done:  # a tela desce 1 px: o que fica por cima é a fenda
		draw_rect(Rect2(CANVAS.position, Vector2(CANVAS.size.x, 1)), SLIT)
		draw_rect(Rect2(CANVAS.position.x, CANVAS.end.y, CANVAS.size.x, 1), SLIT)
	for i in mini(int(_cut), _path.size()):
		draw_rect(Rect2(_path[i], Vector2.ONE), SLIT)
	# o canto de cima à direita dobra para a frente e mostra o linho das costas
	var fold := clampi(int((_cut - CANVAS.size.x) / 3.0), 0, 4)
	var corner := Vector2(CANVAS.end.x - 2, CANVAS.position.y + 1)
	for j in fold:
		for i in fold - j:
			draw_rect(Rect2(corner + Vector2(-i, j), Vector2.ONE), LINEN[(i + j) % 2])


func _draw_dial() -> void:
	for y in range(-4, 5):
		for x in range(-4, 5):
			var d := Vector2(x, y).length()
			if d <= 4.3:
				var c := Color("2f2c37")
				if d > 3.2:
					c = GOLD[0] if (x < 0 or y < 0) else GOLD[1]
				draw_rect(Rect2(DIAL + Vector2(x, y), Vector2.ONE), c)
	var a := -PI / 2 + TAU * _dial / NUMBERS
	for r in [1, 2]:
		draw_rect(Rect2((DIAL + Vector2.from_angle(a) * r).round(), Vector2.ONE), Color("d8d4ca"))


# O cofre a abrir: a roda dá meia volta e a porta roda na dobradiça da direita, até ficar de lado.
func _draw_vault() -> void:
	var r := VAULT_R
	var spin_t := clampf(_anim / SPIN_TIME, 0.0, 1.0)
	var spin := (1.0 - pow(1.0 - spin_t, 2.0)) * PI
	var spokes := {}
	for k in 6:
		var a := k * PI / 3.0 + 0.3 + spin
		for t in range(3, 10):
			spokes[Vector2i(roundi(cos(a) * t), roundi(sin(a) * t))] = GOLD_3 if k > 2 else GOLD_D
	var swing := clampf((_anim - SPIN_TIME) / SWING_TIME, 0.0, 1.0)
	var th := SWING_MAX * swing * swing * (3.0 - 2.0 * swing)
	for dy in range(-r - 2, r + 3):
		for dx in range(-r - 2, r + 3):
			var d := Vector2(dx, dy).length()
			if d > r + 2:
				continue
			var c: Color
			if swing <= 0.0:
				c = _door_px(dx, dy, spokes)
			else:  # o vão: aro de aço, o escuro lá dentro e a prateleira com a almofada vazia
				c = STEEL[3] if d > r + 1 else STEEL[2] if d > r - 1 else VAULT_IN[1] if d > r - 4 or dy < -12 else VAULT_IN[0]
				if d <= r - 2 and dy in [7, 8]:
					c = STEEL[2] if dy == 7 else STEEL[3]
				if dy in [5, 6] and dx >= -3 and dx <= 2:
					c = CUSHION
			_px(Vector2(dx, dy), c)
	if swing <= 0.0:
		return
	var cs := cos(th)
	var xc := (r + 2) * (1.0 - cs)  # a dobradiça fica em dx = r + 2
	var thick := roundi(4.0 * sin(th))
	for dy in range(-r - 2, r + 3):
		var w := sqrt(maxf((r + 2) * (r + 2) - dy * dy, 0.0)) * cs
		var x0 := ceili(xc - w)
		for x in range(x0, floori(xc + w) + 1):
			var c := _door_px(roundi((x - xc) / cs), dy, spokes)
			if c.a > 0.0:
				_px(Vector2(x, dy), c)
		for i in thick:  # a espessura da porta, na aresta que se solta
			_px(Vector2(x0 - 1 - i, dy), STEEL[3] if i == thick - 1 else STEEL[2])


func _door_px(dx: int, dy: int, spokes: Dictionary) -> Color:
	var r := VAULT_R
	var d := Vector2(dx, dy).length()
	if d > r + 2:
		return Color.TRANSPARENT
	var c: Color = STEEL[3] if d > r + 1 else STEEL[2] if d > r - 2 else (STEEL[0] if dx + dy < -8 else STEEL[1] if dx + dy < 10 else STEEL[2])
	if _latches.has(Vector2i(dx, dy)):
		c = GOLD_2
	if d >= 9.0 and d <= 10.5:
		c = GOLD_D if dy < 0 else GOLD_3
	if spokes.has(Vector2i(dx, dy)):
		c = spokes[Vector2i(dx, dy)]
	if absi(dx) <= 2 and absi(dy) <= 2:
		c = GOLD_2 if absi(dx) <= 1 and absi(dy) <= 1 else GOLD_4
	return c


func _px(at: Vector2, c: Color) -> void:
	draw_rect(Rect2(DIAL + at, Vector2.ONE), c)


# A redoma: contorno de vidro por cima da peça, com o círculo a cortar à frente.
func _dome_rect() -> Rect2i:
	var top := int(8 - art.get_height()) - 3
	return Rect2i(-12, top, 24, -13 - top)


func _draw_dome() -> void:
	var r := _dome_rect()
	for x in range(r.position.x, r.end.x):
		var round_off := 2 if x in [r.position.x, r.end.x - 1] else 1 if x in [r.position.x + 1, r.end.x - 2] else 0
		draw_rect(Rect2(x, r.position.y + round_off, 1, 1), GLASS)
	for y in range(r.position.y + 2, r.end.y):
		draw_rect(Rect2(r.position.x, y, 1, 1), GLASS)
		draw_rect(Rect2(r.end.x - 1, y, 1, 1), GLASS)
	for y in range(r.position.y + 3, r.position.y + 8):  # o reflexo
		draw_rect(Rect2(r.position.x + 2, y, 1, 1), GLASS_HI)
	if stolen:
		return  # o disco saiu com a ventosa: fica o buraco
	for i in _hits * 8:  # os terços já cortados
		draw_rect(Rect2(_circle(i / 24.0), Vector2.ONE), Color(0.2, 0.25, 0.3, 0.8))


func _circle(t: float) -> Vector2:
	return (GLASS_C + Vector2.from_angle(-PI / 2 + TAU * t) * GLASS_R).round()


# O código num papel amarelo no quadro de cortiça do pessoal (note_at: canto de cima à esquerda do papel).
func _draw_note() -> void:
	var at := note_at - global_position
	draw_rect(Rect2(at, Vector2(17, 7)), Color("e8d77a"))
	draw_rect(Rect2(at + Vector2(8, -1), Vector2.ONE), Color("b0383c"))  # o pionês
	for i in 4:
		var glyph: String = DIGITS[int(code[i])]
		for j in 15:
			if glyph[j] == "1":
				draw_rect(Rect2(at + Vector2(1 + i * 4 + j % 3, 1 + j / 3), Vector2.ONE), Color("2a2030"))


func _draw_sack(item: CanvasItem, foot: Vector2) -> void:  # foot: o meio do fundo do saco
	var at := foot + Vector2(-6, -SACK.size())
	for y in SACK.size():
		for x in SACK[y].length():
			var ch: String = SACK[y][x]
			if ch != ".":
				item.draw_rect(Rect2(at + Vector2(x, y), Vector2.ONE), SACK_COL[ch])


func _draw_held() -> void:
	if kind == "carry":
		var o := _obj_rect()
		_held.draw_texture_rect_region(art, Rect2(Vector2(-o.size.x / 2.0 + roundf(_sway), -24), o.size), o)
	else:
		_draw_sack(_held, Vector2(9, -2))


# Por cima da noite: letreiro, teclas, guias do mini-jogo, luzes e o que se ouve.
func _draw_title() -> void:
	var n := _title_node
	var font := ThemeDB.fallback_font
	var acc := _acc()
	var playing: bool = acc.stealing == self and not owner.over and is_mini()
	if kind == "safe" and _anim < SPIN_TIME:  # a marca e as luzes estão na porta: vão com ela quando abre
		n.draw_rect(Rect2(DIAL + Vector2(0, -5), Vector2.ONE), ALARM)  # a marca fixa por cima do disco
		for i in 3:
			n.draw_rect(Rect2(DIAL + Vector2(-6 + i * 5, -16), Vector2(2, 2)), LIT if i < _open else ALARM_DIM)
	if kind == "alarm" and not stolen:  # a luz do alarme na frente do pedestal
		var blink := int(Time.get_ticks_msec() / 500) % 2 == 0
		n.draw_rect(Rect2(-1, -6, 2, 2), (ALARM if blink else ALARM_DIM) if armed else LIT)
	if kind == "swap" and not stolen:  # o sensor de peso na frente do pedestal
		for x in range(-5, 6):
			var green := absf(x) <= NEEDLE_GREEN
			n.draw_rect(Rect2(x, -4, 1, 1), (LIT_DIM if green else ALARM_DIM))
		if playing:
			n.draw_rect(Rect2(roundf(clampf(_needle, -5, 5)), -6, 1, 3), OSD)
			n.draw_rect(Rect2(-5, -2, roundf(11 * _swap), 1), LIT)
	if _shout_t > 0.0:
		var at := acc.global_position - global_position + Vector2(8, -44)
		if kind == "carry":
			at = _drop + Vector2(8, -30)
		G.outlined(n, at, _shout, ALARM)
	if acc.carrying == self and not owner.over:
		_keys(n, "[Q] put it down")
		if absf(_sway) > SWAY_FALL * 0.6:
			G.outlined(n, acc.global_position - global_position + Vector2(10, -40), "whoa!", ALARM)
	if not target or (stolen and not loose):
		return
	var top: float
	match kind:
		"canvas":
			top = CANVAS.position.y - 10.0
		"safe":
			top = DIAL.y - 28.0
		_:
			top = 6.0 - art.get_height() - (4.0 if kind == "glass" else 0.0)
	var label_at := _drop if loose else Vector2.ZERO
	var w := font.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
	if not loose:
		G.outlined(n, label_at + Vector2(-w / 2, top), title, Color(1, 1, 0.6))
	if playing:
		_keys(n, {"canvas": "[WASD] cut  [E] hold  [Q] let go", "safe": "[A][D] turn  [E] open  [Q] let go",
				"glass": "[E] cut on the green  [Q] let go", "swap": "[E] hold  [A][D] steady  [Q] let go"}[kind])
		if kind == "canvas":
			for i in range(int(_cut) + 1, _path.size(), 2):  # o que falta cortar
				n.draw_rect(Rect2(_path[i], Vector2.ONE), LIT)
			n.draw_rect(Rect2(_path[mini(int(_cut), _path.size() - 1)], Vector2.ONE), ALARM if _slip > 0.0 else Color.WHITE)
		if kind == "safe" and _dial == _combo[_open]:
			G.outlined(n, DIAL + Vector2(7, -6), "click", LIT)
		if kind == "glass":
			var lo := (_hits + (1.0 - GLASS_WIN) / 2.0) / 3.0
			var hi := (_hits + (1.0 + GLASS_WIN) / 2.0) / 3.0
			for i in 24:
				if i / 24.0 >= lo and i / 24.0 <= hi:
					n.draw_rect(Rect2(_circle(i / 24.0), Vector2.ONE), LIT)
			n.draw_rect(Rect2(_circle(_blade), Vector2.ONE), Color.WHITE)
		return
	if acc.stealing or acc.carrying or owner.over or owner.piece_near(acc.global_position) != self:
		return
	var hint := ""
	var col := OSD
	match kind:
		"canvas":
			hint = "[E] cut the canvas"
		"safe":
			hint = "[E] crack the safe"
		"carry":
			hint = "[E] pick it up (heavy)"
		"glass":
			hint = "[E] cut the glass"
		"swap":
			if _bag_taken:
				hint = "[E] swap it for the sandbag"
			elif acc.global_position.distance_to(global_position + bag) <= owner.STEAL_REACH:
				hint = "[E] take the sandbag"
				label_at = bag + Vector2(0, 14 - top)
			else:
				hint = "[E] swap: needs a sandbag"
		"alarm":
			hint = "[E] steal" if not armed else "alarm on: [C] console"
			col = OSD if not armed else ALARM
	w = font.get_string_size(hint, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
	G.outlined(n, label_at + Vector2(-w / 2, top - (0.0 if loose else 10.0)), hint, col)


func _keys(n: Node2D, keys: String) -> void:  # as teclas aos pés dele: por cima da peça chocavam com o nome da câmara
	var w := ThemeDB.fallback_font.get_string_size(keys, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
	G.outlined(n, _acc().global_position - global_position + Vector2(-w / 2, 16), keys, OSD)


func disarm() -> void:
	armed = false


# Os ladrões automáticos não carregam em teclas: jogam um modelo de cada mini-jogo com as mesmas durações.
# hands (0..1) é a destreza do nível. Devolve quanto tempo leva e em que instantes falha (cada falha faz barulho).
const BOT_FALL := 0.05  # carry: quedas por segundo a andar, com destreza 0
const BOT_TYPE := 1.5  # alarm: segundos a escrever o código, mais outro tanto com destreza 0
const BOT_WRONG_CODE := 0.25


func bot_try(hands: float) -> Dictionary:
	var slip := 1.0 - hands
	var t := 0.0
	var fails := []
	match kind:
		"canvas":  # o perímetro à velocidade da lâmina; nas três esquinas pode forçar para o lado errado
			var side := _path.size() / CUT_SPEED / 3.0
			for corner in 3:
				t += side + 0.4 - 0.3 * hands
				if randf() < 0.35 * slip:
					fails.append(t)
			t += side
		"safe":  # roda num sentido até ouvir o click; às vezes prende o número errado
			for k in 3:
				t += randi_range(1, NUMBERS - 1) * TURN + 0.5 - 0.3 * hands
				if randf() < 0.3 * slip:
					fails.append(t)
					t += 0.5
		"glass":  # espera pelo verde; falhar é esperar mais uma volta
			for k in 3:
				t += randf() * GLASS_REV + 0.2
				while randf() < 0.4 * slip:
					fails.append(t)
					t += GLASS_REV
		"swap":  # parte do tempo a agulha foge do verde; se sair da barra, recomeça
			var need := SWAP_TIME / (0.6 + 0.4 * hands)
			while randf() < 0.5 * slip:
				t += randf() * need
				fails.append(t)
			t += need
		"carry":
			t = 0.3
		_:
			t = owner.accomplice.STEAL_TIME
	return {"time": t, "fails": fails}
