extends SceneTree
# xvfb-run -a godot -s tests/ending_check.gd -- [screenshot folder] : after a win, the credits (first time
# only) and the score screen; the credits from the title. Puts the player's own settings file back the way it was when it's done.

var fails := 0
var out := ""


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
	await create_timer(0.12, true).timeout


func over_feed(prop: String) -> Control:  # the credits ("lines") or the score screen ("main")
	for c in current_scene.get_node("HUD/Monitor").get_children():
		if c is CanvasLayer and c.get_child_count() and c.get_child(0).get(prop) != null:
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


func win(m: Node2D) -> void:  # through the cutscene, three images, two presses each
	m.won = {"time": 252, "new_best": true}
	m._end("HEIST COMPLETE!\nx")
	await create_timer(1.6, true).timeout
	for i in 6:
		await key(KEY_SPACE)
		await create_timer(0.3, true).timeout


func _initialize() -> void:
	out = OS.get_cmdline_user_args()[0] if OS.get_cmdline_user_args().size() else ""
	var saved := FileAccess.get_file_as_string("user://settings.cfg") if FileAccess.file_exists("user://settings.cfg") else ""
	await process_frame
	var s: Node = root.get_node("Settings")
	s.finished = false
	s.best = {"Just Another Tuesday": 252, "High Risk, High Reward": 431}

	var m := await night()
	await win(m)
	var roll := over_feed("lines")
	check(roll != null and over_feed("main") == null, "first win: the credits roll after the cutscene")
	await create_timer(5.0, true).timeout
	if out:
		root.get_texture().get_image().save_png(out + "/credits.png")
	await key(KEY_ENTER)
	await process_frame
	check(over_feed("lines") == null and over_feed("main") != null, "a key skips to the score screen")
	check(s.finished, "the credits are marked as seen")
	var cfg := ConfigFile.new()
	cfg.load("user://settings.cfg")
	check(cfg.get_value("records", "finished", false), "and that's saved")
	if out:
		root.get_texture().get_image().save_png(out + "/score.png")
	await key(KEY_ENTER)  # PLAY AGAIN
	await create_timer(0.6, true).timeout
	check(current_scene != m and not current_scene.over and load("res://main.gd").picked == "Just Another Tuesday", "PLAY AGAIN: same night again")

	m = current_scene
	await win(m)
	check(over_feed("lines") == null and over_feed("main") != null, "second win: straight to the score screen")
	await key(KEY_S)
	await key(KEY_ENTER)  # TITLE
	await create_timer(0.8, true).timeout
	check(load("res://main.gd").picked == "" and current_scene.get_node("HUD/Monitor").get_children().any(
			func(c): return c.get("levels") != null and "START SHIFT" in c.levels), "TITLE goes back to the title")

	await key(KEY_S)  # title: down to CREDITS
	await key(KEY_S)
	await key(KEY_S)
	await key(KEY_ENTER)
	var t: Control = current_scene.get_node("HUD/Monitor").get_children().filter(func(c): return c.get("levels") != null and "START SHIFT" in c.levels)[0]
	check(over_feed("lines") != null and t.blank, "CREDITS on the title rolls the credits")
	await create_timer(1.0, true).timeout
	if out:
		root.get_texture().get_image().save_png(out + "/title_credits.png")
	await key(KEY_SPACE)
	await process_frame
	check(over_feed("lines") == null and not t.blank and t.page == "", "a key goes back to the title menu")

	if saved:
		FileAccess.open("user://settings.cfg", FileAccess.WRITE).store_string(saved)
	else:
		DirAccess.remove_absolute(ProjectSettings.globalize_path("user://settings.cfg"))
	print("ending: ", "OK" if fails == 0 else "%d failed" % fails)
	quit()
