extends SceneTree
# xvfb-run -a godot -s tests/cutscene_check.gd -- [screenshot folder] : intro and endings in the real game.
# Keys get sent to the game; without xvfb the window also picks up whatever the person at the computer types.

const LEVEL := "res://levels/museum.tscn"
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
	await wait(0.1)


func wait(s: float) -> void:
	await create_timer(s, true).timeout


func monitor() -> Control:
	return current_scene.get_node("HUD/Monitor")


# Watches a cutscene to the end: full text, inside the panel, and [Space] moving on.
func watch(name: String, count: int) -> void:
	var c: Control = monitor().playing
	check(c != null and c.frames.size() == count, "%s: %d images" % [name, count])
	if c == null:
		return
	for i in count:
		check(c.k == i, "%s: should be on image %d (it's on %d)" % [name, i, c.k])
		for l: String in c.frames[i].text:
			check(c.width(l) <= c.TEXT_W, "%s: doesn't fit: %s (%d)" % [name, l, c.width(l)])
		await wait(0.5)
		check(not c.typed(), "%s %d: text types out bit by bit" % [name, i])
		await key(KEY_SPACE)
		check(c.typed() and c.k == i, "%s %d: first [Space] shows the whole text" % [name, i])
		if out:
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("%s/%s_%d.png" % [out, name, i + 1])
		await key(KEY_SPACE)
	check(monitor().playing == null, name + ": ends after the last one")


func night(difficulty: String) -> Node2D:
	load("res://main.gd").picked = difficulty
	paused = false
	change_scene_to_file(LEVEL)
	await wait(0.5)
	return current_scene


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	out = args[0] if args else ""
	await process_frame
	root.get_node("Settings").finished = true  # credits have their own test (ending_check); this never saves
	change_scene_to_file(LEVEL)
	await wait(1.0)
	await key(KEY_ENTER)
	check(monitor().playing != null and monitor().playing.k == 0, "START SHIFT opens the intro on the first image")
	await watch("intro", 7)
	await wait(4.0)
	check(current_scene.get_node("HUD").offset == Vector2.ZERO, "after the intro the camera pulls back to the desk")
	check(monitor().get_children().any(func(c): return "levels" in c), "and the night picker shows up")

	var Main = load("res://main.gd")
	Main.picked = ""
	Main.titled = false
	paused = false
	change_scene_to_file(LEVEL)
	await wait(1.0)
	await key(KEY_ENTER)
	check(monitor().playing == null, "the intro only plays the first time")

	var m: Node2D = await night("High Risk, High Reward")
	m._end("HEIST COMPLETE!\nx")
	await wait(0.5)
	check(monitor().playing == null and not monitor()._card.visible, "before the ending you see the camera, no card")
	await wait(1.0)
	check(monitor().playing.frames[2].pieces.size() == m.targets.size(), "the newspaper shows tonight's pieces")
	await watch("win", 3)
	check(not monitor()._card.visible and monitor().get_children().any(func(c): return c is CanvasLayer and c.get_child_count() and c.get_child(0).get("main") != null),
			"a win ends on the score screen, not the card")
	m = await night("Like Taking Candy from a Baby")
	m._end("HEIST COMPLETE!\nx")
	await wait(1.5)
	await watch("win_candy", 3)

	for t in [["busted_cover", "BUSTED!\nYour cover is blown."], ["busted_partner", "BUSTED!\nYour partner was caught while a guard was with you."],
			["busted_locker", "BUSTED!\nThe real night guard broke out of the locker."]]:
		m = await night("Just Another Tuesday")
		m.guard_at_door(m.get_node("Guards").get_children()[-1])
		m._end(t[1])
		await wait(1.5)
		await watch(t[0], 2)
	m = await night("Just Another Tuesday")
	for k in [KEY_F5, KEY_F6, KEY_F7, KEY_F8]:
		await key(k)
	check(not m.over, "F5-F8 don't end the night in the real game")
	var click := InputEventMouseButton.new()  # through the real input path: a subclass once swallowed these
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	click.position = monitor()._key_rect(2).get_center()
	root.push_input(click, true)
	await wait(0.1)
	check(m.active_room == m.rooms[2], "clicking camera key 03 switches to it")
	for g in m.get_node("Guards").get_children() + m.get_node("Reserve").get_children():  # every name fits
		m.room_guard = g
		for text in ["BUSTED!\nYour cover is blown.", "BUSTED!\nYour partner was caught while a guard was with you."]:
			for f in monitor().ending(text):
				for l: String in f.text:
					check(load("res://art/gallery_test/cutscene.gd").width(l) <= 296, "doesn't fit: " + l)
	m.room_guard = null
	for name in ["Marge", "Dolores", "Walt", "Rookie"]:  # the light in the scene has to come from a flashlight
		var f: Dictionary = monitor().ending("EMPTY POCKETS")[0]
		check(not f.guard.resource_path.contains(name.to_lower()), "the flashlight isn't %s's" % name)
		for g in m.get_node("Guards").get_children():
			if g.guard_name == name:
				g.global_position = m.accomplice.global_position
				check(not monitor().ending("EMPTY POCKETS")[0].guard.resource_path.contains(name.to_lower()), "%s is closer but has no flashlight" % name)
	m._end("EMPTY POCKETS\nYour partner was caught. You slip away with nothing.")
	await wait(1.5)
	await watch("empty", 3)

	m = await night("Just Another Tuesday")
	m._end("BUSTED!\nYour cover is blown.")
	await wait(2.0)
	await key(KEY_ESCAPE)
	check(monitor().playing == null and current_scene == m, "[Esc] skips the cutscene without going back to the title")
	m = await night("Just Another Tuesday")
	m._end("BUSTED!\nYour cover is blown.")
	await wait(2.0)
	await key(KEY_R)
	await wait(0.5)
	check(not current_scene.over and monitor().playing == null, "[R] midway restarts the night")
	m = current_scene
	m._end("BUSTED!\nYour cover is blown.")
	await wait(0.3)
	await key(KEY_R)
	await wait(2.0)
	check(not current_scene.over and monitor().playing == null, "[R] before the cutscene too, and it doesn't show up in the new night")
	print("cutscenes: ", "OK" if fails == 0 else "%d failed" % fails)
	quit(1 if fails else 0)
