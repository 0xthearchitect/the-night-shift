extends Node
# Settings (autoload): music and sound volume, fullscreen ([F11] anywhere), reduced effects. Saved in user://settings.cfg,
# which the web build keeps in the browser. Every player goes on the Sound bus unless it's already playing
# music when it joins the tree, so nobody has to remember to pick a bus.

signal applied  # the monitor's static listens, it can't poll while the title has the game paused

const FILE := "user://settings.cfg"
const STEPS := 10

var music := 8
var sound := 8
# The window is the truth: it can go fullscreen without us (the itch.io button, the browser's F11, the
# desktop's own shortcut), and forcing our copy back onto it threw people out whenever a volume changed.
var fullscreen: bool:
	get:
		var win := get_window()
		return win != null and win.mode in [Window.MODE_FULLSCREEN, Window.MODE_EXCLUSIVE_FULLSCREEN]
	set(on):
		if get_window():
			get_window().mode = Window.MODE_FULLSCREEN if on else Window.MODE_WINDOWED
var reduced := false  # no flashing static, for people sensitive to it
var best := {}  # difficulty -> fastest winning night, in seconds
var finished := false  # won a night once: the credits only roll the first time


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS  # F11 works on the paused title too
	for bus in ["Music", "Sound"]:
		if AudioServer.get_bus_index(bus) == -1:
			AudioServer.add_bus()
			AudioServer.set_bus_name(AudioServer.bus_count - 1, bus)
	var cfg := ConfigFile.new()
	cfg.load(FILE)
	if cfg.get_value("video", "fullscreen", true):  # first launch is fullscreen: windowed at 1440x810 only fits 2x
		fullscreen = true
	if cfg.has_section("audio"):
		music = clampi(cfg.get_value("audio", "music", music), 0, STEPS)
		sound = clampi(cfg.get_value("audio", "sound", sound), 0, STEPS)
		reduced = cfg.get_value("video", "reduced_effects", reduced)
		best = cfg.get_value("records", "best", best)
		finished = cfg.get_value("records", "finished", finished)
	apply()
	get_tree().node_added.connect(func(n):
		if n is AudioStreamPlayer:
			n.bus = "Music" if n.stream and n.stream.resource_path.get_file().begins_with("music_") else "Sound")


func apply() -> void:
	for bus in [["Music", music], ["Sound", sound]]:
		var i := AudioServer.get_bus_index(bus[0])
		AudioServer.set_bus_mute(i, bus[1] == 0)
		AudioServer.set_bus_volume_db(i, linear_to_db(bus[1] / float(STEPS)))
	applied.emit()


func _unhandled_key_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_F11:  # same switch as the SETTINGS page
		fullscreen = not fullscreen
		save()


func save() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("audio", "music", music)
	cfg.set_value("audio", "sound", sound)
	cfg.set_value("video", "fullscreen", fullscreen)
	cfg.set_value("video", "reduced_effects", reduced)
	cfg.set_value("records", "best", best)
	cfg.set_value("records", "finished", finished)
	cfg.save(FILE)
