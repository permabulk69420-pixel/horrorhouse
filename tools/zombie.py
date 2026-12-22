"""Retarget Quaternius's CC0 zombie and get-up clips onto the Wayfarer zombie and export it.

blender -b --factory-startup -P tools/zombie.py

Reads art_source/Wayfarer.glb and the trimmed clip files in art_source/quaternius, and writes
vr/zombie/wayfarer.glb. The clips come from a T-posed rig and the Wayfarer stands in an A-pose,
so each bone follows the source bone's direction measured from a reference pose in which the
source has been turned to match the Wayfarer's rest. Copying rotations alone would push the
arms into the body.
"""

from pathlib import Path

import bpy

FPS = 30
root = Path.cwd()
# Game clip, source file, source action and the seconds of it to keep. Hits and deaths have no
# clips: vr/body.gd moves the body itself.
CLIPS = [
    ("Idle", "UAL2_zombie.glb", "Zombie_Idle_Loop", None),
    ("Shamble", "UAL2_zombie.glb", "Zombie_Walk_Fwd_Loop", None),
    ("Attack", "UAL2_zombie.glb", "Zombie_Scratch", None),
    # Off its back, by way of a crouch, and off its face by way of one knee.
    ("Rise", "UAL2_zombie.glb", "LayToIdle", None),
    ("Haul", "UAL1_kneel.glb", "Fixing_Kneeling", (3.3, 5.0)),
]

# The first library uses Rigify deform names. The second matches the Wayfarer's Unreal-style names.
RIGIFY = {"root": "root", "pelvis": "DEF-hips", "spine_01": "DEF-spine.001", "spine_02": "DEF-spine.002",
          "spine_03": "DEF-spine.003", "neck_01": "DEF-neck", "head": "DEF-head"}
for side, s in (("l", "L"), ("r", "R")):
    RIGIFY.update({f"clavicle_{side}": f"DEF-shoulder.{s}", f"upperarm_{side}": f"DEF-upper_arm.{s}",
                   f"lowerarm_{side}": f"DEF-forearm.{s}", f"hand_{side}": f"DEF-hand.{s}",
                   f"thigh_{side}": f"DEF-thigh.{s}", f"calf_{side}": f"DEF-shin.{s}",
                   f"foot_{side}": f"DEF-foot.{s}", f"ball_{side}": f"DEF-toe.{s}"})
    for i in (1, 2, 3):
        RIGIFY[f"thumb_0{i}_{side}"] = f"DEF-thumb.0{i}.{s}"
        for finger in ("index", "middle", "pinky", "ring"):
            RIGIFY[f"{finger}_0{i}_{side}"] = f"DEF-f_{finger}.0{i}.{s}"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = FPS


def load(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE")
    for ob in new:
        if ob.type == "MESH" and len(ob.data.vertices) < 100:
            # The importer's bone display shape.
            bpy.data.objects.remove(ob)
    if arm.animation_data:
        for track in list(arm.animation_data.nla_tracks):
            arm.animation_data.nla_tracks.remove(track)
    return arm


target = load(root / "art_source" / "Wayfarer.glb")
# The supplied idle is replaced by the library's zombie idle.
for action in list(bpy.data.actions):
    bpy.data.actions.remove(action)
sources = {}
for _, file, *_ in CLIPS:
    if file not in sources:
        before = set(bpy.data.actions)
        sources[file] = (load(root / "art_source" / "quaternius" / file), [a for a in bpy.data.actions if a not in before])

bones = target.data.bones
order = sorted(bones, key=lambda b: len(b.parent_recursive))
rest = {b.name: b.matrix_local.to_quaternion() for b in bones}


def direction(bone):
    return (bone.tail_local - bone.head_local).normalized()


def pairs(source):
    """Target bone -> source bone, and each pair's offset from the matched reference pose."""
    names = {b.name.lower(): b.name for b in source.data.bones}
    rigify = "DEF-hips" in source.data.bones
    out = {}
    for b in bones:
        key = b.name.lower()
        src = RIGIFY.get(key) if rigify else names.get(key)
        if not src:
            continue
        sb = source.data.bones[src]
        reference = direction(sb).rotation_difference(direction(b)) @ sb.matrix_local.to_quaternion()
        out[b.name] = (src, reference.inverted() @ rest[b.name])
    return out


def bake(name, source, action, mapping, keep):
    source.animation_data.action = action
    start, end = (round(f) for f in action.frame_range)
    if keep:
        start, end = start + round(keep[0] * FPS), start + round(keep[1] * FPS)
    pelvis = next(t for t in mapping if t.lower() == "pelvis")
    src_pelvis = source.pose.bones[mapping[pelvis][0]]
    rest_height = source.data.bones[mapping[pelvis][0]].head_local.copy()
    scale = bones[pelvis].head_local.z / rest_height.z
    clip = bpy.data.actions.new(name)
    clip.use_fake_user = True
    target.animation_data_create()
    target.animation_data.action = clip
    last = {}
    for f in range(start, end + 1):
        bpy.context.scene.frame_set(f)
        pose = {}
        for b in order:
            if b.name in mapping:
                src, offset = mapping[b.name]
                pose[b.name] = source.pose.bones[src].matrix.to_quaternion() @ offset
            elif b.parent:
                pose[b.name] = pose[b.parent.name] @ rest[b.parent.name].inverted() @ rest[b.name]
            else:
                pose[b.name] = rest[b.name]
        for b in order:
            pb = target.pose.bones[b.name]
            pb.rotation_mode = "QUATERNION"
            if b.parent:
                q = rest[b.name].inverted() @ rest[b.parent.name] @ pose[b.parent.name].inverted() @ pose[b.name]
            else:
                q = rest[b.name].inverted() @ pose[b.name]
            if b.name in last and last[b.name].dot(q) < 0:
                q = -q
            last[b.name] = q
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f - start)
        # Hip travel, scaled by leg length, in the pelvis's rest frame.
        pb = target.pose.bones[pelvis]
        pb.location = rest[pelvis].inverted() @ ((src_pelvis.head - rest_height) * scale)
        pb.keyframe_insert("location", frame=f - start)
    for fc in clip.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"
    print(f"{name}: {action.name} {(end - start) / FPS:.2f} s")


for name, file, action_name, keep in CLIPS:
    source, actions = sources[file]
    action = next(a for a in actions if a.name.startswith(action_name))
    bake(name, source, action, pairs(source), keep)

# Only the Wayfarer and its new clips are exported.
for source, actions in sources.values():
    for action in actions:
        bpy.data.actions.remove(action)
    bpy.data.objects.remove(source)
target.animation_data.action = bpy.data.actions["Idle"]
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
print("wrote", out, sorted(a.name for a in bpy.data.actions))
