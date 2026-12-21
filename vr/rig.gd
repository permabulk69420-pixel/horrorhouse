extends Node3D
## Input and avatar attachment in XROrigin space. Loose pickups remain
## siblings of the player so walking and turning never move dropped items.

const Hand := preload("hand.gd")
const Pickup := preload("pickup.gd")
const Ribbon := preload("ribbon.gd")
const Watch := preload("watch.gd")
const Pack := preload("pack.gd")
const PackMenu := preload("pack_menu.gd")
const ACCESSORIES := [preload("props/rill/Rill-04.glb"), preload("props/kestrel/Kestrel-07.glb")]
const REACH := 1.0
const NAMES := ["kite", "jackal", "rill", "kestrel"]
const EMPTY := -1
const RILL := 2
const KESTREL := 3
# Machete blade in the hand's frame, from just past the guard to the tip.
const BLADE_BASE := Vector3(0., 0., -.11)
const BLADE_TIP := Vector3(0., .017, -.434)
# The tip has to move this fast for a swing to cut.
const SWING := 2.2
# A free hand this close to a wardrobe knob takes the door instead of a pickup.
const KNOB_REACH := .12
# A packed item belongs to neither hand.
const STORED := 2
# The watch starts the night at 22:00 and keeps real time for now.
const NIGHTFALL := 22. * 60.
# A hand this close to a hip holsters or draws. Hips hang from the head's height and heading.
const HIP_REACH := .17
const HIP_DROP := .7
const HIP_SIDE := .2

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
@onready var head: XRCamera3D = $"../Head"
@onready var pickups: Array[Pickup] = [%Kite, %Jackal]
var held: Array[Pickup] = [null, null]
var doors: Array[Node3D] = [null, null]
var hints: Array[Ribbon] = []
var grip_down := [false, false]
var pressed := [false, false]
var lost := Vector2.ZERO
var support := EMPTY
var slide_origin := 0.
var haptics := false
var grip_to_forward: Array[Basis] = [Basis.IDENTITY, Basis.IDENTITY]
var active := EMPTY
var side := 1
var beam: SpotLight3D
var last_tip := Vector3.INF
var swing_cool := 0.
var emitter: StandardMaterial3D
var watch: Watch
var pack := Pack.new()
var menu: PackMenu
var clock := NIGHTFALL
var holster: Pickup
var sheath: Node3D

func _ready() -> void:
    set_process(false)
    set_physics_process(false)
    var xr := XRServer.find_interface("OpenXR")
    if xr and xr.is_initialized():
        haptics = true
        prepare()
        set_process(true)
        set_physics_process(true)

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
        hints.append(Ribbon.new())
        add_child(hints[i])
    var library: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://vr/poses.json"))
    for i in NAMES.size():
        var solutions := {}
        for marker in library[NAMES[i]]:
            var pair: Array = library[NAMES[i]][marker]
            solutions[marker] = [Fit.new(pair[0]), Fit.new(pair[1])]
        poses.append(solutions)
    watch = Watch.new()
    hands[0].model.add_child(watch)
    menu = PackMenu.new()
    menu.name = "Pack"
    add_child(menu)
    menu.chosen.connect(_take_out)
    menu.dismissed.connect(_close_pack)
    for scene in ACCESSORIES:
        var item: Node3D = scene.instantiate()
        item.visible = false
        add_child(item)
        items.append(item)
        _prepare_glb(item)
    # The machete on the left hip whenever it is not in a hand.
    sheath = ACCESSORIES[KESTREL - RILL].instantiate()
    sheath.top_level = true
    add_child(sheath)
    _prepare_glb(sheath)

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
        if held[index]:
            held[index].animate_cycle()
        elif support != index:
            cycle(index)
    elif button == &"by_button" and index == 1 and active == RILL:
        _set_torch(not beam.visible)

# The same button on the other controller transfers the displayed item.
func cycle(index: int) -> void:
    if active == EMPTY:
        active = RILL
    elif index == side:
        active = active + 1 if active + 1 < NAMES.size() else EMPTY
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
    _slash(delta)

## Cut anything on the enemy layer that the machete passes through quickly.
func _slash(delta: float) -> void:
    swing_cool = maxf(0., swing_cool - delta)
    var blade := items[KESTREL - RILL]
    if active != KESTREL or not blade.visible or delta <= 0.:
        last_tip = Vector3.INF
        return
    var base := blade.global_transform * BLADE_BASE
    var tip := blade.global_transform * BLADE_TIP
    var was := last_tip
    last_tip = tip
    if was == Vector3.INF or swing_cool > 0.:
        return
    var speed := tip.distance_to(was) / delta
    if speed < SWING:
        return
    var space := get_world_3d().direct_space_state
    # Along the blade, then along the path the tip swept since the last frame.
    var along := PhysicsRayQueryParameters3D.create(base, tip, Pickup.ENEMY)
    along.hit_from_inside = true
    for ray in [along, PhysicsRayQueryParameters3D.create(was, tip, Pickup.ENEMY)]:
        var hit := space.intersect_ray(ray)
        if hit and hit.collider.has_method("slash"):
            hit.collider.slash(hit.position, clampf(18. + (speed - SWING) * 9., 18., 60.))
            swing_cool = .35
            _buzz(side, .9, .08)
            return

func update_visuals(delta: float, squeeze: Vector2, touch: Vector2) -> void:
    var primary := hands[side]
    var showing := active != EMPTY and primary.visible
    if active != EMPTY:
        items[active-RILL].visible = showing
        items[active-RILL].transform = primary.transform
    for i in 2:
        var hand := hands[i]
        if not hand.visible:
            continue
        var grip := clampf(squeeze[i],0.,1.)
        var flex := clampf(touch[i],0.,1.)
        var free := Vector3(.08 + .92*flex, maxf(.12 + .48*flex,grip), .14 + .86*grip)
        var ease := 1.-exp(-delta*32.)
        if held[i]:
            var item := held[i]
            item.global_transform = hand.global_transform
            var fit: Fit = poses[item.kind].Primary[i]
            hand.pose(free, ease, fit.offset, fit.flex, 1.)
        elif showing and i == side:
            var fit: Fit = poses[active].Primary[i]
            hand.pose(free, ease, fit.offset, fit.flex, 1.)
        elif support == i:
            var item := held[1-i]
            var fit: Fit = poses[item.kind].Secondary[i]
            var target := hand.global_transform.affine_inverse() * item.contact.global_transform
            hand.pose(free, ease, target * fit.offset, fit.flex, 1.)
        else:
            hand.pose(free, ease)

func _buzz(i: int, strength: float, duration: float) -> void:
    if haptics:
        controllers[i].trigger_haptic_pulse(&"haptic", 0., strength, duration, 0.)

func _candidate(hand: Hand) -> Pickup:
    # Prefer pointing at the marker. Within palm reach direction is optional.
    var best: Pickup
    var score := INF
    var start := hand.global_position
    for item in pickups:
        if item.owner_hand != EMPTY:
            continue
        var diff := item.global_position - start
        var distance := diff.length()
        if distance > REACH:
            continue
        var alignment := -hand.global_basis.z.dot(diff.normalized())
        if distance > .20 and alignment < .38:
            continue
        # At a distance, favour the item nearest the pointing ray, even
        # when its neighbour sits a little closer on the same surface.
        var off_axis := sqrt(maxf(0., 2. - 2.*alignment))
        var cost := distance*.22 + off_axis*minf(distance, .58)
        if distance < .13:
            cost = distance
        if cost >= score:
            continue
        var space := get_world_3d().direct_space_state
        var ray := PhysicsRayQueryParameters3D.create(start, item.global_position, Pickup.WORLD)
        ray.hit_from_inside = true
        if space.intersect_ray(ray):
            continue
        ray.from = head.global_position
        ray.to = start
        if space.intersect_ray(ray):
            continue
        score = cost
        best = item
    return best

## The right (pistol) or left (machete) hip: beside and below the head, facing where it faces.
func hip(right: bool) -> Transform3D:
    var forward := -head.global_basis.z
    forward.y = 0.
    forward = forward.normalized() if forward.length() > .01 else Vector3.FORWARD
    var body := Basis.looking_at(forward, Vector3.UP)
    var at := head.global_position + body.x * (HIP_SIDE if right else -HIP_SIDE) + Vector3(0., -HIP_DROP, 0.) + forward * .06
    return Transform3D(body, at)

func near_hip(point: Vector3, right: bool) -> bool:
    return point.distance_to(hip(right).origin) < HIP_REACH

func put_in_holster(item: Pickup) -> void:
    holster = item
    item.owner_hand = STORED
    item.freeze = true
    item.collision_layer = 0
    item.collision_mask = 0
    item.display.show()
    item._sound(Pickup.TOUCH)
    _hips()

func draw_machete(i: int) -> void:
    for item in items:
        item.visible = false
    active = KESTREL
    side = i

func sheathe() -> void:
    active = EMPTY
    for item in items:
        item.visible = false

## Keep the holstered pistol and the sheathed machete on the hips. Barrels and blades hang down.
func _hips() -> void:
    var down := Basis(Vector3.RIGHT, -PI / 2.)
    if holster:
        var at := hip(true)
        holster.global_transform = Transform3D(at.basis * down * Basis(Vector3.FORWARD, -.12), at.origin)
    sheath.visible = active != KESTREL
    if sheath.visible:
        var at := hip(false)
        sheath.global_transform = Transform3D(at.basis * Basis(Vector3.RIGHT, -PI / 2. + .3) * Basis(Vector3.FORWARD, .12), at.origin)

## Is a hand at the chest or stomach, where letting go packs what it holds?
func at_chest(point: Vector3) -> bool:
    var top := head.global_position
    var forward := -head.global_basis.z
    forward.y = 0.
    forward = forward.normalized() if forward.length() > .01 else Vector3.FORWARD
    var middle := top + forward * .08
    var across := Vector2(point.x - middle.x, point.z - middle.z).length()
    return across < .26 and point.y < top.y - .16 and point.y > top.y - .78

func _stow(i: int, item: Pickup) -> void:
    pack.add(item)
    item.owner_hand = STORED
    item.freeze = true
    item.collision_layer = 0
    item.collision_mask = 0
    item._sound(Pickup.TOUCH)
    item.hide()
    _buzz(i, .45, .05)
    if menu.is_open:
        _refresh_pack()

## Out of the pack into the right hand, chosen on the watch.
func _take_out(index: int) -> void:
    if index >= pack.items.size() or held[1] or doors[1]:
        return
    var item: Pickup = pack.items[index]
    pack.remove(item)
    item.show()
    held[1] = item
    item.take(1, hands[1].global_transform)
    _buzz(1, .36, .04)
    _close_pack()

func _refresh_pack() -> void:
    var names := []
    var slots := []
    for item in pack.items:
        names.append(Pack.title(item))
        slots.append(Pack.size_of(item))
    menu.refresh(names, slots, pack.used(), pack.room)

func open_pack() -> void:
    _refresh_pack()
    menu.open(head.global_transform)
    _buzz(0, .3, .03)

func _close_pack() -> void:
    if menu.is_open:
        menu.close()

## The watch's time and load, the tap that opens the pack, and pointing while it is open.
func _watch(delta: float) -> void:
    clock += delta / 60.
    watch.show_status(int(clock), pack.used(), pack.room)
    var right := hands[1]
    if not right.visible or not hands[0].visible:
        return
    var empty := not held[1] and not doors[1] and not (side == 1 and active != EMPTY)
    var relaxed := controllers[1].get_float(&"grip") < .3 and controllers[1].get_float(&"trigger") < .3
    if watch.tapped(right.index_tip()) and empty and (relaxed or menu.is_open):
        if menu.is_open:
            _close_pack()
        else:
            open_pack()
    if menu.is_open:
        menu.point(right.global_position, -right.global_basis.z, controllers[1].get_float(&"trigger") >= .64)
        if head.global_position.distance_to(menu.global_position) > 1.8:
            _close_pack()

## The nearest wardrobe knob within reach of a hand, if any.
func _knob(i: int) -> Node3D:
    var best: Node3D
    var reach := KNOB_REACH
    var at := hands[i].global_position
    for door: Node3D in get_tree().get_nodes_in_group(&"swings"):
        if door == doors[1 - i]:
            continue
        var distance: float = at.distance_to(door.knob())
        if distance < reach:
            reach = distance
            best = door
    return best

func _let_go(i: int) -> void:
    if is_instance_valid(doors[i]):
        doors[i].release()
    doors[i] = null

func _detach() -> void:
    if support == EMPTY:
        return
    var item := held[1-support]
    if item.cycle_time <= 0.:
        item.slide(0.)
    support = EMPTY

func _move_support(i: int, fresh: bool) -> bool:
    var item := held[1-i]
    if not item or not item.slider or not hands[1-i].visible:
        if support == i:
            _detach()
        return false
    var hand := hands[i]
    var diff := hand.global_position.distance_to(item.contact.global_position)
    if support != i:
        if diff > .16:
            return false
        if not fresh:
            hints[i].connect_points(hand.global_position, item.contact.global_position)
            return true
        support = i
        slide_origin = item.to_local(hand.global_position).z
        _buzz(i, .28, .032)
    if diff > .23 or not grip_down[i]:
        _detach()
    elif item.cycle_time > 0.:
        slide_origin = item.to_local(hand.global_position).z
    else:
        var was_end := item.at_end
        var dz := item.to_local(hand.global_position).z - slide_origin
        item.slide(dz / item.travel.z)
        if item.at_end != was_end:
            _buzz(i, .38, .045)
    return true

func _physics_process(delta: float) -> void:
    for item in pickups:
        item.tick(delta)
    var fresh := [false, false]
    for i in 2:
        _track_hand(i)
        var hand := hands[i]
        hints[i].hide()
        var item := held[i]
        if not hand.visible:
            lost[i] += delta
            pressed[i] = true
            if doors[i]:
                _let_go(i)
            if support == i:
                _detach()
            if item:
                item.display.hide()
                if lost[i] > .45:
                    _detach()
                    item.drop(head.global_position, false)
                    held[i] = null
            continue
        var squeeze := controllers[i].get_float(&"grip")
        var trigger := controllers[i].get_float(&"trigger")
        fresh[i] = not grip_down[i] and squeeze >= .56
        grip_down[i] = fresh[i] or (grip_down[i] and squeeze > .24)
        if side == i and active == KESTREL and fresh[i] and near_hip(hand.global_position, false):
            sheathe()
            _buzz(i, .4, .04)
        if doors[i]:
            if not grip_down[i] or not is_instance_valid(doors[i]):
                _let_go(i)
            else:
                var strain: float = doors[i].drag(hand.global_position, delta)
                if strain > 0.:
                    _buzz(i, strain, .035)
            pressed[i] = trigger >= .64 or (pressed[i] and trigger > .26)
            lost[i] = 0.
            continue
        if item:
            item.display.show()
            if not grip_down[i]:
                _detach()
                held[i] = null
                if item.kind == 0 and not holster and near_hip(hand.global_position, true):
                    put_in_holster(item)
                    _buzz(i, .4, .04)
                elif at_chest(hand.global_position) and pack.fits(item):
                    _stow(i, item)
                else:
                    if at_chest(hand.global_position):
                        # No room: it drops, with a double knock.
                        _buzz(i, .5, .03)
                        get_tree().create_timer(.09).timeout.connect(_buzz.bind(i, .5, .03))
                    item.drop(head.global_position, lost[i] == 0.)
            else:
                item.follow(hand.global_transform, delta)
                if not pressed[i] and trigger >= .64 and item.activate():
                    _buzz(i, .66, .065)
        pressed[i] = trigger >= .64 or (pressed[i] and trigger > .26)
        lost[i] = 0.
    _watch(delta)
    _hips()
    # Resolve ownership before either hand can offer the same object again.
    for i in 2:
        var hand := hands[i]
        if not hand.visible or held[i] or doors[i] or (side == i and active != EMPTY):
            continue
        if _move_support(i, fresh[i]) or (grip_down[i] and not fresh[i]):
            continue
        if fresh[i] and holster and near_hip(hand.global_position, true):
            held[i] = holster
            holster.take(i, hand.global_transform)
            holster = null
            _buzz(i, .36, .04)
            continue
        if fresh[i] and active != KESTREL and near_hip(hand.global_position, false):
            draw_machete(i)
            _buzz(i, .36, .04)
            continue
        var knob := _knob(i)
        if knob:
            if fresh[i]:
                doors[i] = knob
                knob.grab(hand.global_position)
                _buzz(i, .3, .03)
            continue
        var selected := _candidate(hand)
        if not selected:
            continue
        if fresh[i]:
            held[i] = selected
            selected.take(i, hand.global_transform)
            _buzz(i, .36, .04)
        else:
            var path := selected.global_position - hand.global_position
            if path.length() > .11:
                var to_item := path.normalized()
                hints[i].connect_points(hand.global_position + to_item*.055,
                    selected.global_position - to_item*.034)
