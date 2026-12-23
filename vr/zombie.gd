extends CharacterBody3D
## A shambling walker. It follows the navigation mesh towards the player's head and lunges
## when close. body.gd gives it weight: shots and cuts shove the part they land on, stagger
## it, buckle a leg or put it on its back, and it dies by falling over.

const Hand := preload("hand.gd")
const Body := preload("body.gd")
const ART := preload("zombie/wayfarer.glb")
const WORLD := 1
const ENEMY := 16
# The upright column that blocks it against walls. The machete can catch it too.
const COLUMN := 32
# The walk's planted feet slide at .96 m/s. It plays at 85% for a slower shamble.
const GAIT := .96
const SPEED := GAIT * .85
# It takes a couple of steps to get going again (m/s per second).
const PICK_UP := .75
# It eases round to face things, and never faster than this (radians a second).
const TURN := 2.4
const TURN_MOST := 1.45
const REACH := 1.
# The scratch is furthest forward 0.6 s in, about 0.7 m ahead.
const STRIKE_AT := .6
const DAMAGE := [34., 70.]
const HEAD_DAMAGE := 2.5
const SCRATCH := 25.
# How hard a Kite round and a Jackal blast push (kg m/s). Real ones push far less, but these
# read as weight.
const PUSH := [155., 270.]
# A body or two leg hits this close together take it off its feet. It steadies over time.
const TOPPLE := 100.
const STEADY := 22.
const JOLT := [26., 110.]
const LEG_JOLT := 58.
const HEAD_JOLT := 45.
# It takes at least this share of Jackal's pellets to floor it.
const MOST := .5
# Sorted from artisticdude's CC0 zombie pack by length and shape. See notices/artisticdude.txt.
const VOICE := {
    "groan": [preload("zombie/sounds/groan_1.ogg"), preload("zombie/sounds/groan_2.ogg"), preload("zombie/sounds/groan_3.ogg"),
        preload("zombie/sounds/groan_4.ogg"), preload("zombie/sounds/groan_5.ogg"), preload("zombie/sounds/groan_6.ogg"),
        preload("zombie/sounds/groan_7.ogg"), preload("zombie/sounds/groan_8.ogg")],
    "attack": [preload("zombie/sounds/attack_1.ogg"), preload("zombie/sounds/attack_2.ogg"), preload("zombie/sounds/attack_3.ogg"),
        preload("zombie/sounds/attack_4.ogg")],
    "hurt": [preload("zombie/sounds/hurt_1.ogg"), preload("zombie/sounds/hurt_2.ogg"), preload("zombie/sounds/hurt_3.ogg"),
        preload("zombie/sounds/hurt_4.ogg"), preload("zombie/sounds/hurt_5.ogg"), preload("zombie/sounds/hurt_6.ogg")],
    "death": [preload("zombie/sounds/death_1.ogg"), preload("zombie/sounds/death_2.ogg")],
}

# The player's hard footsteps as WAV. An OGG sets its decoder up again every time it plays, which
# takes a millisecond, and a crowd takes dozens of steps a second.
const STEPS := [preload("zombie/sounds/step_1.wav"), preload("zombie/sounds/step_2.wav"), preload("zombie/sounds/step_3.wav"),
    preload("zombie/sounds/step_4.wav"), preload("zombie/sounds/step_5.wav"), preload("zombie/sounds/step_6.wav"),
    preload("zombie/sounds/step_7.wav")]
const IMPACT := [preload("audio/flesh_1.wav"), preload("audio/flesh_2.wav"), preload("audio/flesh_3.wav")]
const FALL := preload("audio/fall.wav")

# It looks for a new way to the player this often (seconds), or once they have moved this far.
const REPATH := .4
const REPATH_FAR := .6

enum { WAIT, CHASE, ATTACK, STAGGER, DOWN, RISE, DEAD }

## What shots and blades meet: the real head, trunk and limbs, wherever they are.
class Flesh extends StaticBody3D:
    var owner_zombie: Node

    func shot(points: Array, direction: Vector3, kind: int, fired := 1) -> Vector3:
        return owner_zombie.shot(points, direction, kind, fired)

    func slash(point: Vector3, damage: float, sweep := Vector3.ZERO) -> void:
        owner_zombie.slash(point, damage, sweep)

# How many are about. The more there are, the less each one groans.
static var crowd := 1
# They all wear the same paint.
static var paint: ShaderMaterial

var state := WAIT
var health := 100.
var target: Node3D
var controllers: Array[XRController3D] = []
var anim: AnimationPlayer
var body := Body.new()
var flesh := Flesh.new()
var shells: Array[CollisionShape3D] = []
var agent := NavigationAgent3D.new()
var timer := 0.
# How long this stagger lasts.
var reeling := 0.
var struck := false
var vitals: Node
var voice := AudioStreamPlayer3D.new()
var foot := AudioStreamPlayer3D.new()
var hurt := AudioStreamPlayer3D.new()
var next_groan := 1.5
var repath := 0.
# Which side it comes round to (radians), and how long it goes on stepping round another one.
var side := randf_range(-1.3, 1.3)
var dodge := 0.
var tick := randi() % 3
# Walking speed now, and the push from hits that is still carrying it.
var pace := 0.
var shove := Vector3.ZERO
var spin := 0.
var jolt := 0.
var rising := .62
var gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")

func _ready() -> void:
    collision_layer = COLUMN
    # They push past each other rather than walk through.
    collision_mask = WORLD | COLUMN
    floor_snap_length = .3
    var shape := CollisionShape3D.new()
    var capsule := CapsuleShape3D.new()
    capsule.radius = .26
    capsule.height = 1.5
    shape.shape = capsule
    shape.position.y = .75
    add_child(shape)
    var model: Node3D = ART.instantiate()
    # The GLB faces +Z. Godot moves and looks along -Z.
    model.rotation.y = PI
    add_child(model)
    for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
        if not paint:
            var source := mesh.mesh.surface_get_material(0) as StandardMaterial3D
            paint = Hand.surface(source.albedo_texture, source.normal_texture, source.roughness_texture, false)
            # Clothing colours live in the vertex colours. The torch lights it like a pickup.
            paint.set_shader_parameter("tinted", true)
            paint.set_shader_parameter("pickup", true)
        mesh.material_override = paint
        mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        # The body can lie well away from where it stood.
        mesh.extra_cull_margin = 2.5
    var skeleton: Skeleton3D = model.find_children("*", "Skeleton3D", true, false)[0]
    skeleton.add_child(body)
    body.planted.connect(_step)
    body.thud.connect(_thud)
    anim = model.find_child("AnimationPlayer", true, false)
    for clip in ["Idle", "Shamble"]:
        anim.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
    anim.play("Idle")
    flesh.owner_zombie = self
    flesh.collision_layer = ENEMY
    flesh.collision_mask = 0
    flesh.top_level = true
    add_child(flesh)
    for part in Body.PARTS:
        var shell := CollisionShape3D.new()
        var round := CapsuleShape3D.new()
        # A little generous: a graze still counts.
        round.radius = part[2] + .02
        round.height = .5
        shell.shape = round
        flesh.add_child(shell)
        shells.append(shell)
    agent.path_desired_distance = .6
    agent.target_desired_distance = REACH
    agent.radius = .3
    agent.height = 1.7
    add_child(agent)
    for player in [voice, foot, hurt]:
        add_child(player)
    voice.position.y = 1.2
    voice.unit_size = 4.
    voice.max_distance = 40.
    voice.volume_db = -2.
    foot.top_level = true
    foot.unit_size = 3.
    foot.max_distance = 25.
    foot.max_polyphony = 2
    hurt.top_level = true
    hurt.unit_size = 4.
    hurt.max_distance = 35.
    hurt.max_polyphony = 3

func _say(kind: String) -> void:
    voice.stream = VOICE[kind].pick_random()
    voice.pitch_scale = randf_range(.86, 1.08)
    voice.play()

## Boots with a body on them: the player's hard footsteps, lower.
func _step(at: Vector3) -> void:
    foot.global_position = at
    foot.stream = STEPS.pick_random()
    foot.pitch_scale = randf_range(.62, .74)
    foot.volume_db = -5.
    foot.play()

## The body, or its head, hits the ground.
func _thud(at: Vector3, speed: float) -> void:
    foot.global_position = at
    foot.stream = FALL
    foot.pitch_scale = randf_range(.88, 1.08)
    foot.volume_db = lerpf(-12., 0., clampf(speed / 4.5, 0., 1.))
    foot.play()

func chase(player_head: Node3D, hands: Array[XRController3D], health: Node = null) -> void:
    target = player_head
    controllers = hands
    vitals = health
    state = CHASE
    anim.play("Shamble", .3)

## Put it somewhere else, on its feet and after the player again.
func send(point: Vector3) -> void:
    global_position = point
    velocity = Vector3.ZERO
    shove = Vector3.ZERO
    spin = 0.
    pace = 0.
    jolt = 0.
    timer = 0.
    repath = 0.
    state = CHASE
    body.reset()
    anim.play("Shamble", 0.)

## Where it makes for: beside the player from afar, so that a crowd fans out and closes in from
## all round instead of walking in line.
func _aim() -> Vector3:
    var goal := _goal()
    var back := global_position - goal
    return goal + back.rotated(Vector3.UP, side) * minf(.45, 4. / maxf(back.length(), .1)) if back.length() > 2.5 else goal

func _goal() -> Vector3:
    var p := target.global_position
    return Vector3(p.x, global_position.y, p.z)

func _face(point: Vector3, delta: float) -> void:
    var to := point - global_position
    to.y = 0.
    if to.length() < .01:
        return
    var want := atan2(-to.x, -to.z)
    rotation.y += clampf(angle_difference(rotation.y, want) * TURN, -TURN_MOST, TURN_MOST) * delta

func _physics_process(delta: float) -> void:
    if not is_on_floor():
        velocity.y -= gravity * delta
    else:
        velocity.y = -.1
    timer += delta
    jolt = maxf(0., jolt - STEADY * delta)
    # Groans every few seconds while it is up and about.
    next_groan -= delta
    if next_groan <= 0. and (state == CHASE or state == WAIT):
        _say("groan")
        next_groan = randf_range(2.5, 6.) * (1. + .12 * (crowd - 1))
    var heading := Vector3.ZERO
    var hurry := 0.
    var facing := rotation.y
    if target:
        var distance := Vector2(global_position.x - target.global_position.x, global_position.z - target.global_position.z).length()
        match state:
            CHASE:
                if distance < REACH:
                    state = ATTACK
                    timer = 0.
                    struck = false
                    anim.play("Attack", .2)
                    _say("attack")
                else:
                    repath -= delta
                    if repath <= 0. or agent.target_position.distance_to(_goal()) > 4. + REPATH_FAR:
                        agent.target_position = _aim()
                        repath = REPATH * randf_range(.8, 1.2)
                    var next := agent.get_next_path_position()
                    # Walk straight at the player when there is no map yet or it is close.
                    if agent.is_navigation_finished() or distance < 2.5 or next.distance_to(global_position) < .05:
                        next = _goal()
                    var step := next - global_position
                    step.y = 0.
                    _face(next, delta)
                    # Walk along the path and turn the body after it. Slow down for sharp turns.
                    heading = step.normalized()
                    dodge -= delta
                    if dodge > 0.:
                        heading = heading.rotated(Vector3.UP, signf(side) * 1.1)
                    hurry = SPEED * clampf((-global_basis.z).dot(heading) * .6 + .55, .35, 1.)
            ATTACK:
                _face(_goal(), delta)
                if not struck and timer > STRIKE_AT:
                    struck = true
                    if distance < REACH + .35:
                        for hand in controllers:
                            hand.trigger_haptic_pulse("haptic", 0., .9, .25, 0.)
                        if vitals:
                            vitals.hurt(SCRATCH)
                if timer > anim.current_animation_length:
                    _resume(.3)
            STAGGER:
                if timer > reeling:
                    _resume(.3)
            DOWN:
                # Lies there until it has come to rest, then drags itself up.
                if timer > 1.1 and (body.still > .4 or timer > 3.):
                    _rise()
            RISE:
                # Off its knees and straight into the walk, never upright.
                if anim.current_animation_position > (1.32 if anim.current_animation == "Haul" else 1.02):
                    _resume(.55)
    # Hits knock the walk out of it. It has to get going again.
    pace = move_toward(pace, hurry, PICK_UP * delta) if hurry > 0. else move_toward(pace, 0., 5. * delta)
    shove *= exp(-3.4 * delta)
    spin *= exp(-5. * delta)
    if state != DOWN and state != RISE and state != DEAD:
        rotation.y += spin * delta
    var flat := heading * pace + shove
    velocity.x = flat.x
    velocity.z = flat.z
    var before := global_position
    move_and_slide()
    if state == CHASE and dodge <= 0. and hurry > 0.:
        for i in get_slide_collision_count():
            var met := get_slide_collision(i)
            # Another one is in the way. Step round it.
            if met.get_collider() is CharacterBody3D and met.get_normal().dot(heading) < -.4:
                dodge = randf_range(.5, 1.)
    if anim.current_animation == "Shamble" or anim.assigned_animation == "Shamble":
        # The feet go with the ground, backwards when it is shoved back.
        var moved := (global_position - before) / delta
        # It shuffles its feet to turn on the spot.
        var walk := moved.dot(-global_basis.z)
        var turning := absf(angle_difference(facing, rotation.y)) / delta * .3
        anim.speed_scale = clampf((walk + (turning if walk > -.1 else 0.)) / GAIT, -1.7, 1.4)
    else:
        # Dragging itself off the ground is slow.
        anim.speed_scale = rising if state == RISE else 1.
    _shape()

## Move the hitboxes onto the body.
func _shape() -> void:
    if not body.started:
        return
    # Walking, it moves a centimetre a frame. Every third is enough unless it is within reach.
    tick = (tick + 1) % 3
    if body.asleep and tick and target and global_position.distance_to(target.global_position) > 3.:
        return
    for k in shells.size():
        var part: Array = Body.PARTS[k]
        var a := body.at[part[0]]
        var b := body.at[part[1]]
        var line := b - a
        var length := line.length()
        var round := shells[k].shape as CapsuleShape3D
        var height: float = length + round.radius * 2.
        if absf(round.height - height) > .01:
            round.height = height
        var y := line / length if length > .001 else Vector3.UP
        var x := y.cross(Vector3.RIGHT if absf(y.x) < .9 else Vector3.UP).normalized()
        shells[k].transform = Transform3D(Basis(x, y, x.cross(y)), (a + b) * .5)

func _resume(blend: float) -> void:
    state = CHASE
    timer = 0.
    anim.play("Shamble", blend)

## Line a get-up clip up with where the body lies, then take hold again. One starts flat on its
## back. From its face it drags itself onto a knee with its hands on the ground.
func _rise() -> void:
    state = RISE
    timer = 0.
    var hips: Vector3 = body.middle()
    var along: Vector3 = body.at[Body.NECK] - hips
    var prone := body.prone()
    # On its back the head lies away from where it will face, and on its front towards it. The
    # hips come back over the knee as it kneels.
    rotation.y = atan2(along.x, along.z) + (PI if prone else 0.)
    if prone:
        hips -= Vector3(along.x, 0., along.z).normalized() * .22
    global_position = Vector3(hips.x, global_position.y, hips.z)
    shove = Vector3.ZERO
    anim.play("Haul" if prone else "Rise", 0.)
    anim.seek(0., true)
    rising = .62
    body.gather(1.9 if prone else 1.3)
    _say("groan")

## Rounds meet the body at `points`, out of the number `fired` together. Returns the point
## most of them go in, for the blood.
func shot(points: Array, direction: Vector3, kind: int, fired := 1) -> Vector3:
    direction = direction.normalized()
    # Each round hurts whatever it hits, and the part that takes the most of them moves.
    var found := {}
    var damage := 0.
    var tally := {}
    for point: Vector3 in points:
        var met := body.struck(point, direction)
        if met.is_empty():
            continue
        damage += DAMAGE[kind] / fired * (HEAD_DAMAGE if met.kind == Body.HEAD else 1.)
        tally[met.part] = tally.get(met.part, 0) + 1
        if found.is_empty() or tally[met.part] > tally[found.part]:
            found = met
    if found.is_empty():
        return points[0]
    var share := points.size() / float(fired)
    var blast := kind == 1 and share > MOST
    var push: Vector3 = direction * PUSH[kind] * lerpf(.25, 1., share)
    var head: bool = found.kind == Body.HEAD
    if state != DEAD and state != DOWN:
        # Shots come from above it. Pushed down as well as back it would fold in half.
        push.y = maxf(push.y, 0.)
    if state != DEAD and health <= damage:
        # Nothing braces against the last one.
        push *= 1.4
    body.hit(found.part, found.along, push, .97 if blast else .72, 1.3 if blast else .75, .85 if blast else .4)
    _burst(found.point, blast)
    if state == DEAD:
        return found.point
    _shoved(push, found)
    var weight: float = JOLT[kind]
    if head:
        weight = maxf(weight, HEAD_JOLT)
    elif found.kind == Body.LEG:
        weight = maxf(weight, LEG_JOLT)
    if not blast:
        weight *= share
    _wound(damage, found, weight, 1.15 if blast else (.85 if head else .55))
    return found.point

## Called by rig.gd when the machete blade passes through fast enough, with the way it swept.
func slash(point: Vector3, damage: float, sweep := Vector3.ZERO) -> void:
    if sweep.length() < .01:
        sweep = global_basis.z
    sweep = sweep.normalized()
    var found := body.struck(point, sweep)
    if found.is_empty():
        return
    var push := sweep * (70. + damage)
    if state != DEAD and state != DOWN:
        push.y = maxf(push.y, -25.)
    body.hit(found.part, found.along, push, .75, .8)
    _burst(found.point, false)
    if state == DEAD:
        return
    _shoved(push * .7, found)
    var head: bool = found.kind == Body.HEAD
    _wound(damage * (1.6 if head else 1.), found, LEG_JOLT if found.kind == Body.LEG else 30., .7)

func _burst(at: Vector3, heavy: bool) -> void:
    hurt.global_position = at
    hurt.stream = IMPACT.pick_random()
    hurt.pitch_scale = randf_range(.72, .84) if heavy else randf_range(.92, 1.12)
    hurt.volume_db = 2. if heavy else -2.
    hurt.play()

## The whole body goes with a hit, and one to the side turns it.
func _shoved(push: Vector3, found: Dictionary) -> void:
    var flat := Vector3(push.x, 0., push.z) / Body.TOTAL
    shove += flat * .62
    var arm: Vector3 = found.point - global_position
    spin += clampf((arm.z * flat.x - arm.x * flat.z) * 6., -3., 3.)
    # It stops in its tracks.
    pace *= .15

func _wound(damage: float, found: Dictionary, weight: float, time: float) -> void:
    health -= damage
    jolt += weight
    if health <= 0.:
        state = DEAD
        collision_layer = 0
        timer = 0.
        shove = Vector3.ZERO
        anim.pause()
        # A head shot drops it at once. Otherwise the legs go first.
        body.fall(.05 if found.kind == Body.HEAD else .14)
        _say("death")
        return
    _say("hurt")
    next_groan = randf_range(2., 4.)
    if state == DOWN or state == RISE:
        if state == RISE:
            # Knocked back down before it is up.
            _topple()
        return
    if jolt >= TOPPLE:
        _topple()
        return
    if found.kind == Body.LEG:
        body.buckle(found.left)
        time = .9
    # A light hit to the body does not stop a lunge.
    if state == ATTACK and weight < 40.:
        return
    state = STAGGER
    timer = 0.
    reeling = time * randf_range(.85, 1.15)
    anim.play("Shamble", .25)

func _topple() -> void:
    state = DOWN
    timer = 0.
    jolt = 0.
    shove = Vector3.ZERO
    pace = 0.
    anim.pause()
    body.fall(.4)

func is_dead() -> bool:
    return state == DEAD
