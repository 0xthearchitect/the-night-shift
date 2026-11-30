extends SceneTree
# Screenshots for the itch.io page, from the real game at 3x (1920x1080).
# xvfb-run -a -s "-screen 0 1280x720x24" godot --path . --audio-driver Dummy -s tools/itch_shots.gd
# Writes build/itch/shot_*.png. Never saves settings or records (no night is won).

const OUT := "res://build/itch/"


func shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	img.resize(img.get_width() * 3, img.get_height() * 3, Image.INTERPOLATE_NEAREST)
	img.save_png(ProjectSettings.globalize_path(OUT + "shot_%s.png" % name))
	print("build/itch/shot_%s.png" % name)


func wait(s: float) -> void:
	await create_timer(s, true).timeout


func key(code: Key, hold := 0.0) -> void:
	var e := InputEventKey.new()
	e.keycode = code
	e.physical_keycode = code
	e.pressed = true
	Input.parse_input_event(e)
	await wait(hold if hold > 0.0 else 0.05)
	e = e.duplicate()
	e.pressed = false
	Input.parse_input_event(e)
	await wait(0.05)


func night() -> Node2D:
	var Main = load("res://main.gd")
	Main.picked = "Just Another Tuesday"
	Main.titled = true
	paused = false
	change_scene_to_file("res://levels/museum.tscn")
	await wait(0.6)
	return current_scene


func watch(m: Node2D, p: Vector2) -> void:
	m.accomplice.global_position = p
	m.active_room = m.room_of(p)


func _initialize() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	change_scene_to_file("res://levels/museum.tscn")  # title
	await wait(1.5)
	await shot("title")

	var m: Node2D
	var piece: Node2D
	for i in 20:  # the targets change every night; wait for one played on camera
		m = await night()
		var minis: Array = m.targets.filter(func(p): return p.has_method("is_mini") and p.is_mini())
		if minis:
			piece = minis[0]
			break
	watch(m, piece.global_position + piece.stand)
	await wait(1.5)
	await key(KEY_E)
	await key(KEY_D, 0.5)
	await shot("minigame")

	m = await night()
	await wait(1.5)
	var g: Node2D = m.get_node("Guards").get_children()[0]
	watch(m, g.global_position + Vector2(-90, 8))
	await wait(0.6)
	await shot("guard_near")
	m.map.visible = true
	m.map.queue_redraw()
	await wait(0.2)
	await shot("map")
	m.map.visible = false

	m = await night()
	m.guard_at_door(m.get_node("Guards").get_children()[-1])
	m.turn_around()
	await wait(2.5)
	await shot("door")
	quit()
