extends SkeletonModifier3D
## The weight in the zombie. Seventeen points with real masses hang on the animated pose by
## springs, joined by the bones. A hit throws the points it lands on and slackens the springs
## round it, so the body is knocked where it was struck and hauls itself back into the clip it
## was playing. With the springs let go it falls as a limp body and lies where it lands.
## Only a body that has been hit, is down or is getting up is simulated. The rest of the time
## it follows the clip as it is, which costs a fraction as much.

signal planted(foot: Vector3)
signal thud(at: Vector3, speed: float)

enum {HIP_L, HIP_R, SPINE, NECK, CROWN, SHOULDER_L, SHOULDER_R, ELBOW_L, ELBOW_R, WRIST_L, WRIST_R,
    KNEE_L, KNEE_R, ANKLE_L, ANKLE_R, TOE_L, TOE_R}
const COUNT := 17
const BONES := ["thigh_l", "thigh_r", "spine_02", "neck_01", "head", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r",
    "hand_l", "hand_r", "calf_l", "calf_r", "foot_l", "foot_r", "ball_l", "ball_r"]
# The crown sits this far up the head bone.
const CROWN_UP := .15
# Kilograms, about 80 in all.
const MASS := [11., 11., 14., 6., 5., 7., 7., 2.4, 2.4, 1.4, 1.4, 5., 5., 2., 2., .6, .6]
const TOTAL := 84.8
# How close each point's middle comes to the ground.
const GIRTH := [.1, .1, .1, .08, .09, .08, .08, .045, .045, .04, .04, .06, .06, .05, .05, .025, .025]
# How fast each spring pulls (radians a second) and how much it is damped. Heavy, slow middle.
# Loose arms and head swing past and come back.
const PULL := [12., 12., 10., 9., 8.5, 9.5, 9.5, 8.5, 8.5, 8., 8., 14., 14., 24., 24., 24., 24.]
const DAMP := [.8, .8, .75, .6, .5, .7, .7, .5, .5, .42, .42, .8, .8, 1., 1., 1., 1.]
# Bones and braces that keep their animated length.
const RODS := [[HIP_L, HIP_R], [HIP_L, SPINE], [HIP_R, SPINE], [SPINE, NECK], [SPINE, SHOULDER_L], [SPINE, SHOULDER_R],
    [SHOULDER_L, SHOULDER_R], [NECK, SHOULDER_L], [NECK, SHOULDER_R], [NECK, CROWN], [SHOULDER_L, ELBOW_L],
    [SHOULDER_R, ELBOW_R], [ELBOW_L, WRIST_L], [ELBOW_R, WRIST_R], [HIP_L, KNEE_L], [HIP_R, KNEE_R], [KNEE_L, ANKLE_L],
    [KNEE_R, ANKLE_R], [ANKLE_L, TOE_L], [ANKLE_R, TOE_R]]
# Joint limits for a limp body: the nearest and furthest two points come, as shares of their
# distance in the standing rest pose.
const LIMITS := [
    # The waist bends and twists only so far.
    [HIP_L, SHOULDER_L, .72, 1.08], [HIP_R, SHOULDER_R, .72, 1.08], [HIP_L, SHOULDER_R, .72, 1.08], [HIP_R, SHOULDER_L, .72, 1.08],
    # The neck.
    [CROWN, SPINE, .78, 1.02], [CROWN, SHOULDER_L, .72, 1.25], [CROWN, SHOULDER_R, .72, 1.25],
    # Elbows, and arms kept out of the chest.
    [SHOULDER_L, WRIST_L, .4, .99], [SHOULDER_R, WRIST_R, .4, .99], [ELBOW_L, SPINE, .5, 1.6], [ELBOW_R, SPINE, .5, 1.6],
    [WRIST_L, SPINE, .42, 2.], [WRIST_R, SPINE, .42, 2.], [ELBOW_L, SHOULDER_R, .72, 1.4], [ELBOW_R, SHOULDER_L, .72, 1.4],
    # Knees, and legs kept apart.
    [HIP_L, ANKLE_L, .4, .995], [HIP_R, ANKLE_R, .4, .995], [KNEE_L, HIP_R, .8, 1.5], [KNEE_R, HIP_L, .8, 1.5],
    [KNEE_L, KNEE_R, .5, 3.], [ANKLE_L, ANKLE_R, .4, 4.], [KNEE_L, SPINE, .55, 1.12], [KNEE_R, SPINE, .55, 1.12],
    [KNEE_L, TOE_L, .86, 1.1], [KNEE_R, TOE_R, .86, 1.1],
]
# What a shot can land on: two points, how thick it is between them, and what it is.
enum {HEAD, TORSO, ARM, LEG}
const PARTS := [
    [NECK, CROWN, .115, HEAD], [SPINE, NECK, .15, TORSO], [SHOULDER_L, SHOULDER_R, .11, TORSO], [HIP_L, HIP_R, .13, TORSO],
    [SHOULDER_L, ELBOW_L, .065, ARM], [SHOULDER_R, ELBOW_R, .065, ARM], [ELBOW_L, WRIST_L, .055, ARM], [ELBOW_R, WRIST_R, .055, ARM],
    [HIP_L, KNEE_L, .09, LEG], [HIP_R, KNEE_R, .09, LEG], [KNEE_L, ANKLE_L, .065, LEG], [KNEE_R, ANKLE_R, .065, LEG],
]
# A limp body does not fold up into a ball or tuck its feet under it. These replace or add to
# the limits above, which leave room for the crouching clips.
const SLUMP := [[KNEE_L, SPINE, .84, 1.12], [KNEE_R, SPINE, .84, 1.12], [KNEE_L, NECK, .7, 1.1], [KNEE_R, NECK, .7, 1.1],
    [HIP_L, ANKLE_L, .66, .995], [HIP_R, ANKLE_R, .66, .995], [CROWN, SPINE, .86, 1.02]]
# How far (radians) the shoulders turn against the hips.
const TWIST := .75
# What each point is hung from, and how stiff that joint is when limp (a second). Without it
# the limbs flail like string.
const FROM := [SPINE, SPINE, SPINE, SPINE, NECK, NECK, NECK, SHOULDER_L, SHOULDER_R, ELBOW_L, ELBOW_R, HIP_L, HIP_R,
    KNEE_L, KNEE_R, ANKLE_L, ANKLE_R]
const STIFF := 5.
const STEP := 1. / 60.
const FASTEST := 11.
const WORLD := 1
# Once every spring is tight again it carries on this long, then eases back to the clip (seconds).
const CALM := .5
const EASE := .4

# Where the points are, how fast they go, and where the animation wants them. World space.
var at := PackedVector3Array()
var speed := PackedVector3Array()
var goal := PackedVector3Array()
# How firmly each spring holds, 0 to 1, and what it returns to.
var hold := PackedFloat32Array()
var tone := 1.
# Seconds for a slack spring to take up again.
var recover := .9
# Limp: nothing holds the body up. The springs that are left only keep its posture.
var limp := false
var settled := false
var still := 0.
var index := PackedInt32Array()
var rest := PackedFloat32Array()
var started := false
var asleep := true
# How long the springs have been tight.
var calm := 0.
var ground := PackedFloat32Array()
var ground_turn := 0
var ray := PhysicsRayQueryParameters3D.new()
var foot_speed := [0., 0.]
var foot_last := [Vector3.ZERO, Vector3.ZERO]
var thud_wait := 0.
var bones := {}
# The animated pose of every bone turned here and of their parents, in skeleton space.
var poses: Array[Transform3D] = []
var turns: Array[Quaternion] = []
var needed := PackedInt32Array()
var parents := PackedInt32Array()

func _ready() -> void:
    for list in [at, speed, goal]:
        list.resize(COUNT)
    hold.resize(COUNT)
    hold.fill(1.)
    ground.resize(COUNT)
    ground.fill(-INF)
    ray.collision_mask = WORLD
    var skeleton := get_skeleton()
    for name in BONES + ["pelvis", "spine_01", "spine_03", "clavicle_l", "clavicle_r"]:
        bones[name] = skeleton.find_bone(name)
    for name in BONES:
        index.append(bones[name])
    for bone: int in bones.values():
        needed.append(bone)
    needed.append(skeleton.get_bone_parent(bones.pelvis))
    poses.resize(skeleton.get_bone_count())
    turns.resize(skeleton.get_bone_count())
    for bone in skeleton.get_bone_count():
        parents.append(skeleton.get_bone_parent(bone))
    var stand := PackedVector3Array()
    for i in COUNT:
        var pose := skeleton.get_bone_global_rest(index[i])
        stand.append(pose.origin + (pose.basis.y * CROWN_UP if i == CROWN else Vector3.ZERO))
    for limit in LIMITS + SLUMP:
        rest.append(stand[limit[0]].distance_to(stand[limit[1]]))

## Throw the points at either end of a part. `along` says where between them. `shock` slackens
## the springs near the hit, most at the hit itself.
## `whole` is the share that carries the rest of the body with it.
func hit(part: int, along: float, impulse: Vector3, shock: float, reach := .75, whole := .4) -> void:
    if not started:
        return
    wake()
    var a: int = PARTS[part][0]
    var b: int = PARTS[part][1]
    # A hand or a shin takes some of what it hangs from with it.
    var near: Vector3 = impulse / maxf(MASS[a] + MASS[b], 14.)
    speed[a] += near * 2. * (1. - along)
    speed[b] += near * 2. * along
    if part == 0 and along >= .4:
        # The bowed head snaps up and over instead of driving straight into the chest.
        speed[CROWN] += Vector3.UP * near.length() * .9
    var where := at[a].lerp(at[b], along)
    var feet := minf(at[ANKLE_L].y, at[ANKLE_R].y)
    for i in COUNT:
        # The rest of the body takes some of it too. On its feet, the higher the more, so it
        # tips over them.
        var share := 1. if limp else clampf((at[i].y - feet) / .65, 0., 1.9)
        speed[i] = (speed[i] + impulse / TOTAL * whole * share).limit_length(FASTEST)
        var slack := shock * clampf(1.15 - at[i].distance_to(where) / reach, 0., 1.)
        hold[i] = minf(hold[i], 1. - slack)
    settled = false
    still = 0.

## Slacken one leg so the hip over it drops.
func buckle(left: bool) -> void:
    wake()
    var side := 0 if left else 1
    for i in [HIP_L + side, KNEE_L + side]:
        hold[i] = minf(hold[i], .05)
    for i in [HIP_L, HIP_R, SPINE]:
        hold[i] = minf(hold[i], .16)
    for i in [NECK, CROWN, SHOULDER_L, SHOULDER_R]:
        hold[i] = minf(hold[i], .4)

## Let go. `posture` is how much the body still tenses as it falls.
func fall(posture: float) -> void:
    wake()
    limp = true
    settled = false
    still = 0.
    tone = 0.
    recover = .5
    ground.fill(-INF)
    for i in COUNT:
        hold[i] = minf(hold[i], posture)
    for i in [HIP_L, HIP_R, KNEE_L, KNEE_R]:
        hold[i] = minf(hold[i], posture * .3)

## Take hold again, slowly, wherever the body lies.
func gather(seconds: float) -> void:
    wake()
    limp = false
    settled = false
    tone = 1.
    recover = seconds
    hold.fill(0.)

## Simulate it again, from where it is seen to be and as fast as it is going.
func wake() -> void:
    if started and not asleep:
        _ease_in()
    asleep = false
    calm = 0.

## How far it has eased back to the clip, 0 to 1.
func _eased() -> float:
    return smoothstep(CALM, CALM + EASE, calm)

func _ease_in() -> void:
    var k := _eased()
    if k > 0.:
        for i in COUNT:
            at[i] = at[i].lerp(goal[i], k)

## Stand it up fresh, wherever it has been put.
func reset() -> void:
    limp = false
    settled = false
    tone = 1.
    recover = .9
    hold.fill(1.)
    started = false
    asleep = true
    calm = 0.

## The part a line of fire meets, how far along it, and where. Everything on the hitboxes
## counts, so the nearest part is taken even when the line only grazes it.
func struck(point: Vector3, direction: Vector3) -> Dictionary:
    var best := INF
    var found := {}
    var from := point - direction * .25
    var to := point + direction * .6
    for k in PARTS.size():
        var a := at[PARTS[k][0]]
        var b := at[PARTS[k][1]]
        var pair := Geometry3D.get_closest_points_between_segments(from, to, a, b)
        var miss: float = pair[0].distance_to(pair[1]) - PARTS[k][2]
        # Among parts the line goes through, the first one met.
        var score := miss * 4. if miss > 0. else from.distance_to(pair[0]) * .1 - 1.
        if score < best:
            best = score
            var length := a.distance_to(b)
            var along: float = a.distance_to(pair[1]) / length if length > .001 else .5
            var out: Vector3 = pair[1] - direction * PARTS[k][2] * .8
            # The neck is part of the trunk.
            found = {part = k, kind = TORSO if k == 0 and along < .4 else PARTS[k][3], along = along, point = out,
                left = PARTS[k][0] in [HIP_L, KNEE_L, SHOULDER_L, ELBOW_L]}
    return found

## Lying face down rather than on its back or side.
func prone() -> bool:
    return _frame(at[SHOULDER_L] - at[SHOULDER_R], at[NECK] - at[SPINE]).z.y < -.25

func middle() -> Vector3:
    return (at[HIP_L] + at[HIP_R]) * .5

static func _frame(across: Vector3, up: Vector3) -> Basis:
    var x := across.normalized()
    var y := (up - x * up.dot(x)).normalized()
    return Basis(x, y, x.cross(y))

func _process_modification_with_delta(delta: float) -> void:
    var skeleton := get_skeleton()
    var place := skeleton.global_transform
    var was := goal.duplicate()
    if asleep:
        _follow(skeleton, place, was, delta)
        return
    for bone in needed:
        poses[bone] = skeleton.get_bone_global_pose(bone)
        turns[bone] = poses[bone].basis.get_rotation_quaternion()
    for i in COUNT:
        var pose := poses[index[i]]
        goal[i] = place * (pose.origin + pose.basis.y * CROWN_UP if i == CROWN else pose.origin)
    if not started or (not limp and at[SPINE].distance_to(goal[SPINE]) > 3.):
        # The first frame, or the zombie was moved.
        started = true
        for i in COUNT:
            at[i] = goal[i]
            speed[i] = Vector3.ZERO
        was = goal.duplicate()
        foot_last = [goal[ANKLE_L], goal[ANKLE_R]]
    if delta > 0.:
        _footfall(delta)
        if not settled:
            var steps := clampi(ceili(delta / STEP - .01), 1, 3)
            for n in steps:
                _move(minf(delta, .05) / steps, was, delta)
        var tight := not limp
        for i in COUNT:
            tight = tight and hold[i] > .97
        calm = calm + delta if tight else 0.
        if calm > CALM + EASE:
            asleep = true
            return
    _pose(skeleton, place)

## Only keep up with the clip: where every point is and how fast it goes, for the hitboxes and
## for when it is woken.
func _follow(skeleton: Skeleton3D, place: Transform3D, was: PackedVector3Array, delta: float) -> void:
    for i in COUNT:
        var pose := skeleton.get_bone_global_pose(index[i])
        goal[i] = place * (pose.origin + pose.basis.y * CROWN_UP if i == CROWN else pose.origin)
    at = goal.duplicate()
    if not started or at[SPINE].distance_to(was[SPINE]) > 3.:
        started = true
        speed.fill(Vector3.ZERO)
        foot_last = [goal[ANKLE_L], goal[ANKLE_R]]
        return
    if delta <= 0.:
        return
    _footfall(delta)
    for i in COUNT:
        speed[i] = ((goal[i] - was[i]) / delta).limit_length(5.)

## A foot that stops against the ground has taken the weight. The body sinks onto it.
func _footfall(delta: float) -> void:
    for side in 2:
        var foot := goal[ANKLE_L + side]
        var pace: float = (foot - foot_last[side]).length() / delta
        if not limp and pace < .22 and foot_speed[side] >= .22 and foot.y < goal[ANKLE_R - side].y + .12:
            planted.emit(foot)
            for i in [HIP_L, HIP_R, SPINE, NECK, CROWN, SHOULDER_L, SHOULDER_R]:
                speed[i].y -= .42
        foot_speed[side] = lerpf(foot_speed[side], pace, minf(1., delta * 20.))
        foot_last[side] = foot

func _move(dt: float, was: PackedVector3Array, frame: float) -> void:
    thud_wait = maxf(0., thud_wait - dt)
    var old := at.duplicate()
    var posture := Transform3D.IDENTITY
    if limp:
        # Springs keep the shape of the body round its own hips instead of holding it up.
        var turn := _frame(at[HIP_L] - at[HIP_R], at[SPINE] - middle()) * _frame(goal[HIP_L] - goal[HIP_R],
            goal[SPINE] - (goal[HIP_L] + goal[HIP_R]) * .5).transposed()
        posture = Transform3D(turn, middle() - turn * ((goal[HIP_L] + goal[HIP_R]) * .5))
    var up := dt / recover
    var slack := false
    for i in COUNT:
        # Springs take up slowly at first, then faster.
        hold[i] = move_toward(hold[i], tone, up * (.35 + hold[i]) * 1.1)
        slack = slack or hold[i] < .97
        var h: float = hold[i] * hold[i]
        var w: float = PULL[i] * hold[i]
        var c: float = 2. * DAMP[i] * w
        var want := goal[i]
        # Clips blend and the root is moved to get up. Neither may throw the body.
        var pace := ((goal[i] - was[i]) / frame).limit_length(5.)
        if limp:
            want = posture * goal[i]
            pace = speed[i]
            speed[i] *= 1. - .5 * dt
        speed[i].y -= 9.8 * (1. - h) * dt
        speed[i] = (speed[i] + ((want - at[i]) * w * w + pace * c) * dt) / (1. + c * dt + w * w * dt * dt)
        at[i] += speed[i] * dt
    var loose := limp or slack
    if limp:
        _meet_walls(old, dt)
    if loose:
        _find_ground()
    for round in (7 if loose else 3):
        for rod in RODS:
            var i: int = rod[0]
            var j: int = rod[1]
            var gap := at[j] - at[i]
            var length := gap.length()
            if length < .0001:
                continue
            var push: Vector3 = gap * ((length - goal[i].distance_to(goal[j])) / (length * (MASS[i] + MASS[j])))
            at[i] += push * MASS[j]
            at[j] -= push * MASS[i]
        if loose:
            _limit()
            _land(old, dt)
    for i in COUNT:
        speed[i] = ((at[i] - old[i]) / dt).limit_length(FASTEST)
    if limp:
        var drag := 1. - exp(-STIFF * dt)
        for i in COUNT:
            var from: int = FROM[i]
            if from == i:
                continue
            var share: float = MASS[i] / (MASS[i] + MASS[from])
            var slip := (speed[i] - speed[from]) * drag
            speed[i] -= slip * (1. - share)
            speed[from] += slip * share
        # Dead legs do not kick up.
        for i in range(KNEE_L, COUNT):
            if speed[i].y > .3:
                speed[i].y = lerpf(speed[i].y, .3, .35)
        # Once the trunk has stopped, the rest is quietened and then left alone.
        var drift := 0.
        for i in SHOULDER_R + 1:
            drift = maxf(drift, speed[i].length())
        still = still + dt if drift < .35 else maxf(0., still - dt * 2.)
        var quiet := 1. - .5 * smoothstep(.1, 1., still)
        for i in COUNT:
            speed[i] *= quiet
        settled = still > 1.3

func _limit() -> void:
    for k in LIMITS.size() + (SLUMP.size() if limp else 0):
        var limit: Array = LIMITS[k] if k < LIMITS.size() else SLUMP[k - LIMITS.size()]
        var i: int = limit[0]
        var j: int = limit[1]
        var gap := at[j] - at[i]
        var length := gap.length()
        var want := clampf(length, rest[k] * limit[2], rest[k] * limit[3])
        if want == length or length < .0001:
            continue
        # Softer than the bones, or a limb thrown against its limit springs back.
        var push: Vector3 = gap * (.6 * (length - want) / (length * (MASS[i] + MASS[j])))
        at[i] += push * MASS[j]
        at[j] -= push * MASS[i]
    # The waist turns only so far.
    var axis := (at[NECK] - middle()).normalized()
    var low := at[HIP_L] - at[HIP_R]
    var high := at[SHOULDER_L] - at[SHOULDER_R]
    var turn := (low - axis * low.dot(axis)).signed_angle_to(high - axis * high.dot(axis), axis)
    if absf(turn) > TWIST:
        var fix := (absf(turn) - TWIST) * signf(turn) * .25
        var hip := axis.cross(low) * fix * .5
        var shoulder := axis.cross(high) * fix * .5
        at[HIP_L] += hip
        at[HIP_R] -= hip
        at[SHOULDER_L] -= shoulder
        at[SHOULDER_R] += shoulder
    # Knees bend forwards and elbows back.
    var hips := _frame(at[HIP_L] - at[HIP_R], at[SPINE] - middle())
    var chest := _frame(at[SHOULDER_L] - at[SHOULDER_R], at[NECK] - at[SPINE])
    for side in 2:
        _hinge(HIP_L + side, KNEE_L + side, ANKLE_L + side, hips.z)
        _hinge(SHOULDER_L + side, ELBOW_L + side, WRIST_L + side, -chest.z)
        # The thigh goes back only a little.
        var thigh := at[KNEE_L + side] - at[HIP_L + side]
        var back := -thigh.dot(hips.z) - thigh.length() * .42
        if back > 0.:
            at[KNEE_L + side] += hips.z * back * .7
            at[HIP_L + side] -= hips.z * back * .3

## Keep the middle joint on the `way` side of the line between its ends.
func _hinge(a: int, b: int, c: int, way: Vector3) -> void:
    var line := at[c] - at[a]
    var length := line.length_squared()
    if length < .0001:
        return
    var foot := at[a] + line * clampf((at[b] - at[a]).dot(line) / length, 0., 1.)
    way -= line * (way.dot(line) / length)
    if way.length_squared() < .04:
        return
    way = way.normalized()
    var wrong := .012 - (at[b] - foot).dot(way)
    if wrong > 0.:
        at[b] += way * wrong * .6
        at[a] -= way * wrong * .2
        at[c] -= way * wrong * .2

## Look for the ground under a few points each step. It rarely changes.
func _find_ground() -> void:
    var space := get_skeleton().get_world_3d().direct_space_state
    for n in COUNT:
        if ground[n] != -INF and n % 4 != ground_turn:
            continue
        # From just above it, so a table it falls beside is not taken for the ground.
        ray.from = at[n] + Vector3(0., .2, 0.)
        ray.to = at[n] - Vector3(0., 2.5, 0.)
        var found := space.intersect_ray(ray)
        if found and found.normal.y > .5:
            ground[n] = found.position.y
        elif not found:
            ground[n] = -1000.
    ground_turn = (ground_turn + 1) % 4

## Thrown against something, the trunk and knees stop at it.
func _meet_walls(old: PackedVector3Array, dt: float) -> void:
    var space := get_skeleton().get_world_3d().direct_space_state
    for i in KNEE_R + 1:
        if i >= ELBOW_L and i <= WRIST_R:
            continue
        var go := at[i] - old[i]
        go.y = 0.
        var far := go.length()
        if far < .5 * dt:
            continue
        ray.from = old[i]
        ray.to = old[i] + go * ((far + GIRTH[i]) / far)
        var found := space.intersect_ray(ray)
        if found and absf(found.normal.y) < .5:
            var stop: Vector3 = found.position + found.normal * GIRTH[i]
            at[i].x = stop.x
            at[i].z = stop.z

func _land(old: PackedVector3Array, dt: float) -> void:
    for i in COUNT:
        var deep: float = ground[i] + GIRTH[i] - at[i].y
        if deep <= 0.:
            continue
        var fell := (old[i].y - at[i].y) / dt
        if limp and i <= SHOULDER_R and fell > 1.3 and thud_wait <= 0.:
            thud_wait = .3
            thud.emit(at[i], fell)
        at[i].y += minf(deep, .1)
        # Clothes grip the ground.
        at[i].x = lerpf(at[i].x, old[i].x, .16)
        at[i].z = lerpf(at[i].z, old[i].z, .16)

## Turn the bones to the points. Lengths and everything the points do not cover, such as the
## fingers and the roll of each limb, stay as animated.
func _pose(skeleton: Skeleton3D, place: Transform3D) -> void:
    var into := place.affine_inverse()
    var shown := at
    var k := _eased()
    if k > 0.:
        shown = at.duplicate()
        for i in COUNT:
            shown[i] = at[i].lerp(goal[i], k)
    var x := into * shown
    var t := into * goal
    var hips := _frame(x[HIP_L] - x[HIP_R], x[SPINE] - (x[HIP_L] + x[HIP_R]) * .5) \
        * _frame(t[HIP_L] - t[HIP_R], t[SPINE] - (t[HIP_L] + t[HIP_R]) * .5).transposed()
    var chest := _frame(x[SHOULDER_L] - x[SHOULDER_R], x[NECK] - x[SPINE]) \
        * _frame(t[SHOULDER_L] - t[SHOULDER_R], t[NECK] - t[SPINE]).transposed()
    var a := hips.get_rotation_quaternion()
    var b := chest.get_rotation_quaternion()
    # New global turns, bone by bone. Each is a turn applied over the animated pose.
    var pelvis: int = bones.pelvis
    var origin := (x[HIP_L] + x[HIP_R]) * .5 + a * (poses[pelvis].origin - (t[HIP_L] + t[HIP_R]) * .5)
    skeleton.set_bone_pose_position(pelvis, poses[parents[pelvis]].affine_inverse() * origin)
    _turn(skeleton, pelvis, Quaternion.IDENTITY, a)
    var low := a.slerp(b, .3)
    var mid := a.slerp(b, .7)
    _turn(skeleton, bones.spine_01, a, low)
    _turn(skeleton, bones.spine_02, low, mid)
    _turn(skeleton, bones.spine_03, mid, b)
    var head := _swing(b, t[CROWN] - t[NECK], x[CROWN] - x[NECK])
    var neck := b.slerp(head, .5)
    _turn(skeleton, index[NECK], b, neck)
    _turn(skeleton, index[CROWN], neck, head)
    for side in 2:
        var arm := _swing(b, t[ELBOW_L + side] - t[SHOULDER_L + side], x[ELBOW_L + side] - x[SHOULDER_L + side])
        var fore := _swing(arm, t[WRIST_L + side] - t[ELBOW_L + side], x[WRIST_L + side] - x[ELBOW_L + side])
        _turn(skeleton, index[SHOULDER_L + side], b, arm)
        _turn(skeleton, index[ELBOW_L + side], arm, fore)
        var thigh := _swing(a, t[KNEE_L + side] - t[HIP_L + side], x[KNEE_L + side] - x[HIP_L + side])
        var shin := _swing(thigh, t[ANKLE_L + side] - t[KNEE_L + side], x[ANKLE_L + side] - x[KNEE_L + side])
        var foot := _swing(shin, t[TOE_L + side] - t[ANKLE_L + side], x[TOE_L + side] - x[ANKLE_L + side])
        _turn(skeleton, index[HIP_L + side], a, thigh)
        _turn(skeleton, index[KNEE_L + side], thigh, shin)
        _turn(skeleton, index[ANKLE_L + side], shin, foot)

## The parent's turn, then the shortest swing that brings the bone onto its new line.
static func _swing(parent: Quaternion, from: Vector3, to: Vector3) -> Quaternion:
    var line := (parent * from).normalized()
    var aim := to.normalized()
    if line.dot(aim) > .999999 or line.dot(aim) < -.9999:
        return parent
    return Quaternion(line, aim) * parent

## Set a bone's local rotation, given the turns of its parent and itself in skeleton space.
func _turn(skeleton: Skeleton3D, bone: int, parent: Quaternion, own: Quaternion) -> void:
    skeleton.set_bone_pose_rotation(bone, ((parent * turns[parents[bone]]).inverse() * own * turns[bone]).normalized())
