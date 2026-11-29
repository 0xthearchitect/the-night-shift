extends ColorRect
# Night scanlines; follows the camera as it jumps from room to room.

func _process(_delta: float) -> void:
	global_position = owner.get_node("Camera2D").position - size / 2.0
