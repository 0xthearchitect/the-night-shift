extends SceneTree
# Joga partidas inteiras com um ladrão automático e imprime uma linha JSON por partida.
# godot --headless -s tests/thief_tournament.gd -- --bot=mestre --games=10 [--fixed] [--minutes=15] [--role=Nome:funcao] [--difficulty="Just Another Tuesday"] [--radio=0] [chave=valor] [função.chave=valor]
# Mini-jogos: --level=res://levels/museum_minijogos.tscn [--minis=canvas,safe] [--plain=1]
# Mentiras: --level=res://levels/museum_mentiras.tscn [--lies=0]
# Para ver a tabela: python3 dev/tournament.py

const Bot := preload("res://dev/thief_bot.gd")
const Stats := preload("res://dev/patrol_stats.gd")
const DT := 1.0 / 20.0


func _init() -> void:
	var opts := {"bot": "mestre", "games": "5", "minutes": "15", "level": "res://levels/museum.tscn"}
	var fixed := false
	var tweaks := {}
	var roster := {}
	for a in OS.get_cmdline_user_args():
		if a == "--fixed":
			fixed = true
		elif a.begins_with("--role="):
			roster[a.substr(7).get_slice(":", 0)] = a.get_slice(":", 1)
		elif a.begins_with("--"):
			opts[a.substr(2).get_slice("=", 0)] = a.get_slice("=", 1)
		else:
			tweaks[a.get_slice("=", 0)] = float(a.get_slice("=", 1))
	await process_frame
	for n in int(opts.games):
		print(JSON.stringify(await _game(opts, fixed, tweaks, roster)))
	quit()


func _game(opts: Dictionary, fixed: bool, tweaks: Dictionary, roster: Dictionary) -> Dictionary:
	var main: Node2D = load(opts.level).instantiate()
	main.smart_guards = true
	main.difficulty = opts.get("difficulty", "")
	if opts.has("minis") and "minis" in main:  # --minis=canvas,safe: só estas peças (levels/museum_minijogos.tscn)
		main.minis = Array(opts.minis.split(","))
	root.add_child(main)
	await physics_frame
	for k: String in tweaks:
		if "." in k:
			main.brain.tune.roles[k.get_slice(".", 0)][k.get_slice(".", 1)] = tweaks[k]
		else:
			main.brain.tune[k] = tweaks[k]
	main.brain.tune.roster = roster
	main.brain.apply_tune()
	if fixed:
		Stats.set_smart(main, false)
	var bot: RefCounted = Bot.new(main, opts.bot)
	bot.plain = opts.get("plain", "0") == "1"  # --plain=1: as peças dos mini-jogos roubam-se como as outras
	bot.lies = opts.get("lies", "1") == "1"  # --lies=0: sem mentiras que mandam os guardas (levels/museum_mentiras.tscn)
	if opts.has("radio"):  # --radio=0: o mesmo ladrão sem usar o rádio, para medir quanto vale
		bot.skill = bot.skill.duplicate()
		bot.skill.radio = opts.radio == "1"
	var t := 0.0
	var limit: float = float(opts.minutes) * 60.0
	var catcher: Node2D = null
	while not main.over and t < limit:
		bot.tick(DT)
		main._physics_process(DT)
		for g: Node2D in main.get_node("Guards").get_children():
			g._physics_process(DT)
			if main.over and catcher == null:
				catcher = g
		main._process(DT)
		t += DT
	var text: String = main.get_node("HUD/Msg").text
	var result := "timeout"
	if main.over:
		result = "win" if "HEIST" in text else "cover_blown" if "cover" in text else "watchman" if "locker" in text else "busted" if "BUSTED" in text else "caught"
	var out := {
		"bot": opts.bot, "result": result, "t": snappedf(t, 0.1),
		"stolen": main.targets.filter(func(p): return p.stolen).size(),
		"discoveries": main.discoveries, "suspicion": snappedf(main.suspicion, 1.0),
		"doing": bot.doing, "radio_calls": bot.radio_calls,
		"room": main.room_names.get(main.room_of(main.accomplice.global_position), "?"),
		"by": catcher.guard_name if catcher else "", "role": catcher.role if catcher else "",
		"surprises": main.get("surprises") if "surprises" in main else [],
		"lies": main.get("lies_told") if "lies_told" in main else 0,
		"contradictions": main.get("contradictions") if "contradictions" in main else 0,
	}
	main.free()
	await process_frame
	return out
