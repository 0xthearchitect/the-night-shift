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


func _draw_title() -> void:
	if target and not stolen:
		var font := ThemeDB.fallback_font
		var w := font.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
		_title_node.draw_string(font, Vector2(-w / 2, 6.0 - art.get_height()), title, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(1, 1, 0.6))
