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
}
const TORCH := {"down": Vector2(9, -2), "up": Vector2(-9, -7), "side": Vector2(15, -8)}  # onde está a lente no Frank; de costas é a outra mão
const BUILD := {  # ombros mais largos (x) e pernas mais compridas (y) que o Frank mudam a lente; tem de bater com tools/guards48.py
	"marge": Vector2(1, 0), "pearl": Vector2(0, 1), "gus": Vector2(-1, 2), "rookie": Vector2(0, -2),
	"dolores": Vector2(-1, -1), "night_owl": Vector2(-1, 1), "big_tony": Vector2(2, 2),
}
const TURN_MARGIN := 1.2  # a varrer na diagonal, sem isto o sprite ficava a saltar entre direções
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
var _last := Vector2.ZERO
var _moving := false
var _face := "down"
var _t := 0.0


func _ready() -> void:
	super()
	var id := guard_name.to_lower().replace(" ", "_")
	sheet = load("res://art/gallery_test/guards/%s.png" % id)
	_build = BUILD.get(id, Vector2.ZERO)
	_beam = Beam.new()
	_beam.z_as_relative = false
	_beam.z_index = 2  # por cima de tudo o que a luz toca: lê o ecrã e devolve-lhe a cor
	var m := ShaderMaterial.new()
	m.shader = BEAM_SHADER
	m.set_shader_parameter("night", NIGHT)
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


func _turn() -> void:
	var x := absf(facing.x)
	var y := absf(facing.y)
	if _face == "side":
		if y > x * TURN_MARGIN:
			_face = "down" if facing.y > 0 else "up"
	elif x > y * TURN_MARGIN:
		_face = "side"
	elif y > 0:
		_face = "down" if facing.y > 0 else "up"
	if _face == "side" and x > 0.01:
		flip = facing.x < 0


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
	var wider: float = {"down": _build.x, "up": -_build.x, "side": 0.0}[_face]
	var apex: Vector2 = TORCH[_face] + Vector2(wider, -_build.y)
	var mirrored := flip and _face == "side"  # só o desenho de lado é que se espelha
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
	var side := _face == "side"
	if side and flip:
		draw_set_transform(Vector2.ZERO, 0.0, Vector2(-1, 1))
	# de lado o corpo está na coluna 22, porque a lanterna pesa à direita
	var src := Rect2(_frame() * CELL, ANIMS[anim][0] * CELL, CELL, CELL)
	draw_texture_rect_region(sheet, Rect2(-22 if side else -24, TOP, CELL, CELL), src)
	draw_set_transform(Vector2.ZERO)
