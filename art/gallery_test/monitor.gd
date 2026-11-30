extends Control
# The security desk around the camera feed. The game runs at 640x360 (exactly 3x on 1080p)
# and the museum only fills the monitor's 480x270 hole. The HUD lives on desk objects.
# This only changes how things look, the rules stay in main.gd.
# Positions have to match the grid in tools/monitor_frame.py.

const FRAME := preload("res://art/gallery_test/monitor_frame.png")
const FONT := preload("res://art/gallery_test/pixel_font.fnt")
const SCREEN := Vector2i(640, 360)
const FEED := Rect2(12, 12, 480, 270)
const MARGIN := 6  # text to screen edge, same in all four corners
const TEXT_H := 10  # 7 for a capital, 2 for descenders, 1 spare
const CAP := 7
const INK := Color("140e1a")
const OSD := Color("dcebe0")
const TITLE := Color("6a6c7c")
const STAMPED := Color("aaa48a")
const LIT := Color("7fe08a")
const KEY_OFF := Color("34323f")
const KEY_HOT := Color("4a4855")  # mouse over it: the key looks pressed
const KEYS := Rect2(FEED.position.x, 309, FEED.size.x, 13)
const KEY_GAP := 2
const SUSPICION_AT := Vector2(514, 109)
const NOISE_TIME := 0.18  # how long the camera switch lasts, short so it doesn't hide someone running
const SHIFT_STARTS_AT := 6420.0  # 01:47:00
const RADIO_SCREEN := Rect2(598, 268, 25, 9)  # the walkie-talkie display painted on the frame
const RADIO_LED := Vector2(620, 209)  # tip of the antenna
const RADIO_SCROLL := 18.0  # ticker speed, px/s
const DOOR := Rect2(508, 140, 127, 39)  # the door panel, same as in tools/monitor_frame.py
const CLIP_TEXT := Rect2(516, 17, 112, 76)  # the clipboard paper, inside the margin
const BOX := 7  # one box per objective, as tall as a capital
const DONE := Color("6f6a58")  # paper in shadow, a finished objective fades out
const GOLD := Color("d9ab3e")
const ALARM := Color("e4686c")  # the REC red, a bit lighter so it reads on the glass
const KNOCK := preload("res://audio/knock.wav")
const LOGO := preload("res://art/gallery_test/logo_dots.png")  # from tools/logo_dots.py
const MON := Rect2(2, 2, 500, 297)  # the monitor with its outline, inside the frame
const MON_CENTRED := Vector2(68, 29)  # frame offset that centres the monitor (297 is odd: 31 on top, 32 below)
const PAN_TIME := 1.4
const DESK_DIM := 0.75  # the desk, lights still off, when the camera finishes pulling back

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
var _card := Control.new()  # end of the night, drawn over the static
var _exits := Control.new()  # where each door of the room on screen leads
var _knock := AudioStreamPlayer.new()
var _phase := ""
var _dark: Control = null  # hides the desk on the title screen and lights up when the shift starts
var _dark_a := 1.0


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
	s.content_margin_top = 2  # a capital takes 7 of the top 10, this centres it
	s.content_margin_bottom = 1
	return s


# One font and no rounded corners, Godot's buttons included.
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
	owner.get_node("Camera2D").offset = Vector2(SCREEN) / 2.0 - FEED.get_center()

	_crt.position = FEED.position
	_crt.size = FEED.size
	_crt.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_crt.material = ShaderMaterial.new()
	_crt.material.shader = preload("res://art/gallery_test/crt.gdshader")
	add_child(_crt)
	_still()
	if get_node_or_null("/root/Settings"):
		get_node("/root/Settings").applied.connect(_still)
	_card.position = FEED.position
	_card.size = FEED.size
	_card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_card.draw.connect(_draw_card)
	add_child(_card)
	_exits.position = FEED.position
	_exits.size = FEED.size
	_exits.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_exits.draw.connect(_draw_exits)
	add_child(_exits)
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
	msg.add_theme_font_size_override("font_size", 8)  # same pixel size as everything else, the plate is what makes it stand out
	var plate := _flat(Color("0a120e"), LIT)
	plate.content_margin_left = 8
	plate.content_margin_right = 8
	plate.content_margin_top = 5
	plate.content_margin_bottom = 5
	msg.add_theme_stylebox_override("normal", plate)
	msg.hide()  # an empty plate still drew, and with the game paused _process never hid it
	_place("Warn", Rect2(FEED.position.x + MARGIN, FEED.end.y - MARGIN - CAP, 300, TEXT_H))
	_place("News", Rect2(FEED.position.x + 4, 328, FEED.size.x - 8, TEXT_H))
	owner.get_node("HUD/Objectives").hide()  # the list is drawn on the clipboard in _draw_list
	var title: Label = _place("SuspicionLabel", Rect2(SUSPICION_AT, Vector2(114, TEXT_H)))
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	title.add_theme_color_override("font_color", TITLE)
	var bar: ProgressBar = _place("Suspicion", Rect2(SUSPICION_AT + Vector2(0, 9), Vector2(114, 11)))
	var empty := _flat(Color("0a120e"), INK)
	empty.set_content_margin_all(0)  # with a margin the bar grew past the plate
	bar.add_theme_stylebox_override("background", empty)
	var fill := _flat(Color("b0383c"))
	fill.set_content_margin_all(0)  # with a margin the bar never reached 0
	bar.add_theme_stylebox_override("fill", fill)
	bar.size.y = 11  # set this late on purpose: with the old style the minimum was bigger and Godot won't shrink it
	var door: Label = _place("Door", Rect2(514, 154, 114, 22))
	door.add_theme_constant_override("line_spacing", 1)
	door.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	door.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	# Once you turn to the guard you're not looking at the monitor: the 320x180 room fills the screen at 2x.
	var talk: Control = _place("RoomView", Rect2(Vector2.ZERO, Vector2(SCREEN) / 2))
	talk.scale = Vector2(2, 2)
	# above everything that belongs to the cameras (news, warnings, door), since you can't see the monitor while talking
	talk.get_parent().move_child.call_deferred(talk, -1)


func _process(delta: float) -> void:
	var main: Node2D = owner
	if main.active_room != _room:
		_room = main.active_room
		_noise = 0.0 if _reduced() else 1.0  # reduced: a clean cut, no burst of static
		_cam.text = main.cam_label(_room).to_upper()
	_noise = maxf(move_toward(_noise, 0.0, delta / NOISE_TIME), 0.3 if main.over else 0.0)  # the picture stays noisy once the night is over
	_crt.material.set_shader_parameter("noise", _noise)
	_t += delta
	var s := int(SHIFT_STARTS_AT + _t)
	_clock.text = "%02d:%02d:%02d" % [s / 3600 % 24, s / 60 % 60, s % 60]
	_rec.text = "REC"
	var msg: Label = main.get_node("HUD/Msg")
	msg.visible = msg.text != "" and not main.over  # the end is the card drawn in _draw_card
	_card.queue_redraw()
	_exits.visible = not main.over and not main.map.visible
	_exits.queue_redraw()
	msg.size = Vector2.ZERO  # shrink so the plate fits the text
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
	# while talking, suspicion is on the plate on the room's wall
	for path in ["HUD/SuspicionLabel", "HUD/Suspicion"]:
		main.get_node(path).visible = not main.room_view.visible
	_show_radio(delta)
	queue_redraw()


# The walkie-talkie on the desk shows who was called, scrolling across its display.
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


# Camera keys can be clicked too, like the rooms on the map.
func _unhandled_input(e: InputEvent) -> void:
	var main: Node2D = owner
	if not (e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT) \
			or main.over or main.room_phase == "talking":
		return
	for i in main.rooms.size():
		if _key_rect(i).has_point(e.position - (owner.get_node("HUD") as CanvasLayer).offset):
			main.active_room = main.rooms[i]
			main.map.hide()
			get_viewport().set_input_as_handled()
			return


func _key_rect(i: int) -> Rect2:
	var n: int = owner.rooms.size()
	var w := floori((KEYS.size.x + KEY_GAP) / n) - KEY_GAP
	var x0 := KEYS.position.x + floori((KEYS.size.x - (w + KEY_GAP) * n + KEY_GAP) / 2)  # leftover pixels split between both sides
	return Rect2(x0 + i * (w + KEY_GAP), KEYS.position.y, w, KEYS.size.y)


func _draw() -> void:
	var main: Node2D = owner
	draw_texture(FRAME, Vector2.ZERO)
	if _radio_text.text != "" and int(_t * 3.0) % 2 == 0:  # the antenna blinks while the radio is busy
		draw_rect(Rect2(RADIO_LED, Vector2(1, 2)), Color("b0383c"))
	if int(_t * 2.0) % 2 == 0:  # REC light, left of the word and centred on it
		var rec_w := FONT.get_string_size("REC", HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
		draw_rect(Rect2(FEED.end.x - MARGIN - rec_w - 5, FEED.position.y + MARGIN + 2, 3, 3), Color("b0383c"))
	# Door panel: amber while knocking, blinking red while the guard waits and suspicion climbs
	if _phase == "knock" or (_phase == "waiting" and int(_t * 4.0) % 2 == 0):
		_frame_rect(DOOR.grow(-1), GOLD if _phase == "knock" else ALARM)
	if not main.room_view.visible:  # the list is on the clipboard, it only gets covered when you turn around
		_draw_list()
	var theirs: Vector2i = main.room_of(main.accomplice.global_position)
	var mouse := get_local_mouse_position()
	for i in main.rooms.size():
		var r: Vector2i = main.rooms[i]
		var key := _key_rect(i)
		var at := key.position
		var w := key.size.x
		var on: bool = r == main.active_room
		draw_rect(key, INK)
		draw_rect(key.grow(-1), LIT if on else KEY_HOT if key.has_point(mouse) and not main.over else KEY_OFF)
		var label := "%02d" % (i + 1)
		var tw := FONT.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x - 1
		draw_string(FONT, at + Vector2(floorf((w - tw) / 2.0), 10), label, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, INK if on else OSD)
		if r == theirs:  # where your partner is, even if you're watching another camera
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


# Clipboard: a box per piece with its name next to it, second line lined up with the name.
# A stolen piece gets a cross in its box and is struck through and faded.
func _draw_list() -> void:
	var line := FONT.get_height(8) + 1
	var y := CLIP_TEXT.position.y + FONT.get_ascent(8)
	var x := CLIP_TEXT.position.x
	var head := "GET OUT: CAM %02d" % owner.cam_number(owner.room_of(owner.exit_pos())) if owner.all_stolen() else "OBJECTIVES"
	draw_string(FONT, Vector2(x, y), head, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, INK)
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


# End of the night: the picture goes noisy and the result shows on a plate on the monitor,
# title in the result's colour. All at the same scale as the rest of the screen.
# Tests can run this without the autoloads.
func _reduced() -> bool:
	var settings := get_node_or_null("/root/Settings")
	return settings != null and settings.reduced


func _still() -> void:
	_crt.material.set_shader_parameter("still", _reduced())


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
		var col := accent if i == 0 or lines[i].begins_with("NEW BEST") else STAMPED if i == lines.size() - 1 else OSD
		var pos := Vector2(at.x + floorf((plate.x - tw) / 2), at.y + 7 + FONT.get_ascent(8) + i * line)
		_card.draw_string(FONT, pos, lines[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 8, col)


# At each door of the room, by the screen edge on that side, the camera number of the room behind it
# and a triangle pointing there, so you can get around without the map. It's CCTV text, like CAM and REC.
func _draw_exits() -> void:
	var main: Node2D = owner
	var r: Vector2i = main.active_room
	var to_screen: Transform2D = main.get_viewport().get_canvas_transform()
	for pair: Array in main.door_mid:
		if not r in pair:
			continue
		var other: Vector2i = pair[1] if pair[0] == r else pair[0]
		var d: Vector2i = other - r
		var mid: Vector2 = (to_screen * main.door_mid[pair] - FEED.position).floor()
		var text := "%02d" % main.cam_number(other)
		var tw := FONT.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x - 1
		var tri_w := 4 if d.x != 0 else 7  # triangle is 4x7 pointing sideways, 7x4 pointing up or down
		var w := tw + 2 + tri_w
		var at := Vector2(clampf(mid.x - floorf(w / 2), MARGIN, FEED.size.x - MARGIN - w), clampf(mid.y + 3, MARGIN + CAP, FEED.size.y - MARGIN))
		if d.x < 0:
			at.x = MARGIN
		elif d.x > 0:
			at.x = FEED.size.x - MARGIN - w
		elif d.y < 0:
			at.y = MARGIN + CAP
		else:
			at.y = FEED.size.y - MARGIN
		# the triangle goes on the door's side: left points left, top points up
		var tri_x := at.x if d.x < 0 else at.x + tw + 2
		var num_x := at.x + tri_w + 2 if d.x < 0 else at.x
		_exits.draw_string(FONT, Vector2(num_x, at.y), text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, OSD)
		for k in 4:
			var rect: Rect2
			if d.x != 0:  # sideways: 7 tall, like a capital
				var x := tri_x + (k if d.x > 0 else 3 - k)
				rect = Rect2(x, at.y - 7 + k, 1, 7 - 2 * k)
			else:  # up or down: lying flat, halfway up a capital
				rect = Rect2(tri_x + k, at.y - 5 + (k if d.y > 0 else 3 - k), 7 - 2 * k, 1)
			_exits.draw_rect(rect, OSD)


# The night picker, right on the monitor, over static with the desk already around it
# (after the title, or straight away with [D] at the end of a night). Keyboard or mouse both work.
class Picker extends Control:
	const ROW := 16
	var levels: Dictionary
	var done: Callable
	var pick := 1  # "Just Another Tuesday"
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
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.04, 0.07, 0.055, 0.82))  # the screen's static shows through
		var title := "THE NIGHT SHIFT"
		var tw := _width(title, 3)  # the title stands out by spacing, not a bigger pixel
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
			if on:  # the font has no ">", so a 4 px triangle centred on the capitals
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
	_crt.material.set_shader_parameter("noise", 1.0)  # no picture, just static underneath
	for l: Label in [_cam, _rec, _clock]:
		l.hide()


# Title screen: just the monitor, centred and on standby, with the desk dark around it.
# START pulls the camera back sideways (1x, pixel by pixel), the light comes on and the night picker opens.
func title(levels: Dictionary, done: Callable) -> void:
	var hud: CanvasLayer = owner.get_node("HUD")
	hud.offset = MON_CENTRED
	_dark = Control.new()
	_dark.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_dark.draw.connect(_draw_dark)
	hud.add_child(_dark)
	var links := Socials.new()  # goes away with _dark when the shift starts
	links.position = Vector2(MON.position.x, MON.end.y + 9)
	links.size = Vector2(MON.size.x, 12)
	_dark.add_child(links)
	var t := Title.new()
	t.levels = {"START SHIFT": {}, "HOW TO PLAY": {}, "SETTINGS": {}, "CREDITS": {}}
	t.done = func(name: String):
		if name == "CREDITS" and has_method("roll_credits"):  # the real game rolls them; the test copies show the page
			call("roll_credits", t)
			return
		if name != "START SHIFT":
			t.page = name
			t.queue_redraw()
			return
		t.blank = true  # only the overlay stays over the static until the night picker replaces it
		links.hide()  # the intro and the pan come next, the links are done
		t.queue_redraw()
		_start_shift(levels, done, t)
	t.position = FEED.position
	t.size = FEED.size
	add_child(t)
	for l: Label in [_cam, _rec, _clock]:  # above the title overlay
		move_child(l, -1)
	_crt.material.set_shader_parameter("noise", 1.0)
	_cam.text = "CAM 00 · STANDBY"
	_rec.hide()  # no recording on standby (and the REC light ended up under the overlay)
	_clock.text = "01:47:00"


# [Esc] during the night, or leaving the window: everything stops under a menu on the monitor.
func pause_menu() -> void:
	var main: Node2D = owner
	get_tree().paused = true
	var layer := CanvasLayer.new()  # above the room view, which covers the monitor when you turn around
	layer.layer = main.get_node("HUD").layer + 1
	var t := Title.new()
	t.heading = "PAUSED"
	t.sub = "%s  ·  %s" % [main.difficulty, _clock.text.left(5)]
	t.levels = {"RESUME": {}, "SETTINGS": {}, "RESTART NIGHT": {}, "QUIT TO TITLE": {}}
	var close := func():
		layer.queue_free()
		get_tree().paused = false
	t.back = close
	t.done = func(name: String):
		match name:
			"RESUME":
				close.call()
			"SETTINGS":
				t.page = name
				t.opt = 0
				t.queue_redraw()
			"RESTART NIGHT":
				close.call()
				get_tree().reload_current_scene()
			"QUIT TO TITLE":
				var Main: GDScript = load("res://main.gd")
				Main.picked = ""
				Main.titled = false
				close.call()
				get_tree().reload_current_scene()
	t.position = FEED.position + main.get_node("HUD").offset
	t.size = FEED.size
	layer.add_child(t)
	add_child(layer)


func _start_shift(levels: Dictionary, done: Callable, t: Control) -> void:
	var hud: CanvasLayer = owner.get_node("HUD")
	var tw := create_tween()
	tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)  # the game is paused until a night is picked
	tw.tween_interval(0.2)
	tw.tween_method(func(k: float):
		var e := smoothstep(0.0, 1.0, k)
		hud.offset = (MON_CENTRED * (1.0 - e)).round()  # whole pixels only
		_dim(lerpf(1.0, DESK_DIM, e)), 0.0, 1.0, PAN_TIME)
	tw.tween_interval(0.35)
	for a in [0.0, DESK_DIM, 0.0]:  # fluorescent tube: on, flicker, stays on
		tw.tween_callback(_dim.bind(a))
		tw.tween_interval(0.07)
	tw.tween_interval(0.25)
	tw.tween_callback(func():
		_dark.queue_free()
		t.queue_free()
		pick_difficulty(levels, done))


func _dim(a: float) -> void:
	_dark_a = snappedf(a, 0.125)  # in steps, like the rest of the screen
	_dark.queue_redraw()


# In HUD coordinates: the dark desk around the monitor, and pitch black outside the 640x360 screen
# (what shows while the frame is shifted).
func _draw_dark() -> void:
	var screen := Rect2(Vector2.ZERO, Vector2(SCREEN))
	for r in [Rect2(-SCREEN.x, -SCREEN.y, SCREEN.x * 3, SCREEN.y), Rect2(-SCREEN.x, SCREEN.y, SCREEN.x * 3, SCREEN.y),
			Rect2(-SCREEN.x, 0, SCREEN.x, SCREEN.y), Rect2(SCREEN.x, 0, SCREEN.x, SCREEN.y)]:
		_dark.draw_rect(r, INK)
	var desk := Color(INK, _dark_a)
	for r in [Rect2(0, 0, screen.size.x, MON.position.y), Rect2(0, MON.end.y, screen.size.x, screen.size.y - MON.end.y),
			Rect2(0, MON.position.y, MON.position.x, MON.size.y), Rect2(MON.end.x, MON.position.y, screen.size.x - MON.end.x, MON.size.y)]:
		_dark.draw_rect(r, desk)


# The studio's links under the monitor on the title screen, like other games put theirs. Click to open.
class Socials extends Control:
	const HANDLE := "0xthearchitect"  # the font has no @; X is 0xxthearchitect, the rest match
	const LINKS := [  # icon, url; the handle itself goes to the site
		["", "https://0xthearchitect.github.io"],
		[["...#####...", ".#########.", "##.#####.##", "##..###..##", "#.........#", "#.........#", "#.........#", "##.......##",
				"#.##...####", ".#.....###.", "...#...#..."], "https://github.com/0xthearchitect"],
		[[".#########.", "#.........#", "#.......#.#", "#...###...#", "#..#...#..#", "#..#...#..#", "#..#...#..#", "#...###...#",
				"#.........#", "#.........#", ".#########."], "https://instagram.com/0xthearchitect"],
		[["##........#", ".##......#.", "..##....#..", "...##..#...", "....###....", ".....##....", "....#.##...", "...#...##..",
				"..#.....##.", ".#.......##", "#........##"], "https://x.com/0xxthearchitect"],
	]
	const GAP := 8
	const ICON := 11
	var hot := -1
	var _boxes: Array[Rect2] = []

	func _ready() -> void:
		process_mode = Node.PROCESS_MODE_ALWAYS  # the title pauses the game
		mouse_filter = Control.MOUSE_FILTER_STOP
		var w := FONT.get_string_size(HANDLE, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
		var x := floorf((size.x - (w + (LINKS.size() - 1) * (GAP + ICON))) / 2)
		_boxes.append(Rect2(x, 0, w, 10))
		x += w
		for i in LINKS.size() - 1:
			x += GAP
			_boxes.append(Rect2(x, -1, ICON, ICON))  # centred on the capitals, two pixels past them each way
			x += ICON

	func _at(p: Vector2) -> int:
		for i in _boxes.size():
			if _boxes[i].grow(2).has_point(p):
				return i
		return -1

	func _gui_input(e: InputEvent) -> void:
		if e is InputEventMouseMotion and _at(e.position) != hot:
			hot = _at(e.position)
			mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND if hot >= 0 else Control.CURSOR_ARROW
			queue_redraw()
		elif e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT and _at(e.position) >= 0:
			OS.shell_open(LINKS[_at(e.position)][1])

	func _notification(what: int) -> void:
		if what == NOTIFICATION_MOUSE_EXIT and hot != -1:
			hot = -1
			queue_redraw()

	func _draw() -> void:
		draw_string(FONT, Vector2(_boxes[0].position.x, 8), HANDLE, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, LIT if hot == 0 else STAMPED)
		for i in range(1, LINKS.size()):
			var rows: Array = LINKS[i][0]
			for y in rows.size():
				for x in rows[y].length():
					if rows[y][x] == "#":
						draw_rect(Rect2(_boxes[i].position + Vector2(x, y), Vector2.ONE), LIT if hot == i else STAMPED)


class Title extends Picker:
	const PAGES := {
		"HOW TO PLAY": [
			"Your partner is inside the museum. You are in",
			"the security room, pretending to be the guard.",
			"",
			"[WASD] move your partner    [E] steal a piece",
			"[Tab] map: click a room to switch cameras",
			"[Click] a guard on camera to radio them over",
			"[L] the list    [Esc] pause and settings",
			"",
			"When a guard knocks, turn around with [Space]",
			"and answer like you belong here.",
			"",
			"Steal what is on the clipboard, then get out.",
		],
		"CREDITS": [
			"Made for GitHub Game Off 2026",
			"Theme: SHIFT",
			"",
			"Made with Godot",
			"Game, art and code: TheArchitect",
			"Instruments: FluidR3 GM soundfont",
			"by Frank Wen (MIT licence)",
		],
	}
	const OPTIONS := ["MUSIC", "SOUND", "FULLSCREEN", "EFFECTS", "BACK"]
	const OPT_Y := 84.0
	const OPT_ROW := 20
	const BOX := 7  # one per volume step, like the suspicion meter
	const STEPS := 10  # same as settings.gd
	var page := ""
	var blank := false
	var opt := 0
	var heading := ""  # the pause menu: a plain heading instead of the logo
	var sub := "VIGIL SECURITY  ·  CCTV ROOM"
	var back := Callable()  # what [Esc] does on the menu itself, if anything

	func _ready() -> void:
		super()
		pick = 0
		rows_y = 140.0

	func _input(e: InputEvent) -> void:
		if blank:
			return
		if page == "" and back.is_valid() and e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_ESCAPE:
			get_viewport().set_input_as_handled()  # or the same [Esc] reaches the game and pauses it again
			back.call()
		elif page == "":
			super(e)
		elif page == "SETTINGS":
			_settings_key(e)
		elif e is InputEventKey and e.pressed and not e.echo:
			page = ""
			queue_redraw()

	func _gui_input(e: InputEvent) -> void:
		if blank:
			return
		if page == "":
			super(e)
		elif page == "SETTINGS":
			_settings_mouse(e)
		elif e is InputEventMouseButton and e.pressed:
			page = ""
			queue_redraw()

	# Looked up when used: tests load this script before the autoloads exist, and a bare Settings won't compile then.
	func _settings() -> Node:
		return get_node("/root/Settings")

	func _settings_key(e: InputEvent) -> void:
		if not (e is InputEventKey and e.pressed):
			return
		if e.is_action("move_up") or e.is_action("ui_up"):
			opt = posmod(opt - 1, OPTIONS.size())
		elif e.is_action("move_down") or e.is_action("ui_down"):
			opt = posmod(opt + 1, OPTIONS.size())
		elif e.is_action("move_left") or e.is_action("ui_left"):
			_change(opt, -1)
		elif e.is_action("move_right") or e.is_action("ui_right"):
			_change(opt, 1)
		elif not e.echo and (e.is_action("ui_accept") or e.is_action("interact")):
			_change(opt, 1)
		elif not e.echo and e.keycode in [KEY_ESCAPE, KEY_BACKSPACE]:
			page = ""
		queue_redraw()

	# Columns: names on the left, then the value block: arrow, ten boxes, arrow.
	func _cols() -> Vector2:
		var block := 8 + STEPS * (BOX + 2) - 2 + 8
		var lx := floorf((size.x - (_width("FULLSCREEN") + 24 + block)) / 2)
		return Vector2(lx, lx + _width("FULLSCREEN") + 24)

	func _settings_mouse(e: InputEvent) -> void:
		var row := floori((e.position.y - OPT_Y + OPT_ROW - 6) / OPT_ROW) if e is InputEventMouse else -1
		if row < 0 or row >= OPTIONS.size() or absf(e.position.x - size.x / 2) > 140:
			return
		if e is InputEventMouseMotion and row != opt:
			opt = row
			queue_redraw()
		elif e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			opt = row
			var bar: float = e.position.x - (_cols().y + 8)
			if row < 2 and bar >= 0 and bar < STEPS * (BOX + 2):  # on the boxes: jump straight there
				_set_option(row, floori(bar / (BOX + 2)) + 1)
			else:
				_change(row, -1 if row < 2 and bar < 0 else 1)
			queue_redraw()

	func _change(row: int, by: int) -> void:
		match OPTIONS[row]:
			"MUSIC": _set_option(row, _settings().music + by)
			"SOUND": _set_option(row, _settings().sound + by)
			"FULLSCREEN", "EFFECTS": _set_option(row, 0)
			"BACK": page = ""

	func _set_option(row: int, v: int) -> void:
		match OPTIONS[row]:
			"MUSIC": _settings().music = clampi(v, 0, STEPS)
			"SOUND": _settings().sound = clampi(v, 0, STEPS)
			"FULLSCREEN":
				_settings().fullscreen = not _settings().fullscreen
			"EFFECTS": _settings().reduced = not _settings().reduced
		_settings().apply()
		_settings().save()

	func _draw_settings() -> void:
		var cols := _cols()
		for i in OPTIONS.size():
			var y := OPT_Y + i * OPT_ROW
			var on := i == opt
			if on:
				for k in 4:
					draw_rect(Rect2(cols.x - 9 + k, y - 7 + k, 1, 7 - 2 * k), LIT)
			_text(OPTIONS[i], Vector2(cols.x, y), LIT if on else OSD.darkened(0.35))
			var col := LIT if on else OSD.darkened(0.35)
			if i < 2:
				var v: int = _settings().music if i == 0 else _settings().sound
				for k in 4:  # arrows, the font has neither < nor >
					draw_rect(Rect2(cols.y + 3 - k, y - 7 + k, 1, 7 - 2 * k), col)
					draw_rect(Rect2(cols.y + 8 + STEPS * (BOX + 2) + 2 + k, y - 7 + k, 1, 7 - 2 * k), col)
				for b in STEPS:
					draw_rect(Rect2(cols.y + 8 + b * (BOX + 2), y - 7, BOX, BOX), (LIT if on else OSD.darkened(0.35)) if b < v else KEY_OFF)
			elif i == 2:
				_text("ON" if _settings().fullscreen else "OFF", Vector2(cols.y + 8, y), col)
			elif i == 3:
				_text("REDUCED" if _settings().reduced else "FULL", Vector2(cols.y + 8, y), col)

	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.04, 0.07, 0.055, 0.82))
		if blank:
			return
		var keys := "[W/S] choose     [Enter] select"
		if page != "":
			var tw := _width(page, 3)
			var tx := floorf((size.x - tw) / 2)
			_text(page, Vector2(tx, 40), LIT, 3)
			draw_rect(Rect2(tx, 47, tw, 1), LIT)
			if page == "SETTINGS":
				_draw_settings()
				keys = "[W/S] choose     [A/D] change     [Esc] back"
			else:
				var lines: Array = PAGES[page]
				var w := 0.0
				for l: String in lines:
					w = maxf(w, _width(l))
				for i in lines.size():  # block centred, lines left-aligned
					_text(lines[i], Vector2(floorf((size.x - w) / 2), 72 + i * 14), OSD)
				keys = "[Any key] back"
		else:
			if heading:
				var hw := _width(heading, 3)
				var hx := floorf((size.x - hw) / 2)
				_text(heading, Vector2(hx + 1, 77), INK, 3)
				_text(heading, Vector2(hx, 76), LIT, 3)
				draw_rect(Rect2(hx, 83, hw, 1), LIT)
				keys = "[W/S] choose     [Enter] select     [Esc] resume"
			else:
				draw_texture(LOGO, Vector2(floorf((size.x - (LOGO.get_width() - 1)) / 2), 54))  # centred on the dots, ignoring the shadow
			_text(sub, Vector2(floorf((size.x - _width(sub)) / 2), 105), STAMPED)
			var names: Array = levels.keys()
			var w := 0.0
			for n: String in names:
				w = maxf(w, _width(n))
			var left := floorf((size.x - w) / 2)
			for i in names.size():
				var y := rows_y + i * ROW
				if i == pick:
					for k in 4:
						draw_rect(Rect2(left - 9 + k, y - 7 + k, 1, 7 - 2 * k), LIT)
				_text(names[i], Vector2(left, y), LIT if i == pick else OSD.darkened(0.35))
		_text(keys, Vector2(floorf((size.x - _width(keys)) / 2), size.y - 16), STAMPED)
