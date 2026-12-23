extends Node3D
## One copy of the Skatepark hand. Read the authored rotations once so a
## change of pose never starts an animation that fights controller tracking.

const SIDE := ["left", "right"]
const HANDS := [preload("hands/LeftHand.glb"), preload("hands/RightHand.glb")]
const SHADER := preload("carried.gdshader")
const ROOM_LIGHT := preload("room_light.png")

class Joint:
    var bone: int
    var finger: int
    var key: String
    var bend := -1.0
    var relaxed: Quaternion
    var curled: Quaternion
    var closed: Quaternion

var skeleton: Skeleton3D
var joints: Array[Joint] = []
var socket: Vector3
var model: Node3D
var rest_model: Transform3D
var correction := Transform3D.IDENTITY
var index_bones: Array[int] = []

static func surface(color: Texture2D, normal: Texture2D, finish: Texture2D, skin: bool) -> ShaderMaterial:
    var material := ShaderMaterial.new()
    material.shader = SHADER
    material.set_shader_parameter("rooms", ROOM_LIGHT)
    material.set_shader_parameter("approach", preload("approach_light.png"))
    material.set_shader_parameter("cutting", preload("cutting_light.png"))
    material.set_shader_parameter("station", preload("station_light.png"))
    material.set_shader_parameter("headland", preload("headland_light.png"))
    material.set_shader_parameter("headland_day", preload("headland_day.png"))
    material.set_shader_parameter("rooms_day", preload("room_day.png"))
    material.set_shader_parameter("approach_day", preload("approach_day.png"))
    material.set_shader_parameter("cutting_day", preload("cutting_day.png"))
    material.set_shader_parameter("station_day", preload("station_day.png"))
    material.set_shader_parameter("paint", color)
    material.set_shader_parameter("relief", normal)
    material.set_shader_parameter("has_relief", normal != null)
    material.set_shader_parameter("finish_map", finish)
    material.set_shader_parameter("skin", skin)
    return material

func setup(side: int) -> void:
    name = SIDE[side].capitalize() + "Hand"
    model = HANDS[side].instantiate()
    add_child(model)
    skeleton = model.find_child("Skeleton3D", true, false)
    var mesh: MeshInstance3D = skeleton.find_children("*", "MeshInstance3D", false)[0]
    var path: String = "res://vr/hands/skin/" + SIDE[side]
    mesh.material_override = surface(load(path+"_albedo.png"),load(path+"_normal.png"),load(path+"_roughness.png"),true)
    mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    mesh.extra_cull_margin = .22
    for n in [1, 2, 3]:
        index_bones.append(skeleton.find_bone("b_%s_index%d" % ["l" if side == 0 else "r", n]))
    var player: AnimationPlayer = model.find_child("AnimationPlayer", true, false)
    var rest := _sample(player.get_animation("Open"))
    var curled := _sample(player.get_animation("Grip"))
    var closed := _sample(player.get_animation("Fist"))
    player.free()
    for bone in rest:
        var j := Joint.new()
        j.bone = bone
        var label := String(skeleton.get_bone_name(bone))
        j.key = label.substr(4)
        j.finger = 0 if "_index" in label else (1 if "_thumb" in label else 2)
        j.relaxed = rest[bone]
        j.curled = curled[bone]
        j.closed = closed[bone]
        joints.append(j)

    # Skatepark authored the wrist at the origin. Centre its socket on the controller.
    model.rotation.z = PI * (.5 if side == 0 else -.5)
    var bone := skeleton.find_bone("b_l_grip" if side == 0 else "b_r_grip")
    var bind: Transform3D = model.transform * skeleton.get_parent().transform * skeleton.transform
    socket = bind * skeleton.get_bone_global_rest(bone).origin
    model.position = -socket
    rest_model = model.transform
    pose(Vector3.ZERO, 1.0)

## The tip of the index finger in the world: a little past the last joint, along the last bone.
func index_tip() -> Vector3:
    var last := (skeleton.global_transform * skeleton.get_bone_global_pose(index_bones[2])).origin
    var before := (skeleton.global_transform * skeleton.get_bone_global_pose(index_bones[1])).origin
    return last + (last - before) * .9

func _sample(clip: Animation) -> Dictionary:
    var result := {}
    for track in clip.get_track_count():
        if clip.track_get_type(track) == Animation.TYPE_ROTATION_3D:
            var bone := skeleton.find_bone(clip.track_get_path(track).get_concatenated_subnames())
            if bone >= 0:
                result[bone] = clip.rotation_track_interpolate(track,clip.length).normalized()
    return result

# The controller transform stays live. Only the local pose change is eased.
func pose(free: Vector3, ease: float, target := Transform3D.IDENTITY, fit: Dictionary = {}, amount := 0.0) -> void:
    var desired := Transform3D.IDENTITY.interpolate_with(target, amount)
    correction = correction.interpolate_with(desired, ease)
    model.transform = correction * rest_model
    for j in joints:
        var bend := free[j.finger]
        if amount > 0.0:
            bend = lerpf(bend, fit[j.key], amount)
        if is_equal_approx(j.bend, bend):
            continue
        j.bend = lerpf(j.bend,bend,ease)
        var rotation := j.relaxed.slerp(j.curled, minf(1.,j.bend/.65))
        if j.bend > .65:
            rotation = j.curled.slerp(j.closed, (j.bend-.65)/.35)
        skeleton.set_bone_pose_rotation(j.bone, rotation)
