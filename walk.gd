extends CharacterBody3D

const SPEED := 1.94
# Click the left stick to run. It lasts until the stick is let go. A click
# just before pushing the stick still counts.
const SPRINT := 3.
const SPRINT_GRACE := .4
const TURN := 1.76
const DEADZONE := 0.16

@onready var origin: XROrigin3D = $Origin
@onready var head: XRCamera3D = $Origin/Head
@onready var left: XRController3D = $Origin/Left
@onready var right: XRController3D = $Origin/Right
var immersive := false
var travel := Vector3.ZERO
var sprinting := false
var sprint_grace := 0.
var spawn: Transform3D
# Off the end of the jetty or the cliff at Morrow Head: the sea closes over you, and you come
# to on the beach, badly hurt.
const SEA := -13.1
const WASHED_UP := Vector3(-40.5, -11.4, 279.5)
const HARD_LANDING := 9.
@onready var vitals: Node = $Origin/Head/Vitals
var falling := 0.

func _ready() -> void:
    spawn = transform
    vitals.down.connect(_wash_up)
    if DisplayServer.get_name() != "headless" and not "--script" in OS.get_cmdline_args():
        for source in [%Music, %Timbers, %Hearth, %Escapement]:
            source.play()
    var xr := XRServer.find_interface("OpenXR") as OpenXRInterface
    immersive = xr != null and xr.is_initialized()
    if immersive:
        get_viewport().use_xr = true
        DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
        xr.session_focussed.connect(_request_refresh.bind(xr))
        left.button_pressed.connect(_left_pressed)
    else:
        head.position.y = 1.64
        Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func _request_refresh(xr: OpenXRInterface) -> void:
    for hz in xr.get_available_display_refresh_rates():
        if is_equal_approx(hz,72.0):
            xr.display_refresh_rate = hz
            break

func _left_pressed(button: StringName) -> void:
    if button == &"primary_click":
        sprinting = true
        sprint_grace = SPRINT_GRACE

func _unhandled_input(event: InputEvent) -> void:
    if immersive:
        return
    if event.is_action_pressed("ui_cancel"):
        Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
    elif event is InputEventMouseButton and event.pressed:
        Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
    elif event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
        rotate_y(-event.relative.x * .002)
        head.rotation.x = clampf(head.rotation.x - event.relative.y * .002, -1.49, 1.49)

func stick(v: Vector2) -> Vector2:
    return v.normalized() * clampf((v.length() - DEADZONE) / (1.0 - DEADZONE),0.,1.)

func _physics_process(delta: float) -> void:
    var move := Vector2.ZERO
    var turn := 0.
    if immersive:
        move = stick(left.get_vector2("primary"))
        turn = stick(right.get_vector2("primary")).x
    else:
        move.x = float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A))
        move.y = float(Input.is_physical_key_pressed(KEY_W)) - float(Input.is_physical_key_pressed(KEY_S))
        move = move.limit_length()
        turn = Input.get_axis("ui_left","ui_right")
    sprint_grace -= delta
    if move.length() < .1 and sprint_grace <= 0.:
        sprinting = false
    walk(move * (SPRINT if sprinting else 1.),turn,delta)

func walk(move: Vector2, turn: float, delta: float) -> void:
    # Follow room-scale steps with the capsule. Counter-translate the tracking
    # origin so a real step is included only once, and turn around the head.
    var offset := head.global_position - global_position
    offset.y = 0
    origin.global_position -= offset
    rotate_y(-turn * TURN * delta)
    var forward := -head.global_basis.z
    forward.y = 0
    forward = forward.normalized()
    var target := (forward * move.y + forward.cross(Vector3.UP) * move.x) * SPEED
    travel = travel.move_toward(target, 10.5 * delta)
    var vert := velocity.y
    velocity = travel + offset / delta
    velocity.y = minf(0.,vert) - 12.0 * delta
    falling = maxf(falling, -velocity.y)
    move_and_slide()
    var coast := position.z > 196. and position.x > -110.
    if is_on_floor():
        if falling > HARD_LANDING and coast:
            vitals.hurt((falling - HARD_LANDING) * 12.)
        falling = 0.
    if coast and position.y < SEA - 1.15:
        velocity = Vector3(0., -.6, 0.)
        travel = Vector3.ZERO
        falling = 0.
        if not vitals.is_down():
            vitals.hurt(vitals.MAX)
    elif position.y < -4. and not coast:
        transform = spawn
        _jumped()
        velocity = Vector3.ZERO
        travel = Vector3.ZERO

## The view is black. Only the coast moves you: anywhere else you get up where you fell.
func _wash_up() -> void:
    if position.z > 196. and position.x > -110. and position.y < 1.5:
        position = WASHED_UP
        _jumped()
        velocity = Vector3.ZERO
        travel = Vector3.ZERO
        falling = 0.

## The headset must not smear one place into the other between frames.
func _jumped() -> void:
    if immersive and Engine.has_singleton("OpenXRFbSpaceWarpExtension"):
        Engine.get_singleton("OpenXRFbSpaceWarpExtension").skip_space_warp_frame()
