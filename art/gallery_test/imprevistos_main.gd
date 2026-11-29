extends "res://art/gallery_test/minijogos_main.gd"
# Night surprises: one or two per night, nastier on harder difficulties.
# In levels/museum_imprevistos.tscn (test_keys) F1-F4 force each one: broken camera, new guard (restarts the night), blackout, the watchman waking up.

const WEIGHT := {"camera": 1, "rookie": 1, "blackout": 2, "watchman": 3}
const PLAN := {
	"Like Taking Candy from a Baby": [],
	"Just Another Tuesday": [1],
	"High Risk, High Reward": [1, 2],
	"You're Gonna Need a Lawyer": [2, 3],
}
const ROOKIE_START := 15.0  # suspicion you start the night with
const ROOKIE_RATE := 1.5  # with them at the door or in the room, suspicion goes up this many times faster
const BLACKOUT_TIME := 20.0
const BLACKOUT_AT := Vector2(45, 120)  # when in the night the power can go
const WAKE_AT := Vector2(60, 120)
const WAKE_DEADLINE := 180.0  # after the first thumps, until he gets out of the locker
const THUMP_EVERY := Vector2(4, 10)
const THUMP_HEARD := 8.0  # suspicion if a guard is in the room when he bangs
const SFX_THUMP := preload("res://audio/mg_locker.wav")  # from tools/minigame_sounds.py

@export var test_keys := false
static var force_rookie := false  # F2 in the test copy: the Rookie comes in when the night restarts
var surprises: Array = []
var broken_room := Vector2i(-99, -99)
var rookie: Node2D = null
var _sick := ""
var blackout := 0.0  # seconds left without cameras
var wake_left := -1.0  # the watchman's deadline; negative while he sleeps
var _due := {}  # surprise -> second of the night it starts
var _thump_t := 0.0
var _thump := AudioStreamPlayer.new()


func _ready() -> void:
	var d := difficulty if difficulty else picked
	for w: int in PLAN.get(d, []):
		var kinds := WEIGHT.keys().filter(func(k): return WEIGHT[k] == w and k not in surprises)
		surprises.append(kinds.pick_random())
	if force_rookie and "rookie" not in surprises:
		surprises.append("rookie")
	force_rookie = false
	if "rookie" in surprises:
		_swap_rookie(d)  # before super(): _trim and guard_brain already count them as tonight's guard
		if not rookie:  # nobody could call in sick without leaving a role empty, so the camera breaks instead
			surprises.erase("rookie")
			if "camera" not in surprises:
				surprises.append("camera")
	super()
	_thump.stream = SFX_THUMP
	add_child(_thump)
	var said := 0
	for k: String in surprises:
		if k in ["camera", "rookie"]:  # the ones at the start show one at a time so the news doesn't overlap
			_due[k] = 1.0 + said * 5.0
			said += 1
		elif k == "blackout":
			_due[k] = randf_range(BLACKOUT_AT.x, BLACKOUT_AT.y)
		else:
			_due[k] = randf_range(WAKE_AT.x, WAKE_AT.y)


func start(kind: String) -> void:
	if over:
		return
	match kind:
		"camera":
			var busy := targets.map(func(t): return room_of(t.global_position))
			var free := rooms.filter(func(r): return r not in busy and r != room_of(accomplice.global_position))
			broken_room = free.pick_random()
			news("CAM %02d is faulty tonight: the picture keeps breaking up." % cam_number(broken_room))
		"rookie":
			if rookie:
				add_suspicion(ROOKIE_START)
				news("%s called in sick. Rookie is covering and doesn't trust you yet." % _sick)
		"blackout":
			blackout = BLACKOUT_TIME
			news("Power failure! The cameras are down and the guards stand still.")
		"watchman":
			wake_left = WAKE_DEADLINE
			_thump_t = 0.0
			news("Thumps from locker 1: the real night guard is waking up!")


# One of tonight's guards calls in sick and the Rookie, who was only backup, takes their round.
func _swap_rookie(d: String) -> void:
	var rook := $Reserve.get_children().filter(func(g): return g.guard_name == "Rookie")
	if rook.is_empty():
		return
	var order := func(g: Node) -> int:
		var k := LEAVE_FIRST.find(g.guard_name)
		return k if k >= 0 else LEAVE_FIRST.size()
	var out: Array = $Guards.get_children()
	out.sort_custom(func(a, b): return order.call(a) < order.call(b))
	var kept: Array = out.slice(maxi(out.size() - DIFFICULTIES.get(d, {}).get("guards", out.size()), 0))
	# Only someone whose role stays covered can be missing: the Rookie is a runner and _trim keeps one of each.
	var can := kept.filter(func(g): return g.role == rook[0].role or kept.filter(func(o): return o.role == g.role).size() > 1)
	if can.is_empty():
		return
	var sick: Node2D = can.pick_random()
	rookie = rook[0]
	rookie.patrol = sick.patrol
	$Reserve.remove_child(rookie)
	$Guards.add_child(rookie)
	rookie.owner = self
	rookie.global_position = rookie._point(0)
	_sick = sick.guard_name
	$Guards.remove_child(sick)
	sick.queue_free()


func add_suspicion(x: float) -> void:
	if x > 0.0 and rookie and room_guard == rookie:
		x *= ROOKIE_RATE
	super(x)


func _physics_process(delta: float) -> void:
	super(delta)
	if over:
		return
	for k: String in _due.keys():  # using the night clock, since the tournament doesn't let timers run
		if elapsed >= _due[k]:
			_due.erase(k)
			start(k)
	if blackout > 0.0:
		blackout -= delta
		for g: Node2D in $Guards.get_children():  # in the dark they stop, but the flashlight still sees
			g._wait = maxf(g._wait, delta * 2.0)
		if blackout <= 0.0:
			news("The power is back.")
	if wake_left >= 0.0:
		wake_left -= delta
		_thump_t -= delta
		if _thump_t <= 0.0:
			# closer and closer together as he works himself loose
			_thump_t = lerpf(THUMP_EVERY.y, THUMP_EVERY.x, 1.0 - wake_left / WAKE_DEADLINE)
			_thump.play()
			if room_guard and room_phase in ["waiting", "talking"]:
				add_suspicion(THUMP_HEARD)
				news("%s heard the thumps from the locker!" % room_guard.guard_name)
		if wake_left <= 0.0:
			_end("BUSTED!\nThe real night guard broke out of the locker.")


func _unhandled_input(e: InputEvent) -> void:
	if test_keys and e is InputEventKey and e.pressed and not e.echo and not over and e.keycode in [KEY_F1, KEY_F2, KEY_F3, KEY_F4]:
		if e.keycode == KEY_F2:
			force_rookie = true
			get_tree().reload_current_scene()
		else:
			start(["camera", "rookie", "blackout", "watchman"][e.keycode - KEY_F1])
		get_viewport().set_input_as_handled()
		return
	super(e)
