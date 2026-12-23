extends Node3D
## A wardrobe door on its hinge. tools/pack.gd attaches this to each Wardrobe_ section of the
## estate. rig.gd grabs the knob and drags the door round the hinge. A released door coasts,
## slows and stops at its frame or at the widest swing the bake found clear of the room.

const CREAK := preload("audio/creak.wav")
const LATCH := preload("audio/latch.wav")
const RATTLE := preload("audio/rattle.wav")
# How far a locked door gives before the bolt catches.
const PLAY := .012
const FRICTION := 3.2
const MOST := 5.

var rest := 0.
var way := 1.
var limit := 1.6
var handle := Vector3.ZERO
var locked := false
var angle := 0.
# Where it was, and how long ago, when its speed was last taken.
var last := 0.
var since := 0.
var sampled := -1
var speed := 0.
var held := false
var grip_offset := 0.
var strain_cool := 0.
var creak_cool := 0.
var voice := AudioStreamPlayer3D.new()

func _ready() -> void:
    var swing: Dictionary = get_meta("swing")
    way = swing.sign
    limit = swing.limit
    locked = swing.locked
    handle = Vector3(swing.handle[0], swing.handle[1], swing.handle[2])
    rest = rotation.y
    voice.position = handle
    voice.unit_size = 2.5
    voice.max_distance = 16.
    add_child(voice)
    set_physics_process(false)

## The knob in world space.
func knob() -> Vector3:
    return global_transform * handle

func _hand_angle(point: Vector3) -> float:
    var v := (get_parent() as Node3D).global_transform.affine_inverse() * point - position
    return atan2(-v.z, v.x)

func grab(point: Vector3) -> void:
    held = true
    speed = 0.
    last = angle
    since = 0.
    grip_offset = angle_difference(_hand_angle(point), rotation.y)
    set_physics_process(true)

func release() -> void:
    held = false
    speed = clampf(speed, -MOST, MOST)

## Follow the hand round the hinge. Returns a haptic strength for the holding hand.
func drag(point: Vector3, delta: float) -> float:
    var v := (get_parent() as Node3D).global_transform.affine_inverse() * point - position
    # Too near the hinge line to steer the door.
    if Vector2(v.x, v.z).length() < .08 or delta <= 0.:
        return 0.
    var want := angle_difference(rest, _hand_angle(point) + grip_offset) * way
    if locked:
        _turn(clampf(want, 0., PLAY), delta)
        if want > PLAY + .03 and strain_cool <= 0.:
            strain_cool = .28
            _play(RATTLE, randf_range(.92, 1.08))
            return .7
        return 0.
    var was := angle
    _turn(clampf(want, 0., limit), delta)
    if was > .02 and angle <= 0.:
        _play(LATCH, 1.)
        return .45
    if was < limit and angle >= limit and speed > .8:
        return .3
    return 0.

func _turn(to: float, delta: float) -> void:
    since += delta
    if Engine.get_process_frames() != sampled:
        # The hand moves once a frame, however many physics ticks that takes.
        sampled = Engine.get_process_frames()
        speed = lerpf(speed, (to - last) / since, .5)
        last = to
        since = 0.
    angle = to
    rotation.y = rest + way * angle
    if absf(speed) > 1.1 and creak_cool <= 0. and not locked:
        creak_cool = 1.4
        _play(CREAK, clampf(.85 + absf(speed) * .06, .85, 1.15))

func _play(stream: AudioStream, pitch: float) -> void:
    voice.stream = stream
    voice.pitch_scale = pitch
    if DisplayServer.get_name() != "headless":
        voice.play()

func _physics_process(delta: float) -> void:
    strain_cool -= delta
    creak_cool -= delta
    if held:
        return
    speed *= exp(-FRICTION * delta)
    var next := angle + speed * delta
    if next <= 0.:
        if angle > .02 and speed < -.35:
            _play(LATCH, 1.)
        next = 0.
        speed = 0.
    elif next >= limit:
        if speed > 1.:
            _play(LATCH, .62)
        next = limit
        speed = -speed * .2
    _turn_free(next)
    if absf(speed) < .015 and strain_cool <= 0. and creak_cool <= 0.:
        speed = 0.
        set_physics_process(false)

func _turn_free(to: float) -> void:
    angle = to
    rotation.y = rest + way * angle
