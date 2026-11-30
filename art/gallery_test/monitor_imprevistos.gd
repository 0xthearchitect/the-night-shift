extends "res://art/gallery_test/monitor.gd"
# Surprises on the monitor: broken camera and blackout on the glass, the watchman's deadline in the corner of the feed.

var _over := Control.new()  # above the glass, like the end card


func _ready() -> void:
	super()
	_over.position = FEED.position
	_over.size = FEED.size
	_over.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_over.draw.connect(_draw_surprises)
	add_child(_over)


func _process(delta: float) -> void:
	super(delta)
	var main: Node2D = owner
	var label: String = main.cam_label(_room).to_upper()
	var n := 0.0
	if main.blackout > 0.0:
		n = 1.0
		label += "  NO SIGNAL"
	elif _room == main.broken_room:
		n = 0.7 if _reduced() else 0.7 + 0.25 * float(int(_t * 9.0) % 3 == 0)  # in fits and starts, sometimes you can barely see anything
		label += "  WEAK SIGNAL"
	if n > _noise and not main.over:
		_crt.material.set_shader_parameter("noise", n)
	_cam.text = label
	_over.queue_redraw()


func _draw_surprises() -> void:
	var main: Node2D = owner
	if main.over:
		return
	if main.blackout > 0.0:
		var lines := ["POWER FAILURE", "BACKUP IN %ds" % ceili(main.blackout)]
		var box := Rect2(FEED.size / 2 - Vector2(60, 16), Vector2(120, 32))
		_over.draw_rect(box, LIT)  # 1 px border: draw_rect's outline falls between pixels
		_over.draw_rect(box.grow(-1), Color("0a120e"))
		for i in lines.size():
			var w := FONT.get_string_size(lines[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
			_over.draw_string(FONT, Vector2(floorf(box.get_center().x - w / 2), box.position.y + 14 + i * 11), lines[i],
					HORIZONTAL_ALIGNMENT_LEFT, -1, 8, ALARM if i == 0 else OSD)
	if main.wake_left >= 0.0 and (main.wake_left > 30.0 or int(_t * 2.0) % 2 == 0):  # blinks in the last 30 s
		var s := ceili(main.wake_left)
		var text := "LOCKER %d:%02d" % [s / 60, s % 60]
		var w := FONT.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
		_over.draw_string(FONT, Vector2(FEED.size.x - MARGIN - w, MARGIN + TEXT_H + CAP), text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, ALARM)
