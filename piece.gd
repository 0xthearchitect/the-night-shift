extends StaticBody2D
# Peça de museu. Só as escolhidas como objetivo têm marcador e podem ser roubadas.
# O expositor é sólido (camada 3), mas não tapa a visão: os raios dos guardas só veem a camada 1.

const SIZE := Vector2(14, 14)

@export var title := "Piece"

var target := false
var discovered := false  # um guarda já viu o expositor vazio
var stolen := false:
	set(v):
		stolen = v
		queue_redraw()


func _ready() -> void:
	collision_layer = 4
	collision_mask = 0
	var s := CollisionShape2D.new()
	s.shape = RectangleShape2D.new()
	s.shape.size = SIZE
	add_child(s)


func _draw() -> void:
	draw_rect(Rect2(-SIZE / 2, SIZE), Color(0.55, 0.45, 0.3))  # pedestal/expositor
	if stolen:
		return
	draw_rect(Rect2(-4, -4, 8, 8), Color(0.95, 0.8, 0.3))
	if target:
		var font := ThemeDB.fallback_font
		var w := font.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
		draw_string(font, Vector2(-w / 2, -10), title, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(1, 1, 0.6))
