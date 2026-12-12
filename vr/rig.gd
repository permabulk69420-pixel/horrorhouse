extends Node3D
## Cosmetic controller models. Everything is in XROrigin space, including
## the baked asset markers. The attachments have no physics or actions.

const Hand := preload("hand.gd")
const PROPS := [
    preload("props/kite/visual.glb"),
    preload("props/jackal/visual.glb"),
]
const COLORS := [preload("props/kite/color.jpg"), preload("props/jackal/color.png")]
const NORMALS := [preload("props/kite/normal.png"), preload("props/jackal/normal.png")]
const FINISH := [preload("props/kite/mr.png"), preload("props/jackal/mr.png")]
const NAMES := ["kite", "jackal"]
const EMPTY := -1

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
var active := EMPTY
var side := 1

func _ready() -> void:
    set_process(false)
    var xr := XRServer.find_interface("OpenXR")
    if xr and xr.is_initialized():
        prepare()
        for i in 2:
            controllers[i].button_pressed.connect(_pressed.bind(i))
        set_process(true)

func prepare() -> void:
    if not hands.is_empty():
        return
    for i in 2:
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
        add_child(item)
        var mesh: MeshInstance3D = item.get_node("Display")
        mesh.material_override = Hand.surface(COLORS[i], NORMALS[i], FINISH[i], false)
        mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        var primary: Transform3D = mesh.transform * mesh.get_node("Primary").transform
        var secondary: Transform3D = mesh.transform * mesh.get_node("Secondary").transform
        mesh.transform = primary.affine_inverse() * mesh.transform
        contacts.append(primary.affine_inverse() * secondary)
        item.visible = false
        items.append(item)

func _pressed(button: StringName, index: int) -> void:
    if button == &"ax_button" and controllers[index].get_has_tracking_data():
        cycle(index)

# The same button on the other controller transfers the displayed item.
func cycle(index: int) -> void:
    if active == EMPTY or index == side:
        active = active + 1 if active + 1 < items.size() else EMPTY
    side = index
    for item in items:
        item.visible = false

func _process(delta: float) -> void:
    for i in 2:
        var controller := controllers[i]
        hands[i].visible = controller.get_has_tracking_data()
        if hands[i].visible:
            hands[i].transform = controller.transform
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
