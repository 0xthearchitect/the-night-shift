extends "res://art/gallery_test/accomplice_lit.gd"
# Teste dos mini-jogos: numa peça com mini-jogo não há barra; quem manda no roubo é a peça.
# Com uma escultura nos braços anda mais devagar e só [Q] a pousa.

var carrying: Node2D = null


func _mini() -> bool:
	return stealing != null and stealing.has_method("is_mini") and stealing.is_mini()


func _physics_process(delta: float) -> void:
	var main := owner
	if main.over:
		return
	if carrying:
		_carry(delta)
		return
	if not _mini():
		var before := stealing
		super(delta)
		if stealing and stealing != before and stealing.has_method("begin") and not stealing.begin(self):
			stealing = null
		return
	if _back_to_cam():
		return
	if Input.is_action_just_pressed("let_go"):
		stealing = null
	elif stealing.play(delta):
		main.steal(stealing)
		stealing = null


# Noutra câmara o mini-jogo espera; WASD volta à dele, como a andar.
func _back_to_cam() -> bool:
	var main := owner
	if not main.unwatched_acc():
		return false
	if not main.map.visible and main.room_phase != "talking" \
			and Input.get_vector("move_left", "move_right", "move_up", "move_down") != Vector2.ZERO:
		main.active_room = main.room_of(global_position)
	return true


func _carry(delta: float) -> void:
	var main := owner
	velocity = Vector2.ZERO
	if _back_to_cam():
		return
	if Input.is_action_just_pressed("let_go"):
		carrying.put_down(global_position)
		return
	velocity = Input.get_vector("move_left", "move_right", "move_up", "move_down") * SPEED * carrying.CARRY_SPEED
	if velocity != Vector2.ZERO:
		main.guiding = true
	move_and_slide()
	carrying.wobble(delta, get_real_velocity())
	var r: Vector2i = main.room_of(global_position)
	if r != main.active_room:
		main.active_room = r


func _wanted() -> String:
	if _mini() and not owner.over and stealing.kind == "safe":
		_face = "up"
		return "idle_up"  # de costas, à porta do cofre
	return super()


func _frame() -> int:
	if anim == "steal" and _mini():
		return 9  # o braço esticado até à peça
	return super()


func _draw() -> void:
	if not _mini():
		super()
		return
	var side := anim == "steal"
	if side and flip:
		draw_set_transform(Vector2.ZERO, 0.0, Vector2(-1, 1))
	var src := Rect2(_frame() * CELL, ANIMS[anim][0] * CELL, CELL, CELL)
	draw_texture_rect_region(SHEET, Rect2(-26 if side else -24, TOP, CELL, CELL), src)
