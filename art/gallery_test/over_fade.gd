extends Node2D
# Objetos altos ficam semitransparentes quando escondem alguém.
# Só muda o que se vê: os guardas continuam a ver por cima deles, como antes.
# Com personagens de 48x48 também se passa à frente deles: aí é o objeto que desce de camada.
# ponytail: com um à frente e outro atrás do mesmo objeto, um dos dois fica na camada errada; raro e só visual.

const FADED := 0.45
const FADE_SPEED := 4.0
const BODY := Rect2(-9, -33, 18, 38)  # a parte visível do sprite, sem as margens
const FEET := 5.0
const BEHIND_CHARS := -2  # abaixo das personagens (z 0), com o GalleryOver em z 1
const PIECE_NEAR := Vector2(32, 48)


var _piece_in_front := {}  # objeto -> há uma peça à frente dele (a corda atrás do busto)


# Tile a tile e não pela caixa: um objeto junta às vezes coisas de profundidades diferentes,
# como a corda (atrás do busto) e a coluna ao lado (mais à frente).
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
	var hidden := {}  # quem tem alguma coisa à frente: a lanterna dele deixa de lhe saltar o corpo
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
		# as peças vêm antes das personagens na árvore: sem isto ficavam sempre por cima delas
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
		# os guardas vêm depois dele na árvore: sem isto ficavam sempre por cima dele
		var box := Rect2(g.global_position + BODY.position, BODY.size)
		g.z_index = -1 if box.intersects(acc_box) and g.global_position.y < acc.global_position.y else 0
		if "covered" in g:
			g.covered = g.z_index == -1 or hidden.has(g)
