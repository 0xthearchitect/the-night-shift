extends ColorRect
# Linhas de varrimento da noite; segue a câmara, que salta de sala em sala.

func _process(_delta: float) -> void:
	global_position = owner.get_node("Camera2D").position - size / 2.0
