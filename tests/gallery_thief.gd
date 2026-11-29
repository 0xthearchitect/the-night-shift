extends SceneTree
# godot --headless -s tests/gallery_thief.gd
# The partner picks the right animation and the sheet matches the table.

var main: Node2D
var acc: CharacterBody2D


func tick() -> void:
	for i in 3:
		await process_frame


func _init() -> void:
	main = load("res://levels/museum_gallery_test.tscn").instantiate()
	root.add_child(main)
	await process_frame
	acc = main.accomplice
	for g in main.get_node("Guards").get_children():
		g.process_mode = Node.PROCESS_MODE_DISABLED

	# with real keys: walks, stops, and doesn't fake walking with the map open
	acc.global_position = Vector2(1200, 400)  # in the middle of the rug: up against something, velocity drops to zero
	var start := acc.global_position
	Input.action_press("move_left")
	for i in 10:
		await physics_frame
	await tick()
	assert(acc.global_position.x < start.x and acc.anim == "walk_side" and acc.flip, "a andar: %s" % acc.anim)
	main.map.visible = true
	await tick()
	assert(acc.anim == "idle_side", "with the map open: %s" % acc.anim)
	main.map.visible = false
	Input.action_release("move_left")
	for i in 3:
		await physics_frame
	await tick()
	assert(acc.anim == "idle_side", "parado: %s" % acc.anim)
	acc.set_physics_process(false)  # from here on velocity is set by hand

	var img: Image = acc.SHEET.get_image()
	assert(img.get_height() == acc.ANIMS.size() * acc.CELL)
	for a in acc.ANIMS:
		var row: int = acc.ANIMS[a][0]
		var n: int = acc.ANIMS[a][1]
		var cell := func(c: int) -> Rect2i: return Rect2i(c * acc.CELL, row * acc.CELL, acc.CELL, acc.CELL)
		assert(not img.get_region(cell.call(n - 1)).is_invisible(), "%s: last frame missing" % a)
		if (n + 1) * acc.CELL <= img.get_width():
			assert(img.get_region(cell.call(n)).is_invisible(), "%s: more frames than the table says" % a)

	for c: Array in [[Vector2(70, 0), "walk_side", false], [Vector2(-70, 0), "walk_side", true],
			[Vector2(0, 70), "walk_down", false], [Vector2(0, -70), "walk_up", false], [Vector2.ZERO, "idle_up", false]]:
		acc.velocity = c[0]
		await tick()
		assert(acc.anim == c[1], "%s: %s" % [c[0], acc.anim])
		if c[1] == "walk_side":
			assert(acc.flip == c[2], "facing the wrong way")

	# the theft follows game time and faces the piece
	var piece: Node2D = main.get_node("Pieces").get_child(0)
	piece.global_position = acc.global_position + Vector2(-20, 0)
	acc.stealing = piece
	acc._steal_t = acc.STEAL_TIME * 0.5
	await tick()
	assert(acc.anim == "steal" and acc.flip and acc._frame() == 10, "roubo: %s %s" % [acc.anim, acc._frame()])
	acc._steal_t = acc.STEAL_TIME
	assert(acc._frame() == 20, "the theft can't run off the sheet")
	acc.stealing = null

	# caught: the intro goes to the loop and doesn't go back
	main.over = true
	main.get_node("HUD/Msg").text = "EMPTY POCKETS\nYour partner was caught."
	await tick()
	assert(acc.anim == "busted", acc.anim)
	acc._t = 1.0
	await tick()
	assert(acc.anim == "busted_loop", acc.anim)
	await tick()
	assert(acc.anim == "busted_loop", "went back to the intro: %s" % acc.anim)

	main.get_node("HUD/Msg").text = "HEIST COMPLETE!\n[R] restart"
	await tick()
	assert(acc.anim == "victory", acc.anim)
	acc._t = 99.0
	assert(acc._frame() == 12, "victory holds on the last frame")
	print("OK")
	quit()
