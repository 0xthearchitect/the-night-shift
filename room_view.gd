extends Control
# The security room seen from the side, you turned around to face the guard (conceito_prespetivas.png).
# While it's open you can't see the cameras, but the museum keeps going.

var answers := VBoxContainer.new()
var _speech := Label.new()
var _lines: Array = []  # [{text, answers: [[text, suspicion], ...]}]
var _k := 0
var _guard_name := ""


func _ready() -> void:
	_speech.position = Vector2(16, 14)
	_speech.size = Vector2(300, 60)
	_speech.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_speech.add_theme_font_size_override("font_size", 9)
	answers.position = Vector2(16, 196)
	answers.size = Vector2(300, 70)
	add_child(_speech)
	add_child(answers)


# Space turns you around, but on buttons it also confirms. Someone pressing it twice
# would answer at random, so here you answer with the mouse, or the arrows and Enter.
func _input(e: InputEvent) -> void:
	if visible and e is InputEventKey and e.physical_keycode == KEY_SPACE:
		get_viewport().set_input_as_handled()


func start(guard_name: String, lines: Array) -> void:
	_guard_name = guard_name
	_lines = lines
	_k = 0
	show()
	_show_line("")


func _show_line(prefix: String) -> void:
	for c in answers.get_children():
		answers.remove_child(c)
		c.queue_free()
	if _k >= _lines.size():
		_speech.text = "%s: %sAlright. Back to my rounds." % [_guard_name, prefix]
		_button("[Continue]", func(): owner.end_talk())
	else:
		var line: Dictionary = _lines[_k]
		_speech.text = "%s: %s%s" % [_guard_name, prefix, line.text]
		var opts: Array = line.answers.duplicate()
		opts.shuffle()
		for a in opts:
			_button(a[0], func():
				if a.size() > 2 and owner.has_method("answered"):  # the answer is an order (see mentiras_main.gd)
					owner.answered(a[2])
				_answer(a[1]))
	answers.get_child(0).grab_focus()


func _answer(delta: float) -> void:
	owner.add_suspicion(delta)
	if owner.over:
		return
	_k += 1
	_show_line("Hm. Okay. " if delta <= 0 else "...Right. ")


func _button(text: String, cb: Callable) -> void:
	var b := Button.new()
	b.text = text
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.add_theme_font_size_override("font_size", 8)
	b.pressed.connect(cb)
	b.mouse_entered.connect(b.grab_focus)  # the mouse moves the selection so two answers are never lit
	answers.add_child(b)


# Placeholder figures drawn by hand. The museum uses room_view_320.gd on top of this.
func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.14, 0.15, 0.2))
	draw_rect(Rect2(0, 178, size.x, size.y - 178), Color(0.1, 0.1, 0.13))
	draw_set_transform(Vector2(0, -22))  # the scene sits above the answers
	draw_rect(Rect2(350, 150, 110, 8), Color(0.35, 0.25, 0.18))
	draw_rect(Rect2(358, 158, 6, 42), Color(0.3, 0.2, 0.15))
	draw_rect(Rect2(446, 158, 6, 42), Color(0.3, 0.2, 0.15))
	for m in [Rect2(360, 110, 40, 36), Rect2(405, 110, 40, 36), Rect2(382, 70, 44, 36)]:
		draw_rect(m, Color(0.05, 0.05, 0.05))
		draw_rect(m.grow(-3), Color(0.2, 0.35, 0.22))
	var ink := Color(0.9, 0.9, 0.85)
	draw_rect(Rect2(290, 160, 34, 6), Color(0.25, 0.25, 0.3))
	draw_rect(Rect2(320, 120, 6, 46), Color(0.25, 0.25, 0.3))
	draw_line(Vector2(307, 166), Vector2(307, 200), Color(0.25, 0.25, 0.3), 3)
	draw_circle(Vector2(305, 110), 10, ink)
	draw_line(Vector2(305, 120), Vector2(305, 160), ink, 3)
	draw_line(Vector2(305, 160), Vector2(285, 162), ink, 3)
	draw_line(Vector2(285, 162), Vector2(285, 198), ink, 3)
	draw_line(Vector2(305, 135), Vector2(288, 145), ink, 3)
	var blue := Color(0.45, 0.55, 0.95)
	draw_circle(Vector2(230, 100), 11, blue)
	draw_line(Vector2(230, 111), Vector2(230, 160), blue, 4)
	draw_line(Vector2(230, 160), Vector2(220, 198), blue, 4)
	draw_line(Vector2(230, 160), Vector2(240, 198), blue, 4)
	draw_line(Vector2(230, 125), Vector2(250, 140), blue, 4)
	draw_string(ThemeDB.fallback_font, Vector2(218, 80), "?", HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color(1, 0.3, 0.25))
