extends SceneTree
# godot --headless -s tests/probe_blockers.gd [-- res://levels/museum.tscn]
# Põe o ladrão no centro de cada tile livre e tenta andar um tile para cada vizinho livre (test_move, com a forma real
# dele). Qualquer passo de chão para chão que bata em algo é um bloqueio que o mapa não mostra.

func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var main: Node2D = load(args[0] if args else "res://levels/museum.tscn").instantiate()
	root.add_child(main)
	for g in main.get_node("Guards").get_children() + main.get_node("Reserve").get_children():
		g.process_mode = Node.PROCESS_MODE_DISABLED
	for i in 3:
		await physics_frame
	var acc: CharacterBody2D = main.accomplice
	var bad := {}
	for x in main.grid.x * 30:
		for y in main.grid.y * 17:
			var t := Vector2i(x, y)
			if main.solid.has(t):
				continue
			for d in [Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT, Vector2i.UP]:
				var n: Vector2i = t + d
				if main.solid.has(n) or main.astar.is_point_solid(n) or main.astar.is_point_solid(t):
					continue
				var xf := Transform2D(0, (Vector2(t) + Vector2(.5, .5)) * 16)
				var col := KinematicCollision2D.new()
				if acc.test_move(xf, Vector2(d) * 16, col):
					var room := Vector2i(x / 30, y / 17)
					var key := "%s <- %s" % [main.room_names.get(room, str(room)), col.get_collider().name]
					bad[key] = bad.get(key, []) + ["%s>%s" % [Vector2i(x % 30, y % 17), d]]
	for k in bad:
		print(k, ": ", bad[k].size(), " passos, ex.: ", bad[k].slice(0, 8))
	print("PROBE DONE, ", bad.size(), " grupos")
	quit()
