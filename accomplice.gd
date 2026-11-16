extends CharacterBody2D

const SPEED := 70.0
const STEAL_TIME := 1.75  # imóvel e sem cancelar; continua mesmo noutra câmara

var stealing: Node2D = null
var _steal_t := 0.0


func _physics_process(delta: float) -> void:
	var main := owner
	if main.over:
		return
	if stealing:
		_steal_t += delta
		if _steal_t >= STEAL_TIME:
			main.steal(stealing)
			stealing = null
		queue_redraw()
		return
	# Só se mexe se o jogador o estiver a ver (câmara dele, sem mapa, sem conversa).
	if main.unwatched_acc():
		# Uma direção noutra câmara salta para a dele: nunca se fica preso a carregar em WASD.
		if not main.map.visible and main.room_phase != "talking" \
				and Input.get_vector("move_left", "move_right", "move_up", "move_down") != Vector2.ZERO:
			main.active_room = main.room_of(global_position)
		return
	if Input.is_action_just_pressed("interact"):
		stealing = main.piece_near(global_position)
		if stealing:
			_steal_t = 0.0
			return
	velocity = Input.get_vector("move_left", "move_right", "move_up", "move_down") * SPEED
	if velocity != Vector2.ZERO:
		main.guiding = true  # com um guarda na sala, isto é "falar sozinho"
	move_and_slide()
	var r: Vector2i = main.room_of(global_position)
	if r != main.active_room:
		main.active_room = r  # a câmara acompanha-o para o bloco seguinte


func _draw() -> void:
	draw_rect(Rect2(-5, -5, 10, 10), Color(1, 0.55, 0.15))
	if stealing:
		draw_rect(Rect2(-8, 8, 16, 3), Color.BLACK)
		draw_rect(Rect2(-8, 8, 16 * _steal_t / STEAL_TIME, 3), Color(1, 0.9, 0.3))
