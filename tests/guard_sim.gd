extends SceneTree
# Simula o turno sem janela e imprime a cobertura.
# godot --headless -s tests/guard_sim.gd -- [--fixed] [--min=20] [--guards=7] [--level=res://levels/museum.tscn] [chave=valor do guard_brain.tune]

const Stats := preload("res://dev/patrol_stats.gd")
const DT := 1.0 / 20.0
const TALK_TIME := 12.0


func _init() -> void:
	var opts := {"min": "20", "guards": "7", "level": "res://levels/museum.tscn"}
	var fixed := false
	var tweaks := {}
	var roster := {}
	for a in OS.get_cmdline_user_args():
		if a == "--fixed":
			fixed = true
		elif a.begins_with("--role="):  # --role=Pearl:balanced
			roster[a.substr(7).get_slice(":", 0)] = a.get_slice(":", 1)
		elif a.begins_with("--"):
			opts[a.substr(2).get_slice("=", 0)] = a.get_slice("=", 1)
		else:  # chave=valor, ou função.chave=valor
			tweaks[a.get_slice("=", 0)] = float(a.get_slice("=", 1))
	await process_frame
	var main: Node2D = load(opts.level).instantiate()
	main.smart_guards = true
	root.add_child(main)
	await physics_frame
	await physics_frame
	for k: String in tweaks:
		if "." in k:
			main.brain.tune.roles[k.get_slice(".", 0)][k.get_slice(".", 1)] = tweaks[k]
		else:
			main.brain.tune[k] = tweaks[k]
	main.brain.tune.roster = roster
	main.brain.apply_tune()
	main.accomplice.global_position = Vector2(-1000, -1000)
	var guards: Array = main.get_node("Guards").get_children().slice(0, int(opts.guards))
	for g in main.get_node("Guards").get_children():
		if not g in guards:
			main.get_node("Guards").remove_child(g)
	if fixed:
		Stats.set_smart(main, false)
	var stats := Stats.new(main.brain)
	var talk := 0.0
	var t0 := Time.get_ticks_msec()
	for tick in int(float(opts.min) * 60.0 / DT):
		main._physics_process(DT)
		for g in main.get_node("Guards").get_children():
			g._physics_process(DT)
		if main.room_phase == "waiting":
			talk += DT
			main.suspicion = 0.0
			if talk >= TALK_TIME:
				talk = 0.0
				main.guard_leaves()
		stats.sample_guards(main.get_node("Guards").get_children(), DT)
		if tick % 20 == 0:
			stats.sample_ages()
	var s := stats.summary()
	print("%s %s min, %d guardas, %d tiles, %d vigias (%d ms reais)" % ["FIXAS" if fixed else "IA", opts.min, guards.size(), main.brain.tiles.size(), main.brain.vantages.size(), Time.get_ticks_msec() - t0])
	for k in 3:
		var d: Dictionary = s.kinds[k]
		print("  %-6s pior espera %4d s, média das piores %4d s, nunca vistos %d/%d" % [["chão", "portas", "peças"][k], d.worst, d.sum / maxi(d.count, 1), d.never, d.count])
	var order := range(stats.worst.size())
	order.sort_custom(func(a, b): return stats.worst[a] > stats.worst[b])
	var pct := func(p: float) -> int: return int(stats.worst[order[int((1.0 - p) * order.size())]])
	print("  espera por tile: 50%% até %d s, 90%% até %d s, 99%% até %d s" % [pct.call(0.5), pct.call(0.9), pct.call(0.99)])
	for i in order.slice(0, 5):
		print("  pior: %d s em %s, tile %s" % [stats.worst[i], main.room_names.get(main.room_of(main.brain.center[i]), "?"), main.brain.tiles[i]])
	print("  zona das peças-alvo: pior espera %d s; zona dos postos: pior espera %d s; dois a revistar a mesma sala: %.1f s" % [s.value_worst, s.post_worst, stats.shared_search])
	print("  juntos (sala e vizinhas): 3+ %d%%, 4+ %d%%, 5+ %d%% do tempo; sala sem guarda perto: %.1f em média, pior %d s" % [stats.crowded(3) * 100, stats.crowded(4) * 100, stats.crowded(5) * 100, stats.quiet_rooms / stats.total_t, stats.quiet_worst])
	print("  na mesma sala: 2+ %d%%, 3+ %d%%, 4+ %d%% do tempo" % [stats.same_room(2) * 100, stats.same_room(3) * 100, stats.same_room(4) * 100])
	var minutes := brain_minutes(main, stats)
	for g in main.get_node("Guards").get_children():
		print("  %-9s %-9s útil %3d%%  salas/min %4.1f  nos postos %3d%%  junto às peças-alvo %3d%%" % [g.guard_name, g.role, stats.useful(g) * 100, stats.rooms_entered.get(g, 0) / minutes, stats.at_post.get(g, 0.0) / (minutes * 60.0) * 100, stats.at_value.get(g, 0.0) / (minutes * 60.0) * 100])
	print("  tempo útil dos guardas %d%%, atrasados agora %d" % [stats.useful_all() * 100, s.overdue])
	quit()


func brain_minutes(main: Node2D, stats: RefCounted) -> float:
	return (main.brain.now - stats.since) / 60.0
