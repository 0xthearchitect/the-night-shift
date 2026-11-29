extends Node
# Guard AI lab. Runs the real game without the HUD and with the whole museum in view.
# godot --path . res://dev/guard_lab.tscn [-- res://levels/other.tscn]
# The "Thief bot" menu has a bot (dev/thief_bot.gd) play night after night and counts the wins.
# Not in the web build (export_presets.cfg leaves dev/ out).

const Stats := preload("res://dev/patrol_stats.gd")
const ThiefBot := preload("res://dev/thief_bot.gd")
const PANEL_W := 380
const TALK_TIME := 12.0  # how long a guard stays in the security room (nobody is playing here)
const NOWHERE := Vector2(-1000, -1000)
const COLORS: Array[Color] = [Color.DEEP_SKY_BLUE, Color.ORANGE, Color.MAGENTA, Color.LIME, Color.YELLOW, Color.CYAN, Color.HOT_PINK, Color.WHITE, Color.CORAL]
const KNOBS := [
	["revisit_piece", "Recheck pieces every (s)", 10, 400, 5],
	["revisit_door", "Recheck doors every (s)", 10, 400, 5],
	["revisit_floor", "Recheck floor every (s)", 30, 800, 10],
	["stale_at", "Ignore what was seen less than (fraction) ago", 0.0, 1.0, 0.05],
	["urgency", "Weight of overdue corners", 1.0, 8.0, 0.5],
	["walk_cost", "Distance weight", 0.0, 5.0, 0.1],
	["stop_cost", "Cost of each stop (s)", 0.0, 10.0, 0.5],
	["speed", "Speed (px/s)", 10, 120, 5],
	["view_range", "Flashlight range (px)", 48, 192, 8],
	["fov_deg", "Flashlight angle (degrees)", 30, 150, 5],
	["turn_speed", "Flashlight turn speed (degrees/s)", 30, 720, 10],
	["pause", "Pause between vantage points (s)", 0.0, 3.0, 0.1],
	["post_time", "Doorman: time at each post (s)", 10, 300, 5],
	["alarm", "Alarm when a piece is found missing (0 = none)", 0.0, 3.0, 0.25],
]
const ROLE_KNOBS := [
	["floor", "Floor urgency", 0.0, 3.0, 0.05],
	["door", "Door urgency", 0.0, 3.0, 0.05],
	["piece", "Piece urgency", 0.0, 3.0, 0.05],
	["value", "Urgency around listed pieces", 0.0, 12.0, 0.25],
	["post", "Post urgency", 0.0, 12.0, 0.25],
	["stale", "Strictness (lower = rechecks sooner)", 0.05, 2.0, 0.05],
	["walk", "Distance weight", 0.0, 6.0, 0.1],
	["stop", "Stop cost", 0.0, 4.0, 0.1],
	["speed", "Speed", 0.3, 2.0, 0.05],
	["turn", "Flashlight turn speed", 0.2, 2.0, 0.05],
	["wait", "Pause", 0.0, 8.0, 0.1],
	["fov", "Flashlight angle", 0.4, 1.6, 0.05],
]
const ROLE_LABEL := {"balanced": "Equilibrado", "runner": "Corredor", "inspector": "Detalhista", "doorman": "Porteiro"}

# Survive reloading the scene: each bot night is a fresh game with the same settings.
static var bot_level := ""
static var score := {}  # bot -> {played, won}
static var last_game := ""
static var kept_tune := {}

var main: Node2D
var brain: RefCounted
var bot: RefCounted
var _bot_done := false
var stats: RefCounted
var overlay: Node2D
var cam: Camera2D
var heat: Image
var heat_tex: ImageTexture
var show_heat := true
var show_vantages := true
var show_routes := true
var show_territory := true
var thief_at := -1.0  # since when the partner has been hidden; -1 = no partner on the map
var last_thief := ""
var _talk := 0.0
var _slow_t := 0.0
var _summary := {}
var _dragging := false
var _stats_label: Label
var _guards_box: VBoxContainer
var _guard_status := {}
var _role_knobs: VBoxContainer


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	main = load(args[0] if args else "res://levels/museum.tscn").instantiate()
	main.smart_guards = true
	main.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(main)
	brain = main.brain
	stats = Stats.new(brain)
	main.get_node("HUD").hide()
	main.get_node("CanvasModulate").hide()
	if main.has_node("Decor"):
		main.get_node("Decor").hide()  # carpets hide the heat colours
	if not kept_tune.is_empty():
		brain.tune = kept_tune.duplicate(true)
		brain.apply_tune()
	main.accomplice.set_physics_process(false)
	if bot_level:
		bot = ThiefBot.new(main, bot_level)
	else:
		main.on_caught = _thief_seen
		main.accomplice.global_position = NOWHERE
	get_window().content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED

	var area: Vector2i = main.grid * main.ROOM
	heat = Image.create(area.x, area.y, false, Image.FORMAT_RGBA8)
	heat_tex = ImageTexture.create_from_image(heat)
	overlay = Node2D.new()
	main.add_child(overlay)
	main.move_child(overlay, main.get_node("Walls").get_index() + 1)
	overlay.draw.connect(_draw_overlay)

	cam = Camera2D.new()
	cam.anchor_mode = Camera2D.ANCHOR_MODE_FIXED_TOP_LEFT
	add_child(cam)
	cam.make_current()
	_build_panel()
	_fit_camera.call_deferred()


func _fit_camera() -> void:
	var world := Vector2(main.grid * main.ROOM * main.TILE)
	var free := get_viewport().get_visible_rect().size - Vector2(PANEL_W, 0)
	var z := minf(free.x / world.x, free.y / world.y)
	cam.zoom = Vector2(z, z)
	cam.position = -Vector2(PANEL_W, 0) / z - (free / z - world) / 2.0


func _physics_process(delta: float) -> void:
	if get_tree().paused:
		return
	stats.sample_guards(main.get_node("Guards").get_children(), delta)
	if bot:
		if main.over:
			_finish_bot_game()
		else:
			bot.tick(delta)
		return
	main.suspicion = 0.0
	if main.room_phase == "waiting":
		_talk += delta
		if _talk >= TALK_TIME:
			_talk = 0.0
			main.guard_leaves()


func _finish_bot_game() -> void:
	if _bot_done:
		return
	_bot_done = true
	var text: String = main.get_node("HUD/Msg").text
	var won := "HEIST" in text
	var tally: Dictionary = score.get(bot_level, {"played": 0, "won": 0})
	tally.played += 1
	tally.won += 1 if won else 0
	score[bot_level] = tally
	last_game = "Last: %s at %d s, %d pieces (%s)" % [text.get_slice("\n", 0), brain.now, main.targets.filter(func(p): return p.stolen).size(), bot.doing]
	_restart(1.0)


func _restart(wait := 0.0) -> void:
	kept_tune = brain.tune.duplicate(true)
	if wait > 0.0:
		await get_tree().create_timer(wait, true, false, true).timeout
	get_tree().reload_current_scene()


func _process(delta: float) -> void:
	overlay.queue_redraw()
	_slow_t -= delta
	if _slow_t <= 0.0:
		_slow_t = 0.25
		stats.sample_ages()
		_summary = stats.summary()
		_paint_heat()
		_update_text()


func _paint_heat() -> void:
	for i in brain.tiles.size():
		var s: float = clampf(brain.staleness(i), 0.0, 2.0)
		var c := Color(0.1, 0.8, 0.3, 0.35).lerp(Color(1, 0.85, 0.1, 0.55), s) if s < 1.0 \
				else Color(1, 0.85, 0.1, 0.55).lerp(Color(1, 0.05, 0.05, 0.85), s - 1.0)
		heat.set_pixelv(brain.tiles[i], c)
	heat_tex.update(heat)


func _draw_overlay() -> void:
	var t: float = main.TILE
	var px: float = 1.0 / cam.zoom.x
	var font := ThemeDB.fallback_font
	if show_heat:
		overlay.draw_texture_rect(heat_tex, Rect2(Vector2.ZERO, Vector2(heat.get_size()) * t), false)
	for r: Vector2i in main.room_names:
		var at := Vector2(r * main.ROOM * main.TILE) + Vector2(24, 34)
		overlay.draw_string(font, at, main.room_names[r], HORIZONTAL_ALIGNMENT_LEFT, -1, int(13 * px), Color(1, 1, 1, 0.75))
	for p: Node2D in main.targets:
		overlay.draw_arc(p.global_position, 8.0 * px, 0, TAU, 12, Color.GOLD, 2.0 * px)
	for post: Vector2i in [main.entrance, main.exit, main.security_door]:
		overlay.draw_rect(Rect2(main.tile_center(post) - Vector2(6, 6) * px, Vector2(12, 12) * px), Color.SPRING_GREEN, false, 2.0 * px)
	if show_vantages:
		for v in brain.vantages:
			overlay.draw_circle(brain.center[v], 2.0 * px, Color(1, 1, 1, 0.6))
	var gs: Array = main.get_node("Guards").get_children()
	for k in gs.size():
		var g: Node2D = gs[k]
		var c: Color = COLORS[k % COLORS.size()]
		if show_territory and g.role in ["balanced", "runner"] and g.visible:
			for r: Vector2i in brain.territory(g):
				var corner := Vector2(Vector2i(r.x + 1, r.y) * main.ROOM * main.TILE) + Vector2(-30, 30)
				overlay.draw_circle(corner + Vector2(-k * 8.0 * px, 0), 3.0 * px, c)
		if show_routes and g.visible:
			var line := PackedVector2Array([g.global_position])
			line.append_array(g._route)
			if line.size() > 1:
				overlay.draw_polyline(line, c, 1.5 * px)
			if g.goal >= 0:
				overlay.draw_arc(brain.center[g.goal], 6.0 * px, 0, TAU, 12, c, 1.5 * px)
		if g.visible:
			overlay.draw_circle(g.global_position, 5.0 * px, c)
			overlay.draw_string(font, g.global_position + Vector2(7, -5) * px, g.guard_name, HORIZONTAL_ALIGNMENT_LEFT, -1, int(11 * px), c)
	if bot:
		_draw_bot(px, font)
	var s := _summary
	if s.is_empty():
		return
	overlay.draw_arc(brain.center[s.oldest], 10.0 * px, 0, TAU, 16, Color.RED, 2.0 * px)
	overlay.draw_string(font, brain.center[s.oldest] + Vector2(11, 4) * px, "%d s" % s.oldest_age, HORIZONTAL_ALIGNMENT_LEFT, -1, int(11 * px), Color.RED)


# The thief, the room it's looking at and where it thinks the guards are (cross = it lost sight of them).
func _draw_bot(px: float, font: Font) -> void:
	var at: Vector2 = main.accomplice.global_position
	var r: Vector2i = main.active_room
	overlay.draw_rect(Rect2(Vector2(r * main.ROOM * main.TILE), Vector2(main.ROOM * main.TILE)), Color.RED, false, 2.0 * px)
	for g: Node2D in bot.known:
		var seen: Vector2 = bot.known[g].pos
		if main.room_of(g.global_position) != main.active_room:
			overlay.draw_line(seen - Vector2(5, 5) * px, seen + Vector2(5, 5) * px, Color.RED, 1.5 * px)
			overlay.draw_line(seen - Vector2(5, -5) * px, seen + Vector2(5, -5) * px, Color.RED, 1.5 * px)
	if not bot._route.is_empty():
		var line := PackedVector2Array([at])
		line.append_array(bot._route)
		overlay.draw_polyline(line, Color.RED, 1.5 * px)
	overlay.draw_circle(at, 6.0 * px, Color.RED)
	overlay.draw_string(font, at + Vector2(8, 12) * px, bot.doing, HORIZONTAL_ALIGNMENT_LEFT, -1, int(11 * px), Color.RED)


func _update_text() -> void:
	var s := _summary
	var lines := PackedStringArray()
	if bot:
		var tally: Dictionary = score.get(bot_level, {"played": 0, "won": 0})
		lines.append("Thief: %s, %s. Pieces %d/%d" % [bot_level, bot.doing, main.targets.filter(func(p): return p.stolen).size(), main.targets.size()])
		lines.append("Won %d of %d nights" % [tally.won, tally.played])
		if last_game:
			lines.append(last_game)
	lines.append("Measured: %d s   Vantage points: %d   Alert: %.1f" % [brain.now - stats.since, brain.vantages.size(), main.alert])
	lines.append("Longest wait for a look (worst / average):")
	for k in 3:
		var d: Dictionary = s.kinds[k]
		lines.append("  %s: %d s / %d s%s" % [["floor", "doors", "pieces"][k], d.worst, d.sum / maxi(d.count, 1), "  (%d never seen)" % d.never if d.never else ""])
	lines.append("Overdue now: %d of %d tiles" % [s.overdue, brain.tiles.size()])
	lines.append("Listed pieces area (gold): %d s   Posts area (green): %d s" % [s.value_worst, s.post_worst])
	lines.append("Two searching the same room: %.1f s" % stats.shared_search)
	lines.append("Bunched up: 4+ %d%%, 5+ %d%% of the time (room and neighbours); 3+ in one room %d%%" % [stats.crowded(4) * 100, stats.crowded(5) * 100, stats.same_room(3) * 100])
	lines.append("Rooms with no guard nearby: %.1f on average; worst %d s" % [stats.quiet_rooms / maxf(stats.total_t, 0.01), stats.quiet_worst])
	lines.append("Useful time (flashlight catching what it needs): %d%%" % (stats.useful_all() * 100))
	if bot:
		pass
	elif thief_at >= 0.0:
		lines.append("Partner hidden for %d s" % (brain.now - thief_at))
	elif last_thief:
		lines.append(last_thief)
	else:
		lines.append("Right click: hide the partner")
	_stats_label.text = "\n".join(lines)

	var minutes := maxf((brain.now - stats.since) / 60.0, 0.01)
	for g: Node2D in _guard_status:
		_guard_status[g].text = "%s | useful %d%% | %.1f rooms/min | posts %d%% | targets %d%%" % [_doing(g), stats.useful(g) * 100, stats.rooms_entered.get(g, 0) / minutes, stats.at_post.get(g, 0.0) / minutes / 0.6, stats.at_value.get(g, 0.0) / minutes / 0.6]


func _doing(g: Node2D) -> String:
	if g.state == g.State.IN_ROOM:
		return "in the room (%s)" % main.room_phase
	if g.heading_to_room():
		return "to the room: %s" % g.reason
	if not main.smart_guards:
		return "fixed patrol"
	if g.state == g.State.PATROL:
		return "sweeping"
	return "-> %s" % main.room_names.get(main.room_of(brain.center[g.goal]), "?") if g.goal >= 0 else "heading back"


func _thief_seen() -> void:
	last_thief = "Partner seen after %d s" % (brain.now - thief_at)
	thief_at = -1.0
	main.accomplice.global_position = NOWHERE


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseButton:
		if e.button_index == MOUSE_BUTTON_WHEEL_UP or e.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			var before := overlay.get_global_mouse_position()
			cam.zoom *= 1.15 if e.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0 / 1.15
			cam.force_update_scroll()
			cam.position += before - overlay.get_global_mouse_position()
		elif e.button_index == MOUSE_BUTTON_LEFT:
			_dragging = e.pressed
		elif e.button_index == MOUSE_BUTTON_RIGHT and e.pressed and not bot:
			_hide_thief(overlay.get_global_mouse_position())
	elif e is InputEventMouseMotion and _dragging:
		cam.position -= e.relative / cam.zoom.x
	elif e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_SPACE:
		get_tree().paused = not get_tree().paused


func _hide_thief(world: Vector2) -> void:
	if brain.tile_index(world) >= 0 and brain.kind[brain.tile_index(world)] != brain.PIECE:
		main.accomplice.global_position = main.tile_center(main.tile_of(world))
		thief_at = brain.now


func _build_panel() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var panel := PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	panel.custom_minimum_size.x = PANEL_W
	layer.add_child(panel)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	panel.add_child(scroll)
	var box := VBoxContainer.new()
	box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(box)

	var speed_row := HBoxContainer.new()
	box.add_child(speed_row)
	_button(speed_row, "Pausa", func(): get_tree().paused = not get_tree().paused)
	for x in [1, 2, 4, 8, 16]:
		_button(speed_row, "%dx" % x, func(): Engine.time_scale = x)
	var row := HBoxContainer.new()
	box.add_child(row)
	_check(row, "Heat", show_heat, func(v): show_heat = v)
	_check(row, "Vantage points", show_vantages, func(v): show_vantages = v)
	_check(row, "Routes", show_routes, func(v): show_routes = v)
	_check(box, "Territories (dots in each room's corner)", show_territory, func(v): show_territory = v)
	_check(box, "AI on (off = fixed patrols)", true, func(v):
		Stats.set_smart(main, v)
		stats.reset())

	var thief_row := HBoxContainer.new()
	box.add_child(thief_row)
	var thief_label := Label.new()
	thief_label.text = "Thief bot:"
	thief_row.add_child(thief_label)
	var thief_menu := OptionButton.new()
	thief_menu.add_item("none")
	for level: String in ThiefBot.LEVELS:
		thief_menu.add_item(level)
		if level == bot_level:
			thief_menu.select(thief_menu.item_count - 1)
	thief_menu.item_selected.connect(func(i: int):
		bot_level = "" if i == 0 else thief_menu.get_item_text(i)
		last_game = ""
		_restart())
	thief_row.add_child(thief_menu)

	_stats_label = Label.new()
	_stats_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(_stats_label)
	_guards_box = VBoxContainer.new()
	box.add_child(_guards_box)
	_rebuild_guards()

	var actions := HBoxContainer.new()
	box.add_child(actions)
	_button(actions, "Reset stats", func(): stats.reset())
	_button(actions, "- guard", _remove_guard)
	_button(actions, "+ guard", _add_guard)
	var actions2 := HBoxContainer.new()
	box.add_child(actions2)
	_button(actions2, "Steal a piece", _steal_one)
	_button(actions2, "Save", _save)
	_button(actions2, "Restart", func():
		get_tree().paused = false
		Engine.time_scale = 1.0
		kept_tune = {}
		score.clear()
		last_game = ""
		get_tree().reload_current_scene())

	for k in KNOBS:
		var name_label := Label.new()
		name_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		box.add_child(name_label)
		var slider := HSlider.new()
		slider.min_value = k[2]
		slider.max_value = k[3]
		slider.step = k[4]
		slider.value = brain.tune[k[0]]
		box.add_child(slider)
		name_label.text = "%s: %s" % [k[1], slider.value]
		slider.value_changed.connect(func(v: float):
			name_label.text = "%s: %s" % [k[1], v]
			brain.tune[k[0]] = v
			brain.apply_tune())

	var role_title := Label.new()
	role_title.text = "Tune the role:"
	box.add_child(role_title)
	var role_pick := _role_menu("balanced")
	box.add_child(role_pick)
	_role_knobs = VBoxContainer.new()
	box.add_child(_role_knobs)
	role_pick.item_selected.connect(func(i: int): _show_role_knobs(brain.ROLE_NAMES[i]))
	_show_role_knobs("balanced")


func _role_menu(selected: String) -> OptionButton:
	var menu := OptionButton.new()
	for r: String in brain.ROLE_NAMES:
		menu.add_item(ROLE_LABEL[r])
	menu.selected = brain.ROLE_NAMES.find(selected)
	return menu


func _show_role_knobs(role: String) -> void:
	for c in _role_knobs.get_children():
		c.free()
	var values: Dictionary = brain.tune.roles[role]
	for k in ROLE_KNOBS:
		var label := Label.new()
		_role_knobs.add_child(label)
		var slider := HSlider.new()
		slider.min_value = k[2]
		slider.max_value = k[3]
		slider.step = k[4]
		slider.value = values[k[0]]
		_role_knobs.add_child(slider)
		label.text = "%s: %s" % [k[1], slider.value]
		slider.value_changed.connect(func(v: float):
			label.text = "%s: %s" % [k[1], v]
			values[k[0]] = v
			brain.apply_tune())


func _rebuild_guards() -> void:
	for c in _guards_box.get_children():
		c.free()
	_guard_status.clear()
	var gs: Array = main.get_node("Guards").get_children()
	for k in gs.size():
		var g: Node2D = gs[k]
		var row := HBoxContainer.new()
		_guards_box.add_child(row)
		var title := Label.new()
		title.text = "● " + g.guard_name
		title.add_theme_color_override("font_color", COLORS[k % COLORS.size()])
		title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(title)
		var menu := _role_menu(g.role)
		menu.item_selected.connect(func(i: int):
			g.goal = -1
			brain.tune.roster[g.guard_name] = brain.ROLE_NAMES[i]
			brain.apply_tune()
			stats.reset())
		row.add_child(menu)
		var status := Label.new()
		status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		status.add_theme_font_size_override("font_size", 12)
		_guards_box.add_child(status)
		_guard_status[g] = status


func _button(parent: Node, text: String, f: Callable) -> void:
	var b := Button.new()
	b.text = text
	b.pressed.connect(f)
	parent.add_child(b)


func _check(parent: Node, text: String, on: bool, f: Callable) -> void:
	var b := CheckBox.new()
	b.text = text
	b.button_pressed = on
	b.toggled.connect(f)
	parent.add_child(b)


func _remove_guard() -> void:
	var gs: Array = main.get_node("Guards").get_children()
	if gs.size() > 1 and gs[-1] != main.room_guard:
		gs[-1].goal = -1
		gs[-1].reparent(main.get_node("Reserve"))
		stats.reset()
		_rebuild_guards()


func _add_guard() -> void:
	var reserve: Array = main.get_node("Reserve").get_children()
	if reserve:
		reserve[-1].reparent(main.get_node("Guards"))
		reserve[-1].arrive_as_reinforcement()
		stats.reset()
		_rebuild_guards()


func _steal_one() -> void:
	for p: Node2D in main.targets:
		if not p.stolen:
			main.steal(p)
			return


func _save() -> void:
	var f := FileAccess.open(brain.TUNING_FILE, FileAccess.WRITE)
	f.store_string(JSON.stringify(brain.tune, "\t"))
	last_thief = "Saved to guard_tuning.json"
