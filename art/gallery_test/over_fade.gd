extends Node2D
# Tall objects go see-through when they hide someone.
# Visual only: guards still see over them as before.
# With 48x48 characters you can also walk in front of them, so then the object moves down a layer.
# Known gap: with one person in front of an object and another behind it, one ends up on the wrong layer. Rare and only visual.

const FADED := 0.45
const FADE_SPEED := 4.0
const BODY := Rect2(-9, -33, 18, 38)  # the visible part of the sprite, no margins
const FEET := 5.0
const BEHIND_CHARS := -2  # below the characters (z 0), with GalleryOver at z 1
const PIECE_NEAR := Vector2(32, 48)


var _piece_in_front := {}  # object -> there's a piece in front of it (the rope behind the bust)


# Tile by tile, not by bounding box: one object sometimes mixes things at different depths,
# like the rope (behind the bust) and the column next to it (further forward).
func _find_pieces_in_front() -> void:
	for obj: Node2D in get_children():
		_piece_in_front[obj] = false
		if not obj is TileMapLayer:
			continue
		var size := Vector2(obj.tile_set.tile_size)
		for p: Node2D in owner.get_node("Pieces").get_children():
			var sprite := Rect2(p.global_position + BODY.position, BODY.size)
			var bottom := -INF
			for cell: Vector2i in obj.get_used_cells():
				var r := Rect2(Vector2(cell) * size + obj.position, size)
				if r.intersects(sprite):
					bottom = maxf(bottom, r.end.y)
			if bottom > -INF and bottom <= p.global_position.y + FEET:
				_piece_in_front[obj] = true


func _process(delta: float) -> void:
	var acc: Node2D = owner.accomplice
	var chars: Array[Node2D] = [acc]
	for n: Node2D in owner.get_node("Guards").get_children() + owner.get_node("Reserve").get_children():
		if n.visible:
			chars.append(n)
	if _piece_in_front.is_empty():
		_find_pieces_in_front()
	var hidden := {}  # whoever has something in front of them: their flashlight stops skipping their own body
	for obj: Node2D in get_children():
		var box: Rect2 = obj.get_meta("box")
		var near := chars.filter(func(c: Node2D) -> bool: return box.intersects(Rect2(c.global_position + BODY.position, BODY.size)))
		var behind := near.any(func(c: Node2D) -> bool: return c.global_position.y + FEET < box.end.y)
		for c: Node2D in near:
			if c.global_position.y + FEET < box.end.y:
				hidden[c] = true
		obj.z_index = BEHIND_CHARS if (not near.is_empty() or _piece_in_front[obj]) and not behind else 0
		obj.modulate.a = move_toward(obj.modulate.a, FADED if behind else 1.0, FADE_SPEED * delta)
	for p: Node2D in owner.get_node("Pieces").get_children():
		# pieces come before characters in the tree, so without this they'd always be on top
		var close := chars.filter(func(c: Node2D) -> bool:
			var d: Vector2 = (p.global_position - c.global_position).abs()
			return d.x < PIECE_NEAR.x and d.y < PIECE_NEAR.y)
		var covers := not close.is_empty() and close.all(func(c: Node2D) -> bool: return p.global_position.y > c.global_position.y + FEET)
		p.z_index = 1 if covers else 0
		if covers:
			for c: Node2D in close:
				hidden[c] = true
	var acc_box := Rect2(acc.global_position + BODY.position, BODY.size)
	for g: Node2D in chars.slice(1):
		# guards come after the partner in the tree, so without this they'd always be on top
		var box := Rect2(g.global_position + BODY.position, BODY.size)
		g.z_index = -1 if box.intersects(acc_box) and g.global_position.y < acc.global_position.y else 0
		if "covered" in g:
			g.covered = g.z_index == -1 or hidden.has(g)
