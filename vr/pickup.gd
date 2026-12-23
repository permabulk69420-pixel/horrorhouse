extends "carry.gd"
## The two guns. Each holds a few rounds and clicks when it is empty. rig.gd loads them.
const Pulse := preload("pulse.gd")
const ART := [preload("props/kite/visual.glb"), preload("props/jackal/visual.glb")]
const COLORS := [preload("props/kite/color.jpg"), preload("props/jackal/color.png")]
const NORMALS := [preload("props/kite/normal.png"), preload("props/jackal/normal.png")]
const FINISH := [preload("props/kite/mr.png"), preload("props/jackal/mr.png")]
const UNLATCH := preload("audio/guns/pump_unlatch.ogg")
const OPEN := preload("audio/guns/pump_back.ogg")
const FORWARD := preload("audio/guns/pump_forward.ogg")
const LOCK := preload("audio/guns/pump_lock.ogg")
const DRY := preload("audio/dry.wav")
const FEED := [preload("audio/magazine.wav"), preload("audio/shell.wav")]
const TITLES := ["Kite pistol", "Jackal shotgun"]
const CYCLE_TIME := .46
# The pump opens this far through its stroke, and locks once it is back within this much.
const OPENS := .8
const LOCKS := .25
# Kite's slide: how far it is thrown back (metres), and how long until it is home (seconds).
const BLOWBACK := .036
const SLIDE_TIME := .11
# Jackal's pellets, and how far they spread per metre held in one hand and in two.
const PELLETS := 7
const SPREAD := [.055, .02]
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
# Where the pump is in its stroke, and where it shows. It springs home when it locks.
var stroke := 0.
var shown := 0.
var works: AudioStreamPlayer3D
var breech: MeshInstance3D
var thrown := 0.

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
        works = AudioStreamPlayer3D.new()
        works.volume_db = -5.
        works.max_distance = 20.
        works.max_polyphony = 2
        add_child(works)
    breech = display.get_node_or_null("Slide")
    if breech:
        breech.material_override = display.material_override
        breech.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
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
        needs_cycle = true
        cycle_time = CYCLE_TIME

## Work the pump. It is locked forward until the gun is fired, so a hand can rest on it and
## shoot. Then it has to come back and go home again.
func slide(fraction: float) -> void:
    if not slider or not needs_cycle:
        return
    var was := stroke
    stroke = clampf(fraction, 0., 1.)
    if at_end:
        if stroke <= LOCKS:
            at_end = false
            needs_cycle = false
            stroke = 0.
            _work(LOCK)
        elif stroke < .7 and was >= .7:
            _work(FORWARD)
    elif stroke >= OPENS:
        at_end = true
        _work(OPEN)
    elif stroke > .12 and was <= .12:
        _work(UNLATCH)
    _show_pump(.45)

func _show_pump(most: float) -> void:
    shown = move_toward(shown, stroke, most)
    slider.position = travel * shown

func _work(clip: AudioStream) -> void:
    works.stream = clip
    works.pitch_scale = randf_range(.96, 1.04)
    if DisplayServer.get_name() != "headless":
        works.play()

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
    elif slider and shown != stroke:
        _show_pump(delta / .035)
    if thrown > 0.:
        # Back in the first quarter, then forward on its spring.
        thrown = maxf(0., thrown - delta / SLIDE_TIME)
        breech.position.z = BLOWBACK * minf((1. - thrown) * 4., thrown / .75)

func activate() -> bool:
    if owner_hand < 0 or cooldown > 0. or cycle_time > 0.:
        return false
    if loaded <= 0:
        cooldown = .16
        _sound(DRY)
        return false
    if needs_cycle:
        return false
    cooldown = .16
    needs_cycle = slider != null
    loaded -= 1
    # Each round ends at the first game-world surface. Include the space
    # between the hand and the effect marker so it can't skip a nearby wall.
    var start := fx.global_position
    var ahead := -global_basis.z
    var ray := PhysicsRayQueryParameters3D.create(global_position, start, WORLD | PROPS | ENEMY)
    var space := get_world_3d().direct_space_state
    var blocked := space.intersect_ray(ray)
    var rounds := PELLETS if kind == 1 else 1
    var marks: Array[Dictionary] = []
    # Where the rounds met each body, so that it takes them as one hit.
    var bodies := {}
    ray.from = start
    for i in rounds:
        # The first goes down the middle and the rest in a ring round it.
        var way := ahead
        if i > 0:
            var off: Vector2 = Vector2.from_angle(TAU * (i + randf() * .8) / (rounds - 1)) * sqrt(randf_range(.12, 1.)) * SPREAD[int(braced)]
            way = (ahead + global_basis.x * off.x + global_basis.y * off.y).normalized()
        ray.to = start + way * 45.
        var hit := blocked if blocked else space.intersect_ray(ray)
        var mark := {at = hit.get("position", ray.to), normal = hit.get("normal", Vector3.ZERO), struck = Pulse.WALL}
        if hit and hit.collider is RigidBody3D:
            hit.collider.apply_central_impulse(way * .52 / rounds)
            mark.struck = Pulse.LOOSE
        elif hit and hit.collider.has_method("shot"):
            bodies.get_or_add(hit.collider, []).append(hit.position)
            mark.struck = Pulse.FLESH
        marks.append(mark)
    for body in bodies:
        var entry: Vector3 = body.shot(bodies[body], ahead, kind, rounds)
        for mark in marks:
            if mark.struck == Pulse.FLESH:
                mark.at = entry
    pulse.play(kind, start, marks, ahead)
    kick = 1.
    if breech:
        thrown = 1.
    return true
