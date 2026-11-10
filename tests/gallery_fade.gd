extends SceneTree
# godot --headless -s tests/gallery_fade.gd
# O fuste da coluna fica semitransparente só enquanto alguém está atrás dele.

var main: Node2D


func alpha_at(p: Vector2) -> float:
	for obj: Node2D in main.get_node("GalleryOver").get_children():
		if obj.get_meta("box").has_point(p):
			return obj.modulate.a
	assert(false, "nada em %s" % p)
	return -1.0


func settle() -> void:
	for i in 40:
		await process_frame


func _init() -> void:
	main = load("res://levels/museum_gallery_test.tscn").instantiate()
	root.add_child(main)
	await process_frame
	var guards: Array = main.get_node("Guards").get_children()
	for g: Node2D in guards:
		g.process_mode = Node.PROCESS_MODE_DISABLED
		g.global_position = Vector2.ZERO
	var o := Vector2(60, 17) * 16
	var left := o + Vector2(9.5, 5) * 16  # fuste da coluna da esquerda
	var right := o + Vector2(21.5, 5) * 16

	main.accomplice.global_position = left + Vector2(0, 5)
	await settle()
	assert(alpha_at(left) < 0.5, "o ladrão atrás da coluna não a desvanece")
	assert(alpha_at(right) == 1.0, "a outra coluna não devia mudar")

	guards[0].global_position = right + Vector2(0, 5)
	main.accomplice.global_position = o + Vector2(15.5, 8.5) * 16
	await settle()
	assert(alpha_at(right) < 0.5, "o guarda atrás da coluna não a desvanece")
	assert(alpha_at(left) == 1.0, "a coluna não voltou ao normal")
	# à frente da coluna, a cabeça dele passa por cima do fuste: o fuste nem desvanece nem o tapa
	guards[0].global_position = Vector2.ZERO
	main.accomplice.global_position = left + Vector2(0, 33)
	await settle()
	assert(alpha_at(left) == 1.0, "à frente da coluna não a devia desvanecer")
	assert(main.get_node("GalleryOver").get_children().any(func(n): return n.z_index < 0), "o fuste tapa-lhe a cabeça")

	# um guarda à frente da coluna também passa por cima dela
	main.accomplice.global_position = o + Vector2(15.5, 8.5) * 16
	guards[0].global_position = right + Vector2(0, 33)
	await settle()
	assert(alpha_at(right) == 1.0, "o guarda à frente da coluna não a devia desvanecer")
	guards[0].global_position = Vector2.ZERO

	# atrás de uma peça fica tapado por ela; à frente, tapa-a ele
	var piece: Node2D = main.get_node("Pieces/Amphora")
	main.accomplice.global_position = piece.global_position + Vector2(0, -24)
	await settle()
	assert(piece.z_index == 1, "a peça devia tapar quem está atrás")
	main.accomplice.global_position = piece.global_position + Vector2(0, 24)
	await settle()
	assert(piece.z_index == 0, "a peça não devia tapar quem está à frente")
	print("OK")
	quit()
