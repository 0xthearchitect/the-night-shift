extends "res://art/gallery_test/piece_lit.gd"
# Mini-games in the room: instead of a 1.75 s bar, you play the theft right there on camera.
#   canvas: cut the canvas out of its frame with the blade      safe: turn the dial until it clicks, three times
#   carry:  heavy, wobbly sculpture carried in your arms        glass: three cuts in the glass dome, timed right
#   swap:   swap the egg for the sandbag without the sensor noticing
#   alarm:  alarmed case; you switch it off at the console ([C]) with a code hidden somewhere on the cameras
# Failing makes noise (the nearest guard comes to look). [Q] lets go halfway and keeps what's done.

@export_enum("canvas", "safe", "carry", "glass", "swap", "alarm") var kind := "canvas"
@export var canvas: Texture2D
@export var stand := Vector2.ZERO  # where your partner stands to play, relative to the piece
@export var bag := Vector2.ZERO  # swap: where the sandbag is, relative to the piece
@export var note_at := Vector2.ZERO  # alarm: the note with the code, in world coordinates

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
const PEDESTAL := 21  # plinth lines at the bottom of each piece's art
const SHOUT := 1.2
const SFX := {
	"tick": preload("res://audio/mg_tick.wav"), "click": preload("res://audio/mg_click.wav"),
	"clunk": preload("res://audio/mg_clunk.wav"), "crash": preload("res://audio/mg_crash.wav"),
	"rip": preload("res://audio/mg_rip.wav"), "tink": preload("res://audio/mg_tink.wav"),
	"pop": preload("res://audio/mg_pop.wav"), "beep": preload("res://audio/mg_beep.wav"),
	"key": preload("res://audio/mg_key.wav"), "vault": preload("res://audio/mg_vault.wav"),
}
const SACK := [".kkkkkkkkkk.", "kcccccccccck", "kcccccccccCk", "kCcccccccCCk", ".kkkkkkkkkk."]  # sandbag lying down
const SACK_COL := {"k": Color("15131e"), "c": Color("d8b77a"), "C": Color("a3804a"), "t": Color("9a6f22")}
# 3x5 digits for the code note on the corkboard
const DIGITS := ["111101101101111", "010110010010111", "111001111100111", "111001111001111", "101101111001001",
		"111100111001111", "111100111101111", "111001001001001", "111101111101111", "111101111001111"]

const CANVAS := Rect2i(-13, -42, 26, 18)  # the canvas inside the frame on the wall
const CUT_SPEED := 14.0  # px/s
const SLIP := 0.3  # seconds pushing the blade the wrong way before it tears
const DIAL := Vector2(0, -40)  # the dial, in the middle of the round door (door centre as in art/concepts/src/vault.py)
# the door, drawn like vault_door() in art/concepts/src/vault.py so it can turn and swing open
const VAULT_R := 21
const STEEL := [Color("b8bcc6"), Color("8a8f9c"), Color("5c606c"), Color("3a3d47")]  # steel2, steel, steel3, steel4
const GOLD_D := Color("d9ab3e")
const GOLD_2 := Color("f4dc80")
const GOLD_3 := Color("9a6f22")
const GOLD_4 := Color("5f4216")
const VAULT_IN := [Color("1f1d26"), Color("16151c")]
const CUSHION := Color("6e1424")
const SPIN_TIME := 0.6  # the wheel turns half a turn
const SWING_TIME := 0.9  # then the door opens
const SWING_MAX := 1.36  # 78 degrees, open to the side
const NUMBERS := 20
const TURN := 0.16  # seconds per number while holding A/D
const CARRY_SPEED := 0.55
const SWAY_K := 36.0  # tilt spring (1/s²)
const SWAY_DAMP := 2.4
const SWAY_KICK := 0.15  # how much starting, stopping or turning pushes the sculpture
const SWAY_FALL := 2.6  # tilt in px before it falls (zigzagging in its rhythm gets to 2.9, a single turn to 1.6)
const GLASS_C := Vector2(0, -21)  # centre of the circle on the dome
const GLASS_R := 5.0
const GLASS_REV := 1.4  # seconds per blade lap
const GLASS_WIN := 0.7  # how much of each third counts as a hit
const SWAP_TIME := 2.5  # seconds holding E with the needle in the green
const NEEDLE_MAX := 5.5
const NEEDLE_GREEN := 2.0
const NEEDLE_JITTER := 80.0
const NEEDLE_PUSH := 7.0

var _shout := ""
var _shout_t := 0.0
var _sfx := AudioStreamPlayer.new()
var _held := Node2D.new()  # what your partner carries (sculpture or sandbag), drawn on top
var _path: Array[Vector2i] = []
var _dirs: Array[Vector2] = []
var _cut := 0.0
var _slip := 0.0
var _combo: Array[int] = []
var _dial := 0
var _open := 0
var _turn_t := 0.0
var _anim := -1.0  # seconds since it opened; -1 while closed
var _latches := {}
var loose := false  # dropped, or put down off the plinth
var _drop := Vector2.ZERO
var _sway := 0.0
var _sway_v := 0.0
var _last_v := Vector2.ZERO
var _blade := 0.0  # 0..1, one lap
var _hits := 0
var _bag_taken := false
var _needle := 0.0
var _needle_v := 0.0
var _swap := 0.0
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
		collision_layer = 0  # it hangs on the wall, there's no case on the floor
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
	if owner.room_of(at) == owner.active_room and not owner.map.visible:  # only heard through that room's camera
		_sfx.stream = SFX[name]
		_sfx.play()


func _fail(what: String, sound: String, at := Vector2.INF) -> void:
	_shout = what
	_shout_t = SHOUT
	at = _acc().global_position if at == Vector2.INF else at
	_sound(sound, at)
	owner.noise(at)


# What the partner and main.gd ask for.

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


# E near the piece. Returns true if a mini-game starts (or a plain theft, if the alarm's off).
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


# One step of the mini-game; true once the piece is out.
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
		var into := _blade * 3.0 - _hits  # 0..1 through the third still to cut
		if into >= (1.0 - GLASS_WIN) / 2.0 and into <= (1.0 + GLASS_WIN) / 2.0:
			_hits += 1
			_sound("key")
			if _hits == 3:
				_sound("pop")
		else:
			_fail("tink!", "tink")
	return _hits >= 3


func _play_swap(delta: float, dir: Vector2) -> bool:
	if Input.is_action_pressed("interact"):  # touching the egg or the bag, the sensor feels everything
		_needle_v += (randf_range(-1.0, 1.0) * NEEDLE_JITTER - _needle_v * 1.5) * delta
		_needle += (_needle_v + dir.x * NEEDLE_PUSH) * delta
		if absf(_needle) <= NEEDLE_GREEN:
			_swap += delta / SWAP_TIME
		if absf(_needle) > NEEDLE_MAX:
			_fail("beep beep!", "beep")
			_needle = 0.0
			_needle_v = 0.0
			_swap = 0.0
	# Letting go of E doesn't calm the sensor: the needle stays put and keeps drifting when you grab it again.
	if _swap >= 1.0:
		discovered = true  # the sandbag is where the egg was, so nobody walking past notices
		_held.hide()
		return true
	return false


# carry: the sculpture sways with every start, stop and turn, and falls if it leans too far.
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


# Drawing.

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
			_draw_sack(self, bag + Vector2(-6, 0))  # the stack by the T. rex, you take the top one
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
		draw_rect(Rect2(CANVAS), SLIT)  # the empty frame
		return
	var top_done := _cut >= CANVAS.size.x
	draw_texture(canvas, Vector2(CANVAS.position) + Vector2(0, 1 if top_done else 0))
	if top_done:  # the canvas drops 1 px, what's left above is the slit
		draw_rect(Rect2(CANVAS.position, Vector2(CANVAS.size.x, 1)), SLIT)
		draw_rect(Rect2(CANVAS.position.x, CANVAS.end.y, CANVAS.size.x, 1), SLIT)
	for i in mini(int(_cut), _path.size()):
		draw_rect(Rect2(_path[i], Vector2.ONE), SLIT)
	# the top right corner folds forward and shows the linen back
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


# The safe opening: the wheel turns half a turn and the door swings on its right hinge until it's side-on.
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
			else:  # the opening: steel rim, darkness inside and the shelf with the empty cushion
				c = STEEL[3] if d > r + 1 else STEEL[2] if d > r - 1 else VAULT_IN[1] if d > r - 4 or dy < -12 else VAULT_IN[0]
				if d <= r - 2 and dy in [7, 8]:
					c = STEEL[2] if dy == 7 else STEEL[3]
				if dy in [5, 6] and dx >= -3 and dx <= 2:
					c = CUSHION
			_px(Vector2(dx, dy), c)
	if swing <= 0.0:
		return
	var cs := cos(th)
	var xc := (r + 2) * (1.0 - cs)  # the hinge sits at dx = r + 2
	var thick := roundi(4.0 * sin(th))
	for dy in range(-r - 2, r + 3):
		var w := sqrt(maxf((r + 2) * (r + 2) - dy * dy, 0.0)) * cs
		var x0 := ceili(xc - w)
		for x in range(x0, floori(xc + w) + 1):
			var c := _door_px(roundi((x - xc) / cs), dy, spokes)
			if c.a > 0.0:
				_px(Vector2(x, dy), c)
		for i in thick:  # the door's thickness, on the edge that comes free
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


# The dome: glass outline over the piece, with the cutting circle in front.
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
	for y in range(r.position.y + 3, r.position.y + 8):  # reflection
		draw_rect(Rect2(r.position.x + 2, y, 1, 1), GLASS_HI)
	if stolen:
		return  # the disc came off with the suction cup, leaving the hole
	for i in _hits * 8:  # thirds already cut
		draw_rect(Rect2(_circle(i / 24.0), Vector2.ONE), Color(0.2, 0.25, 0.3, 0.8))


func _circle(t: float) -> Vector2:
	return (GLASS_C + Vector2.from_angle(-PI / 2 + TAU * t) * GLASS_R).round()


# The code on a yellow note on the staff corkboard (note_at: top left corner of the note).
func _draw_note() -> void:
	var at := note_at - global_position
	draw_rect(Rect2(at, Vector2(17, 7)), Color("e8d77a"))
	draw_rect(Rect2(at + Vector2(8, -1), Vector2.ONE), Color("b0383c"))  # drawing pin
	for i in 4:
		var glyph: String = DIGITS[int(code[i])]
		for j in 15:
			if glyph[j] == "1":
				draw_rect(Rect2(at + Vector2(1 + i * 4 + j % 3, 1 + j / 3), Vector2.ONE), Color("2a2030"))


func _draw_sack(item: CanvasItem, foot: Vector2) -> void:  # foot: middle of the bag's bottom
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


# On top of the night: label, keys, mini-game guides, lights and sounds.
func _draw_title() -> void:
	var n := _title_node
	var font := ThemeDB.fallback_font
	var acc := _acc()
	var playing: bool = acc.stealing == self and not owner.over and is_mini()
	if kind == "safe" and _anim < SPIN_TIME:  # the brand and lights are on the door, so they move with it when it opens
		n.draw_rect(Rect2(DIAL + Vector2(0, -5), Vector2.ONE), ALARM)  # the brand stays above the dial
		for i in 3:
			n.draw_rect(Rect2(DIAL + Vector2(-6 + i * 5, -16), Vector2(2, 2)), LIT if i < _open else ALARM_DIM)
	if kind == "alarm" and not stolen:  # alarm light on the front of the plinth
		var blink := int(Time.get_ticks_msec() / 500) % 2 == 0
		n.draw_rect(Rect2(-1, -6, 2, 2), (ALARM if blink else ALARM_DIM) if armed else LIT)
	if kind == "swap" and not stolen:  # weight sensor on the front of the plinth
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
			for i in range(int(_cut) + 1, _path.size(), 2):  # what's left to cut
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


func _keys(n: Node2D, keys: String) -> void:  # keys at their feet, above the piece they clashed with the camera name
	var w := ThemeDB.fallback_font.get_string_size(keys, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
	G.outlined(n, _acc().global_position - global_position + Vector2(-w / 2, 16), keys, OSD)


func disarm() -> void:
	armed = false


# Thief bots don't press keys, they play a model of each mini-game with the same timings.
# hands (0..1) is the bot's skill. Returns how long it takes and when it fails (each fail makes noise).
const BOT_FALL := 0.05  # carry: falls per second while walking, at skill 0
const BOT_TYPE := 1.5  # alarm: seconds typing the code, plus as much again at skill 0
const BOT_WRONG_CODE := 0.25


func bot_try(hands: float) -> Dictionary:
	var slip := 1.0 - hands
	var t := 0.0
	var fails := []
	match kind:
		"canvas":  # the outline at blade speed; at the three corners it can push the wrong way
			var side := _path.size() / CUT_SPEED / 3.0
			for corner in 3:
				t += side + 0.4 - 0.3 * hands
				if randf() < 0.35 * slip:
					fails.append(t)
			t += side
		"safe":  # turn one way until the click; sometimes it locks the wrong number
			for k in 3:
				t += randi_range(1, NUMBERS - 1) * TURN + 0.5 - 0.3 * hands
				if randf() < 0.3 * slip:
					fails.append(t)
					t += 0.5
		"glass":  # wait for the green; missing means waiting another lap
			for k in 3:
				t += randf() * GLASS_REV + 0.2
				while randf() < 0.4 * slip:
					fails.append(t)
					t += GLASS_REV
		"swap":  # part of the time the needle drifts out of the green; if it leaves the bar, start over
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
