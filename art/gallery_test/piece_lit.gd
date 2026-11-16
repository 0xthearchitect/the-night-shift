extends "res://piece.gd"
# Teste da Great Gallery: peça com arte; o expositor vazio mostra-se depois do roubo.

@export var art: Texture2D
@export var art_empty: Texture2D

# O título vai num nó à parte: tem de ficar por cima das colunas e fora da noite.
var _title_node := Node2D.new()


func _ready() -> void:
	super()
	_title_node.z_index = 2
	var unlit := CanvasItemMaterial.new()
	unlit.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	_title_node.material = unlit
	_title_node.draw.connect(_draw_title)
	add_child(_title_node)


func _draw() -> void:
	var tex := art_empty if stolen else art
	draw_texture(tex, Vector2(-tex.get_width() / 2.0, 8.0 - tex.get_height()))
	_title_node.queue_redraw()


func _process(_delta: float) -> void:
	if target and not stolen:
		_title_node.queue_redraw()  # a indicação de [E] depende de onde está o cúmplice


func _draw_title() -> void:
	if target and not stolen:
		var font := ThemeDB.fallback_font
		var top := 6.0 - art.get_height()
		var w := font.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
		preload("res://guard.gd").outlined(_title_node, Vector2(-w / 2, top), title, Color(1, 1, 0.6))
		var acc: Node2D = owner.accomplice
		if not acc.stealing and not owner.over and owner.piece_near(acc.global_position) == self:
			var hint := "[E] steal"
			w = font.get_string_size(hint, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
			preload("res://guard.gd").outlined(_title_node, Vector2(-w / 2, top - 10), hint, Color("dcebe0"))
