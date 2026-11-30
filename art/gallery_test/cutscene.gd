extends Control
# Cutscenes: still images with text (art/concepts/src/cutscenes.py), 320x180 shown at 2x like the security room.
# Each image is {tex, text: [lines], clock, sfx, guard, at, pieces, music}; only tex and text are required.

signal finished

const DIR := "res://art/gallery_test/cutscenes/"
const FONT := preload("res://art/gallery_test/pixel_font.fnt")
const INK := Color("140e1a")
const TEXT := Color("c4bea2")
const HINT_COL := Color("8f8a72")
const LED := Color("7fe08a")
const STONE := [Color("2b3244"), Color("1d2230")]
const FRAME_GOLD := Color("9a6f22")  # the gallery frames' shade
const SHELL := [Color("1b171f"), Color("262430"), Color("34323f"), Color("4a4855")]
const SCREEN := Rect2i(219, 61, 55, 29)  # the glass of the desk monitor
const HINT := "[Space] next   [Esc] skip"
const CHARS_PER_SEC := 45.0  # same speed as the security room dialogue
const DARK := 0.25  # seconds of black before each image
const TEXT_W := 296
const PHOTO := Vector2(48, 57)  # the newspaper photos
const PHOTO_GAP := 4

var som: Node = null  # the game's sound node, if there is one
var frames: Array = []
var k := -1
var _t := 0.0  # time on this image; negative while it's dark
var _tex: Texture2D


func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS  # the title runs with the game paused
	mouse_filter = MOUSE_FILTER_STOP
	size = Vector2(320, 180)
	scale = Vector2(2, 2)
	_next()


func _next() -> void:
	k += 1
	if k >= frames.size():
		_finish()
		return
	_tex = load(DIR + frames[k].tex + ".png")
	_t = -DARK
	queue_redraw()


func _finish() -> void:
	k = frames.size()
	set_process(false)
	set_process_input(false)
	finished.emit()


func _length() -> int:
	return frames[k].text.reduce(func(n, l): return n + l.length(), 0)


func typed() -> bool:
	return _t * CHARS_PER_SEC >= _length()


func _process(delta: float) -> void:
	var was := _t
	_t += delta
	if was < 0.0 and _t >= 0.0 and som:
		if frames[k].has("sfx"):
			som.sfx(frames[k].sfx, -6.0)
		if frames[k].has("music"):
			som.music(frames[k].music)
	queue_redraw()


# First press shows the whole text, second moves on. [R] goes through to the game and restarts the night.
func _input(e: InputEvent) -> void:
	if not (e is InputEventKey or e is InputEventMouseButton) or (e is InputEventKey and e.keycode == KEY_R):
		return
	get_viewport().set_input_as_handled()
	if _t < 0.0 or not e.pressed or e.is_echo():  # while it's dark this also eats the Enter from START SHIFT that's still on its way
		return
	if e is InputEventKey and e.keycode == KEY_ESCAPE:
		_finish()
	elif (e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT) \
			or (e is InputEventKey and e.keycode in [KEY_SPACE, KEY_ENTER, KEY_KP_ENTER, KEY_E]):
		if not typed():
			_t = (_length() + 1) / CHARS_PER_SEC
		else:
			if som:
				som.sfx("sfx_click", -8.0)
			_next()


func _stamp(x: float, y: float, text: String, col: Color) -> void:
	draw_string(FONT, Vector2(x, y + 7), text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, col)


static func width(text: String) -> int:
	return int(FONT.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x) - 1


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), INK)
	if _t < 0.0 or k >= frames.size():
		return
	var f: Dictionary = frames[k]
	draw_texture(_tex, Vector2.ZERO)
	if f.has("clock"):  # security room scenes only: clock and static on the monitor
		var rng := RandomNumberGenerator.new()
		rng.seed = int(_t * 12.0)
		for y in SCREEN.size.y:
			for x in SCREEN.size.x:
				draw_rect(Rect2(SCREEN.position + Vector2i(x, y), Vector2.ONE), SHELL[rng.randi_range(0, 3)])
		var hm: String = f.clock if int(_t) % 2 == 0 else f.clock.replace(":", " ")
		_stamp((10 + 44 + 1 - width(hm)) / 2, 11, hm, LED)
	if f.has("guard"):
		draw_texture(f.guard, f.at)
	var pics: Array = f.get("pieces", [])
	var x0 := 160 - (pics.size() * (PHOTO.x + PHOTO_GAP) - PHOTO_GAP) / 2
	for i in pics.size():
		var r := Rect2(Vector2(x0 + i * (PHOTO.x + PHOTO_GAP), 48), PHOTO)
		draw_rect(r, INK)
		draw_rect(r.grow(-1), STONE[0])
		draw_rect(Rect2(r.position + Vector2(1, PHOTO.y - 7), Vector2(PHOTO.x - 2, 1)), STONE[1])
		var pic: Texture2D = pics[i]
		if pic.resource_path.get_file().begins_with("canvas_"):  # a painting: in its gold frame, hung in the middle
			var at := r.position + ((PHOTO - pic.get_size()) / 2).floor()
			draw_rect(Rect2(at - Vector2(2, 2), pic.get_size() + Vector2(4, 4)), INK)
			draw_rect(Rect2(at - Vector2.ONE, pic.get_size() + Vector2(2, 2)), FRAME_GOLD)
			draw_texture(pic, at)
		else:
			draw_texture(pic, r.position + Vector2(floorf((PHOTO.x - pic.get_width()) / 2), PHOTO.y - 4 - pic.get_height()))
	var left := int(_t * CHARS_PER_SEC)
	for i in f.text.size():
		_stamp(12, 146 + i * 12, f.text[i].left(left), TEXT)
		left = maxi(left - f.text[i].length(), 0)
	_stamp(320 - 12 - width(HINT), 169, HINT, HINT_COL)
