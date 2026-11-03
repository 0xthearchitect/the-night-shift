extends Control
# Mapa CCTV: blocos, ligações, cúmplice e saída. Não mostra peças nem guardas.

const CELL := Vector2(60, 34)  # mesma proporção de um bloco (30x17)
const GAP := 12.0
const NAME_SIZE := 6
const LINE := Color(0.5, 0.9, 0.6)
const DANGER := Color(1, 0.25, 0.2)

var blink := false  # guarda perto do cúmplice: o bloco dele pisca


func _process(_delta: float) -> void:
	if visible:
		queue_redraw()


func title(r: Vector2i) -> String:
	return ("%02d " % owner.cam_number(r)) + owner.room_names.get(r, "")


func cell(r: Vector2i) -> Rect2:
	var g: Vector2i = owner.grid
	var total := Vector2(g) * CELL + Vector2(g - Vector2i.ONE) * GAP
	return Rect2((size - total) / 2 + Vector2(r) * (CELL + Vector2(GAP, GAP)), CELL)


# Posição do mundo -> posição no mapa.
func to_map(p: Vector2) -> Vector2:
	var room_px := Vector2(owner.ROOM * owner.TILE)
	var r: Vector2i = owner.room_of(p)
	return cell(r).position + (p - Vector2(r) * room_px) / room_px * CELL


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		for x in owner.grid.x:
			for y in owner.grid.y:
				if cell(Vector2i(x, y)).has_point(e.position):
					owner.active_room = Vector2i(x, y)
					hide()
					return


func _draw() -> void:
	var m := owner
	var font := get_theme_default_font()
	draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 0.8))
	for d in m.doors:
		draw_line(cell(d[0]).get_center(), cell(d[1]).get_center(), LINE, 3)
	for x in m.grid.x:
		for y in m.grid.y:
			var r := Vector2i(x, y)
			var c := cell(r)
			draw_rect(c, Color(0.08, 0.16, 0.1))
			draw_rect(c, LINE if r == m.active_room else LINE.darkened(0.5), false, 1)
			draw_string(font, c.position + Vector2(3, 9), title(r), HORIZONTAL_ALIGNMENT_LEFT, -1, NAME_SIZE, LINE)
	if blink:
		draw_rect(cell(m.room_of(m.accomplice.global_position)).grow(1), DANGER, false, 2)
	var exit := to_map((Vector2(m.exit) + Vector2(0.5, 0.5)) * m.TILE)
	draw_rect(Rect2(exit - Vector2(3, 3), Vector2(6, 6)), Color(0.3, 1, 0.3))
	draw_string(font, exit + Vector2(-22, 3), "EXIT", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(0.3, 1, 0.3))
	draw_circle(to_map(m.accomplice.global_position), 2.5, Color(1, 0.55, 0.15))
	draw_string(font, Vector2(4, size.y - 4), "[Tab] close   click a camera", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, LINE)
