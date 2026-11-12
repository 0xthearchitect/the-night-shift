extends "res://map.gd"
# Com a letra pixel, "07 Natural History" não cabe numa linha: o número fica em cima e o nome por baixo.

const NAME_AT := Vector2(3, 19)  # x igual à do número, que vem do map.gd
const LINE_H := 10


func title(r: Vector2i) -> String:
	return "%02d" % owner.cam_number(r)


func _draw() -> void:
	super()
	var font := get_theme_default_font()
	for r: Vector2i in owner.rooms:
		var y := NAME_AT.y
		for word in _lines(owner.room_names.get(r, ""), font, CELL.x - NAME_AT.x * 2):
			draw_string(font, cell(r).position + Vector2(NAME_AT.x, y), word, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, LINE)
			y += LINE_H
	# por cima do círculo do pai, que a 3x sai redondo e liso
	draw_rect(Rect2(to_map(owner.accomplice.global_position).floor() - Vector2(2, 2), Vector2(5, 5)), Color(1, 0.55, 0.15))


# Na linha do número, encostado à direita como o número à esquerda: assim não corta o nome da sala.
func exit_label(font: Font, exit: Vector2) -> void:
	var c := cell(owner.room_of((Vector2(owner.exit) + Vector2(0.5, 0.5)) * owner.TILE))
	var w := font.get_string_size("EXIT", HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
	draw_string(font, Vector2(c.end.x - NAME_AT.x - w, c.position.y + 9), "EXIT", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(0.3, 1, 0.3))


func _lines(text: String, font: Font, max_w: float) -> PackedStringArray:
	var out := PackedStringArray()
	for word in text.split(" "):
		var joined: String = out[-1] + " " + word if out.size() > 0 else word
		if out.size() > 0 and font.get_string_size(joined, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x <= max_w:
			out[-1] = joined
		else:
			out.append(word)
	return out
