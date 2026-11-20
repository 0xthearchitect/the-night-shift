extends "res://art/gallery_test/minijogos_main.gd"
# Cópia de teste dos imprevistos (ideia.md, secção 15, ideia 2): um ou dois por noite, mais pesados a cada dificuldade.
# Na cópia de teste (test_keys), F1-F4 forçam cada um: câmara avariada, guarda novo (recomeça a noite), falha de luz, o vigia a acordar.

const WEIGHT := {"camera": 1, "rookie": 1, "blackout": 2, "watchman": 3}
const PLAN := {
	"Like Taking Candy from a Baby": [],
	"Just Another Tuesday": [1],
	"High Risk, High Reward": [1, 2],
	"You're Gonna Need a Lawyer": [2, 3],
}
const ROOKIE_START := 15.0  # suspeita com que se começa a noite
const ROOKIE_RATE := 1.5  # com ele à porta ou na sala, a suspeita sobe isto vezes mais
const BLACKOUT_TIME := 20.0
const BLACKOUT_AT := Vector2(45, 120)  # segundos da noite em que a luz pode falhar
const WAKE_AT := Vector2(60, 120)
const WAKE_DEADLINE := 180.0  # depois das primeiras pancadas, até ele sair do cacifo
const THUMP_EVERY := Vector2(4, 10)
const THUMP_HEARD := 8.0  # suspeita, se um guarda estiver na sala quando ele bate
const SFX_THUMP := preload("res://audio/mg_locker.wav")  # tools/minigame_sounds.py

@export var test_keys := false
static var force_rookie := false  # F2 no teste: o Rookie entra ao recomeçar a noite
var surprises: Array = []
var broken_room := Vector2i(-99, -99)
var rookie: Node2D = null
var _sick := ""
var blackout := 0.0  # segundos que faltam sem câmaras
var wake_left := -1.0  # prazo do vigia; negativo enquanto dorme
var _due := {}  # imprevisto -> segundo da noite em que começa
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
		_swap_rookie(d)  # antes do super: o _trim e o guard_brain já o contam como guarda da noite
		if not rookie:  # ninguém podia faltar sem deixar uma função vazia: fica a câmara avariada
			surprises.erase("rookie")
			if "camera" not in surprises:
				surprises.append("camera")
	super()
	_thump.stream = SFX_THUMP
	add_child(_thump)
	var said := 0
	for k: String in surprises:
		if k in ["camera", "rookie"]:  # os do início dizem-se um de cada vez, para as notícias não se taparem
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


# Um dos guardas que ficavam esta noite mete baixa e o Rookie, que só vinha de reforço, fica com a ronda dele.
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
	# Só falta quem não deixa uma função vazia: o Rookie é runner, e o _trim garante uma de cada.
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
	for k: String in _due.keys():  # pelo relógio da noite: o torneio não deixa correr temporizadores
		if elapsed >= _due[k]:
			_due.erase(k)
			start(k)
	if blackout > 0.0:
		blackout -= delta
		for g: Node2D in $Guards.get_children():  # às escuras param, mas a lanterna continua a ver
			g._wait = maxf(g._wait, delta * 2.0)
		if blackout <= 0.0:
			news("The power is back.")
	if wake_left >= 0.0:
		wake_left -= delta
		_thump_t -= delta
		if _thump_t <= 0.0:
			# cada vez mais seguidas, à medida que ele se solta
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
