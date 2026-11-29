extends SceneTree
# godot --headless -s tests/gallery_guard.gd
# Guards pick the right animation, and only whoever catches the thief reacts.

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

	# every guard has their own sheet, reinforcements included, and no two are the same
	var seen := {}
	for o in guards + main.get_node("Reserve").get_children():
		assert(o.sheet != null, o.guard_name)
		assert(o.sheet.get_width() == g.sheet.get_width(), o.guard_name)
		assert(o._diag and o.sheet.get_height() == g.ANIMS.size() * g.CELL, "%s: diagonals missing" % o.guard_name)
		var bytes: PackedByteArray = o.sheet.get_image().get_data()
		assert(not seen.has(bytes), "%s igual a %s" % [o.guard_name, seen.get(bytes)])
		seen[bytes] = o.guard_name
	assert(seen.size() == 9, str(seen.size()))

	var frank: Node2D = (guards + main.get_node("Reserve").get_children()).filter(func(o): return o.guard_name == "Frank")[0]
	var img: Image = frank.sheet.get_image()
	for a in g.ANIMS:
		var row: int = g.ANIMS[a][0]
		var n: int = g.ANIMS[a][1]
		assert(not img.get_region(Rect2i((n - 1) * g.CELL, row * g.CELL, g.CELL, g.CELL)).is_invisible(), "%s: last frame missing" % a)
		if (n + 1) * g.CELL <= img.get_width():
			assert(img.get_region(Rect2i(n * g.CELL, row * g.CELL, g.CELL, g.CELL)).is_invisible(), "%s: too many frames" % a)

	# with diagonals: eight views, mirrored on the left
	for c: Array in [[Vector2(1, 1), "idle_ddown", false], [Vector2(-1, 1), "idle_ddown", true], [Vector2(1, -1), "idle_dup", false],
			[Vector2(-1, -1), "idle_dup", true], [Vector2.DOWN, "idle_down", false], [Vector2.LEFT, "idle_side", true]]:
		frank.facing = c[0].normalized()
		await tick()
		assert(frank.anim == c[1] and (frank.flip == c[2] or c[1] == "idle_down"), "Frank %s: %s %s" % [c[0], frank.anim, frank.flip])
	# the diagonal flashlight comes out of the lens, on the side they're looking
	frank.facing = Vector2(-1, 1).normalized()
	await tick()
	frank._look()
	assert(frank._beam.fan[0].x < -10, "diagonal lens: %s" % frank._beam.fan[0])
	# while sweeping it only switches view with a margin: 25 degrees off the axis is still front
	frank.facing = Vector2.DOWN
	await tick()
	frank.facing = Vector2.DOWN.rotated(deg_to_rad(-25))
	await tick()
	assert(frank.anim == "idle_down", "at 25 degrees it shouldn't switch: %s" % frank.anim)
	frank.facing = Vector2.DOWN.rotated(deg_to_rad(-30))
	await tick()
	assert(frank.anim == "idle_ddown", "at 30 degrees it should go diagonal: %s" % frank.anim)

	for c: Array in [[Vector2.RIGHT, "idle_side", false], [Vector2.LEFT, "idle_side", true], [Vector2.DOWN, "idle_down", false], [Vector2.UP, "idle_up", false]]:
		g.facing = c[0]
		await tick()
		assert(g.anim == c[1], "%s: %s" % [c[0], g.anim])
		if c[1] == "idle_side":
			assert(g.flip == c[2], "facing the wrong way")

	g.facing = Vector2.DOWN
	await tick()
	g._moving = true
	await tick()
	assert(g.anim == "walk_down", g.anim)
	g._moving = false

	# the flashlight is drawn from the lens, mirrored when facing left
	g.facing = Vector2.LEFT
	g.global_position = Vector2(1300, 400)
	await tick()
	g._look()
	assert(g._beam.fan[0].x < 0 and g.anim == "idle_side", "lente: %s" % g._beam.fan[0])
	# front and back views keep the flashlight in opposite hands on screen, whichever way they came from
	for c: Array in [[Vector2.DOWN, 1.0], [Vector2.UP, -1.0]]:
		g.facing = c[0]
		await tick()
		g._look()
		assert(signf(g._beam.fan[0].x) == c[1], "%s: lente em %s" % [c[0], g._beam.fan[0]])
	g.facing = Vector2.LEFT
	await tick()

	# catches you: reacts, holds the last frame, and the other guards don't
	main.accomplice.global_position = g.global_position + Vector2(-30, 0)
	g.set_physics_process(true)
	await physics_frame
	await tick()
	assert(main.over and g.caught_thief and g.anim == "alert_side", "%s %s" % [main.over, g.anim])
	g._t = 99.0
	assert(g._frame() == 8)
	var other: Node2D = guards.filter(func(o): return o != g)[0]
	assert(not other.caught_thief and other.anim.begins_with("idle"), other.anim)
	print("OK")
	quit()
