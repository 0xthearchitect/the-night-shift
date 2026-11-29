extends SceneTree
# godot -s tests/shot.gd -- <folder> [level]   (opens a window, takes screenshots, closes)

func snap(path: String) -> void:
	for i in 5:
		await process_frame
	root.get_texture().get_image().save_png(path)


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var out: String = args[0]
	var main: Node2D = load(args[1] if args.size() > 1 else "res://levels/museum.tscn").instantiate()
	root.add_child(main)
	await process_frame
	for g in main.get_node("Guards").get_children():
		g.process_mode = Node.PROCESS_MODE_DISABLED
	await snap(out + "/start.png")
	# Overview of the whole museum (no HUD).
	var cam: Camera2D = main.get_node("Camera2D")
	var world := Vector2(main.grid * main.ROOM * main.TILE)
	var vp: Vector2 = root.get_visible_rect().size
	var z := minf(vp.x / world.x, vp.y / world.y)
	cam.zoom = Vector2(z, z)
	cam.position = world / 2
	main.get_node("HUD").hide()
	await snap(out + "/overview.png")
	main.get_node("HUD").show()
	cam.zoom = Vector2.ONE
	main.active_room = main.active_room
	main.map.show()
	await snap(out + "/map.png")
	main.map.hide()
	main.active_room = main.room_of(main.tile_center(main.entrance))
	await snap(out + "/lobby.png")
	main.active_room = Vector2i(1, 2)  # longest name
	await snap(out + "/longest.png")
	quit()
