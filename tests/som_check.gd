extends SceneTree
# godot --headless -s tests/som_check.gd : cada momento da noite na cópia de teste do som toca o som certo.

var heard: Array[String] = []
var fails := 0


func check(ok: bool, what: String) -> void:
	if not ok:
		fails += 1
		print("FALHOU: ", what, "   ouvido: ", heard)


func frames(n: int) -> void:
	for i in n:
		await physics_frame
		await process_frame


func expect(name: String, what: String) -> void:
	check(heard.any(func(h): return name in h), what)
	heard.clear()


func _init() -> void:
	var Main = load("res://main.gd")
	Main.picked = ""
	change_scene_to_file("res://levels/museum_som.tscn")  # o main.gd só mostra o título se for a cena principal
	await frames(5)
	check(paused and current_scene.get_node("Som")._music.title.playing, "o ecrã de título tem a música do título")
	paused = false
	current_scene.free()
	Main.picked = "Just Another Tuesday"
	var main: Node2D = load("res://levels/museum_som.tscn").instantiate()
	root.add_child(main)
	var som: Node = main.get_node("Som")
	som.child_entered_tree.connect(func(n):
		if n is AudioStreamPlayer and n.stream:
			heard.append(n.stream.resource_path.get_file()))
	await frames(3)
	check(som._playing == "night" and som._music.night.playing, "a noite começa com a música da noite")
	check(som._room.playing, "o zumbido da sala está ligado")
	heard.clear()

	main.active_room = main.rooms[(main.rooms.find(main.active_room) + 1) % main.rooms.size()]
	await frames(2)
	expect("sfx_cam", "trocar de câmara")

	var g: Node2D = main.get_node("Guards").get_child(0)
	main.guard_at_door(g)
	await frames(200)  # o knock dura 3 s
	expect("sfx_door_open", "o guarda entra depois do knock")
	main.turn_around()
	await frames(60)
	check(heard.count("sfx_chair.wav") == 1, "a cadeira range ao virar")
	check(heard.count("sfx_blip.wav") >= 5, "o guarda fala aos blips (%d)" % heard.count("sfx_blip.wav"))
	await frames(240)
	var n := heard.count("sfx_blip.wav")
	await frames(60)
	check(heard.count("sfx_blip.wav") == n, "acabada a fala, os blips param")
	heard.clear()
	main.room_view.answers.get_child(0).pressed.emit()
	await frames(2)
	expect("sfx_click", "responder faz clique")
	main.end_talk()
	await frames(2)
	expect("sfx_door_close", "o guarda sai e fecha a porta")

	var plain: Array = main.get_node("Pieces").get_children().filter(func(p): return p.get("kind") == null)
	main.targets.append(plain[0])
	main.steal(plain[0])
	await frames(2)
	expect("sfx_steal", "roubar uma peça simples")
	main.discover(plain[0], main.get_node("Guards").get_child(1))
	await frames(2)
	check("sfx_alarm.wav" in heard, "descoberta: alarme")
	check("sfx_reinforce.wav" in heard, "descoberta: chega o reforço")
	heard.clear()
	await frames(10)
	check(som._playing == "tense", "com o alerta a subir, entra a tensa")
	var night_at: float = 0.0
	await frames(100)
	check(not som._music.night.playing and som._music.tense.playing, "a da noite cala-se depois do fade")

	main.alert = 0.5
	var t_tense: float = som._music.tense.get_playback_position()
	await frames(2)
	night_at = som._music.night.get_playback_position()
	check(absf(night_at - t_tense * 124.0 / 100.0) < 0.3, "a noite volta no mesmo compasso (%.2f vs %.2f)" % [night_at, t_tense * 1.24])

	var free: Node2D = main.get_node("Guards").get_children().filter(func(x): return main.can_call(x))[0]
	main.radio_pick = free
	main.call_radio()
	await frames(2)
	expect("sfx_radio", "chamar pelo rádio")

	main.start("blackout")
	await frames(2)
	check("sfx_power_down.wav" in heard and som._static.playing, "falha de luz: corrente abaixo e neve")
	heard.clear()
	await frames(int(main.BLACKOUT_TIME * 60) + 10)
	check("sfx_power_up.wav" in heard, "a luz volta")
	heard.clear()

	main.suspicion = 90.0
	await frames(90)
	check("sfx_heartbeat.wav" in heard, "suspeita alta: o coração")
	main.suspicion = 0.0
	heard.clear()

	var acc: Node2D = main.accomplice
	main.active_room = main.room_of(acc.global_position)
	await frames(2)
	heard.clear()
	for i in 20:
		acc.global_position += Vector2(2, 0)
		await frames(1)
	check(heard.any(func(h): return "sfx_sneak" in h), "o cúmplice anda: passos de ténis")
	heard.clear()

	main._end("HEIST COMPLETE!\nx")
	await frames(2)
	expect("music_win", "vitória")
	await frames(100)
	check(not som._music.night.playing and not som._room.playing, "no fim cala-se a noite e o zumbido")

	var s: AudioStreamOggVorbis = load("res://audio/music_night.ogg")
	check(s.loop and is_equal_approx(s.loop_offset, 9.6), "a música da noite está em loop a partir de 9.6 s")
	print("som: ", "OK" if fails == 0 else "%d falhas" % fails)
	quit(1 if fails else 0)
