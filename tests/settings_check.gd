extends SceneTree
# xvfb-run -a godot -s tests/settings_check.gd : the SETTINGS page on the title, the audio buses, F11.
# Puts the player's own settings file back the way it was when it's done.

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


func _initialize() -> void:
	var saved := FileAccess.get_file_as_string("user://settings.cfg") if FileAccess.file_exists("user://settings.cfg") else ""
	var s: Node = root.get_node("Settings")
	s.music = 8
	s.sound = 8
	s.fullscreen = false
	s.apply()
	var Main = load("res://main.gd")
	Main.picked = ""
	Main.titled = false
	change_scene_to_file("res://levels/museum.tscn")
	await create_timer(1.0, true).timeout
	var som: Node = current_scene.get_node("Som")
	check(som._music.values().all(func(p): return p.bus == "Music"), "music plays on the Music bus")
	check(som._room.bus == "Sound", "room tone plays on the Sound bus")

	await key(KEY_S)
	await key(KEY_S)
	await key(KEY_ENTER)
	var t: Control = current_scene.get_node("HUD/Monitor").get_children().filter(func(c): return c.get("page") != null)[0]
	check(t.page == "SETTINGS", "third entry opens SETTINGS")
	await key(KEY_A)
	await key(KEY_A)
	check(s.music == 6, "[A] turns the music down (%d)" % s.music)
	check(is_equal_approx(AudioServer.get_bus_volume_db(AudioServer.get_bus_index("Music")), linear_to_db(0.6)), "the Music bus follows")
	await key(KEY_S)
	for i in 9:
		await key(KEY_A)
	check(s.sound == 0 and AudioServer.is_bus_mute(AudioServer.get_bus_index("Sound")), "sound at 0 mutes the Sound bus")
	var click := InputEventMouseButton.new()  # the third box of the sound bar
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	click.position = t.get_global_transform_with_canvas() * Vector2(t._cols().y + 8 + 2 * (t.BOX + 2) + 3, t.OPT_Y + t.OPT_ROW - 3)
	root.push_input(click, true)
	await create_timer(0.1, true).timeout
	check(s.sound == 3, "clicking a box sets the volume there (%d)" % s.sound)
	await key(KEY_S)
	await key(KEY_ENTER)
	check(s.fullscreen, "[Enter] on FULLSCREEN turns it on")
	await key(KEY_F11)
	check(not s.fullscreen, "F11 flips the same setting")
	var cfg := ConfigFile.new()
	cfg.load("user://settings.cfg")
	check(cfg.get_value("audio", "music") == 6 and cfg.get_value("audio", "sound") == 3, "changes are saved")
	await key(KEY_ESCAPE)
	check(t.page == "", "[Esc] goes back to the menu")

	if saved:
		var f := FileAccess.open("user://settings.cfg", FileAccess.WRITE)
		f.store_string(saved)
	else:
		DirAccess.remove_absolute(ProjectSettings.globalize_path("user://settings.cfg"))
	print("settings: ", "OK" if fails == 0 else "%d failed" % fails)
	quit()
