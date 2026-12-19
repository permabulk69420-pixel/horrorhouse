extends CharacterBody3D
## One shambling walker. It follows the navigation mesh towards the player's head,
## lunges when close and takes hits from the arcade shots in pickup.gd and the machete.

const Hand := preload("hand.gd")
const ART := preload("zombie/wayfarer.glb")
const WORLD := 1
const ENEMY := 16
# The walk's planted feet slide at .96 m/s. It plays at 85% for a slower shamble.
const WALK_RATE := .85
const SPEED := .96 * WALK_RATE
const TURN := 2.6
const REACH := 1.
# The scratch is furthest forward 0.6 s in, about 0.7 m ahead.
const STRIKE_AT := .6
const DAMAGE := [34., 70.]
const HEAD_HEIGHT := 1.38
const SCRATCH := 25.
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

enum { WAIT, CHASE, ATTACK, STAGGER, DEAD }

var state := WAIT
var health := 100.
var target: Node3D
var controllers: Array[XRController3D] = []
var anim: AnimationPlayer
var agent := NavigationAgent3D.new()
var timer := 0.
var struck := false
var vitals: Node
var voice := AudioStreamPlayer3D.new()
var next_groan := 1.5
var gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")

func _ready() -> void:
    collision_layer = ENEMY
    collision_mask = WORLD
    floor_snap_length = .3
    var shape := CollisionShape3D.new()
    var capsule := CapsuleShape3D.new()
    capsule.radius = .26
    capsule.height = 1.68
    shape.shape = capsule
    shape.position.y = .84
    add_child(shape)
    var model: Node3D = ART.instantiate()
    # The GLB faces +Z. Godot moves and looks along -Z.
    model.rotation.y = PI
    add_child(model)
    for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
        var source := mesh.mesh.surface_get_material(0) as StandardMaterial3D
        var paint := Hand.surface(source.albedo_texture, source.normal_texture, source.roughness_texture, false)
        # Clothing colours live in the vertex colours. The torch lights it like a pickup.
        paint.set_shader_parameter("tinted", true)
        paint.set_shader_parameter("pickup", true)
        mesh.material_override = paint
        mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        mesh.extra_cull_margin = 1.
    anim = model.find_child("AnimationPlayer", true, false)
    for clip in ["Idle", "Shamble"]:
        anim.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
    anim.play("Idle")
    agent.path_desired_distance = .6
    agent.target_desired_distance = REACH
    agent.radius = .3
    agent.height = 1.7
    add_child(agent)
    voice.position.y = 1.5
    voice.unit_size = 4.
    voice.max_distance = 40.
    voice.volume_db = -2.
    add_child(voice)

func _say(kind: String) -> void:
    voice.stream = VOICE[kind].pick_random()
    voice.pitch_scale = randf_range(.86, 1.08)
    voice.play()

func chase(player_head: Node3D, hands: Array[XRController3D], health: Node = null) -> void:
    target = player_head
    controllers = hands
    vitals = health
    state = CHASE
    anim.play("Shamble", .3, WALK_RATE)

func _goal() -> Vector3:
    var p := target.global_position
    return Vector3(p.x, global_position.y, p.z)

func _face(point: Vector3, delta: float) -> void:
    var to := point - global_position
    to.y = 0.
    if to.length() < .01:
        return
    var want := atan2(-to.x, -to.z)
    rotation.y = lerp_angle(rotation.y, want, minf(1., TURN * delta))

func _physics_process(delta: float) -> void:
    if not is_on_floor():
        velocity.y -= gravity * delta
    else:
        velocity.y = -.1
    var flat := Vector3.ZERO
    timer += delta
    # Groans every few seconds while it is up and about.
    next_groan -= delta
    if next_groan <= 0. and (state == CHASE or state == WAIT):
        _say("groan")
        next_groan = randf_range(2.5, 6.)
    if target and state != DEAD:
        var distance := Vector2(global_position.x - target.global_position.x, global_position.z - target.global_position.z).length()
        match state:
            CHASE:
                if distance < REACH:
                    state = ATTACK
                    timer = 0.
                    struck = false
                    anim.play("Attack", .15)
                    _say("attack")
                else:
                    agent.target_position = _goal()
                    var next := agent.get_next_path_position()
                    # Walk straight at the player when there is no map yet or it is close.
                    if agent.is_navigation_finished() or distance < 2.5 or next.distance_to(global_position) < .05:
                        next = _goal()
                    var step := next - global_position
                    step.y = 0.
                    _face(next, delta)
                    # Walk along the path and turn the body after it. Slow down for sharp turns.
                    var ahead := -global_basis.z
                    flat = step.normalized() * SPEED * clampf(ahead.dot(step.normalized()) * .6 + .55, .35, 1.)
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
                    _resume()
            STAGGER:
                if timer > anim.current_animation_length:
                    _resume()
    velocity.x = flat.x
    velocity.z = flat.z
    move_and_slide()

func _resume() -> void:
    state = CHASE
    timer = 0.
    anim.play("Shamble", .25, WALK_RATE)

## Called by pickup.gd when an arcade shot lands on the capsule.
func shot(point: Vector3, _direction: Vector3, kind: int) -> void:
    var head := point.y - global_position.y > HEAD_HEIGHT
    # Head shots snap the head back. The Jackal knocks it back a step.
    _wound(DAMAGE[kind] * (2.5 if head else 1.), "HitHead" if head else ("Knockback" if kind == 1 else "Hit"))

## Called by rig.gd when the machete blade passes through the capsule fast enough.
func slash(point: Vector3, damage: float) -> void:
    var head := point.y - global_position.y > HEAD_HEIGHT
    _wound(damage * (1.6 if head else 1.), "HitHead" if head else "Hit")

func _wound(damage: float, clip: String) -> void:
    if state == DEAD:
        return
    health -= damage
    if health <= 0.:
        state = DEAD
        collision_layer = 0
        timer = 0.
        anim.play("Death", .08)
        _say("death")
        return
    _say("hurt")
    next_groan = randf_range(2., 4.)
    if state != ATTACK:
        state = STAGGER
        timer = 0.
        anim.play(clip, .05)
        anim.seek(0., true)

func is_dead() -> bool:
    return state == DEAD
