extends SceneTree
# xvfb-run -a godot -s tests/splash_check.gd -- [screenshot folder] : studio logo, game logo, then the museum title.

var fails := 0


func check(ok: bool, what: String) -> void:
	if not ok:
		fails += 1
		print("FAILED: ", what)


func wait(s: float) -> void:
	await create_timer(s, true).timeout


func _initialize() -> void:
	var out: String = OS.get_cmdline_user_args()[0] if OS.get_cmdline_user_args().size() else ""
	change_scene_to_file("res://splash.tscn")
	await wait(0.3)
	check(current_scene.name == "Splash", "starts on the splash")
	var studio: Sprite2D = current_scene.get_child(1)
	var mark: Sprite2D = current_scene.get_child(2)
	check(studio.frame < 11 and mark.modulate.a == 0.0, "studio logo first, still popping in")
	await wait(1.4)
	check(studio.frame == 11, "whole studio logo")
	if out:
		current_scene.get_viewport().get_texture().get_image().save_png(out + "/splash_studio.png")
	await wait(1.6)
	check(mark.modulate.a > 0.9 and mark.frame <= 1, "then the game's mark from its first frame")
	if out:
		current_scene.get_viewport().get_texture().get_image().save_png(out + "/splash_face.png")
	await wait(2.4)
	check(mark.frame >= 8, "moved on to the monitor (frame %d)" % mark.frame)
	if out:
		current_scene.get_viewport().get_texture().get_image().save_png(out + "/splash_monitor.png")
	await wait(2.6)
	check(current_scene.scene_file_path == "res://levels/museum.tscn", "ends on the museum")
	await wait(0.5)
	check(current_scene.get("titled") == true, "and the museum shows its title screen")

	change_scene_to_file("res://splash.tscn")  # any key skips it
	await wait(0.3)
	var e := InputEventKey.new()
	e.keycode = KEY_SPACE
	e.pressed = true
	Input.parse_input_event(e)
	await wait(0.5)
	check(current_scene.scene_file_path == "res://levels/museum.tscn", "a key skips the splash")
	print("splash: ", "OK" if fails == 0 else "%d failed" % fails)
	quit()
