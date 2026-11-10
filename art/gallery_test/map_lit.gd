extends "res://map.gd"
# Com a letra pixel, "07 Natural History" não cabe numa linha: o número fica em cima e o nome por baixo.

const NAME_AT := Vector2(3, 19)  # x igual à do número, que vem do map.gd
const LINE_H := 10
const BESIDE_NUMBER := 16.0  # o letreiro EXIT passa no meio da célula: "Loading" sobe para ao lado do número


func title(r: Vector2i) -> String:
	return "%02d" % owner.cam_number(r)


func _draw() -> void:
	super()
	var font := get_theme_default_font()
	var exit_room: Vector2i = owner.room_of((Vector2(owner.exit) + Vector2(0.5, 0.5)) * owner.TILE)
	for r: Vector2i in owner.rooms:
		var y := NAME_AT.y
		var words := _lines(owner.room_names.get(r, ""), font, CELL.x - NAME_AT.x * 2)
		if r == exit_room:
			words = owner.room_names.get(r, "").split(" ")
			draw_string(font, cell(r).position + Vector2(NAME_AT.x + BESIDE_NUMBER, 9), words[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 8, LINE)
			words = words.slice(1)
			y += LINE_H
		for word in words:
			draw_string(font, cell(r).position + Vector2(NAME_AT.x, y), word, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, LINE)
			y += LINE_H
	# o T do EXIT do pai entra no quadrado da saída: apaga-se e volta a escrever-se um pouco à esquerda
	var exit := to_map((Vector2(owner.exit) + Vector2(0.5, 0.5)) * owner.TILE)
	draw_rect(Rect2(exit + Vector2(-28, -4), Vector2(25, 8)), Color(0.08, 0.16, 0.1))
	draw_string(font, exit + Vector2(-28, 3), "EXIT", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(0.3, 1, 0.3))
	# por cima do círculo do pai, que a 3x sai redondo e liso
	draw_rect(Rect2(to_map(owner.accomplice.global_position).floor() - Vector2(2, 2), Vector2(5, 5)), Color(1, 0.55, 0.15))


func _lines(text: String, font: Font, max_w: float) -> PackedStringArray:
	var out := PackedStringArray()
	for word in text.split(" "):
		var joined: String = out[-1] + " " + word if out.size() > 0 else word
		if out.size() > 0 and font.get_string_size(joined, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x <= max_w:
			out[-1] = joined
		else:
			out.append(word)
	return out
