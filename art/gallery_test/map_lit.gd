extends "res://map.gd"
# With the pixel font "07 Natural History" doesn't fit on one line, so the number goes on top and the name below.

const NAME_AT := Vector2(3, 19)  # same x as the number, which comes from map.gd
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
	# over the parent's circle, which at 3x comes out round and smooth
	draw_rect(Rect2(to_map(owner.accomplice.global_position).floor() - Vector2(2, 2), Vector2(5, 5)), Color(1, 0.55, 0.15))


# On the number's line, right-aligned like the number is left-aligned, so it doesn't cut into the room name.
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
