extends SceneTree
# godot --headless -s tests/check.gd

const ThiefBot := preload("res://dev/thief_bot.gd")
const DEV := "res://levels/dev.tscn"
const MUSEUM := "res://levels/museum.tscn"

var level := DEV
var main: Node2D
var acc: CharacterBody2D
var failures := 0


# assert() inside a coroutine only aborts that function, so we count failures instead.
func check(cond: bool, msg := "") -> void:
	if not cond:
		failures += 1
		push_error("FAILED: " + msg)
		print_stack()


func frames(n: int) -> void:
	for i in n:
		await physics_frame


func fresh() -> void:
	if main:
		main.free()
	main = load(level).instantiate()
	root.add_child(main)
	acc = main.accomplice
	await frames(2)


func all_guards() -> Array:
	return main.get_node("Guards").get_children() + main.get_node("Reserve").get_children()


func guards_off() -> void:
	for g in main.get_node("Guards").get_children():
		g.process_mode = Node.PROCESS_MODE_DISABLED


# Sends the event through the normal pipeline (it reaches _unhandled_input).
func press(action: String) -> void:
	var e := InputEventAction.new()
	e.action = action
	e.pressed = true
	Input.parse_input_event(e)
	await process_frame  # Input only hands the event over on the next frame, and physics frames can come first
	await process_frame
	await frames(2)


func tap(action: String) -> void:
	Input.action_press(action)
	await frames(1)
	Input.action_release(action)
	await frames(1)


func click_cam(r: Vector2i) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = MOUSE_BUTTON_LEFT
	e.pressed = true
	e.position = main.map.cell(r).get_center()
	main.map._gui_input(e)


func put_acc(p: Vector2) -> void:
	acc.global_position = p
	main.active_room = main.room_of(p)


func _init() -> void:
	await test_museum()
	await test_map()
	await test_objectives()
	await test_steal()
	await test_caught_while_stealing()
	await test_detection()
	await test_reachable()
	await test_patrol_paths()
	await test_piece_is_solid()
	await test_exit()
	await test_warning()
	await test_guard_to_room()
	await test_second_guard_moves_on()
	await test_dialogue_data()
	await test_room_flow()
	await test_endings()
	await test_enter_answers()
	await test_visits()
	await test_radio()
	await test_world_runs_while_talking()
	await test_discovery()
	await test_discovery_needs_line_of_sight()
	await test_alert_decay()
	await test_reinforcements()
	await test_pieces_seen()
	await test_start_safe()
	# The big museum: only the tests that check the map (the others use spots on the dev map).
	level = MUSEUM
	await test_level()
	await test_reachable()
	await test_patrol_paths()
	await test_piece_is_solid()
	await test_guard_to_room()
	await test_reinforcements()
	await test_brain_map()
	await test_brain_line_of_sight()
	await test_brain_covers_everything()
	await test_brain_finds_stolen_piece()
	await test_brain_room_visits()
	await test_brain_start_grace()
	await test_brain_drops_pointless_trip()
	await test_one_searcher_per_room()
	await test_territory()
	await test_territory_by_role()
	await test_guards_stay_apart()
	await test_roles_behave_differently()
	await test_role_rules()
	await test_doorman_visits_the_room()
	await test_role_dialogue()
	await test_bot_sees_only_active_camera()
	await test_bot_danger_follows_alert()
	await test_bot_leaves_the_beam()
	await test_bots_win_empty_museum()
	await test_routes_link_the_stops()
	await test_alarm_after_discovery()
	await test_difficulties()
	await test_notice_margin()
	await test_desk_radio()
	await test_reports_wait_their_turn()
	print("OK" if failures == 0 else "FAILED: %d" % failures)
	quit(1 if failures else 0)


func tile(p: Vector2) -> Vector2i:
	return Vector2i((p / main.TILE).floor())


const DIRS := [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]


func piece_rects() -> Array[Rect2]:
	var out: Array[Rect2] = []
	for p in main.get_node("Pieces").get_children():
		out.append(Rect2(p.global_position - p.SIZE / 2, p.SIZE))
	return out


# Does a body of half-size `half` at `p` touch a wall or a display case?
func blocked(p: Vector2, half: float) -> bool:
	var box := Rect2(p - Vector2(half, half), Vector2(half, half) * 2)
	for c in [box.position, box.end, Vector2(box.position.x, box.end.y), Vector2(box.end.x, box.position.y)]:
		if main.solid.has(tile(c)):
			return true
	return piece_rects().any(func(r: Rect2): return r.intersects(box))


# A free spot right next to a piece (the case is solid, you can't stand on it).
func beside(piece: Node2D) -> Vector2:
	for d in DIRS:
		var p: Vector2 = piece.global_position + Vector2(d) * 13
		if not blocked(p, 5):
			return p
	check(false, "piece with no free side: " + piece.title)
	return piece.global_position


# BFS over free tiles: everything that matters has to be reachable on foot from the start.
func test_reachable() -> void:
	await fresh()
	var piece_tiles := {}
	for p in main.get_node("Pieces").get_children():
		piece_tiles[tile(p.global_position)] = true
	var start := tile(acc.global_position)
	var seen := {start: true}
	var queue: Array[Vector2i] = [start]
	while queue:
		var t: Vector2i = queue.pop_front()
		for d in DIRS:
			var n: Vector2i = t + d
			if not seen.has(n) and not main.solid.has(n) and not piece_tiles.has(n) \
					and Rect2i(Vector2i.ZERO, main.grid * main.ROOM).has_point(n):
				seen[n] = true
				queue.append(n)
	check(seen.has(main.exit), "exit unreachable")
	check(seen.has(main.entrance), "entrance unreachable")
	check(seen.has(main.security_door), "security room door unreachable")
	for p in main.get_node("Pieces").get_children():
		var t := tile(p.global_position)
		check(DIRS.any(func(d): return seen.has(t + d)), "piece unreachable: " + p.title)
	for g in all_guards():
		for w in g.patrol:
			check(seen.has(Vector2i(w)), "patrol point unreachable: %s %s" % [g.name, w])


# Every leg of every patrol: the guard (radius 5) never touches a wall or a case.
func test_patrol_paths() -> void:
	await fresh()
	for g in all_guards():
		var n: int = g.patrol.size()
		for i in n:
			var a: Vector2 = g._point(i)
			var b: Vector2 = g._point((i + 1) % n)
			var steps := ceili(a.distance_to(b) / 2.0)
			for s in steps + 1:
				var p := a.lerp(b, float(s) / maxi(steps, 1))
				if blocked(p, 5):
					check(false, "%s goes through a wall/case between %s and %s (at %s)" % [g.name, g.patrol[i], g.patrol[(i + 1) % n], p])
					break


# Steps a guard by hand (fast and deterministic) until `done` is true,
# checking at every step that it isn't touching a wall or a case.
func sim(g: Node2D, done: Callable, max_steps := 20000) -> bool:
	for i in max_steps:
		g._physics_process(1.0 / 60.0)
		if g.visible and blocked(g.global_position, 5):
			check(false, "%s went through a wall/case at %s" % [g.name, g.global_position])
			return false
		if done.call():
			return true
	return false


func names(parent: String) -> Array:
	return main.get_node(parent).get_children().map(func(n): return n.name)


func test_guard_to_room() -> void:
	await fresh()
	for gname in names("Guards"):
		await fresh()
		guards_off()
		acc.global_position = Vector2(-1000, -1000)  # off the map, nobody sees them
		var g: Node2D = main.get_node("Guards/" + gname)
		await frames(1)
		g.go_to_room("visit")
		check(g.heading_to_room(), gname + " should head to the room")
		var arrived := sim(g, func(): return g.state == g.State.IN_ROOM)
		check(arrived, gname + " never got to the room")
		check(main.room_guard == g and not g.visible, gname + " should be inside the room")
		check(main.tile_of(g.global_position) == main.security_door, gname + " came in away from the door")

		# Hidden in the room: they don't see and don't count for the warning.
		acc.global_position = g.global_position + g.facing * 20
		g._physics_process(1.0 / 60.0)
		check(not main.over, gname + " can't see the partner from inside the room")
		acc.global_position = Vector2(-1000, -1000)

		main.guard_leaves()
		check(main.room_guard == null and g.visible)
		var back := sim(g, func(): return g.state == g.State.PATROL)
		check(back, gname + " didn't go back to patrolling")
		check(main.smart_guards or g.global_position == g._point(g._i), gname + " should pick up the patrol at a point on the route")
		check(sim(g, func(): return false, 600) == false and not main.over, gname + " patrolling after coming back")


func test_second_guard_moves_on() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var g1: Node2D = main.get_node("Guards/Guard1")
	var g2: Node2D = main.get_node("Guards/Guard2")
	await frames(1)
	g1.go_to_room("visit")
	sim(g1, func(): return g1.state == g1.State.IN_ROOM)
	g2.go_to_room("visit")
	var turned_back := sim(g2, func(): return g2.state == g2.State.TRAVEL and not g2.heading_to_room())
	check(turned_back, "second guard should move on")
	check(main.room_guard == g1 and g2.visible, "first one stays in the room, the second keeps going")
	check(sim(g2, func(): return g2.state == g2.State.PATROL), "second one should go back to patrolling")


# Waits `secs` of game time. Each physics tick is exactly 1/60 s (time_scale gave flaky results).
func game_secs(secs: float) -> void:
	await frames(ceili(secs * 60.0))


func answer(pick_best: bool) -> float:
	var rv: Control = main.room_view
	var line: Dictionary = rv._lines[rv._k]
	var best: Array = line.answers[0]
	for a in line.answers:
		if (a[1] < best[1]) == pick_best and a[1] != best[1]:
			best = a
	for b in rv.answers.get_children():
		if b.text == best[0]:
			b.pressed.emit()
			return best[1]
	check(false, "answer button not found: " + best[0])
	return 0.0


func test_dialogue_data() -> void:
	await fresh()
	var qs: Array = main.questions
	for reason in ["visit", "radio", "discovery", "small_talk"]:
		check(qs.any(func(q): return q.reason == reason), "dialogue.json has no questions for " + reason)
	for q in qs:
		check(q.answers.size() >= 2, "question with fewer than 2 answers: " + q.text)
		check(q.answers.all(func(a): return a[0] is String and (a[1] is float or a[1] is int)), "resposta mal formada: " + q.text)
		check(q.answers.any(func(a): return a[1] <= 0), "question with no convincing answer: " + q.text)
	# "Where's X?": the right answer is the camera X is on right now.
	var g2: Node2D = main.get_node("Guards/Guard2")
	var w: Dictionary = main.where_is(g2)
	var right := "On %s." % main.cam_label(main.room_of(g2.global_position))
	check(w.answers.filter(func(a): return a[0] == right and a[1] < 0).size() == 1, "where-is: right answer missing")
	check(w.answers.filter(func(a): return a[1] > 0).size() == 2, "where-is: should have 2 wrong ones")
	var g1: Node2D = main.get_node("Guards/Guard1")
	g1.reason = "visit"
	var conv: Array = main.conversation(g1)
	check(conv.size() == 2, "conversation should have 2 questions")
	check(qs.any(func(q): return q.reason == "visit" and q.text == conv[0].text), "first question should be about the reason for the visit")
	g1.reason = "discovery"
	g1.found_piece = "Ruby Scarab"
	check("Ruby Scarab" in main.conversation(g1)[0].text, "{piece} should be filled in")
	# Names like "The Golden Duck" must not turn into "the The".
	for p in main.get_node("Pieces").get_children():
		g1.found_piece = p.title
		for q in main.questions.filter(func(q): return q.reason == "discovery"):
			var txt: String = main._fill(q, g1).text
			check(not "the the" in txt.to_lower(), "text with 'the the': " + txt)
	g1.reason = ""
	check(main.conversation(g1).size() == 2, "unknown reason: uses visit questions, but still 2 of them")


func test_room_flow() -> void:
	await fresh()
	guards_off()
	var g: Node2D = main.get_node("Guards/Guard1")
	var door: Label = main.get_node("HUD/Door")
	g.reason = "visit"
	main.guard_at_door(g)
	await frames(1)
	check(main.room_phase == "knock" and door.text == "*knock knock*", "should knock")
	await press("turn_around")
	check(main.room_phase == "knock", "can't turn around during the knock")
	await game_secs(2.5)
	check(main.room_phase == "knock" and main.suspicion == 0.0, "the 3 s knock adds no suspicion")
	await game_secs(0.7)
	check(main.room_phase == "waiting" and "[Space]" in door.text, "after the knock the guard waits")
	# A few seconds of grace at the door, and only then does suspicion start to climb.
	await game_secs(main.DOOR_GRACE - 0.6)
	check(main.suspicion == 0.0, "for the first few seconds at the door the guard isn't suspicious yet")
	await game_secs(0.6)

	# Ignoring raises suspicion; guiding the partner at the same time raises it faster.
	var s0: float = main.suspicion
	await game_secs(1.0)
	var idle_rate: float = main.suspicion - s0
	check(idle_rate > main.IGNORE_RATE * 0.7 and idle_rate < main.IGNORE_RATE * 1.3, "ignorar: ~%s/s, deu %s" % [main.IGNORE_RATE, idle_rate])
	Input.action_press("move_up")
	s0 = main.suspicion
	await game_secs(1.0)
	Input.action_release("move_up")
	var talk_rate: float = main.suspicion - s0
	check(talk_rate > idle_rate + main.TALK_RATE * 0.7, "talking to nobody should add ~%s/s, got %s" % [main.TALK_RATE, talk_rate - idle_rate])

	# Turning around: blind, partner frozen, no map or warning, suspicion stops.
	await press("turn_around")
	check(main.room_phase == "talking" and main.room_view.visible, "Space should turn to the guard")
	# Pressing Space again (to turn) must not pick the selected answer.
	await frames(2)
	var k0: int = main.room_view._k
	var sp := InputEventKey.new()
	sp.keycode = KEY_SPACE
	sp.physical_keycode = KEY_SPACE
	sp.pressed = true
	Input.parse_input_event(sp)
	await frames(2)
	sp = sp.duplicate()
	sp.pressed = false
	Input.parse_input_event(sp)
	await frames(2)
	check(main.room_view.get_viewport().gui_get_focus_owner() != null, "test setup: the answer should be selected")
	check(main.room_view._k == k0, "Space mid-conversation picked an answer")
	var p0 := acc.global_position
	Input.action_press("move_right")
	await frames(10)
	Input.action_release("move_right")
	check(acc.global_position == p0, "while talking, the partner doesn't move")
	await press("cctv_map")
	check(not main.map.visible, "map doesn't open while talking")
	s0 = main.suspicion
	await game_secs(1.0)
	check(main.suspicion == s0, "while talking, suspicion doesn't rise from ignoring")

	# Convincing answers lower it, bad ones raise it.
	s0 = main.suspicion
	var d1 := answer(true)
	check(is_equal_approx(main.suspicion, clampf(s0 + d1, 0, 100)), "answer should change suspicion by %s" % d1)
	s0 = main.suspicion
	var d2 := answer(false)
	check(d2 > 0 and is_equal_approx(main.suspicion, s0 + d2), "bad answer should raise suspicion")
	check(main.room_view.answers.get_child_count() == 1, "only [Continue] at the end")
	main.room_view.answers.get_child(0).pressed.emit()
	await frames(2)
	check(not main.room_view.visible and main.room_phase == "" and main.room_guard == null, "end of conversation")
	check(g.visible and g.state == g.State.TRAVEL and not g.heading_to_room(), "guard leaves and goes back to patrolling")
	check(main.active_room == main.room_of(acc.global_position), "back to the partner's camera")
	check(main.get_node("HUD/Door").text == "")


# While talking, arrows + Enter pick the answer (Space doesn't, see test_room_flow).
func test_enter_answers() -> void:
	await fresh()
	guards_off()
	main.guard_at_door(main.get_node("Guards/Guard1"))
	main.room_phase = "waiting"
	main.turn_around()
	await frames(2)
	for down in [true, false]:
		var e := InputEventKey.new()
		e.keycode = KEY_ENTER
		e.physical_keycode = KEY_ENTER
		e.pressed = down
		Input.parse_input_event(e)
		await frames(2)
	check(main.room_view._k == 1, "Enter should pick the selected answer")
	# Hovering changes the selection, only one answer stays lit.
	var bs: Array = main.room_view.answers.get_children()
	bs[-1].mouse_entered.emit()
	await frames(1)
	check(bs[-1].has_focus() and not bs[0].has_focus(), "mouse should change the selected answer")


func test_endings() -> void:
	var msg := func(): return main.get_node("HUD/Msg").text
	await fresh()
	guards_off()
	main.caught()
	check("EMPTY POCKETS" in msg.call(), "no guard in the room: Empty Pockets")

	await fresh()
	guards_off()
	main.guard_at_door(main.get_node("Guards/Guard1"))
	main.caught()
	check("BUSTED" in msg.call(), "guard at the door: Busted")

	await fresh()
	guards_off()
	main.guard_at_door(main.get_node("Guards/Guard1"))
	main.room_phase = "waiting"
	main.turn_around()
	main.caught()
	check("BUSTED" in msg.call() and not main.room_view.visible, "a conversar: Busted, e mostra a captura")

	await fresh()
	guards_off()
	main.add_suspicion(150)
	check(main.over and "cover is blown" in msg.call() and main.suspicion == 100.0, "suspeita a 100%: Busted")


func test_visits() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var gs := main.get_node("Guards").get_children()
	main.send_visit()
	check(gs.filter(func(g): return g.heading_to_room()).size() == 1, "one visit = one guard on the way")
	main.send_visit()
	check(gs.filter(func(g): return g.heading_to_room()).size() == 1, "doesn't send another while one is on the way")
	var g: Node2D = gs.filter(func(g): return g.heading_to_room())[0]
	sim(g, func(): return g.state == g.State.IN_ROOM)
	main.send_visit()
	check(gs.filter(func(o): return o.heading_to_room()).size() == 0, "doesn't send another while the room is busy")
	# The timer fires on its own.
	await fresh()
	main._visit_t = 0.01
	await frames(3)
	check(main.get_node("Guards").get_children().any(func(o): return o.heading_to_room()), "timer should send a visit")


func click_world(p: Vector2) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = MOUSE_BUTTON_LEFT
	e.pressed = true
	e.position = main.get_canvas_transform() * p
	main._unhandled_input(e)


func test_radio() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var g1: Node2D = main.get_node("Guards/Guard1")
	var g2: Node2D = main.get_node("Guards/Guard2")
	var btn: Button = main.get_node("HUD/Radio")
	main.active_room = main.room_of(g1.global_position)
	await frames(2)  # the camera updates the screen transform

	click_world(g1.global_position + Vector2(30, 0))
	check(not btn.visible, "clicking empty space doesn't open the radio")
	click_world(g1.global_position + Vector2(3, 2))
	check(btn.visible and not btn.disabled and "Frank" in btn.text, "clicking a guard opens the radio button")
	click_world(g1.global_position + Vector2(40, 40))
	check(not btn.visible, "clicking elsewhere closes the button")
	click_world(g1.global_position)
	main._visit_t = 1.0
	btn.pressed.emit()
	check(g1.heading_to_room() and g1.reason == "radio", "the called guard goes to the room")
	check(main._visit_t >= main.VISIT_EVERY.x, "the call counts as the routine visit")
	check(not btn.visible, "button closes after calling")

	# One at a time.
	main.active_room = main.room_of(g2.global_position)
	await frames(2)
	click_world(g2.global_position)
	check(btn.visible and btn.disabled and btn.text == "Radio busy", "with a guard called, the radio is busy")
	btn.pressed.emit()
	check(not g2.heading_to_room(), "radio busy: the second one doesn't go")
	check(main.guard_at_screen(main.get_canvas_transform() * g1.global_position) == null, "you can only click guards on the active camera")
	main.active_room = main.room_of(g1.global_position)
	check(main.guard_at_screen(main.get_canvas_transform() * (g1.global_position + Vector2(0, -28))) == g1, "clicking the guard's head picks them too")
	check(main.guard_at_screen(main.get_canvas_transform() * (g1.global_position + Vector2(40, 0))) == null, "next to the guard isn't the guard")
	main.active_room = main.room_of(g2.global_position)

	# Arrives, asks over the radio, leaves -> radio free again.
	sim(g1, func(): return g1.state == g1.State.IN_ROOM)
	var conv: Array = main.conversation(g1)
	check(main.questions.any(func(q): return q.reason == "radio" and q.text == conv[0].text), "called on the radio: radio question")
	check(conv.size() == 1, "called on the radio: just one line")
	check(main.radio_busy(), "busy while they're in the room")
	main.guard_leaves()
	check(not main.radio_busy(), "once they leave, the radio is free")
	click_world(g2.global_position)
	check(btn.visible and not btn.disabled, "radio free: you can call another one")

	# With the map open or while talking, clicks don't call anyone.
	btn.hide()
	await press("cctv_map")
	click_world(g2.global_position)
	check(not btn.visible, "no radio with the map open")
	await press("cctv_map")
	main.guard_at_door(g1)
	main.room_phase = "waiting"
	main.turn_around()
	click_world(g2.global_position)
	check(not btn.visible, "no radio while talking")


# Puts the guard 40 px from the piece, facing it, on the inside of the block.
func face_piece(g: Node2D, p: Node2D) -> void:
	var c: Vector2 = (Vector2(main.room_of(p.global_position)) + Vector2(0.5, 0.5)) * Vector2(main.ROOM * main.TILE)
	var dir := p.global_position.direction_to(c)
	g.global_position = p.global_position + dir * 40
	g.facing = -dir


func test_discovery() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var t: Node2D = main.targets[0]
	var other: Node2D = main.targets[1]
	var g: Node2D = main.get_node("Guards/Guard1")
	var n_guards: int = main.get_node("Guards").get_child_count()

	face_piece(g, other)
	g._look()
	check(not other.discovered and main.discoveries == 0, "a full case isn't a discovery")

	main.steal(t)
	face_piece(g, t)
	g._look()
	check(t.discovered and main.discoveries == 1, "guard should notice the empty case")
	check(is_equal_approx(main.suspicion, main.DISCOVERY_SUSPICION), "descoberta sobe a suspeita")
	check(main.alert == 1.0, "descoberta sobe o alerta")
	check(g.heading_to_room() and g.reason == "discovery" and g.found_piece == t.title, "whoever finds it goes to the room to talk about it")
	check(t.title in main.conversation(g)[0].text, "the conversation mentions the piece")
	check(main.get_node("HUD/News").visible and t.title in main.get_node("HUD/News").text, "discovery warning on screen")
	check(main.get_node("Guards").get_child_count() == n_guards + 1, "reinforcements arrive")
	var r: Node2D = main.get_node("Guards").get_child(n_guards)
	check(r.visible and r.state == r.State.TRAVEL and main.tile_of(r.global_position) == main.entrance, "reinforcements come in through the main entrance")
	g._look()
	check(main.discoveries == 1, "the same piece isn't discovered twice")

	# Alert: faster and further.
	check(is_equal_approx(g.sight(), g.view_range * (1.0 + main.ALERT_SIGHT)), "alerta aumenta o alcance")
	var g3: Node2D = main.get_node("Guards/Guard3")
	var p0: Vector2 = g3.global_position
	g3._step(p0 + Vector2(10000, 0), 1.0)  # far target: walks exactly 1 s
	check(is_equal_approx(p0.distance_to(g3.global_position), g3.speed * (1.0 + main.ALERT_SPEED)), "alerta aumenta a velocidade")

	# Running out of reserves doesn't error.
	for k in 3:
		var pc: Node2D = main.targets[min(k + 1, main.targets.size() - 1)]
		pc.stolen = true
		pc.discovered = false
		main.discover(pc, main.get_node("Guards/Guard2"))
	check(main.get_node("Reserve").get_child_count() == 0, "reserva esgotada")
	check(main.alert == 4.0)


func test_discovery_needs_line_of_sight() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var clown: Node2D = main.get_node("Pieces/SadClown")  # block 02, against the bottom wall
	if not clown in main.targets:
		main.targets.append(clown)
		clown.target = true
	main.steal(clown)
	var g: Node2D = main.get_node("Guards/Guard1")
	g.global_position = main.tile_center(Vector2i(45, 18))  # block 05, on the other side of the wall
	g.facing = Vector2.UP
	check(g.global_position.distance_to(clown.global_position) < g.sight(), "test setup: the piece has to be in range")
	g._look()
	check(not clown.discovered, "the wall blocks the flashlight: no discovery")


func test_alert_decay() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	main.alert = 2.0
	main.discoveries = 1
	await game_secs(1.0)
	check(main.alert == 2.0, "alert doesn't drop before CALM_TIME")
	main._calm_t = main.CALM_TIME + 1.0
	await game_secs(1.0)
	check(main.alert < 2.0 and main.alert > 2.0 - main.ALERT_DECAY * 1.5, "once calm, it drops slowly")
	main.alert = main.ALERT_FLOOR + 0.01
	await game_secs(2.0)
	check(is_equal_approx(main.alert, main.ALERT_FLOOR), "never drops below the floor the discoveries left")


func test_reinforcements() -> void:
	await fresh()
	for rname in names("Reserve"):
		await fresh()
		guards_off()
		acc.global_position = Vector2(-1000, -1000)
		var r: Node2D = main.get_node("Reserve/" + rname)
		r.reparent(main.get_node("Guards"))
		r.process_mode = Node.PROCESS_MODE_DISABLED  # stepped by hand
		r.arrive_as_reinforcement()
		check(sim(r, func(): return r.state == r.State.PATROL), rname + " never got from the entrance to the patrol")
		check(sim(r, func(): return false, 900) == false and not main.over, rname + " a patrulhar")
		r.go_to_room("visit")
		check(sim(r, func(): return r.state == r.State.IN_ROOM), rname + " can't reach the security room")


# The museum keeps going during the conversation: a guard walking past the partner catches them -> Busted.
func test_world_runs_while_talking() -> void:
	await fresh()
	var frank: Node2D = main.get_node("Guards/Guard1")
	var dolores: Node2D = main.get_node("Guards/Guard2")
	acc.global_position = main.tile_center(Vector2i(75, 20))  # on Dolores's path (75,4)->(75,25)
	main.guard_at_door(frank)
	main.room_phase = "waiting"
	main.turn_around()
	var d0: Vector2 = dolores.global_position
	for i in 60 * 30:
		await physics_frame
		if main.over:
			break
	check(dolores.global_position != d0, "while talking, the other guards keep patrolling")
	check(main.over and "BUSTED" in main.get_node("HUD/Msg").text, "caught during the conversation should be Busted")
	check(not main.room_view.visible, "the catch closes the room view so you can see what happened")


func test_piece_is_solid() -> void:
	await fresh()
	guards_off()
	# The painting and the safe hang on the wall (piece_minigame.gd), so they have no case on the floor.
	var t: Node2D = main.targets.filter(func(p): return p.collision_layer != 0)[0]
	var side := beside(t)
	put_acc(side)
	var dir := side.direction_to(t.global_position)
	Input.action_press("move_right" if dir.x > 0.5 else "move_left" if dir.x < -0.5 else "move_down" if dir.y > 0 else "move_up")
	await frames(30)
	for a in ["move_right", "move_left", "move_down", "move_up"]:
		Input.action_release(a)
	var still_same_side: bool = (acc.global_position - t.global_position).dot(side - t.global_position) > 0
	check(still_same_side and acc.global_position.distance_to(t.global_position) >= 11.5, "partner walked through the case")
	check(main.piece_near(acc.global_position) == t, "right up against the case is still close enough to steal")


func test_exit() -> void:
	await fresh()
	guards_off()
	var msg: Label = main.get_node("HUD/Msg")
	put_acc(main.exit_pos())
	await frames(2)
	check(not main.over, "without the pieces the exit doesn't end the heist")
	check(msg.text == "Steal everything first", "should warn that pieces are missing")
	main.active_room = Vector2i(0, 0)
	await frames(2)
	check(msg.text == "", "exit warning can't get stuck on another camera")

	put_acc(main.exit_pos() + Vector2(-60, 0))
	for t in main.targets:
		main.steal(t)
	await frames(2)
	check(not main.over, "far from the exit, not won yet")
	# Walk to the exit with the keys, not by teleporting.
	Input.action_press("move_right")
	await frames(60)
	Input.action_release("move_right")
	check(main.over and "HEIST COMPLETE" in msg.text, "should win on reaching the exit")
	check(main.targets.all(func(t): return t.title in msg.text), "the win summary lists the pieces")

	# A key let go in another tab: when focus is lost, the game lets go too.
	Input.action_press("move_left")
	main.notification(Node.NOTIFICATION_APPLICATION_FOCUS_OUT)
	check(not Input.is_action_pressed("move_left"), "losing focus has to release the directions")

	# After winning, guards can't catch you anymore.
	var g: Node2D = main.get_node("Guards/Guard1")
	g.global_position = acc.global_position + Vector2(-30, 0)
	g.facing = Vector2.RIGHT
	g._look()
	check("HEIST COMPLETE" in msg.text, "a catch after winning can't count")


func test_warning() -> void:
	await fresh()
	guards_off()
	var g: Node2D = main.get_node("Guards/Guard1")
	var spot: Vector2 = Vector2(40.5, 15.5) * main.TILE  # block 02, by the bottom wall
	put_acc(spot)
	g.global_position = spot + Vector2(0, -60)
	await frames(2)
	check(not main.danger, "no warning while watching the partner")

	main.active_room = Vector2i(2, 1)
	await frames(2)
	check(main.danger, "guard nearby and partner on another camera: warning")
	check("CAM 02" in main.get_node("HUD/Warn").text, "warning should name the partner's camera")

	g.global_position = spot + Vector2(0, -(main.WARN_DIST + 10))
	await frames(2)
	check(not main.danger, "guard far away: no warning")

	# Block 05 is below 02 but has no door: close, but on the other side of the wall.
	g.global_position = Vector2(40.5, 18.5) * main.TILE
	check(main.room_of(g.global_position) == Vector2i(1, 1))
	await frames(2)
	check(not main.danger, "guard behind a wall with no door: no warning")

	# Block 01 has a door to 02: close and connected -> warning.
	put_acc(Vector2(31.5, 8.5) * main.TILE)
	main.active_room = Vector2i(2, 1)
	g.global_position = Vector2(27.5, 8.5) * main.TILE
	check(main.room_of(g.global_position) == Vector2i(0, 0))
	await frames(2)
	check(main.danger, "guard in the next block with a door: warning")
	put_acc(spot)

	g.global_position = spot + Vector2(0, -60)
	main.active_room = main.room_of(spot)
	await press("cctv_map")
	check(main.danger, "map open counts as not watching too")
	await press("cctv_map")
	await frames(2)
	check(not main.danger)

	main.caught()
	main.active_room = Vector2i(2, 1)  # force "not watching" after the end
	await frames(2)
	check(not main.danger and not main.get_node("HUD/Warn").visible, "no warning after the end")


func test_museum() -> void:
	await fresh()
	check(main.room_of(Vector2(500, 10)) == Vector2i(1, 0))
	check(not main.solid.has(Vector2i(30, 8)), "door (0,0)-(1,0) should be open")
	check(main.solid.has(Vector2i(30, 2)), "wall should exist")
	# The doors worked out from the tiles are the prototype's.
	var expected := [[Vector2i(0, 0), Vector2i(1, 0)], [Vector2i(1, 0), Vector2i(2, 0)], [Vector2i(0, 0), Vector2i(0, 1)],
			[Vector2i(2, 0), Vector2i(2, 1)], [Vector2i(0, 1), Vector2i(1, 1)], [Vector2i(1, 1), Vector2i(2, 1)]]
	check(main.doors.size() == expected.size() and expected.all(func(d): return d in main.doors), "portas deduzidas erradas: %s" % [main.doors])
	await test_level()


# Checks for any map.
func test_level() -> void:
	await fresh()
	var area := Rect2i(Vector2i.ZERO, main.grid * main.ROOM)
	for d in main.doors:
		check(d[0] in [d[1] + Vector2i.LEFT, d[1] + Vector2i.UP], "door %s: the first block has to be left of/above the second" % [d])
	# Tiles: every room painted, nothing outside the grid, no floor touching the void (closed museum).
	var walls: TileMapLayer = main.get_node("Walls")
	var holes := 0
	for r in main.rooms:
		for x in main.ROOM.x:
			for y in main.ROOM.y:
				if walls.get_cell_source_id(r * main.ROOM + Vector2i(x, y)) == -1:
					holes += 1
	check(holes == 0, "%d unpainted tiles inside rooms" % holes)
	check(walls.get_used_cells().all(func(t): return area.has_point(t)), "tiles painted outside the grid")
	var open_edge := []
	for t in walls.get_used_cells():
		if not main.solid.has(t):
			for d in DIRS:
				if walls.get_cell_source_id(t + d) == -1:
					open_edge.append(t)
	check(open_edge.is_empty(), "floor touching the void (the partner could walk out of the museum): %s" % [open_edge.slice(0, 5)])
	check(main.rooms.size() >= 2, "the map needs painted rooms")
	for t in [main.exit, main.security_door, main.entrance]:
		check(area.has_point(t) and not main.solid.has(t), "exit/entrance/room inside a wall or off the map: %s" % t)
	check(main.solid.has(main.security_door + Vector2i.DOWN), "the security room door has to be against a bottom wall")
	var seen_titles := {}
	for p in main.get_node("Pieces").get_children():
		check(not main.solid.has(tile(p.global_position)), "piece inside a wall: " + p.title)
		check(not seen_titles.has(p.title), "duplicate title: " + p.title)
		seen_titles[p.title] = true
	check(main.get_node("Pieces").get_child_count() >= main.objective_count, "not enough pieces for the objectives")
	# Room names fit their map cell and the HUD doesn't run over the suspicion bar.
	var font: Font = main.map.get_theme_default_font()
	var hud_room: float = main.get_node("HUD/SuspicionLabel").position.x
	for r in main.room_names:
		check(r in main.rooms, "name for a block that isn't a room: %s" % r)
		check(font.get_string_size(main.map.title(r), HORIZONTAL_ALIGNMENT_LEFT, -1, main.map.NAME_SIZE).x <= main.map.CELL.x - 6, "name doesn't fit on the map: " + main.map.title(r))
		main.active_room = r
		var cam: Label = main.get_node("HUD/Cam")
		check(cam.position.x + font.get_string_size(cam.text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x < hud_room - 4, "camera text runs over the suspicion bar: " + cam.text)
	await frames(30)
	check(not main.over, "shouldn't get caught at the start")


# Points along the patrol, facing the way the guard walks: [position, direction].
func patrol_samples(g: Node2D) -> Array:
	var out := []
	var n: int = g.patrol.size()
	for i in n:
		var a: Vector2 = g._point(i)
		var b: Vector2 = g._point((i + 1) % n)
		for s in ceili(a.distance_to(b) / 8.0):
			out.append([a.lerp(b, s * 8.0 / a.distance_to(b)), a.direction_to(b)])
	return out


# Every piece is seen by some patrol, otherwise stealing it would never be found out.
func test_pieces_seen() -> void:
	await fresh()
	guards_off()
	var space: PhysicsDirectSpaceState2D = main.get_world_2d().direct_space_state
	var samples := {}
	for g in main.get_node("Guards").get_children():
		samples[g] = patrol_samples(g)
	for p in main.get_node("Pieces").get_children():
		var seen := false
		for g in samples:
			for s in samples[g]:
				g.global_position = s[0]
				g.facing = s[1]
				if g.sees(p.global_position, space):
					seen = true
					break
			if seen:
				break
		check(seen, "%s: no patrol sees piece %s at %s" % [level.get_file(), p.title, tile(p.global_position)])


# Every block has at least 2 guards patrolling, so one going to the security room never leaves an area empty.
func test_start_safe() -> void:
	await fresh()
	guards_off()
	main._visit_t = INF
	var gs := main.get_node("Guards").get_children()
	for i in 120 * 60:
		for g in gs:
			g._physics_process(1.0 / 60.0)
		if main.over:
			break
	check(not main.over, "partner gets caught standing still at the start: " + main.get_node("HUD/Msg").text)


func test_map() -> void:
	await fresh()
	await frames(60)  # guards start with a 1 s pause at their first point
	var g1: Node2D = main.get_node("Guards/Guard1")
	Input.action_press("move_right")
	var x0 := acc.global_position.x
	await frames(10)
	check(acc.global_position.x > x0, "partner should move")

	await press("cctv_map")
	check(main.map.visible, "Tab should open the map")
	x0 = acc.global_position.x
	var gp := g1.global_position
	await frames(30)
	check(acc.global_position.x == x0, "partner doesn't move with the map open")
	check(g1.global_position != gp, "guards keep going with the map open")
	check(main.map.cell(Vector2i(0, 0)).has_point(main.map.to_map(acc.global_position)), "partner's dot in the right block")
	await press("cctv_map")
	check(not main.map.visible, "Tab should close the map")

	await press("cctv_map")
	click_cam(Vector2i(2, 1))
	check(main.active_room == Vector2i(2, 1), "click should switch to camera 06")
	check(not main.map.visible, "click should close the map")

	# Holding a direction on another camera jumps the picture to theirs and they move.
	x0 = acc.global_position.x
	await frames(10)
	check(main.active_room == main.room_of(acc.global_position), "WASD on another camera should jump back to theirs")
	check(acc.global_position.x > x0, "back on their camera, they move again")
	Input.action_release("move_right")


func test_objectives() -> void:
	await fresh()
	var pieces := main.get_node("Pieces").get_children()
	check(main.targets.size() == mini(main.objective_count, pieces.size()), "wrong number of objectives")
	var seen := {}
	for t in main.targets:
		check(t.target and not t.stolen)
		check(not seen.has(t), "objetivo repetido")
		seen[t] = true
		check(("[ ] " + t.title) in main.get_node("HUD/Objectives").text, "list is missing " + t.title)
	check(pieces.filter(func(p): return not p.target).size() == pieces.size() - main.targets.size())
	var list: Label = main.get_node("HUD/Objectives")
	check(not list.visible, "the list starts closed")
	await press("objectives")
	check(list.visible, "L should show the list")
	await press("objectives")
	check(not list.visible, "L should hide the list")


func test_steal() -> void:
	await fresh()
	guards_off()
	var t: Node2D = main.targets[0]
	put_acc(beside(t))
	await tap("interact")
	check(acc.stealing == t, "E near a target should start the theft")

	# Frozen while stealing, and the theft carries on even on another camera.
	Input.action_press("move_right")
	var p0 := acc.global_position
	await frames(20)
	check(acc.global_position == p0, "frozen while stealing")
	main.active_room = Vector2i(2, 1) if main.room_of(p0) != Vector2i(2, 1) else Vector2i(0, 0)
	await frames(90)  # ~1.83 s total at 60 Hz
	check(t.stolen, "theft should finish even on another camera")
	check(acc.stealing == null)
	check(("[x] " + t.title) in main.get_node("HUD/Objectives").text, "objective should get ticked off")
	check(not main.over, "stealing doesn't set off an alarm")
	Input.action_release("move_right")

	# Doesn't finish too early: 1.75 s minimum.
	var t2: Node2D = main.targets[1]
	put_acc(beside(t2))
	await tap("interact")
	await frames(90)  # ~1.5 s
	check(not t2.stolen, "theft can't finish before 1.75 s")
	await frames(30)
	check(t2.stolen)

	# E on a target already stolen, a piece that isn't a target, or from far away: nothing.
	put_acc(beside(t))
	await tap("interact")
	check(acc.stealing == null, "a stolen target can't be stolen again")
	var other: Node2D = main.get_node("Pieces").get_children().filter(func(p): return not p.target)[0]
	put_acc(beside(other))
	await tap("interact")
	check(acc.stealing == null and not other.stolen, "a piece off the list can't be stolen")
	check(main.piece_near(main.targets[2].global_position + Vector2(main.STEAL_REACH + 1, 0)) == null)

	# E with the map open: nothing.
	put_acc(beside(main.targets[2]))
	await press("cctv_map")
	await tap("interact")
	check(acc.stealing == null, "no stealing with the map open")
	await press("cctv_map")

	check(not main.all_stolen())
	await tap("interact")
	await frames(110)
	check(main.all_stolen(), "all objectives stolen")


func test_caught_while_stealing() -> void:
	await fresh()
	guards_off()
	var t: Node2D = main.targets[0]
	put_acc(beside(t))
	await tap("interact")
	await frames(10)
	var g: Node2D = main.get_node("Guards/Guard1")
	var room_center := (Vector2(main.room_of(acc.global_position)) + Vector2(0.5, 0.5)) * Vector2(main.ROOM * main.TILE)
	var dir := acc.global_position.direction_to(room_center)
	g.global_position = acc.global_position + dir * 40
	g.facing = -dir
	g._look()
	check(main.over, "guard should catch them mid-theft")
	await frames(120)
	check(not t.stolen, "theft interrupted by the catch")


func test_detection() -> void:
	await fresh()
	var g1: Node2D = main.get_node("Guards/Guard1")
	put_acc(g1.global_position - g1.facing * 40)
	await frames(2)
	check(not main.over, "guard shouldn't see behind them")
	await press("cctv_map")
	acc.global_position = g1.global_position + g1.facing * 40
	await frames(2)
	check(main.over, "guard should see the partner in front")
	check(main.active_room == main.room_of(acc.global_position), "camera jumps to the catch")
	check(not main.map.visible, "catch closes the map")
	await press("cctv_map")
	check(not main.map.visible, "map doesn't open after getting caught")


# Guard AI (guard_brain.gd). These tests are about the museum, where it's switched on.
func sim_shift(seconds: float, each_tick := Callable()) -> void:
	var dt := 1.0 / 20.0
	for i in int(seconds / dt):
		main._physics_process(dt)
		for g in main.get_node("Guards").get_children():
			g._physics_process(dt)
		if each_tick.is_valid() and each_tick.call():
			return
		if main.room_phase == "waiting":
			main.guard_leaves()


func test_brain_map() -> void:
	await fresh()
	var b: RefCounted = main.brain
	check(b != null, "the museum should have the AI on")
	var covered := {}
	for v in b.vantages:
		check(b.kind[v] != b.PIECE and not main.astar.is_point_solid(b.tiles[v]), "vantage point %s isn't walkable" % b.tiles[v])
		for j in b.view(v):
			covered[j] = true
	for i in b.tiles.size():
		check(covered.has(i), "no vantage point sees tile %s" % b.tiles[i])
	# Few spots: if this grows, guards go back to stopping everywhere.
	check(b.vantages.size() < b.tiles.size() / 15, "demasiadas vigias: %d" % b.vantages.size())
	for p in main.get_node("Pieces").get_children():
		check(b.kind[b.tile_index(p.global_position)] == b.PIECE, "%s should count as a piece" % p.title)


# The guards' memory has to match what the flashlight really sees.
func test_brain_line_of_sight() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var b: RefCounted = main.brain
	var g: Node2D = main.get_node("Guards").get_child(0)
	var space: PhysicsDirectSpaceState2D = main.get_world_2d().direct_space_state
	var total := 0
	var wrong := 0
	for v in b.vantages:
		g.global_position = b.center[v]
		var a: Vector2i = b.tiles[v]
		var visible_from := {}
		for j in b.view(v):
			visible_from[j] = true
		for dx in range(-5, 6):
			for dy in range(-5, 6):
				var j: int = b.index.get(a + Vector2i(dx, dy), -1)
				if j < 0 or j == v or dx * dx + dy * dy >= 36:
					continue
				total += 1
				if (g._ray(space, b.center[j]) == b.center[j]) != visible_from.has(j):
					wrong += 1
	check(total > 5000, "amostra pequena demais: %d" % total)
	check(float(wrong) / total < 0.02, "memory and flashlight disagree on %d of %d" % [wrong, total])


func test_brain_covers_everything() -> void:
	await fresh()
	acc.global_position = Vector2(-1000, -1000)
	main._visit_t = INF
	var b: RefCounted = main.brain
	var guards: Array = main.get_node("Guards").get_children()
	var at: Dictionary = {}
	await sim_shift(900.0, func():
		for g in guards:
			at[main.tile_of(g.global_position)] = true
		return false)
	for t in at:
		check(not main.solid.has(t), "a guard stepped on wall %s" % t)
	var never := 0
	for i in b.tiles.size():
		if b.seen_at[i] < 0.0:
			never += 1
	check(never == 0, "%d tiles not looked at once in 15 minutes" % never)
	# Specialised roles leave corners to the others, but nobody gets forgotten.
	var late := 0
	for i in b.tiles.size():
		if b.staleness(i) > 2.5:
			late += 1
	check(late < b.tiles.size() / 50, "%d tiles way overdue" % late)


func test_brain_finds_stolen_piece() -> void:
	await fresh()
	acc.global_position = Vector2(-1000, -1000)
	main._visit_t = INF
	var p: Node2D = main.targets[0]
	p.stolen = true
	await sim_shift(main.brain.revisit[main.brain.tile_index(p.global_position)] * 3.0, func(): return p.discovered)
	check(p.discovered, "nobody noticed %s was gone" % p.title)
	check(main.alert > 0.0, "the discovery should raise the alert")


func test_brain_room_visits() -> void:
	await fresh()
	acc.global_position = Vector2(-1000, -1000)
	main._visit_t = INF
	await sim_shift(10.0)
	# Everyone halfway through a trip, nobody idle: someone still has to go.
	for o in main.get_node("Guards").get_children():
		o.goal = 0
		o._travel(main.path_to(o.global_position, main.brain.tiles[0]))
	main.send_visit()
	var gs: Array = main.get_node("Guards").get_children().filter(func(g): return g.heading_to_room())
	check(gs.size() == 1, "a guard midway through a round should still be able to go to the room")
	if gs.is_empty():
		return
	var g: Node2D = gs[0]
	check(g.goal == -1, "whoever goes to the room drops their vantage point")
	await sim_shift(120.0, func(): return g.state == g.State.IN_ROOM)
	check(g.state == g.State.IN_ROOM, "%s never got to the room" % g.guard_name)
	main.guard_leaves()
	await sim_shift(5.0)
	check(g.state != g.State.IN_ROOM and g.goal >= 0, "%s should pick the round back up after leaving the room" % g.guard_name)


# The partner standing still at the start needs time for the player to work out what's going on.
func test_brain_start_grace() -> void:
	for run in 5:
		await fresh()
		main._visit_t = INF
		await sim_shift(90.0, func(): return main.over)
		check(not main.over, "partner caught standing still in the first 90 s")


func test_brain_drops_pointless_trip() -> void:
	await fresh()
	acc.global_position = Vector2(-1000, -1000)
	var b: RefCounted = main.brain
	var g: Node2D = main.get_node("Guards").get_child(0)
	await sim_shift(5.0, func(): return g.goal >= 0 and g._route.size() > 3)
	check(g.goal >= 0 and g._route.size() > 3, "%s should be on the way to a vantage point" % g.guard_name)
	var goal: int = g.goal
	for j in b.view(goal):
		b.seen_at[j] = b.now
	await sim_shift(1.0)
	check(g.goal != goal or g._route.is_empty(), "%s kept going to a vantage point that was already seen" % g.guard_name)


# One guard searching per room is enough, the other is more useful elsewhere.
func test_one_searcher_per_room() -> void:
	await fresh()
	acc.global_position = Vector2(-1000, -1000)
	main._visit_t = INF
	var b: RefCounted = main.brain
	var guards: Array = main.get_node("Guards").get_children()
	var by_role := func(r): return guards.filter(func(g): return g.role == r)[0]
	var vault := Vector2i(2, 0)
	var in_vault: Array = Array(b.vantages).filter(func(v): return main.room_of(b.center[v]) == vault)
	var a: Node2D = by_role.call("balanced")
	var other: Node2D = by_role.call("inspector")
	var runner: Node2D = by_role.call("runner")
	var doorman: Node2D = by_role.call("doorman")
	# The room is very overdue: without the rule, that's where they'd go.
	for i in b.tiles.size():
		b.seen_at[i] = b.now - 1000.0 if main.room_of(b.center[i]) == vault else b.now
	for g in guards:
		g.goal = -1
	check(main.room_of(b.center[b.pick(other)]) == vault, "with no owner, the overdue room should get picked")
	a.goal = in_vault[0]
	check(b.claimed(vault, other), "with a guard on the way, the room has an owner")
	check(not b.claimed(vault, a), "doesn't block itself")
	var chosen: int = b.pick(other)
	check(chosen < 0 or main.room_of(b.center[chosen]) != vault, "second guard should search somewhere else")
	check(not b.claimed(vault, doorman), "the doorman isn't kept off the posts")
	# Whoever was already on the way gives up as soon as the room has an owner.
	runner.goal = b.hubs[vault]
	check(b.pointless(runner), "the runner should change target")
	a.goal = -1
	check(not b.claimed(vault, other), "with nobody on the way, the room is free")
	check(not b.pointless(runner), "with the room free, the runner can carry on")
	# A whole shift: never two searching the same room, and nobody stays there forever.
	await fresh()
	acc.global_position = Vector2(-1000, -1000)
	main._visit_t = INF
	b = main.brain
	guards = main.get_node("Guards").get_children()
	var stuck := {}
	var worst := [0.0]
	await sim_shift(600.0, func():
		var holders := {}
		for g in guards:
			if g.goal >= 0 and g.role in ["balanced", "inspector"]:
				var r: Vector2i = main.room_of(b.center[g.goal])
				check(not holders.has(r), "two guards searching %s" % main.room_names[r])
				holders[r] = true
				# The dead-end room is where a stuck guard would block the most.
				if main.doors.filter(func(d): return r in d).size() == 1:
					stuck[g] = stuck.get(g, 0.0) + 0.05
					worst[0] = maxf(worst[0], stuck[g])
					continue
			stuck[g] = 0.0
		return false)
	check(worst[0] < 240.0, "a guard was stuck %d s in a dead-end room" % worst[0])


# An overdue room calls the nearest guard, not all of them.
func test_territory() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var b: RefCounted = main.brain
	var guards: Array = main.get_node("Guards").get_children()
	var balanced: Array = guards.filter(func(g): return g.role == "balanced")
	var a: Node2D = balanced[0]
	var c: Node2D = balanced[1]
	var put := func(g: Node2D, r: Vector2i):
		g.global_position = b.center[b.hubs[r]]
		g.goal = -1
	var dock := Vector2i(5, 2)
	var modern := Vector2i(4, 2)
	var grand := Vector2i(3, 2)
	var storage := Vector2i(0, 1)
	var egypt := Vector2i(1, 1)
	check(b.hops[dock][modern] == 1 and b.hops[dock][grand] == 2 and b.hops[storage][dock] > 2, "wrong door count")
	# The others are far away in a corner, only these two count.
	for g in guards:
		if g != a and g != c:
			g.state = g.State.IN_ROOM
	put.call(a, storage)
	put.call(c, dock)
	var mine: Dictionary = b.territory(a)
	check(mine.has(storage) and mine.has(egypt), "the nearby rooms are theirs")
	check(not mine.has(dock) and not mine.has(modern), "the Loading Dock is closer to the other one")
	check(b.territory(c).has(dock) and not b.territory(c).has(storage), "and the other one has their side")
	# Counts where the other one is already going, not where they are now.
	c.goal = b.hubs[egypt]
	check(not b.territory(a).has(modern) or b.hops[storage][modern] <= b.hops[egypt][modern], "measures from the other one's target")
	check(not b.territory(a).has(egypt) or b.hops[storage][egypt] <= 0, "the other one's target stops being territory")
	c.goal = -1
	# Whoever is inside the security room has no territory.
	c.state = c.State.IN_ROOM
	check(b.territory(a).has(dock), "with the other one in the security room, the whole territory is theirs")
	c.state = c.State.PATROL
	# The most overdue room in the museum goes to whoever is near it.
	b.now = 5000.0
	for i in b.tiles.size():
		b.seen_at[i] = b.now - (2000.0 if main.room_of(b.center[i]) == dock else 200.0)
	var chosen: int = b.pick(a)
	check(chosen >= 0 and mine.has(main.room_of(b.center[chosen])), "the far guard should stay on their side, went to %s" % main.room_names.get(main.room_of(b.center[chosen]), "?"))
	chosen = b.pick(c)
	check(chosen >= 0 and main.room_of(b.center[chosen]) == dock, "the near guard is the one who goes to the overdue room")
	# No work in their territory, so they help where there is some.
	for i in b.tiles.size():
		b.seen_at[i] = b.now - (2000.0 if main.room_of(b.center[i]) == dock else 0.0)
	chosen = b.pick(a)
	check(chosen >= 0 and main.room_of(b.center[chosen]) == dock, "with no work in their territory they should go help")


# Roles with a fixed place to go, and the runner, who uses rooms instead of spots.
func test_territory_by_role() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var b: RefCounted = main.brain
	var guards: Array = main.get_node("Guards").get_children()
	var by_role := func(r): return guards.filter(func(g): return g.role == r)[0]
	var other: Node2D = by_role.call("balanced")
	var put := func(g: Node2D, r: Vector2i):
		g.global_position = b.center[b.hubs[r]]
		g.goal = -1
		g.state = g.State.PATROL
	for g in guards:
		g.state = g.State.IN_ROOM
		g.goal = -1
	b.now = 5000.0
	# The doorman goes to their post even with another guard closer to it.
	var doorman: Node2D = by_role.call("doorman")
	var post_room: Vector2i = b.post_rooms[1]
	put.call(doorman, b.post_rooms[0])
	put.call(other, post_room)
	doorman.post = 1
	doorman.post_since = b.now
	for i in b.tiles.size():
		b.seen_at[i] = 0.0
	check(not b.territory(doorman).has(post_room), "the post has to be on the other one's side for the test to mean anything")
	var chosen: int = b.pick(doorman)
	check(chosen >= 0 and main.room_of(b.center[chosen]) == post_room, "the doorman should go to the post")
	doorman.state = doorman.State.IN_ROOM
	# The inspector goes to the listed pieces even if they're on another guard's side.
	var inspector: Node2D = by_role.call("inspector")
	var piece_room: Vector2i = main.room_of(main.targets[0].global_position)
	var far_room: Vector2i = main.rooms[0]
	for r in main.rooms:
		if b.hops[piece_room][r] > b.hops[piece_room][far_room]:
			far_room = r
	put.call(inspector, far_room)
	put.call(other, piece_room)
	for i in b.tiles.size():
		# They have work on their own side too, and still have to prefer the piece.
		b.seen_at[i] = b.now - (1000.0 if b.valuable.has(i) and main.room_of(b.center[i]) == piece_room else 300.0)
	check(not b.territory(inspector).has(piece_room), "the piece has to be on the other one's side for the test to mean anything")
	chosen = b.pick(inspector)
	check(chosen >= 0 and main.room_of(b.center[chosen]) == piece_room, "the inspector should go to the listed piece")
	inspector.state = inspector.State.IN_ROOM
	# The runner respects territory: the most overdue room on the other side doesn't call them.
	var runner: Node2D = by_role.call("runner")
	var storage := Vector2i(0, 1)
	var dock := Vector2i(5, 2)
	put.call(runner, storage)
	put.call(other, dock)
	for i in b.tiles.size():
		b.seen_at[i] = b.now - (4000.0 if main.room_of(b.center[i]) == dock else 100.0)
	chosen = b.pick(runner)
	check(chosen >= 0 and b.territory(runner).has(main.room_of(b.center[chosen])), "the runner should stay on their side")
	# Cornered in their own room, they still have to leave.
	put.call(other, Vector2i(1, 1))
	check(b.territory(runner).keys() == [storage], "the runner has to be left with just their room for the test to mean anything")
	chosen = b.pick(runner)
	check(chosen >= 0 and main.room_of(b.center[chosen]) != storage, "with no territory to go to, the runner can't just stand there")


# What the player feels: the museum never has one corner packed with guards and the rest empty.
func test_guards_stay_apart() -> void:
	await fresh()
	acc.global_position = Vector2(-1000, -1000)
	main._visit_t = INF
	var stats: RefCounted = preload("res://dev/patrol_stats.gd").new(main.brain)
	var guards: Array = main.get_node("Guards").get_children()
	await sim_shift(900.0, func():
		stats.sample_guards(guards, 0.05)
		return false)
	check(stats.same_room(3) < 0.05, "3+ guards in one room %d%% of the time" % (stats.same_room(3) * 100))
	check(stats.crowded(5) < 0.14, "5+ guards bunched up %d%% of the time" % (stats.crowded(5) * 100))
	check(stats.shared_search == 0.0, "two searching the same room for %.1f s" % stats.shared_search)


func test_roles_behave_differently() -> void:
	await fresh()
	acc.global_position = Vector2(-1000, -1000)
	main._visit_t = INF
	var stats: RefCounted = preload("res://dev/patrol_stats.gd").new(main.brain)
	var guards: Array = main.get_node("Guards").get_children()
	await sim_shift(600.0, func():
		stats.sample_guards(guards, 0.05)
		return false)
	var avg := func(role: String, data: Dictionary) -> float:
		var some: Array = guards.filter(func(g): return g.role == role)
		check(not some.is_empty(), "the museum should have a guard with role " + role)
		var total := 0.0
		for g in some:
			total += float(data.get(g, 0))
		return total / maxi(some.size(), 1)
	var rooms_runner: float = avg.call("runner", stats.rooms_entered)
	var rooms_balanced: float = avg.call("balanced", stats.rooms_entered)
	check(rooms_runner > rooms_balanced * 1.5, "runner %d rooms vs %d" % [rooms_runner, rooms_balanced])
	var value_inspector: float = avg.call("inspector", stats.at_value)
	var value_balanced: float = avg.call("balanced", stats.at_value)
	check(value_inspector > value_balanced * 2.0, "inspector %d s near listed pieces vs %d" % [value_inspector, value_balanced])
	var post_doorman: float = avg.call("doorman", stats.at_post)
	check(post_doorman > 600.0 * 0.5, "doorman only %d s at posts out of 600" % post_doorman)
	var doorman: Node2D = guards.filter(func(g): return g.role == "doorman")[0]
	check(doorman.goal < 0 or main.room_of(main.brain.center[doorman.goal]) in main.brain.post_rooms, "the doorman should only go to posts")
	check(doorman.post_since > 0.0, "the doorman should switch posts")
	check(doorman.speed < guards.filter(func(g): return g.role == "runner")[0].speed, "the runner is the fastest")
	# Pieces in view of both: the special tiles really exist.
	check(main.brain.valuable.size() > 10 and main.brain.posts.size() > 10, "tiles especiais vazios")
	for p in main.targets:
		check(main.brain.valuable.has(main.brain.tile_index(p.global_position)), "%s should count as a listed piece" % p.title)


# Rules you only see with everything overdue: each role reacts to the same situation its own way.
func test_role_rules() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var b: RefCounted = main.brain
	var guards: Array = main.get_node("Guards").get_children()
	var by_role := func(r): return guards.filter(func(g): return g.role == r)[0]
	var runner: Node2D = by_role.call("runner")
	var balanced: Node2D = by_role.call("balanced")
	var doorman: Node2D = by_role.call("doorman")
	for g in guards:
		g.goal = -1
	b.now = 5000.0
	# The runner doesn't stop to sweep; the others do.
	check(b.stale_dir(runner) == Vector2.ZERO, "the runner shouldn't sweep")
	check(b.stale_dir(balanced) != Vector2.ZERO, "the balanced one should sweep")
	# The runner's target doesn't count as seen, they walk by without looking around.
	for i in b.tiles.size():
		b.seen_at[i] = b.now
	var v: int = b.vantages[0]
	for j in b.view(v):
		b.seen_at[j] = 0.0
	runner.goal = v
	var chosen: int = b.pick(balanced)
	check(chosen >= 0 and b.view(chosen).has(b.view(v)[0]), "the runner's target shouldn't take work away from the others")
	runner.goal = -1
	# The doorman stays at the current post even with the other one overdue.
	check(b.post_rooms.size() >= 2, "the museum should have at least 2 posts")
	doorman.post = 0
	doorman.post_since = b.now
	for i in b.tiles.size():
		b.seen_at[i] = 0.0
	chosen = b.pick(doorman)
	check(chosen >= 0 and main.room_of(b.center[chosen]) == b.post_rooms[0], "the doorman should stay at the current post")
	# Once the time's up, they switch.
	doorman.post_since = b.now - b.tune.post_time - 1.0
	chosen = b.pick(doorman)
	check(doorman.post == 1 and doorman.post_since == b.now, "the doorman should switch posts")
	check(chosen >= 0 and main.room_of(b.center[chosen]) == b.post_rooms[1], "the doorman should go to the next post")


func test_doorman_visits_the_room() -> void:
	await fresh()
	guards_off()
	acc.global_position = Vector2(-1000, -1000)
	var guards: Array = main.get_node("Guards").get_children()
	var doorman: Node2D = guards.filter(func(g): return g.role == "doorman")[0]
	var count := 0
	for i in 200:
		for g in guards:
			g.reason = ""
			g.state = g.State.PATROL
		main.send_visit()
		if doorman.heading_to_room():
			count += 1
	# 70%, plus their share when the pick falls on anyone.
	check(count > 120, "the doorman only went to the room %d times out of 200" % count)
	check(count < 200, "the others have to visit the room too")


func test_role_dialogue() -> void:
	await fresh()
	var g: Node2D = main.get_node("Guards").get_child(0)
	var with_role: Array = main.questions.filter(func(q): return q.has("role"))
	for role in ["runner", "inspector", "doorman"]:
		check(with_role.any(func(q): return q.role == role), "missing a line for " + role)
	for role in main.brain.ROLE_NAMES:
		g.role = role
		for q in main._lines("small_talk", g):
			check(q.get("role", role) == role, "%s said a line that isn't theirs: %s" % [role, q.text])
		check(not main._lines("visit", g).is_empty(), "%s has no visit lines" % role)
	g.role = "runner"
	check(main._lines("small_talk", g).any(func(q): return q.get("role", "") == "runner"), "the runner should get to say their own")
	check(main._lines("small_talk", g).any(func(q): return not q.has("role")), "the general lines are still there")


# Thief bots (dev/thief_bot.gd) and what the guards learned from them.
func a_guard_in_the_open(g: Node2D) -> Vector2:
	var b: RefCounted = main.brain
	var reach := floori(g.sight() / main.TILE)
	while reach * main.TILE >= g.sight():
		reach -= 1
	for t: Vector2i in b.tiles:
		var far: Vector2i = t + Vector2i.RIGHT * reach
		if b.index.has(far) and b._clear(t, far) and not main.astar.is_point_solid(far):
			g.global_position = main.tile_center(t)
			g.facing = Vector2.RIGHT
			return main.tile_center(far)
	check(false, "there's no open line that long")
	return Vector2.ZERO


func test_bot_sees_only_active_camera() -> void:
	await fresh()
	guards_off()
	var g: Node2D = main.get_node("Guards").get_child(0)
	var there: Vector2i = main.room_of(g.global_position)
	var elsewhere: Vector2i = main.rooms.filter(func(r): return r != there)[0]
	var bot: RefCounted = ThiefBot.new(main, "mestre")
	main.active_room = elsewhere
	bot._look(0.05)
	check(not bot.known.has(g), "the bot shouldn't see a guard off the active camera")
	main.active_room = there
	bot._look(0.05)
	check(bot.known.has(g), "the bot should see the guard on the active camera")
	main.active_room = elsewhere
	var cheat: RefCounted = ThiefBot.new(main, "oraculo")
	cheat._look(0.05)
	check(cheat.known.has(g), "the oracle sees everyone")


func test_bot_danger_follows_alert() -> void:
	await fresh()
	guards_off()
	var g: Node2D = main.get_node("Guards").get_child(0)
	main.alert = 3.0
	var far: Vector2 = a_guard_in_the_open(g)
	check(g.global_position.distance_to(far) > g.view_range, "the test needs a tile past the no-alert range")
	var bot: RefCounted = ThiefBot.new(main, "mestre")
	main.active_room = main.room_of(g.global_position)
	bot._look(0.05)
	check(bot._danger_tiles().has(main.tile_of(far)), "on alert the flashlight reaches further and the bot has to allow for it")


func test_bot_leaves_the_beam() -> void:
	await fresh()
	guards_off()
	var g: Node2D = main.get_node("Guards").get_child(0)
	var far: Vector2 = a_guard_in_the_open(g)
	acc.global_position = g.global_position.lerp(far, 0.5)
	var start: Vector2 = acc.global_position
	var bot: RefCounted = ThiefBot.new(main, "oraculo")
	bot._look(0.05)
	check(bot._danger_tiles().has(main.tile_of(start)), "the test needs the bot inside the beam")
	for i in 120:
		bot.tick(0.05)
	check(acc.global_position != start, "the bot should get out of the beam")
	check(not bot._danger_tiles().has(main.tile_of(acc.global_position)), "the bot should end up outside the beam")


func test_bots_win_empty_museum() -> void:
	for bot_level: String in ThiefBot.LEVELS:
		await fresh()
		guards_off()
		for g: Node2D in main.get_node("Guards").get_children():
			g.hide()
		var bot: RefCounted = ThiefBot.new(main, bot_level)
		var t := 0.0
		while not main.over and t < 400.0:
			bot.tick(0.05)
			main._physics_process(0.05)
			main._process(0.05)
			t += 0.05
		var state := "%s acc=%s route=%d goal=%s blocked=%s phase=%s found=%d stolen=%d rooms=%d" % [bot.doing, main.tile_of(acc.global_position), bot._route.size(), bot._goal, bot._blocked, main.room_phase, bot._found.size(), bot._stolen_count(), bot._rooms_left.size()]
		check("HEIST" in main.get_node("HUD/Msg").text, "%s should win in a museum with no guards: %s" % [bot_level, state])


func test_routes_link_the_stops() -> void:
	await fresh()
	guards_off()
	var b: RefCounted = main.brain
	check(b.routes.has(b.index[main.entrance]) and b.routes.has(b.index[main.exit]), "entrance and exit are part of the paths")
	for point: Vector2 in main.astar.get_point_path(main.entrance, main.exit):
		check(b.routes.has(b.tile_index(point)), "a tile is missing from the path between entrance and exit")
	check(b.routes.size() < b.tiles.size() / 3, "the paths should be a few tiles, not the whole museum")


func test_alarm_after_discovery() -> void:
	await fresh()
	guards_off()
	var b: RefCounted = main.brain
	var doorman: Node2D = main.get_node("Guards").get_children().filter(func(g): return g.role == "doorman")[0]
	b.now = 1000.0
	for i in b.tiles.size():
		b.seen_at[i] = b.now
	var way_out: int = b.post_rooms.find(main.room_of(main.tile_center(main.exit)))
	doorman.post = (way_out + 1) % b.post_rooms.size()
	var target: int = b.valuable.keys()[0]
	var route: int = b.routes.keys()[0]
	b.tune.alarm = 0.0
	b.on_discovery()
	check(b.staleness(target) == 0.0, "with the alarm at zero nothing changes")
	check(doorman.post != way_out, "with the alarm at zero the doorman stays put")
	b.tune.alarm = 1.0
	b.on_discovery()
	check(b.staleness(target) >= 1.0, "the other pieces should become urgent")
	check(b.staleness(route) >= 1.0, "the paths to the exit should become urgent")
	check(doorman.post == way_out, "the doorman should go to the exit")
	check(doorman.post_since == b.now, "the doorman should stay at the exit the whole shift")
	# And it's the game that tells the brain when a guard notices a piece is gone.
	for i in b.tiles.size():
		b.seen_at[i] = b.now
	var p: Node2D = main.targets[0]
	main.steal(p)
	main.discover(p, doorman)
	check(b.staleness(target) >= 1.0, "the discovery should sound the alarm")


func test_difficulties() -> void:
	var levels: Dictionary = load("res://main.gd").DIFFICULTIES
	await fresh()
	var full_guards: int = main.get_node("Guards").get_child_count()
	var full_speed: float = main.brain.tune.speed
	check(main.targets.size() == main.objective_count, "with no difficulty the scene stays as it is")
	for name: String in levels:
		var d: Dictionary = levels[name]
		main.free()
		main = load(level).instantiate()
		main.difficulty = name
		root.add_child(main)
		acc = main.accomplice
		await frames(2)
		var names: Array = main.get_node("Guards").get_children().map(func(g): return g.guard_name)
		check(names.size() == mini(d.guards, full_guards), "%s: %d guards instead of %d" % [name, names.size(), d.guards])
		check(main.get_node("Reserve").get_child_count() == d.reserve, "%s: wrong reinforcements" % name)
		check(main.targets.size() == d.pieces, "%s: %d pieces instead of %d" % [name, main.targets.size(), d.pieces])
		check(is_equal_approx(main.brain.tune.speed, full_speed * d.speed), "%s: velocidade errada" % name)
		check(main.brain.tune.notice == d.notice, "%s: margem errada" % name)
		for a: Node2D in main.targets:
			var hops: Dictionary = main.room_hops(main.room_of(a.global_position))
			for b: Node2D in main.targets:
				if a != b:
					check(hops[main.room_of(b.global_position)] >= d.apart, "%s: two listed pieces too close together" % name)
		check(is_equal_approx(main.get_node("Guards").get_child(0).speed, main.brain.tune.speed * main.brain.tune.roles[main.get_node("Guards").get_child(0).role].speed), "%s: the guards didn't get the speed" % name)
		# Every role stays as long as there are guards for it: the balanced ones leave first.
		if d.guards >= 4:
			for role in ["balanced", "inspector", "doorman", "runner"]:
				check(main.get_node("Guards").get_children().any(func(g): return g.role == role), "%s: lost its %s" % [name, role])
	main.free()
	main = null
	await fresh()


func test_notice_margin() -> void:
	await fresh()
	guards_off()
	var g: Node2D = main.get_node("Guards").get_child(0)
	var far: Vector2 = a_guard_in_the_open(g)
	acc.global_position = g.global_position.lerp(far, 0.5)
	var dt := 1.0 / Engine.physics_ticks_per_second
	main.brain.tune.notice = 0.5
	for i in int(0.4 / dt):
		g._look()
	check(not main.over, "with 0.5 s of grace, 0.4 s in the beam isn't a catch yet")
	acc.global_position = Vector2(-1000, -1000)
	for i in int(0.4 / dt):
		g._look()
	check(g.noticing < 0.001, "out of the beam the grace refills")
	acc.global_position = g.global_position.lerp(far, 0.5)
	for i in int(0.6 / dt):
		g._look()
	check(main.over, "0.6 s straight in the beam is a catch")
	# While suspicious, they stop and turn the flashlight to where they saw something.
	await fresh()
	g = main.get_node("Guards").get_child(0)
	for o in main.get_node("Guards").get_children():
		if o != g:
			o.process_mode = Node.PROCESS_MODE_DISABLED
	main.brain.tune.notice = 5.0
	far = a_guard_in_the_open(g)
	var side: Vector2 = g.global_position + Vector2(far.x - g.global_position.x, 0).normalized().rotated(0.5) * 40.0
	acc.global_position = side
	g.noticing = 0.01
	g._suspect = side
	var from: Vector2 = g.global_position
	for i in 20:
		g._physics_process(dt)
	check(g.global_position == from, "while suspicious, the guard doesn't walk")
	check(absf(g.facing.angle_to(side - g.global_position)) < 0.05, "while suspicious, the guard turns to where they saw them")
	await fresh()
	guards_off()
	g = main.get_node("Guards").get_child(0)
	far = a_guard_in_the_open(g)
	acc.global_position = g.global_position.lerp(far, 0.5)
	g._look()
	check(main.over, "with no grace the catch is instant")


func test_desk_radio() -> void:
	await fresh()
	guards_off()
	var monitor: Control = main.get_node("HUD/Monitor")
	monitor._process(0.1)
	check(monitor._radio_text.text == "", "radio free: display off")
	var g: Node2D = main.get_node("Guards").get_child(0)
	g.go_to_room("radio")
	monitor._process(0.1)
	check(g.guard_name.to_upper() in monitor._radio_text.text, "the radio display should say who was called")
	g.return_to_patrol()
	monitor._process(0.1)
	check(monitor._radio_text.text == "", "once they leave, the display goes off")


func test_reports_wait_their_turn() -> void:
	await fresh()
	guards_off()
	var gs: Array = main.get_node("Guards").get_children()
	var a: Node2D = gs[0]
	var b: Node2D = gs[1]
	var c: Node2D = gs[2]
	a.reason = "visit"
	main.guard_at_door(a)
	b.reason = "discovery"
	main.guard_at_door(b)
	c.reason = "visit"
	main.guard_at_door(c)
	check(main.room_guard == a, "first to arrive goes in")
	check(b.state == b.State.IN_ROOM and b.reason == "discovery", "whoever brings a discovery waits at the door")
	check(c.reason == "" and c.state != c.State.IN_ROOM, "a routine visit with the room busy moves on")
	main.guard_leaves()
	check(main.room_guard == b and main.room_phase == "knock", "next, whoever was waiting comes in, knocking")
	# And run to report it.
	var p: float = b.speed
	b.reason = "discovery"
	var from: Vector2 = b.global_position
	b.state = b.State.TRAVEL
	b._step(from + Vector2(1000, 0), 0.1)
	check(absf(b.global_position.distance_to(from) - p * b.HURRY * 0.1) < 0.01, "with a discovery the guard goes faster: %s instead of %s (alert %s)" % [b.global_position.distance_to(from), p * b.HURRY * 0.1, main.alert])
