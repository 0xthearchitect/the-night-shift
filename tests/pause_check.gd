extends SceneTree
# xvfb-run -a godot -s tests/pause_check.gd -- [screenshot folder] : the pause menu in the real game.

var fails := 0


func check(ok: bool, what: String) -> void:
	if not ok:
		fails += 1
		print("FAILED: ", what)


func key(code: Key) -> void:
	for p in [true, false]:
		var e := InputEventKey.new()
		e.keycode = code
		e.physical_keycode = code
		e.pressed = p
		Input.parse_input_event(e)
	await create_timer(0.15, true).timeout


func menu() -> Control:  # the pause menu's Title, if it's up
	for c in current_scene.get_node("HUD/Monitor").get_children():
		if c is CanvasLayer and c.get_child_count() and c.get_child(0).get("heading") == "PAUSED":
			return c.get_child(0)
	return null


func night() -> Node2D:
	var Main = load("res://main.gd")
	Main.picked = "Just Another Tuesday"
	Main.titled = true
	paused = false
	change_scene_to_file("res://levels/museum.tscn")
	await create_timer(0.6, true).timeout
	return current_scene


func _initialize() -> void:
	var out: String = OS.get_cmdline_user_args()[0] if OS.get_cmdline_user_args().size() else ""
	var m := await night()
	check(not paused and menu() == null, "the night starts unpaused")
	await key(KEY_ESCAPE)
	check(paused and menu() != null, "[Esc] pauses under the menu")
	if out:
		root.get_texture().get_image().save_png(out + "/pause.png")
	await key(KEY_ESCAPE)
	await process_frame
	check(not paused and menu() == null, "[Esc] again resumes")

	m.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	await create_timer(0.1, true).timeout
	check(paused and menu() != null, "leaving the window pauses")
	await key(KEY_S)
	await key(KEY_ENTER)
	check(menu().page == "SETTINGS", "SETTINGS opens from the pause menu")
	if out:
		root.get_texture().get_image().save_png(out + "/pause_settings.png")
	await key(KEY_ESCAPE)
	check(paused and menu() and menu().page == "", "[Esc] in SETTINGS goes back to the pause menu")
	await key(KEY_W)  # the cursor is still on SETTINGS
	await key(KEY_ENTER)
	await process_frame
	check(not paused and menu() == null, "RESUME resumes")

	m.guard_at_door(m.get_node("Guards").get_children()[-1])
	m.turn_around()  # the security room view covers the monitor; the menu has to sit above it
	await key(KEY_ESCAPE)
	check(paused and menu() and menu().get_parent().layer > m.get_node("HUD").layer, "the menu shows over the security room")
	await key(KEY_S)
	await key(KEY_S)
	await key(KEY_ENTER)  # RESTART NIGHT
	await create_timer(0.5, true).timeout
	check(current_scene != m and not paused and load("res://main.gd").picked == "Just Another Tuesday", "RESTART NIGHT starts the same night again")

	m = current_scene
	await key(KEY_ESCAPE)
	await key(KEY_W)  # up from RESUME wraps to QUIT TO TITLE
	await key(KEY_ENTER)
	await create_timer(0.8, true).timeout
	check(load("res://main.gd").picked == "" and current_scene.get_node("HUD/Monitor").get_children().any(func(c): return c.get("levels") != null and "START SHIFT" in c.levels), "QUIT TO TITLE goes back to the title")

	m = await night()
	m._end("BUSTED!\nYour cover is blown.")
	await create_timer(0.3, true).timeout
	m.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	check(menu() == null, "no pause once the night is over")
	print("pause: ", "OK" if fails == 0 else "%d failed" % fails)
	quit()
