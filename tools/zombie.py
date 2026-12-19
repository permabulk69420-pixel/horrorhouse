"""Add a shamble, attack, hit and death to the Wayfarer zombie and export it for Godot.

blender -b --factory-startup -P tools/zombie.py

Reads art_source/Wayfarer.glb (rigged, with an idle) and writes vr/zombie/wayfarer.glb.
Poses are written as rotations in armature space relative to each bone's rest, with the
parent at rest, so the numbers read as "bend the knee 40 degrees" rather than bone rolls.
Blender axes: the character faces -Y, its left side is +X and Z is up.
"""

from math import cos, pi, radians, sin
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

FPS = 30
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
root = Path.cwd()


def rot(axis, degrees):
    return Quaternion(axis, radians(degrees))


def smooth(s):
    s = min(1.0, max(0.0, s))
    return s * s * (3 - 2 * s)


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root / "art_source" / "Wayfarer.glb"))
for ob in list(bpy.data.objects):
    if ob.type == "MESH" and len(ob.data.vertices) < 100:
        # The importer's bone display shape.
        bpy.data.objects.remove(ob)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
bones = arm.data.bones
rest = {b.name: b.matrix_local.to_quaternion() for b in bones}


def direction(name):
    b = bones[name]
    return (b.tail_local - b.head_local).normalized()


# Hands and fingers keep the idle's claw.
idle = arm.animation_data.action
idle.name = "Idle"
# The importer wraps the idle in an NLA track under its old name. Export actions by name.
for track in list(arm.animation_data.nla_tracks):
    arm.animation_data.nla_tracks.remove(track)
bpy.context.scene.frame_set(0)
claw = {pb.name: pb.rotation_quaternion.copy() for pb in arm.pose.bones if "hand" in pb.name or pb.name.split("_")[0] in
        ("index", "middle", "pinky", "ring", "thumb")}


class Aim:
    """Point a bone along a direction in armature space, whatever its parents do."""

    def __init__(self, *target):
        self.target = Vector(target).normalized()


def arms(left_upper, left_lower, right_upper, right_lower):
    return dict(upperarm_l=Aim(*left_upper), lowerarm_l=Aim(*left_lower),
                upperarm_r=Aim(*right_upper), lowerarm_r=Aim(*right_lower))


order = sorted(bones, key=lambda b: len(b.parent_recursive))


def resolve(pose):
    """Turn a pose into rotations relative to each parent at rest. Aims follow the chain."""
    out, chain = {}, {}
    for b in order:
        parent = chain.get(b.parent.name, Quaternion()) if b.parent else Quaternion()
        value = pose.get(b.name)
        if isinstance(value, Aim):
            value = direction(b.name).rotation_difference(parent.inverted() @ value.target)
        if value is not None:
            out[b.name] = value
        chain[b.name] = parent @ (value or Quaternion())
    for key, value in pose.items():
        if key.endswith("@"):
            out[key] = value
    return out


def leg(side, thigh, knee, ankle=0.0, splay=0.0):
    """Thigh forward, knee bent back, foot kept level unless ankle is given."""
    s = 1 if side == "l" else -1
    return {
        f"thigh_{side}": rot(Z, splay * s) @ rot(X, -thigh),
        f"calf_{side}": rot(X, knee),
        f"foot_{side}": rot(X, thigh - knee + ankle),
    }


def shamble(t):
    """One 1.6 s cycle. The left leg walks, the right one drags with the toe down."""
    a = 2 * pi * t
    p = {}
    pl, pr = t % 1, (t + 0.5) % 1
    swing = lambda q: sin(pi * (q - 0.5) / 0.5) if q > 0.5 else 0.0
    p.update(leg("l", 6 + 24 * cos(2 * pi * pl), 6 + 44 * swing(pl)))
    p.update(leg("r", 2 + 14 * cos(2 * pi * pr), 8 + 16 * swing(pr), ankle=-16, splay=12))
    p["pelvis"] = rot(Z, 7 * cos(a)) @ rot(Y, 4 * sin(a))
    p["pelvis@"] = Vector((0.035 * sin(a), 0.0, -0.05 + 0.022 * abs(sin(a))))
    p["spine_01"] = rot(X, 10) @ rot(Z, -3 * cos(a))
    p["spine_02"] = rot(X, 9) @ rot(Y, -3 * sin(a)) @ rot(Z, -2 * cos(a))
    p["spine_03"] = rot(X, 8)
    p["neck_01"] = rot(X, 10)
    p["head"] = rot(Y, -20 + 3 * sin(a)) @ rot(X, 6 + 5 * sin(2 * a))
    p["clavicle_l"] = rot(X, 8)
    p.update(arms((0.22, -0.9, -0.3 + 0.05 * sin(2 * a)), (0.1, -0.94, -0.26 + 0.05 * sin(2 * a)),
                  (-0.26, -0.24 * cos(a), -0.94), (-0.14, -0.4 - 0.24 * cos(a), -0.9)))
    return p


def blend(a, b, s):
    a, b = resolve(a), resolve(b)
    out = {}
    for key in a.keys() | b.keys():
        x, y = a.get(key), b.get(key)
        if key.endswith("@"):
            out[key] = (x if x is not None else Vector()).lerp(y if y is not None else Vector(), s)
        else:
            out[key] = (x or Quaternion()).slerp(y or Quaternion(), s)
    return out


def keyed(poses, t):
    """Interpolate a list of (time, pose) with eased blends."""
    for (t0, a), (t1, b) in zip(poses, poses[1:]):
        if t <= t1:
            return blend(a, b, smooth((t - t0) / (t1 - t0)))
    return resolve(poses[-1][1])


stance = shamble(0.0)


def attack():
    windup = dict(stance)
    windup.update(leg("l", 10, 14))
    windup.update(leg("r", -4, 10))
    windup.update(spine_01=rot(X, 0), spine_02=rot(X, -4), spine_03=rot(X, -4), neck_01=rot(X, -6), head=rot(Y, -12) @ rot(X, -10))
    windup.update(arms((0.3, -0.55, 0.75), (0.15, -0.8, 0.55), (-0.3, -0.55, 0.75), (-0.15, -0.8, 0.55)))
    windup["pelvis@"] = Vector((0, 0.04, -0.04))
    strike = dict(stance)
    strike.update(leg("l", 32, 34))
    strike.update(leg("r", -14, 12, ankle=-10))
    strike.update(spine_01=rot(X, 16), spine_02=rot(X, 14), spine_03=rot(X, 10), neck_01=rot(X, 6), head=rot(Y, -8) @ rot(X, 4))
    strike.update(arms((0.15, -0.95, -0.2), (0.05, -0.9, -0.42), (-0.15, -0.95, -0.2), (-0.05, -0.9, -0.42)))
    strike["pelvis@"] = Vector((0, -0.12, -0.09))
    strike["pelvis"] = Quaternion()
    return [(0.0, stance), (0.38, windup), (0.56, strike), (0.78, strike), (1.2, stance)], 1.2


def hit():
    jolt = dict(stance)
    jolt.update(spine_01=rot(X, -6), spine_02=rot(X, -10), spine_03=rot(X, -8), neck_01=rot(X, -12), head=rot(Y, -30) @ rot(X, -16))
    jolt.update(arms((0.7, -0.15, -0.65), (0.5, -0.5, -0.7), (-0.7, -0.2, -0.65), (-0.5, -0.55, -0.68)))
    jolt["pelvis@"] = Vector((0, 0.07, -0.06))
    return [(0.0, stance), (0.12, jolt), (0.5, stance)], 0.5


def death():
    jolt = hit()[0][1][1]
    buckle = dict(stance)
    buckle.update(leg("l", 46, 92))
    buckle.update(leg("r", 38, 84, ankle=-10))
    buckle.update(spine_01=rot(X, 18), spine_02=rot(X, 16), spine_03=rot(X, 10), neck_01=rot(X, 12), head=rot(Y, -34) @ rot(X, 10))
    buckle.update(arms((0.35, -0.3, -0.88), (0.25, -0.5, -0.83), (-0.35, -0.3, -0.88), (-0.25, -0.5, -0.83)))
    buckle["pelvis@"] = Vector((0, -0.05, -0.34))
    buckle["pelvis"] = Quaternion()
    fall = dict(buckle)
    fall["Root"] = rot(X, 58)
    fall["Root@"] = Vector((0, -0.18, 0.05))
    fall.update(leg("l", 20, 40))
    fall.update(leg("r", 14, 34, ankle=-10))
    fall.update(arms((0.35, -0.8, -0.5), (0.3, -0.75, -0.6), (-0.35, -0.8, -0.5), (-0.3, -0.75, -0.6)))
    down = dict(fall)
    down["Root"] = rot(X, 90)
    down["Root@"] = Vector((0, -0.3, 0.13))
    down["pelvis@"] = Vector((0, -0.02, -0.33))
    down.update(leg("l", 6, 14, ankle=30))
    down.update(leg("r", 2, 10, ankle=30, splay=16))
    down.update(spine_01=rot(X, 2), spine_02=rot(X, 0), spine_03=rot(X, 0), neck_01=rot(X, -10), head=rot(Y, -70))
    down.update(arms((0.9, -0.3, -0.05), (0.6, -0.78, -0.06), (-0.15, -0.98, -0.05), (-0.4, -0.9, -0.06)))
    settle = dict(down)
    settle["Root@"] = Vector((0, -0.3, 0.125))
    return [(0.0, stance), (0.15, jolt), (0.55, buckle), (1.05, fall), (1.38, down), (1.6, settle), (1.8, settle)], 1.8


def bake(name, sample, length, loop):
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    arm.animation_data.action = action
    frames = round(length * FPS)
    last = {}
    for f in range(frames + 1):
        t = f / frames if loop else f / FPS
        pose = sample(t)
        for pb in arm.pose.bones:
            pb.rotation_mode = "QUATERNION"
            r = rest[pb.name]
            if pb.name in pose:
                q = r.inverted() @ pose[pb.name] @ r
            elif pb.name in claw:
                q = claw[pb.name]
            else:
                q = Quaternion()
            if pb.name in last and last[pb.name].dot(q) < 0:
                q = -q
            last[pb.name] = q
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f)
            offset = pose.get(pb.name + "@")
            pb.location = r.inverted() @ offset if offset is not None else Vector()
            if pb.name in ("pelvis", "Root"):
                pb.keyframe_insert("location", frame=f)
    for fc in action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
    return action


bake("Shamble", lambda t: resolve(shamble(t)), 1.6, True)
for name, build in (("Attack", attack), ("Hit", hit), ("Death", death)):
    poses, length = build()
    bake(name, lambda t, p=poses: keyed(p, t), length, False)
arm.animation_data.action = idle
bpy.context.scene.render.fps = FPS

out = root / "vr" / "zombie" / "wayfarer.glb"
out.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=str(out),
    export_format="GLB",
    export_animation_mode="ACTIONS",
    export_force_sampling=True,
    export_frame_step=1,
    export_anim_single_armature=True,
    export_vertex_color="ACTIVE",
    export_yup=True,
)
print("wrote", out, [a.name for a in bpy.data.actions])
