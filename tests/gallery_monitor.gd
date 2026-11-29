extends SceneTree
# godot --headless -s tests/gallery_monitor.gd
# The frame must not hide the room or knock the radio clicks out of line.


func _init() -> void:
	var main: Node2D = load("res://levels/museum_gallery_test.tscn").instantiate()
	root.add_child(main)
	await process_frame
	var mon: Control = main.get_node("HUD/Monitor")
	assert(root.content_scale_size == Vector2i(640, 360))

	var frame: Image = mon.FRAME.get_image()
	assert(frame.get_size() == Vector2i(640, 360))
	var feed: Rect2 = mon.FEED
	assert(frame.get_pixelv(feed.get_center()).a == 0.0, "the room has to show through the middle of the screen")
	assert(frame.get_pixelv(feed.position + Vector2(20, 1)).a == 0.0, "the top edge too")
	assert(frame.get_pixelv(feed.end - Vector2(20, 1)).a == 0.0, "and the bottom one")
	assert(frame.get_pixelv(feed.position - Vector2(1, 1)).a == 1.0, "outside the screen is opaque")
	assert(frame.get_pixel(600, 200).a == 1.0)

	for r: Vector2i in main.rooms:
		main.active_room = r
		await process_frame
		var centre: Vector2 = main.get_canvas_transform() * main.get_node("Camera2D").position
		assert(centre == feed.get_center(), "room %s ended up off the monitor: %s" % [r, centre])

	var g: Node2D = main.get_node("Guards").get_child(0)
	main.active_room = main.room_of(g.global_position)
	await process_frame
	assert(main.guard_at_screen(main.get_canvas_transform() * g.global_position) == g, "radio click is misaligned")

	assert(main.map.get_rect() == feed, "the map is the monitor's software")
	var talk: Control = main.room_view
	assert(talk.size * talk.scale == Vector2(640, 360), "facing the guard, the room fills the screen")
	# The font is ours, a missing character would be a hole in the game's text.
	var used: String = FileAccess.get_file_as_string("res://dialogue.json")
	var known: Array = (JSON.parse_string(used) as Dictionary).questions
	var texts := PackedStringArray(main.room_names.values())
	for q: Dictionary in known:
		texts.append(q.text)
		for a: Array in q.answers:
			texts.append(a[0])
	for p: Node2D in main.get_node("Pieces").get_children():
		texts.append(p.title)
	for text in texts:
		for c in text.replace("{piece}", ""):
			assert(mon.FONT.has_char(c.unicode_at(0)), "font is missing '%s' (in \"%s\")" % [c, text])

	# No name can spill out of its map cell.
	for r: Vector2i in main.rooms:
		for line in main.map._lines(main.room_names.get(r, ""), mon.FONT, main.map.CELL.x - 8):
			var w: float = mon.FONT.get_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
			assert(w <= main.map.CELL.x - 2, "'%s' doesn't fit on the map" % line)

	# The three pieces with the longest names have to fit on the clipboard.
	var titles: Array = main.get_node("Pieces").get_children().map(func(p): return p.title)
	titles.sort_custom(func(a, b): return a.length() > b.length())
	var list: Label = main.get_node("HUD/Objectives")
	list.text = "OBJECTIVES\n[ ] %s\n[ ] %s\n[ ] %s" % titles.slice(0, 3)
	await process_frame
	assert(list.get_line_count() * list.get_line_height() + (list.get_line_count() - 1) <= list.size.y, "objectives spill off the clipboard")
	assert(main.get_node("HUD/Suspicion").size.y <= 11, "the bar sticks out of the plate")
	# The longest end message has to fit on the camera screen.
	var msg: Label = main.get_node("HUD/Msg")
	msg.text = "BUSTED!\nYour partner was caught while a guard was with you.\n[R] restart"
	await process_frame
	await process_frame
	assert(mon.FEED.encloses(msg.get_global_rect()), "end message spills off the screen")
	# Every guard line fits in 2 lines in the security room bubble, or it covers Frank's cap;
	# the reaction ("Hm. Okay.") goes on the name line. And every answer fits on one line.
	var rv = main.room_view
	var longest_piece: String = titles[0]
	var longest_name: String = ""
	for guard in main.get_node("Guards").get_children() + main.get_node("Reserve").get_children():
		if guard.guard_name.length() > longest_name.length():
			longest_name = guard.guard_name
	var said: Array = main.questions.map(func(q): return q.text.format({"piece": longest_piece}))
	said.append("Have you seen %s? Not answering the radio." % longest_name)
	said.append("Alright. Back to my rounds.")
	for text: String in said:
		assert(rv._wrap(text).size() <= rv.MAX_LINES, "doesn't fit in the bubble: " + text)
	assert(rv.width(longest_name.to_upper() + "  ...Right.") <= rv.TEXT_W, "name and reaction don't fit on one line")
	for q in main.questions:
		for a in q.answers:
			assert(rv.width(a[0]) <= rv.ANSWER_W, "answer doesn't fit on one line: " + a[0])
	# Clicking a key on the console switches camera, like on the map.
	var click := InputEventMouseButton.new()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	click.position = mon._key_rect(main.rooms.size() - 1).get_center()
	mon._unhandled_input(click)
	assert(main.active_room == main.rooms[-1], "camera key didn't respond to the click")
	print("GALLERY MONITOR OK")
	quit()
