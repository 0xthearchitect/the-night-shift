extends SceneTree
# godot --headless -s tests/gallery_guard.gd
# O guarda da Great Gallery escolhe a animação certa, e só quem apanha o ladrão reage.

var main: Node2D
var g: Node2D


func tick() -> void:
	for i in 3:
		await process_frame


func _init() -> void:
	main = load("res://levels/museum_gallery_test.tscn").instantiate()
	root.add_child(main)
	await process_frame
	var guards: Array = main.get_node("Guards").get_children()
	g = guards[0]
	for o in guards:
		o.set_physics_process(false)
	main.accomplice.set_physics_process(false)
	main.accomplice.global_position = Vector2(1200, 400)

	# cada guarda tem a sua folha, reforços incluídos, e não há dois iguais
	var seen := {}
	for o in guards + main.get_node("Reserve").get_children():
		assert(o.sheet != null, o.guard_name)
		assert(o.sheet.get_size() == g.sheet.get_size(), o.guard_name)
		var bytes: PackedByteArray = o.sheet.get_image().get_data()
		assert(not seen.has(bytes), "%s igual a %s" % [o.guard_name, seen.get(bytes)])
		seen[bytes] = o.guard_name
	assert(seen.size() == 9, str(seen.size()))

	var img: Image = g.sheet.get_image()
	assert(img.get_height() == g.ANIMS.size() * g.CELL)
	for a in g.ANIMS:
		var row: int = g.ANIMS[a][0]
		var n: int = g.ANIMS[a][1]
		assert(not img.get_region(Rect2i((n - 1) * g.CELL, row * g.CELL, g.CELL, g.CELL)).is_invisible(), "%s: falta o último frame" % a)
		if (n + 1) * g.CELL <= img.get_width():
			assert(img.get_region(Rect2i(n * g.CELL, row * g.CELL, g.CELL, g.CELL)).is_invisible(), "%s: tem frames a mais" % a)

	for c: Array in [[Vector2.RIGHT, "idle_side", false], [Vector2.LEFT, "idle_side", true], [Vector2.DOWN, "idle_down", false], [Vector2.UP, "idle_up", false]]:
		g.facing = c[0]
		await tick()
		assert(g.anim == c[1], "%s: %s" % [c[0], g.anim])
		if c[1] == "idle_side":
			assert(g.flip == c[2], "virado para o lado errado")

	# a varrer na diagonal não salta de direção
	g.facing = Vector2.DOWN
	await tick()
	g.facing = Vector2(1.05, 1).normalized()
	await tick()
	assert(g.anim == "idle_down", "a diagonal não devia mudar a direção")

	g._moving = true
	await tick()
	assert(g.anim == "walk_down", g.anim)
	g._moving = false

	# a lanterna desenha-se a partir da lente, espelhada quando está virado à esquerda
	g.facing = Vector2.LEFT
	g.global_position = Vector2(1300, 400)
	await tick()
	g._look()
	assert(g._beam.fan[0].x < 0 and g.anim == "idle_side", "lente: %s" % g._beam.fan[0])
	# de frente e de costas a lanterna fica em mãos opostas do ecrã, venha ele de onde vier
	for c: Array in [[Vector2.DOWN, 1.0], [Vector2.UP, -1.0]]:
		g.facing = c[0]
		await tick()
		g._look()
		assert(signf(g._beam.fan[0].x) == c[1], "%s: lente em %s" % [c[0], g._beam.fan[0]])
	g.facing = Vector2.LEFT
	await tick()

	# apanha: reage, fica no último frame e os outros guardas não
	main.accomplice.global_position = g.global_position + Vector2(-30, 0)
	g.set_physics_process(true)
	await physics_frame
	await tick()
	assert(main.over and g.caught_thief and g.anim == "alert_side", "%s %s" % [main.over, g.anim])
	g._t = 99.0
	assert(g._frame() == 8)
	assert(not guards[1].caught_thief and guards[1].anim.begins_with("idle"), guards[1].anim)
	print("OK")
	quit()
