extends RigidBody3D
## One physical instance per pickup. The root frame is always the primary
## avatar marker, including when the physics engine is simulating a drop.
const Hand := preload("hand.gd")
const Pulse := preload("pulse.gd")
const ART := [preload("props/kite/visual.glb"), preload("props/jackal/visual.glb")]
const COLORS := [preload("props/kite/color.jpg"), preload("props/jackal/color.png")]
const NORMALS := [preload("props/kite/normal.png"), preload("props/jackal/normal.png")]
const FINISH := [preload("props/kite/mr.png"), preload("props/jackal/mr.png")]
const TOUCH := preload("audio/touch.wav")
const LAND := preload("audio/land.wav")
const SHIFT := preload("audio/shift.wav")
const LOCK := preload("audio/lock.wav")
const PROPS := 4
const WORLD := 1
const ENEMY := 16
const CYCLE_TIME := .39
# Recoil: how far the muzzle flips up (radians) and the gun comes back (metres), per gun.
const KICK := [Vector2(.1, .016), Vector2(.15, .026)]
const KICK_TIME := .13

@export_enum("Kite", "Jackal") var kind := 0
var home: Transform3D
var display: MeshInstance3D
var contact: Node3D
var fx: Node3D
var slider: MeshInstance3D
var travel: Vector3
var cue := AudioStreamPlayer3D.new()
var pulse := Pulse.new()
var velocity_hint := Vector3.ZERO
var spin_hint := Vector3.ZERO
var last_pose: Transform3D
var owner_hand := -1
var needs_cycle := false
var at_end := false
var cycle_time := 0.
var cooldown := 0.
var quiet := .4
var boxes: Array[CollisionShape3D] = []
var rest_display: Transform3D
var kick := 0.

func _ready() -> void:
    home = global_transform
    collision_layer = PROPS
    collision_mask = WORLD | PROPS
    continuous_cd = true
    physics_material_override = PhysicsMaterial.new()
    physics_material_override.friction = .82
    physics_material_override.bounce = .13
    angular_damp = .85
    contact_monitor = true
    max_contacts_reported = 3
    body_entered.connect(_bump)
    var art: Node3D = ART[kind].instantiate()
    add_child(art)
    display = art.get_node("Display")
    display.transform = display.get_node("Primary").transform.affine_inverse()
    rest_display = display.transform
    display.material_override = Hand.surface(COLORS[kind], NORMALS[kind], FINISH[kind], false)
    display.material_override.set_shader_parameter("pickup", true)
    display.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    fx = display.get_node("FX")
    contact = display.get_node("Secondary")
    slider = display.get_node_or_null("Slider")
    if slider:
        slider.material_override = display.material_override
        slider.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        travel = display.get_node("Travel").position
        contact.reparent(slider, true)
    for marker: Node3D in display.find_children("Bounds*", "Node3D", false, false):
        var collider := CollisionShape3D.new()
        var shape := BoxShape3D.new()
        shape.size = marker.scale
        collider.shape = shape
        collider.transform = (display.transform * marker.transform).orthonormalized()
        add_child(collider)
        boxes.append(collider)
    assert(not boxes.is_empty())
    add_child(cue)
    cue.volume_db = -12.
    cue.max_distance = 10.
    add_child(pulse)

func _sound(clip: AudioStream) -> void:
    cue.stream = clip
    cue.pitch_scale = randf_range(.94, 1.05)
    if DisplayServer.get_name() != "headless":
        cue.play()

func _bump(_other: Node) -> void:
    if quiet <= 0. and owner_hand == -1:
        _sound(LAND)
        quiet = .3

func take(index: int, pose: Transform3D) -> void:
    owner_hand = index
    freeze = true
    collision_layer = 0
    collision_mask = 0
    velocity_hint = Vector3.ZERO
    spin_hint = Vector3.ZERO
    last_pose = pose
    global_transform = pose
    reset_physics_interpolation()
    _sound(TOUCH)

func follow(pose: Transform3D, delta: float) -> void:
    # Sample in world space so a moving player can let go naturally. Ignore
    # tracking jumps and never turn the initial pickup snap into a throw.
    var change := pose.origin - last_pose.origin
    if change.length() > .25 or delta > .10:
        velocity_hint = Vector3.ZERO
        spin_hint = Vector3.ZERO
    else:
        var rate := 1. - exp(-delta*30.)
        velocity_hint = velocity_hint.lerp((change/delta).limit_length(6.), rate)
        var turn := (pose.basis * last_pose.basis.inverse()).get_rotation_quaternion()
        if turn.w < 0.:
            turn = -turn
        var spin := Vector3.ZERO
        if turn.w < .999999:
            spin = turn.get_axis() * turn.get_angle() / delta
        spin_hint = spin_hint.lerp(spin.limit_length(12.), rate)
    last_pose = pose
    global_transform = pose

func _clear(pose: Transform3D) -> bool:
    var query := PhysicsShapeQueryParameters3D.new()
    query.collision_mask = WORLD | PROPS
    query.exclude = [get_rid()]
    for box in boxes:
        query.shape = box.shape
        query.transform = pose * box.transform
        if not get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty():
            return false
    return true

func drop(viewer: Vector3, tracked: bool) -> void:
    owner_hand = -1
    display.show()
    # If a tracked hand clipped into furniture, move the release point
    # towards the user until all proxy boxes are clear of solid geometry.
    var pose := last_pose
    if not _clear(pose):
        tracked = false
        for i in range(1, 13):
            pose.origin = last_pose.origin.lerp(viewer, i/12.)
            if _clear(pose):
                break
    global_transform = pose
    collision_layer = PROPS
    collision_mask = WORLD | PROPS
    freeze = false
    sleeping = false
    linear_velocity = velocity_hint if tracked else Vector3.ZERO
    angular_velocity = spin_hint if tracked else Vector3.ZERO
    quiet = .05
    reset_physics_interpolation()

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
    if kick > 0.:
        # Flip up and back about the grip, then settle.
        kick = maxf(0., kick - delta / KICK_TIME)
        var ease := kick * kick
        display.transform = Transform3D(Basis(Vector3.RIGHT, KICK[kind].x * ease), Vector3(0., 0., KICK[kind].y * ease)) * rest_display
    cooldown = maxf(0., cooldown - delta)
    quiet = maxf(0., quiet - delta)
    if cycle_time > 0.:
        cycle_time = maxf(0., cycle_time - delta)
        slide(.5 - .5*cos(TAU * cycle_time / CYCLE_TIME))
    if owner_hand == -1 and (global_position.y < -2. or global_position.x < -458. or global_position.x > 49. or
            global_position.z < -59.1 or global_position.z > 244.):
        global_transform = home
        linear_velocity = Vector3.ZERO
        angular_velocity = Vector3.ZERO
        sleeping = false
        reset_physics_interpolation()

func activate() -> bool:
    if owner_hand < 0 or cooldown > 0. or needs_cycle or cycle_time > 0.:
        return false
    if slider and slider.position.length() > travel.length()*.2:
        return false
    cooldown = .16
    needs_cycle = slider != null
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
            hit.collider.shot(hit.position, -global_basis.z, kind)
            struck = Pulse.FLESH
    pulse.play(kind, fx.global_position, end, hit.get("normal", Vector3.ZERO), -global_basis.z, struck)
    kick = 1.
    return true
