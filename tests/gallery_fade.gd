extends SceneTree
# godot --headless -s tests/gallery_fade.gd
# The column shaft only goes see-through while someone is behind it.

var main: Node2D


func alpha_at(p: Vector2) -> float:
	for obj: Node2D in main.get_node("GalleryOver").get_children():
		if obj.get_meta("box").has_point(p):
			return obj.modulate.a
	assert(false, "nothing at %s" % p)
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
	var left := o + Vector2(9.5, 5) * 16  # shaft of the left column
	var right := o + Vector2(21.5, 5) * 16

	main.accomplice.global_position = left + Vector2(0, 5)
	await settle()
	assert(alpha_at(left) < 0.5, "thief behind the column doesn't fade it")
	assert(alpha_at(right) == 1.0, "the other column shouldn't change")

	guards[0].global_position = right + Vector2(0, 5)
	main.accomplice.global_position = o + Vector2(15.5, 8.5) * 16
	await settle()
	assert(alpha_at(right) < 0.5, "guard behind the column doesn't fade it")
	assert(alpha_at(left) == 1.0, "column didn't go back to normal")
	# in front of the column, their head goes over the shaft: the shaft neither fades nor covers them
	guards[0].global_position = Vector2.ZERO
	main.accomplice.global_position = left + Vector2(0, 33)
	await settle()
	assert(alpha_at(left) == 1.0, "in front of the column it shouldn't fade")
	assert(main.get_node("GalleryOver").get_children().any(func(n): return n.z_index < 0), "the shaft covers their head")

	# a guard in front of the column goes over it too
	main.accomplice.global_position = o + Vector2(15.5, 8.5) * 16
	guards[0].global_position = right + Vector2(0, 33)
	await settle()
	assert(alpha_at(right) == 1.0, "guard in front of the column shouldn't fade it")
	guards[0].global_position = Vector2.ZERO

	# behind a piece they're covered by it; in front, they cover it
	var piece: Node2D = main.get_node("Pieces/Amphora")
	main.accomplice.global_position = piece.global_position + Vector2(0, -24)
	await settle()
	assert(piece.z_index == 1, "piece should cover whoever is behind it")
	main.accomplice.global_position = piece.global_position + Vector2(0, 24)
	await settle()
	assert(piece.z_index == 0, "piece shouldn't cover whoever is in front")
	print("OK")
	quit()
