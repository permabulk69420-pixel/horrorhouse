extends "carry.gd"
## The two guns. Each holds a few rounds and clicks when it is empty. rig.gd loads them.
const Pulse := preload("pulse.gd")
const ART := [preload("props/kite/visual.glb"), preload("props/jackal/visual.glb")]
const COLORS := [preload("props/kite/color.jpg"), preload("props/jackal/color.png")]
const NORMALS := [preload("props/kite/normal.png"), preload("props/jackal/normal.png")]
const FINISH := [preload("props/kite/mr.png"), preload("props/jackal/mr.png")]
const SHIFT := preload("audio/shift.wav")
const LOCK := preload("audio/lock.wav")
const DRY := preload("audio/dry.wav")
const FEED := [preload("audio/magazine.wav"), preload("audio/shell.wav")]
const TITLES := ["Kite pistol", "Jackal shotgun"]
const CYCLE_TIME := .39
# Recoil: how far the muzzle flips up (radians) and the gun comes back (metres), per gun.
const KICK := [Vector2(.1, .016), Vector2(.15, .026)]
const KICK_TIME := .13
# Rounds a full gun holds, and what is in it at the start.
const HOLDS := [10, 5]
const START := [6, 2]
# Where the ammo goes in: under Kite's grip, and the port in front of Jackal's trigger.
const PORT := [Vector3(0., -.07, .012), Vector3(0., .02, -.17)]

@export_enum("Kite", "Jackal") var kind := 0
var fx: Node3D
var travel: Vector3
var pulse := Pulse.new()
var needs_cycle := false
var cooldown := 0.
var rest_display: Transform3D
var kick := 0.
var loaded := 0

func _ready() -> void:
    super()
    pose = kind
    title = TITLES[kind]
    slots = kind + 1
    loaded = START[kind]
    var paint := Hand.surface(COLORS[kind], NORMALS[kind], FINISH[kind], false)
    paint.set_shader_parameter("pickup", true)
    _dress(ART[kind].instantiate(), paint)
    rest_display = display.transform
    fx = display.get_node("FX")
    contact = display.get_node("Secondary")
    slider = display.get_node_or_null("Slider")
    if slider:
        slider.material_override = display.material_override
        slider.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        travel = display.get_node("Travel").position
        contact.reparent(slider, true)
    add_child(pulse)

## Put rounds in, up to what it holds. Returns how many went in.
func reload(rounds: int) -> int:
    var taken := mini(rounds, HOLDS[kind] - loaded)
    if taken > 0:
        loaded += taken
        _sound(FEED[kind])
    return taken

func animate_cycle() -> void:
    if slider and cycle_time <= 0.:
        cycle_time = CYCLE_TIME

func slide(fraction: float) -> void:
    if not slider:
        return
    slider.position = travel * clampf(fraction, 0., 1.)
    if fraction >= .88 and not at_end:
        at_end = true
        _sound(SHIFT)
    elif fraction <= .16 and at_end:
        at_end = false
        needs_cycle = false
        _sound(LOCK)

func tick(delta: float) -> void:
    super(delta)
    if kick > 0.:
        # Flip up and back about the grip, then settle.
        kick = maxf(0., kick - delta / KICK_TIME)
        var ease := kick * kick
        display.transform = Transform3D(Basis(Vector3.RIGHT, KICK[kind].x * ease), Vector3(0., 0., KICK[kind].y * ease)) * rest_display
    cooldown = maxf(0., cooldown - delta)
    if cycle_time > 0.:
        cycle_time = maxf(0., cycle_time - delta)
        slide(.5 - .5*cos(TAU * cycle_time / CYCLE_TIME))

func activate() -> bool:
    if owner_hand < 0 or cooldown > 0. or cycle_time > 0.:
        return false
    if loaded <= 0:
        cooldown = .16
        _sound(DRY)
        return false
    if needs_cycle:
        return false
    if slider and slider.position.length() > travel.length()*.2:
        return false
    cooldown = .16
    needs_cycle = slider != null
    loaded -= 1
    # The pulse ends at the first game-world surface. Include the space
    # between the hand and the effect marker so it can't skip a nearby wall.
    var start := fx.global_position
    var end := start - global_basis.z*45.
    var ray := PhysicsRayQueryParameters3D.create(global_position, start, WORLD | PROPS | ENEMY)
    var space := get_world_3d().direct_space_state
    var hit := space.intersect_ray(ray)
    if hit:
        start = global_position
    else:
        ray.from = start
        ray.to = end
        hit = space.intersect_ray(ray)
    var struck := Pulse.WALL
    if hit:
        end = hit.position
        if hit.collider is RigidBody3D:
            hit.collider.apply_central_impulse(-global_basis.z * .52)
            struck = Pulse.LOOSE
        elif hit.collider.has_method("shot"):
            end = hit.collider.shot(hit.position, -global_basis.z, kind, fx.global_position.distance_to(hit.position))
            struck = Pulse.FLESH
    pulse.play(kind, fx.global_position, end, hit.get("normal", Vector3.ZERO), -global_basis.z, struck)
    kick = 1.
    return true
