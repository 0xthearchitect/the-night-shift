extends "res://accomplice.gd"
# Teste da Great Gallery: troca o quadrado laranja pelas animações de art/thief_anim_48.pxo.
# Só a aparência muda; movimento, colisão e deteção continuam no accomplice.gd.
# A folha sai de: python3 tools/pxo_sheet.py art/thief_anim_48.pxo art/gallery_test/thief_48.png

const SHEET := preload("res://art/gallery_test/thief_48.png")
const CELL := 48
const FPS := 12.0
const TOP := -40  # os pés ficam 5 px abaixo da origem
const ANIMS := {  # linha da folha e número de frames
	"idle_down": [0, 36], "idle_up": [1, 18], "idle_side": [2, 18],
	"walk_down": [3, 8], "walk_up": [4, 8], "walk_side": [5, 8],
	"steal": [6, 21], "busted": [7, 7], "busted_loop": [8, 6], "victory": [9, 13],
	# três quartos, virado à direita: de frente (ddown) e de costas (dup)
	"idle_ddown": [10, 18], "idle_dup": [11, 18], "walk_ddown": [12, 8], "walk_dup": [13, 8],
}

var anim := "idle_down"
var flip := false
var _face := "down"
var _t := 0.0


func _process(delta: float) -> void:
	var next := _wanted()
	if next == "busted" and anim == "busted_loop":
		next = anim
	if next != anim:
		if not (next.begins_with("walk") and anim.begins_with("walk")):  # virar não recomeça o passo
			_t = 0.0
		anim = next
	_t += delta
	if anim == "busted" and _t * FPS >= ANIMS.busted[1]:
		anim = "busted_loop"
		_t = 0.0
	queue_redraw()


func _wanted() -> String:
	var main := owner
	if main.over:
		return "victory" if main.get_node("HUD/Msg").text.begins_with("HEIST") else "busted"
	if stealing:
		_face = "side"
		flip = stealing.global_position.x < global_position.x
		return "steal"
	if velocity == Vector2.ZERO or main.unwatched_acc():
		return "idle_" + _face
	# oito direções, como os guardas: a diagonal é a que fica a menos de 22,5 graus
	var a := absf(rad_to_deg(velocity.angle()))  # 0 direita, 90 baixo/cima, 180 esquerda
	if a < 22.5 or a > 157.5:
		_face = "side"
	elif a > 67.5 and a < 112.5:
		_face = "down" if velocity.y > 0 else "up"
	else:
		_face = "ddown" if velocity.y > 0 else "dup"
	if _face != "down" and _face != "up":
		flip = velocity.x < 0
	return "walk_" + _face


func _frame() -> int:
	var n: int = ANIMS[anim][1]
	if anim == "steal":
		return mini(int(_steal_t / STEAL_TIME * n), n - 1)
	if anim == "victory":
		return mini(int(_t * FPS), n - 1)
	return int(_t * FPS) % n


func _draw() -> void:
	var side := anim.ends_with("side") or anim == "steal"
	if (side or anim.ends_with("ddown") or anim.ends_with("dup")) and flip:
		draw_set_transform(Vector2.ZERO, 0.0, Vector2(-1, 1))
	# de lado o corpo está na coluna 26, porque a bolsa pesa à esquerda
	var src := Rect2(_frame() * CELL, ANIMS[anim][0] * CELL, CELL, CELL)
	draw_texture_rect_region(SHEET, Rect2(-26 if side else -24, TOP, CELL, CELL), src)
	draw_set_transform(Vector2.ZERO)
	if stealing and not owner.over:
		draw_rect(Rect2(-8, 8, 16, 3), Color.BLACK)
		draw_rect(Rect2(-8, 8, 16 * _steal_t / STEAL_TIME, 3), Color(1, 0.9, 0.3))
