extends SceneTree
# godot --headless -s tests/soak.gd [-- res://levels/dev.tscn]
# Corre o jogo inteiro muito tempo com um "jogador" aleatório, à procura de erros de execução.

const GAME_MINUTES := 12.0
const SPEED := 6.0

var main: Node2D
var level: String = OS.get_cmdline_user_args()[0] if OS.get_cmdline_user_args() else "res://levels/museum.tscn"
var n_guards := 0
var rounds := {"BUSTED": 0, "EMPTY POCKETS": 0, "HEIST COMPLETE": 0}
var stats := {"visits": 0, "talks": 0, "discoveries": 0, "reinforcements": 0, "steals": 0}


func fresh() -> void:
	if main:
		main.free()
	main = load(level).instantiate()
	root.add_child(main)
	n_guards = main.get_node("Guards").get_child_count()


func _init() -> void:
	Engine.time_scale = SPEED
	fresh()
	var ticks := int(GAME_MINUTES * 60.0 * 60.0 / SPEED)
	for i in ticks:
		await physics_frame
		await play_step(i)
	Engine.time_scale = 1.0
	print("rounds: ", rounds)
	print("stats: ", stats)
	print("SOAK DONE")
	quit()


func play_step(i: int) -> void:
	if main.over:
		for k in rounds:
			if k in main.get_node("HUD/Msg").text:
				rounds[k] += 1
		stats.discoveries += main.discoveries
		stats.reinforcements += main.get_node("Guards").get_child_count() - n_guards
		fresh()
		return
	# Visitas frequentes para exercitar a sala.
	if i % 200 == 0:
		main.send_visit()
		stats.visits += 1
	# Jogador: às vezes demora a virar-se (deixa a suspeita subir), depois responde ao acaso.
	if main.room_phase == "waiting" and randf() < 0.05:
		main.turn_around()
		stats.talks += 1
	if main.room_phase == "talking" and randf() < 0.1:
		var bs: Array = main.room_view.answers.get_children()
		if bs:
			bs.pick_random().pressed.emit()
	# Rouba peças por teletransporte (os expositores ficam vazios para os guardas descobrirem).
	if i % 500 == 250:
		for t in main.targets:
			if not t.stolen:
				main.steal(t)
				stats.steals += 1
				break
	# Câmaras e rádio ao acaso.
	if i % 97 == 0:
		main.active_room = Vector2i(randi() % main.grid.x, randi() % main.grid.y)
	if i % 131 == 0:
		var gs: Array = main.get_node("Guards").get_children().filter(func(g): return g.visible)
		if gs:
			var g: Node2D = gs.pick_random()
			main.radio_pick = g
			main.call_radio()
