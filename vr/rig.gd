extends Node3D
## Visual attachments in XROrigin space. The hands share one tracked pose
## convention whether empty or carrying one of the models.

const Hand := preload("hand.gd")
const PROPS := [
    preload("props/kite/visual.glb"),
    preload("props/jackal/visual.glb"),
    preload("props/rill/Rill-04.glb"),
    preload("props/kestrel/Kestrel-07.glb"),
]
const COLORS := [preload("props/kite/color.jpg"), preload("props/jackal/color.png")]
const NORMALS := [preload("props/kite/normal.png"), preload("props/jackal/normal.png")]
const FINISH := [preload("props/kite/mr.png"), preload("props/jackal/mr.png")]
const NAMES := ["kite", "jackal", "rill", "kestrel"]
const EMPTY := -1
const RILL := 2

class Fit:
    var offset: Transform3D
    var flex: Dictionary

    func _init(data: Dictionary):
        var v: Array = data.offset
        var q: Array = data.rotation
        offset = Transform3D(Basis(Quaternion(q[0],q[1],q[2],q[3]).normalized()), Vector3(v[0],v[1],v[2]))
        flex = data.flex

var poses: Array[Dictionary] = []
@onready var controllers: Array[XRController3D] = [$"../Left", $"../Right"]
var hands: Array[Hand] = []
var items: Array[Node3D] = []
var contacts: Array[Transform3D] = []
var grip_to_forward: Array[Basis] = [Basis.IDENTITY, Basis.IDENTITY]
var active := EMPTY
var side := 1
var beam: SpotLight3D
var emitter: StandardMaterial3D

func _ready() -> void:
    set_process(false)
    var xr := XRServer.find_interface("OpenXR")
    if xr and xr.is_initialized():
        prepare()
        set_process(true)

func prepare() -> void:
    if not hands.is_empty():
        return
    for i in 2:
        controllers[i].button_pressed.connect(_pressed.bind(i))
        var hand := Hand.new()
        add_child(hand)
        hand.setup(i)
        hand.visible = false
        hands.append(hand)
    var library: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://vr/poses.json"))
    for i in PROPS.size():
        var solutions := {}
        for marker in library[NAMES[i]]:
            var pair: Array = library[NAMES[i]][marker]
            solutions[marker] = [Fit.new(pair[0]), Fit.new(pair[1])]
        poses.append(solutions)
        var item: Node3D = PROPS[i].instantiate()
        item.visible = false
        add_child(item)
        items.append(item)
        if item.has_node("Display"):
            var mesh: MeshInstance3D = item.get_node("Display")
            mesh.material_override = Hand.surface(COLORS[i], NORMALS[i], FINISH[i], false)
            mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
            var primary: Transform3D = mesh.transform * mesh.get_node("Primary").transform
            var secondary: Transform3D = mesh.transform * mesh.get_node("Secondary").transform
            mesh.transform = primary.affine_inverse() * mesh.transform
            contacts.append(primary.affine_inverse() * secondary)
        else:
            _prepare_glb(item)
            contacts.append(Transform3D.IDENTITY)

func _prepare_glb(item: Node3D) -> void:
    # The supplied GLBs keep all their artwork and markers under one root.
    var primary: Node3D = item.find_child("Grip_Primary", true, false)
    primary.get_parent().transform = primary.transform.affine_inverse()
    var paint: ShaderMaterial
    for mesh: MeshInstance3D in item.find_children("*", "MeshInstance3D", true, false):
        mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        var source: StandardMaterial3D = mesh.mesh.surface_get_material(0)
        if mesh.name == &"Emitter":
            emitter = source.duplicate()
            emitter.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
            mesh.material_override = emitter
        else:
            if not paint:
                paint = Hand.surface(source.albedo_texture, source.normal_texture, source.roughness_texture, false)
            mesh.material_override = paint
    var socket := item.find_child("Beam_Origin", true, false)
    if socket:
        beam = SpotLight3D.new()
        beam.name = "Torch"
        beam.spot_range = 15.
        beam.spot_angle = 23.
        beam.spot_angle_attenuation = 1.85
        beam.spot_attenuation = 1.04
        beam.light_energy = 8.6
        beam.light_color = Color("e0ecff")
        beam.light_specular = 0.
        beam.shadow_enabled = true
        beam.shadow_bias = .045
        beam.shadow_normal_bias = .7
        socket.add_child(beam)
        _set_torch(true)

func _set_torch(on: bool) -> void:
    # The light inherits visibility and tracking loss from its GLB.
    beam.visible = on
    emitter.albedo_color = Color("d0efff") if on else Color("273037")

func _pressed(button: StringName, index: int) -> void:
    if not controllers[index].get_has_tracking_data():
        return
    if button == &"ax_button":
        cycle(index)
    elif button == &"by_button" and index == 1 and active == RILL:
        _set_torch(not beam.visible)

# The same button on the other controller transfers the displayed item.
func cycle(index: int) -> void:
    if active == EMPTY or index == side:
        active = active + 1 if active + 1 < items.size() else EMPTY
    side = index
    for item in items:
        item.visible = false

func _track_hand(i: int) -> void:
    var controller := controllers[i]
    var hand := hands[i]
    hand.visible = controller.get_has_tracking_data()
    if not hand.visible:
        return
    # Keep the grip position. Its local axes are device dependent, whereas
    # OpenXR's forward ray matches the -Z convention of these avatar assets.
    # Both transforms are adjusted into the same XROrigin coordinate space.
    var grip := controller.transform
    var tracker := XRServer.get_tracker(controller.tracker) as XRPositionalTracker
    var forward: XRPose = tracker.get_pose(&"aim") if tracker else null
    if forward and forward.has_tracking_data:
        grip_to_forward[i] = grip.basis.inverse() * forward.get_adjusted_transform().basis
    # Retain the last controller-relative correction during a ray dropout.
    hand.transform = Transform3D(grip.basis * grip_to_forward[i], grip.origin)

func _process(delta: float) -> void:
    for i in 2:
        _track_hand(i)
    update_visuals(delta, Vector2(controllers[0].get_float("grip"), controllers[1].get_float("grip")),
        Vector2(controllers[0].get_float("trigger"), controllers[1].get_float("trigger")))

func update_visuals(delta: float, squeeze: Vector2, touch: Vector2) -> void:
    var primary := hands[side]
    var showing := active != EMPTY and primary.visible
    if active != EMPTY:
        items[active].visible = showing
        items[active].transform = primary.transform
    for i in 2:
        var hand := hands[i]
        if not hand.visible:
            continue
        var grip := clampf(squeeze[i],0.,1.)
        var flex := clampf(touch[i],0.,1.)
        var free := Vector3(.08 + .92*flex, maxf(.12 + .48*flex,grip), .14 + .86*grip)
        var ease := 1.-exp(-delta*32.)
        if showing and i == side:
            var fit: Fit = poses[active].Primary[i]
            hand.pose(free, ease, fit.offset, fit.flex, 1.)
        elif showing and poses[active].has("Secondary"):
            # Follow the free controller until the avatar reaches the other marker.
            # Never move the displayed prop to compensate for controller separation.
            var target: Transform3D = primary.transform * contacts[active]
            var distance := target.origin.distance_to(hand.position)
            var weight := smoothstep(.25,.8,grip) * (1.-smoothstep(.058,.139,distance))
            var fit: Fit = poses[active].Secondary[i]
            var relative := hand.transform.affine_inverse() * target * fit.offset
            hand.pose(free, ease, relative, fit.flex, weight)
        else:
            hand.pose(free, ease)
