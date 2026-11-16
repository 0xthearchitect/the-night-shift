extends "res://guard.gd"
# Teste da Great Gallery: cada guarda com as suas animações (art/guards/<nome>.pxo) e lanterna que ilumina de verdade.
# Só a aparência muda; a deteção continua toda no guard.gd.
# As folhas saem de: python3 tools/pxo_sheet.py art/guards/<nome>.pxo art/gallery_test/guards/<nome>.png

const BEAM_SHADER := preload("res://art/gallery_test/beam.gdshader")
const CELL := 48
const FPS := 12.0
const TOP := -40  # os pés ficam 5 px abaixo da origem
const ANIMS := {  # linha da folha e número de frames
	"idle_down": [0, 24], "idle_up": [1, 24], "idle_side": [2, 24],
	"walk_down": [3, 8], "walk_up": [4, 8], "walk_side": [5, 8],
	"alert_down": [6, 9], "alert_up": [7, 9], "alert_side": [8, 9],
	# três quartos, virado à direita; só quem já as tem desenhadas (a folha é mais alta)
	"idle_ddown": [9, 24], "idle_dup": [10, 24], "walk_ddown": [11, 8], "walk_dup": [12, 8], "alert_ddown": [13, 9], "alert_dup": [14, 9],
}
const TORCH := {"down": Vector2(9, -2), "up": Vector2(-9, -7), "side": Vector2(15, -8), "ddown": Vector2(17, -4), "dup": Vector2(5, -12)}  # onde está a lente no Frank; de costas é a outra mão, e na diagonal de costas a luz sai à frente dele, junto ao ombro
const BUILD := {  # ombros mais largos (x) e pernas mais compridas (y) que o Frank mudam a lente; tem de bater com tools/guards48.py
	"marge": Vector2(1, 0), "pearl": Vector2(0, 1), "gus": Vector2(-1, 2), "rookie": Vector2(0, -2),
	"dolores": Vector2(-1, -1), "night_owl": Vector2(-1, 1), "big_tony": Vector2(2, 2),
}
# Ângulo do desenho (0 = direita, 90 = baixo), vista e se se espelha. Sem diagonais ficam só as quatro retas.
const DIRS := [[0.0, "side", false], [45.0, "ddown", false], [90.0, "down", false], [135.0, "ddown", true],
	[180.0, "side", true], [-135.0, "dup", true], [-90.0, "up", false], [-45.0, "dup", false]]
const TURN_MARGIN := 5.0  # graus a mais antes de trocar: a varrer, sem isto o sprite ficava a saltar entre direções
const VIS_RAYS := 48
const PAST := 5.0  # a luz pinta um pouco do obstáculo onde bate; só visual
const NIGHT := Vector3(0.46, 0.58, 0.50)  # tem de ser a cor do CanvasModulate do nível


class Beam extends Node2D:
	var fan := PackedVector2Array()

	func _draw() -> void:
		var c := Color.WHITE
		for k in range(1, fan.size() - 1):
			draw_primitive([fan[0], fan[k], fan[k + 1]], [c, c, c], [])


var sheet: Texture2D
var _build := Vector2.ZERO
var _beam: Beam
var anim := "idle_down"
var flip := false
var caught_thief := false
var covered := false  # algo à frente dele (over_fade.gd): aí a luz dele pode pintar-lhe o corpo
var _last := Vector2.ZERO
var _moving := false
var _face := "down"
var _diag := false
var _t := 0.0


func _ready() -> void:
	super()
	var id := guard_name.to_lower().replace(" ", "_")
	sheet = load("res://art/gallery_test/guards/%s.png" % id)
	_build = BUILD.get(id, Vector2.ZERO)
	_diag = sheet.get_height() > 9 * CELL
	_beam = Beam.new()
	_beam.z_as_relative = false
	_beam.z_index = 2  # por cima de tudo o que a luz toca: lê o ecrã e devolve-lhe a cor
	var m := ShaderMaterial.new()
	m.shader = BEAM_SHADER
	m.set_shader_parameter("night", NIGHT)
	m.set_shader_parameter("own_sheet", sheet)
	_beam.material = m
	add_child(_beam)


func _physics_process(delta: float) -> void:
	super(delta)
	_moving = global_position != _last
	_last = global_position


func _process(delta: float) -> void:
	_turn()
	var next: String = ("alert_" if caught_thief else "walk_" if _moving and not owner.over else "idle_") + _face
	if next != anim:
		if not (next.begins_with("walk") and anim.begins_with("walk")):  # virar não recomeça o passo
			_t = 0.0
		anim = next
	_t += delta
	queue_redraw()
	var mirrored := flip and _face not in ["down", "up"]
	var x := _sprite_x()
	var m: ShaderMaterial = _beam.material
	m.set_shader_parameter("own_src", Vector4(_frame() * CELL, ANIMS[anim][0] * CELL, CELL, CELL))
	m.set_shader_parameter("own_at", global_position.round() + Vector2(-x - CELL if mirrored else x, TOP))
	m.set_shader_parameter("own_flip", mirrored)
	m.set_shader_parameter("own_mask", not covered)


# o corpo está na coluna 22 de lado e 23 nas diagonais, porque a lanterna pesa à direita
func _sprite_x() -> int:
	return {"side": -22, "ddown": -23, "dup": -23}.get(_face, -24)


func _turn() -> void:
	if facing.length() < 0.01:
		return
	var dirs := DIRS if _diag else DIRS.filter(func(d): return not d[1].begins_with("d") or d[1] == "down")
	var half := 180.0 / dirs.size()
	var now := facing.angle()
	for d in dirs:  # continua na mesma vista enquanto a luz não sair dela com folga
		if d[1] == _face and (d[2] == flip or _face in ["down", "up"]):
			if absf(angle_difference(deg_to_rad(d[0]), now)) <= deg_to_rad(half + TURN_MARGIN):
				return
	var best: Array = dirs[0]
	for d in dirs:
		if absf(angle_difference(deg_to_rad(d[0]), now)) < absf(angle_difference(deg_to_rad(best[0]), now)):
			best = d
	_face = best[1]
	if _face not in ["down", "up"]:
		flip = best[2]


func _frame() -> int:
	var n: int = ANIMS[anim][1]
	return mini(int(_t * FPS), n - 1) if anim.begins_with("alert") else int(_t * FPS) % n


func _look() -> void:
	var was_over: bool = owner.over
	super()
	if owner.over and not was_over:
		caught_thief = true  # no fim só quem o apanhou reage
	var space := get_world_2d().direct_space_state
	var half := deg_to_rad(fov_deg) / 2.0
	var r := sight()
	var wider: float = {"down": _build.x, "up": -_build.x, "side": 0.0, "ddown": _build.x, "dup": -_build.x}[_face]
	var apex: Vector2 = TORCH[_face] + Vector2(wider, -_build.y)
	var mirrored := flip and _face not in ["down", "up"]  # de frente e de costas não se espelha
	var fan := PackedVector2Array([Vector2(-apex.x if mirrored else apex.x, apex.y)])  # só o desenho: vê a partir da origem
	for k in VIS_RAYS + 1:
		var dir := facing.rotated(lerpf(-half, half, float(k) / VIS_RAYS))
		var end := global_position + dir * r
		var hit := _ray(space, end)
		fan.append(hit - global_position + (dir * PAST if hit != end else Vector2.ZERO))
	_beam.fan = fan
	_beam.queue_redraw()
	var m: ShaderMaterial = _beam.material
	m.set_shader_parameter("facing", facing)
	m.set_shader_parameter("beam_range", r)
	m.set_shader_parameter("half_angle", half)


func _draw() -> void:
	if flip and _face not in ["down", "up"]:
		draw_set_transform(Vector2.ZERO, 0.0, Vector2(-1, 1))
	var src := Rect2(_frame() * CELL, ANIMS[anim][0] * CELL, CELL, CELL)
	draw_texture_rect_region(sheet, Rect2(_sprite_x(), TOP, CELL, CELL), src)
	draw_set_transform(Vector2.ZERO)
	draw_notice(Vector2(0, TOP + 6))
