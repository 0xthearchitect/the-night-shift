extends Node
# Settings (autoload): music and sound volume, fullscreen ([F11] anywhere). Saved in user://settings.cfg,
# which the web build keeps in the browser. Every player goes on the Sound bus unless it's already playing
# music when it joins the tree, so nobody has to remember to pick a bus.

const FILE := "user://settings.cfg"
const STEPS := 10

var music := 8
var sound := 8
var fullscreen := false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS  # F11 works on the paused title too
	for bus in ["Music", "Sound"]:
		if AudioServer.get_bus_index(bus) == -1:
			AudioServer.add_bus()
			AudioServer.set_bus_name(AudioServer.bus_count - 1, bus)
	var cfg := ConfigFile.new()
	if cfg.load(FILE) == OK:
		music = clampi(cfg.get_value("audio", "music", music), 0, STEPS)
		sound = clampi(cfg.get_value("audio", "sound", sound), 0, STEPS)
		fullscreen = cfg.get_value("video", "fullscreen", fullscreen)
	apply()
	get_tree().node_added.connect(func(n):
		if n is AudioStreamPlayer:
			n.bus = "Music" if n.stream and n.stream.resource_path.get_file().begins_with("music_") else "Sound")


func apply() -> void:
	for bus in [["Music", music], ["Sound", sound]]:
		var i := AudioServer.get_bus_index(bus[0])
		AudioServer.set_bus_mute(i, bus[1] == 0)
		AudioServer.set_bus_volume_db(i, linear_to_db(bus[1] / float(STEPS)))
	var win := get_window()  # null until the autoload is in the tree (tests set values that early)
	if win and fullscreen != (win.mode == Window.MODE_FULLSCREEN):
		win.mode = Window.MODE_FULLSCREEN if fullscreen else Window.MODE_WINDOWED


func _unhandled_key_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_F11:  # same switch as the SETTINGS page
		fullscreen = not fullscreen
		apply()
		save()


func save() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("audio", "music", music)
	cfg.set_value("audio", "sound", sound)
	cfg.set_value("video", "fullscreen", fullscreen)
	cfg.save(FILE)
