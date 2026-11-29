extends Node2D
# Opening splash, two cards. First "a game by TheArchitect" at 1x: the triangle shows up alone, then the
# rest wipes in. Then the game's card at 4x: the partner's face, camera static, the CCTV monitor, with
# the name under it. Then the museum loads and shows its title screen. Any key or click skips it all.
# Art comes from tools/studio_logo.py and tools/icon.py.

const NEXT := "res://levels/museum.tscn"
const BG := Color("0d1117")  # the studio site's background
const STUDIO := preload("res://art/studio_logo.png")
const STUDIO_FRAMES := 12
const MARK := preload("res://art/logo_frames.png")
const MARK_SCALE := 4  # 332 x 172 of the 480 x 270 screen
const TIMES := [700, 350, 150, 350, 500, 70, 70, 70, 400, 400, 400, 400, 300, 70, 70, 70]  # ms, same order as tools/icon.py
const SNOW := [5, 13]  # first frame of each burst of static, where the camera switch sound goes

var _studio := Sprite2D.new()
var _mark := Sprite2D.new()
var _sfx := AudioStreamPlayer.new()
var _left := INF  # the mark waits for the studio card
var _done := false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS  # the museum's title pauses the tree, and coming back here must still play
	var size := get_viewport_rect().size
	var bg := ColorRect.new()  # not the clear colour: that would stick around into the museum
	bg.color = BG
	bg.size = size
	add_child(bg)

	_studio.texture = STUDIO
	_studio.hframes = STUDIO_FRAMES
	_studio.centered = false
	_studio.position = ((size - Vector2(STUDIO.get_width() / STUDIO_FRAMES, STUDIO.get_height())) / 2).floor()
	add_child(_studio)

	_mark.texture = MARK
	_mark.hframes = TIMES.size()
	_mark.scale = Vector2(MARK_SCALE, MARK_SCALE)
	_mark.centered = false
	_mark.position = ((size - Vector2(MARK.get_width() / TIMES.size(), MARK.get_height()) * MARK_SCALE) / 2).floor()
	_mark.modulate.a = 0.0
	add_child(_mark)
	add_child(_sfx)

	var t := create_tween()
	t.tween_callback(_play.bind(preload("res://audio/mg_tink.wav"), -10.0))  # the triangle shows up alone
	t.tween_interval(0.45)
	for i in range(1, STUDIO_FRAMES):
		t.tween_property(_studio, "frame", i, 0.0)
		t.tween_interval(0.05)
	t.tween_interval(1.3)
	t.tween_property(_studio, "modulate:a", 0.0, 0.4)
	t.tween_interval(0.3)
	t.tween_property(_mark, "modulate:a", 1.0, 0.3)
	t.tween_callback(_show.bind(0))


func _play(stream: AudioStream, db: float) -> void:
	_sfx.stream = stream
	_sfx.volume_db = db
	_sfx.play()


func _show(i: int) -> void:
	_mark.frame = i
	_left = TIMES[i] / 1000.0
	if i in SNOW:
		_play(preload("res://audio/sfx_cam.wav"), -12.0)  # same level the game uses


func _process(delta: float) -> void:
	_left -= delta
	if _left > 0.0:
		return
	if _mark.frame + 1 < TIMES.size():
		_show(_mark.frame + 1)
	else:
		_left = INF
		var t := create_tween()
		t.tween_property(_mark, "modulate:a", 0.0, 0.3)
		t.tween_callback(_finish)


func _unhandled_input(e: InputEvent) -> void:
	if (e is InputEventKey or e is InputEventMouseButton) and e.is_pressed():
		_finish()


func _finish() -> void:
	if _done:
		return
	_done = true
	get_tree().change_scene_to_file.call_deferred(NEXT)
