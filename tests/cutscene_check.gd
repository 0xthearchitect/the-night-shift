extends SceneTree
# xvfb-run -a godot -s tests/cutscene_check.gd -- [pasta das capturas] : intro e finais, no jogo real.
# As teclas são mandadas ao jogo; sem xvfb a janela também apanha as de quem está ao computador.

const LEVEL := "res://levels/museum.tscn"
var fails := 0
var out := ""


func check(ok: bool, what: String) -> void:
	if not ok:
		fails += 1
		print("FALHOU: ", what)


func key(code: Key) -> void:
	for p in [true, false]:
		var e := InputEventKey.new()
		e.keycode = code
		e.physical_keycode = code
		e.pressed = p
		Input.parse_input_event(e)
	await wait(0.1)


func wait(s: float) -> void:
	await create_timer(s, true).timeout


func monitor() -> Control:
	return current_scene.get_node("HUD/Monitor")


# Vê a cutscene até ao fim: texto inteiro, dentro do painel, e [Space] a passar.
func watch(name: String, count: int) -> void:
	var c: Control = monitor().playing
	check(c != null and c.frames.size() == count, "%s: %d imagens" % [name, count])
	if c == null:
		return
	for i in count:
		check(c.k == i, "%s: está na imagem %d (está na %d)" % [name, i, c.k])
		for l: String in c.frames[i].text:
			check(c.width(l) <= c.TEXT_W, "%s: não cabe: %s (%d)" % [name, l, c.width(l)])
		await wait(0.5)
		check(not c.typed(), "%s %d: o texto escreve-se aos poucos" % [name, i])
		await key(KEY_SPACE)
		check(c.typed() and c.k == i, "%s %d: o primeiro [Space] mostra o texto todo" % [name, i])
		if out:
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("%s/%s_%d.png" % [out, name, i + 1])
		await key(KEY_SPACE)
	check(monitor().playing == null, name + ": acaba depois da última")


func night(difficulty: String) -> Node2D:
	load("res://main.gd").picked = difficulty
	paused = false
	change_scene_to_file(LEVEL)
	await wait(0.5)
	return current_scene


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	out = args[0] if args else ""
	change_scene_to_file(LEVEL)
	await wait(1.0)
	await key(KEY_ENTER)
	check(monitor().playing != null and monitor().playing.k == 0, "START SHIFT abre a intro na primeira imagem")
	await watch("intro", 7)
	await wait(4.0)
	check(current_scene.get_node("HUD").offset == Vector2.ZERO, "depois da intro a câmara recua até à secretária")
	check(monitor().get_children().any(func(c): return "levels" in c), "e aparece a escolha da noite")

	var Main = load("res://main.gd")
	Main.picked = ""
	Main.titled = false
	paused = false
	change_scene_to_file(LEVEL)
	await wait(1.0)
	await key(KEY_ENTER)
	check(monitor().playing == null, "a intro só passa da primeira vez")

	var m: Node2D = await night("High Risk, High Reward")
	m._end("HEIST COMPLETE!\nx")
	await wait(0.5)
	check(monitor().playing == null and not monitor()._card.visible, "antes do final vê-se a câmara, sem cartão")
	await wait(1.0)
	check(monitor().playing.frames[2].pieces.size() == m.targets.size(), "o jornal mostra as peças desta noite")
	await watch("win", 3)
	check(monitor()._card.visible, "o cartão aparece depois da cutscene")
	m = await night("Like Taking Candy from a Baby")
	m._end("HEIST COMPLETE!\nx")
	await wait(1.5)
	await watch("win_candy", 3)

	for t in [["busted_cover", "BUSTED!\nYour cover is blown."], ["busted_partner", "BUSTED!\nYour partner was caught while a guard was with you."],
			["busted_locker", "BUSTED!\nThe real night guard broke out of the locker."]]:
		m = await night("Just Another Tuesday")
		m.guard_at_door(m.get_node("Guards").get_children()[-1])
		m._end(t[1])
		await wait(1.5)
		await watch(t[0], 2)
	m = await night("Just Another Tuesday")
	for k in [KEY_F5, KEY_F6, KEY_F7, KEY_F8]:
		await key(k)
	check(not m.over, "F5-F8 não acabam a noite no jogo real")
	for g in m.get_node("Guards").get_children() + m.get_node("Reserve").get_children():  # todos os nomes cabem
		m.room_guard = g
		for text in ["BUSTED!\nYour cover is blown.", "BUSTED!\nYour partner was caught while a guard was with you."]:
			for f in monitor().ending(text):
				for l: String in f.text:
					check(load("res://art/gallery_test/cutscene.gd").width(l) <= 296, "não cabe: " + l)
	m.room_guard = null
	for name in ["Marge", "Dolores", "Walt", "Rookie"]:  # a luz da cena tem de sair de uma lanterna
		var f: Dictionary = monitor().ending("EMPTY POCKETS")[0]
		check(not f.guard.resource_path.contains(name.to_lower()), "a lanterna não é de %s" % name)
		for g in m.get_node("Guards").get_children():
			if g.guard_name == name:
				g.global_position = m.accomplice.global_position
				check(not monitor().ending("EMPTY POCKETS")[0].guard.resource_path.contains(name.to_lower()), "%s está mais perto mas não tem lanterna" % name)
	m._end("EMPTY POCKETS\nYour partner was caught. You slip away with nothing.")
	await wait(1.5)
	await watch("empty", 3)

	m = await night("Just Another Tuesday")
	m._end("BUSTED!\nYour cover is blown.")
	await wait(2.0)
	await key(KEY_ESCAPE)
	check(monitor().playing == null and current_scene == m, "[Esc] salta a cutscene sem voltar ao título")
	m = await night("Just Another Tuesday")
	m._end("BUSTED!\nYour cover is blown.")
	await wait(2.0)
	await key(KEY_R)
	await wait(0.5)
	check(not current_scene.over and monitor().playing == null, "[R] a meio recomeça a noite")
	m = current_scene
	m._end("BUSTED!\nYour cover is blown.")
	await wait(0.3)
	await key(KEY_R)
	await wait(2.0)
	check(not current_scene.over and monitor().playing == null, "[R] antes da cutscene também, e ela não aparece na noite nova")
	print("cutscenes: ", "OK" if fails == 0 else "%d falhas" % fails)
	quit(1 if fails else 0)
