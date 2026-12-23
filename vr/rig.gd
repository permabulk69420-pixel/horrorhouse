extends Node3D
## Input and avatar attachment in XROrigin space. Loose pickups remain
## siblings of the player so walking and turning never move dropped items.

const Hand := preload("hand.gd")
const Carry := preload("carry.gd")
const Pickup := preload("pickup.gd")
const Loot := preload("loot.gd")
const Ammo := preload("ammo.gd")
const Ribbon := preload("ribbon.gd")
const Watch := preload("watch.gd")
const Pack := preload("pack.gd")
const PackMenu := preload("pack_menu.gd")
const MAG := preload("props/finds/mag.glb")
const SHELL := preload("props/finds/shell.glb")
const ACCESSORIES := [preload("props/rill/Rill-04.glb"), preload("props/kestrel/Kestrel-07.glb")]
const REACH := 1.0
const NAMES := ["kite", "jackal", "rill", "kestrel", "rounds", "shells", "bandage", "beans", "mag", "shell"]
const EMPTY := -1
const RILL := 2
const KESTREL := 3
# The grips for a magazine and for a shell.
const FEEDS := [8, 9]
# Machete blade in the hand's frame, from just past the guard to the tip.
const BLADE_BASE := Vector3(0., 0., -.11)
const BLADE_TIP := Vector3(0., .017, -.434)
# The tip has to move this fast for a swing to cut.
const SWING := 2.2
# A free hand this close to a wardrobe knob takes the door instead of a pickup.
const KNOB_REACH := .12
# A packed item belongs to neither hand.
const STORED := 2
# The belt hangs under the head and turns with the body. tools/finds.py models it with the
# holster, the scabbard and the ammo pouch at these places, in the body's frame.
const BELT := preload("props/finds/belt.glb")
const HIP_DROP := .7
const HIP := Vector3(.2, 0., -.06)
const POUCH := Vector3(-.085, -.01, -.136)
# A hand this close to a hip or the pouch reaches what is there.
const HIP_REACH := .17
const POUCH_REACH := .13
# The head can turn this far (radians) before the body and the belt follow.
const TWIST := .7
# Behind either shoulder, where the shotgun is slung.
const SHOULDER := Vector3(.17, -.08, .16)
const SHOULDER_REACH := .24
enum {NOWHERE, HOLSTER, SHEATH, BACK, AMMO}
# Ammo held this close to where it goes in loads the gun. Shells go in one at a time.
const LOAD_REACH := .1
const SHELL_TIME := .42
# The end of a magazine and of a shell that meets the gun, in the hand's frame.
const FEED_TIP := [Vector3(0., .05, 0.), Vector3(0., 0., -.02)]
# Holding a bandage to the other forearm this long patches you up by this much.
const FOREARM := Vector3(0., 0., .09)
const WRAP_REACH := .13
const WRAP_TIME := 1.4
const HEAL := 45.
const WRAP := preload("audio/wrap.wav")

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
# Everything a hand can take. finds.gd adds what it puts out.
@onready var pickups: Array[Carry] = [%Kite, %Jackal]
@onready var weather: Weather = %Weather
@onready var vitals: Node = $"../Head/Vitals"
var held: Array[Carry] = [null, null]
var doors: Array[Node3D] = [null, null]
var hints: Array[Ribbon] = []
var grip_down: Array[bool] = [false, false]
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
var holster: Pickup
var slung: Pickup
var sheath: Node3D
var belt: Node3D
# Which way the body faces, in the origin's frame.
var heading := 0.
# Loose rounds in the pouch, and the ammo each hand has taken out of it (a gun's kind).
var ammo := Ammo.new()
var feed: Array[int] = [EMPTY, EMPTY]
var feed_wait := 0.
var parts: Array[Array] = []
var in_pouch: Array[Node3D] = []
var wrapping := 0.
var cloth: AudioStreamPlayer3D
var rattle: AudioStreamPlayer3D
var near: Array[int] = [NOWHERE, NOWHERE]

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
    belt = _model(BELT)
    belt.top_level = true
    add_child(belt)
    # What shows at the mouth of the pouch, and what comes out of it into each hand.
    var place := Transform3D(Basis(Vector3.UP, .1), POUCH + Vector3(0., -.02, 0.))
    in_pouch = [_model(MAG), _model(SHELL), _model(SHELL)]
    in_pouch[0].transform = place * Transform3D(Basis(Vector3.UP, .06), Vector3(-.029, .004, 0.))
    for i in 2:
        in_pouch[i + 1].transform = place * Transform3D(Basis(Vector3.RIGHT, -PI / 2.), Vector3(.017 + .024 * i, .012, 0.))
    for part in in_pouch:
        belt.add_child(part)
    for i in 2:
        parts.append([_model(MAG), _model(SHELL)])
        for part: Node3D in parts[i]:
            part.hide()
            hands[i].add_child(part)
    cloth = AudioStreamPlayer3D.new()
    cloth.stream = WRAP
    cloth.volume_db = -8.
    add_child(cloth)
    rattle = AudioStreamPlayer3D.new()
    rattle.stream = Pickup.FEED[1]
    rattle.volume_db = -10.
    add_child(rattle)
    _turn_body(INF)
    _hips()

func _model(scene: PackedScene) -> Node3D:
    var art: Node3D = scene.instantiate()
    var mesh: MeshInstance3D = art.get_node("Display")
    mesh.material_override = Loot.surface()
    mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    return art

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
        elif support != index and feed[index] == EMPTY:
            cycle(index)
    elif button == &"by_button" and index == 1 and active == RILL:
        _set_torch(not beam.visible)

# The same button on the other controller transfers the displayed item.
func cycle(index: int) -> void:
    if active == EMPTY:
        active = RILL
    elif index == side:
        active = active + 1 if active < KESTREL else EMPTY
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
    _turn_body(delta)
    _hips()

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
    var column := PhysicsRayQueryParameters3D.create(base, tip, Pickup.COLUMN)
    for ray in [along, PhysicsRayQueryParameters3D.create(was, tip, Pickup.ENEMY), column]:
        var hit := space.intersect_ray(ray)
        if hit and hit.collider.has_method("slash"):
            hit.collider.slash(hit.position, clampf(18. + (speed - SWING) * 9., 18., 60.), tip - was)
            swing_cool = .35
            _buzz(side, .9, .08)
            return

func update_visuals(delta: float, squeeze: Vector2, touch: Vector2) -> void:
    var primary := hands[side]
    var showing := active != EMPTY and primary.visible
    if active != EMPTY:
        items[active-RILL].visible = showing
        items[active-RILL].transform = primary.transform
        if feed[side] != EMPTY:
            # Both hands are busy with the gun. The torch lights the way from the chest.
            items[active-RILL].global_transform = body() * Transform3D(Basis(Vector3.RIGHT, -.12), Vector3(-.09, -.3, -.12))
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
            var fit: Fit = poses[item.pose].Primary[i]
            hand.pose(free, ease, fit.offset, fit.flex, 1.)
        elif feed[i] != EMPTY:
            var fit: Fit = poses[FEEDS[feed[i]]].Primary[i]
            hand.pose(free, ease, fit.offset, fit.flex, 1.)
        elif showing and i == side:
            var fit: Fit = poses[active].Primary[i]
            hand.pose(free, ease, fit.offset, fit.flex, 1.)
        elif support == i:
            var item := held[1-i]
            var fit: Fit = poses[item.pose].Secondary[i]
            var target := hand.global_transform.affine_inverse() * item.contact.global_transform
            hand.pose(free, ease, target * fit.offset, fit.flex, 1.)
        else:
            hand.pose(free, ease)

func _buzz(i: int, strength: float, duration: float) -> void:
    if haptics:
        controllers[i].trigger_haptic_pulse(&"haptic", 0., strength, duration, 0.)

func _candidate(hand: Hand) -> Carry:
    # Prefer pointing at the marker. Within palm reach direction is optional.
    var best: Carry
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

## Turn the body after the head: at once past TWIST, and slowly the rest of the way.
func _turn_body(delta: float) -> void:
    var look := global_basis.inverse() * head.global_basis
    # The crown points ahead when the player looks straight down at the belt.
    var ahead := Vector2(-look.z.x, -look.z.z) + Vector2(look.y.x, look.y.z) * look.z.y
    if ahead.length() < .1:
        return
    var off := angle_difference(heading, atan2(-ahead.x, -ahead.y))
    var kept := clampf(off, -TWIST, TWIST) * exp(-delta * 1.4)
    heading = wrapf(heading + off - kept, -PI, PI)

## The body's frame: at the head, upright, facing where the body does.
func body() -> Transform3D:
    return Transform3D(global_basis.orthonormalized() * Basis(Vector3.UP, heading), head.global_position)

## The right (pistol) or left (machete) hip.
func hip(right: bool) -> Transform3D:
    var at := body()
    return Transform3D(at.basis, at * (Vector3(HIP.x if right else -HIP.x, HIP.y - HIP_DROP, HIP.z)))

func near_hip(point: Vector3, right: bool) -> bool:
    return point.distance_to(hip(right).origin) < HIP_REACH

func pouch_at() -> Vector3:
    return body() * (POUCH + Vector3(0., -HIP_DROP, 0.))

## Behind either shoulder.
func near_shoulder(point: Vector3) -> bool:
    var p := body().affine_inverse() * point
    return p.z > .03 and Vector3(absf(p.x), p.y, p.z).distance_to(SHOULDER) < SHOULDER_REACH

## What an empty hand at `point` would take from the belt or the back. `gun` is what the other
## hand holds, if it is a gun that takes ammo.
func _reach(point: Vector3, gun: Pickup) -> int:
    var best := NOWHERE
    var nearest := INF
    var right := point.distance_to(hip(true).origin)
    var left := point.distance_to(hip(false).origin)
    var pouch := point.distance_to(pouch_at())
    if holster and right < HIP_REACH:
        best = HOLSTER
        nearest = right
    if active != KESTREL and left < minf(HIP_REACH, nearest):
        best = SHEATH
        nearest = left
    # A shotgun held low can bring its pump nearer than the pouch.
    if gun and pouch < minf(POUCH_REACH, nearest) and not (gun.slider and point.distance_to(gun.contact.global_position) < pouch):
        best = AMMO
    if best == NOWHERE and slung and near_shoulder(point):
        best = BACK
    return best

func put_in_holster(item: Pickup) -> void:
    holster = item
    item.store(STORED)
    item.display.show()
    _hips()

## The shotgun goes over the shoulder, out of sight behind the player.
func sling(item: Pickup) -> void:
    slung = item
    item.store(STORED)
    item.hide()

func unsling(i: int) -> void:
    slung.show()
    held[i] = slung
    slung.take(i, hands[i].global_transform)
    slung = null

func draw_machete(i: int) -> void:
    for item in items:
        item.visible = false
    active = KESTREL
    side = i

func sheathe() -> void:
    active = EMPTY
    for item in items:
        item.visible = false

## Keep the belt round the waist, with the pistol in its holster and the machete in its
## scabbard. Barrels and blades hang down.
func _hips() -> void:
    var at_waist := body()
    belt.global_transform = Transform3D(at_waist.basis, at_waist.origin + Vector3(0., -HIP_DROP, 0.))
    in_pouch[0].visible = ammo.rounds[0] > 0
    in_pouch[1].visible = ammo.rounds[1] > 0
    in_pouch[2].visible = ammo.rounds[1] > 1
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
    var middle := top - body().basis.z * .08
    var across := Vector2(point.x - middle.x, point.z - middle.z).length()
    return across < .26 and point.y < top.y - .16 and point.y > top.y - .78

func _stow(i: int, item: Carry) -> void:
    pack.add(item)
    item.store(STORED)
    item.hide()
    _buzz(i, .45, .05)
    if menu.is_open:
        _refresh_pack()

## Tip a box of ammo into the pouch. False if some of it would not fit.
func _pocket(i: int, item: Loot) -> bool:
    var taken: int = ammo.add(item.kind, item.amount)
    item.amount -= taken
    if taken > 0:
        rattle.global_position = pouch_at()
        if haptics:
            rattle.play()
        _buzz(i, .45, .05)
    if item.amount > 0:
        return false
    %Finds.use_up(item)
    return true

## No room: two short knocks.
func _refuse(i: int) -> void:
    _buzz(i, .5, .03)
    get_tree().create_timer(.09).timeout.connect(_buzz.bind(i, .5, .03))

## The gun in a hand, if there is one.
func _gun(i: int) -> Pickup:
    return held[i] as Pickup

## Take ammo for the other hand's gun out of the pouch.
func _draw_ammo(i: int) -> void:
    var gun := _gun(1 - i)
    if ammo.rounds[gun.kind] <= 0:
        _refuse(i)
        return
    feed[i] = gun.kind
    feed_wait = 0.
    parts[i][gun.kind].show()
    gun._sound(Carry.TOUCH)
    _buzz(i, .3, .03)

func _drop_ammo(i: int) -> void:
    if feed[i] == EMPTY:
        return
    parts[i][feed[i]].hide()
    feed[i] = EMPTY

## Ammo in a hand loads the gun in the other when it is held to it. Letting go puts it back.
func _load(i: int, delta: float) -> void:
    var gun := _gun(1 - i)
    var kind := feed[i]
    if not grip_down[i] or not gun or gun.kind != kind:
        _drop_ammo(i)
        return
    feed_wait = maxf(0., feed_wait - delta)
    parts[i][kind].visible = feed_wait <= SHELL_TIME * .5
    var tip := hands[i].to_global(FEED_TIP[kind])
    if feed_wait > 0. or tip.distance_to(gun.to_global(Pickup.PORT[kind])) > LOAD_REACH:
        return
    var taken := gun.reload(mini(ammo.rounds[kind], Pickup.HOLDS[kind] if kind == 0 else 1))
    if taken == 0:
        return
    ammo.take(kind, taken)
    feed_wait = SHELL_TIME
    _buzz(i, .6, .05)
    _buzz(1 - i, .4, .04)
    # A magazine stays in the gun. Shells keep coming until the tube or the pouch says stop.
    if kind == 0 or ammo.rounds[kind] <= 0 or gun.loaded >= Pickup.HOLDS[kind]:
        _drop_ammo(i)

## A bandage held to the other forearm patches the player up.
func _bandage(i: int, item: Loot, delta: float) -> void:
    var arm := hands[1 - i]
    var on: bool = arm.visible and vitals.health < vitals.MAX and not vitals.is_down() \
        and item.global_position.distance_to(arm.to_global(FOREARM)) < WRAP_REACH
    if not on:
        wrapping = 0.
        cloth.stop()
        return
    if wrapping == 0. and haptics:
        cloth.global_position = item.global_position
        cloth.play()
    var was := wrapping
    wrapping += delta
    if int(was / .2) != int(wrapping / .2):
        _buzz(i, .25, .03)
        _buzz(1 - i, .25, .03)
    if wrapping >= WRAP_TIME:
        wrapping = 0.
        vitals.heal(HEAL)
        held[i] = null
        %Finds.use_up(item)
        _buzz(1 - i, .5, .08)

## Out of the pack into the right hand, chosen on the watch.
func _take_out(index: int) -> void:
    if index >= pack.items.size() or held[1] or doors[1] or feed[1] != EMPTY:
        return
    var item: Carry = pack.items[index]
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
        names.append(item.title)
        slots.append(item.slots)
    menu.refresh(names, slots, pack.used(), pack.room)

func open_pack() -> void:
    _refresh_pack()
    menu.open(head.global_transform)
    _buzz(0, .3, .03)

func _close_pack() -> void:
    if menu.is_open:
        menu.close()

## The watch's time and load, the tap that opens the pack, and pointing while it is open.
func _watch(_delta: float) -> void:
    # Rounds in the gun and in the pouch while a gun is out, and the pack otherwise.
    var gun := _gun(1) if _gun(1) else _gun(0)
    var note := "%d | %d" % [gun.loaded, ammo.rounds[gun.kind]] if gun else "PACK %d/%d" % [pack.used(), pack.room]
    watch.show_status(int(weather.minutes), weather.kind(), note, vitals.health / vitals.MAX)
    var right := hands[1]
    if not right.visible or not hands[0].visible:
        return
    var empty := not held[1] and not doors[1] and feed[1] == EMPTY and not (side == 1 and active != EMPTY)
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
    item.braced = false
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
        item.braced = true
        slide_origin = item.to_local(hand.global_position).z
        _buzz(i, .28, .032)
    if diff > .23 or not grip_down[i]:
        _detach()
    elif item.cycle_time > 0. or not item.needs_cycle:
        slide_origin = item.to_local(hand.global_position).z
    else:
        var was_end := item.at_end
        var at := item.to_local(hand.global_position).z
        # A hand that goes past either end slips along the pump, so it always answers at once
        # when the hand turns back.
        slide_origin = clampf(slide_origin, at - item.travel.z, at)
        item.slide((at - slide_origin) / item.travel.z)
        if item.at_end != was_end:
            _buzz(i, .38, .045)
    return true

## Where a released thing goes: its place on the belt or back, the pouch, the pack or the floor.
func _put_away(i: int, item: Carry) -> void:
    var at := hands[i].global_position
    if wrapping > 0.:
        wrapping = 0.
        cloth.stop()
    if item == %Kite and not holster and near_hip(at, true):
        put_in_holster(item)
        _buzz(i, .4, .04)
    elif item == %Jackal and not slung and near_shoulder(at):
        sling(item)
        _buzz(i, .4, .04)
    elif at_chest(at) and item is Loot and item.is_ammo():
        if not _pocket(i, item):
            _refuse(i)
            item.drop(head.global_position, lost[i] == 0.)
    elif at_chest(at) and pack.fits(item):
        _stow(i, item)
    else:
        if at_chest(at):
            _refuse(i)
        item.drop(head.global_position, lost[i] == 0.)

func _physics_process(delta: float) -> void:
    for item in pickups:
        item.tick(delta)
    var fresh: Array[bool] = [false, false]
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
            _drop_ammo(i)
            if item:
                item.display.hide()
                if lost[i] > .45:
                    _detach()
                    held[i] = null
                    # The cameras lose a hand behind the back. It was slinging the shotgun.
                    if item == %Jackal and not slung and near_shoulder(hand.global_position):
                        item.display.show()
                        sling(item)
                    else:
                        item.drop(head.global_position, false)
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
        if feed[i] != EMPTY:
            _load(i, delta)
            pressed[i] = trigger >= .64 or (pressed[i] and trigger > .26)
            lost[i] = 0.
            continue
        if item:
            item.display.show()
            if not grip_down[i]:
                _detach()
                held[i] = null
                _put_away(i, item)
            else:
                item.follow(hand.global_transform, delta)
                if not pressed[i] and trigger >= .64 and item.activate():
                    _buzz(i, .66, .065)
                if item is Loot and item.kind == Loot.BANDAGE:
                    _bandage(i, item, delta)
        pressed[i] = trigger >= .64 or (pressed[i] and trigger > .26)
        lost[i] = 0.
    _watch(delta)
    _hips()
    # Resolve ownership before either hand can offer the same object again.
    for i in 2:
        var hand := hands[i]
        if not hand.visible or held[i] or doors[i] or feed[i] != EMPTY:
            continue
        # A hand with the torch can still fetch ammo. With the machete it can do nothing else.
        var busy: bool = side == i and active != EMPTY
        var spot := _reach(hand.global_position, _gun(1 - i))
        if busy and (spot != AMMO or active != RILL):
            spot = NOWHERE
        # A nudge when a hand finds the pouch or the shotgun, so nobody has to look.
        if spot != near[i] and spot in [AMMO, BACK] and not grip_down[i]:
            _buzz(i, .16, .02)
        near[i] = spot
        if fresh[i] and spot != NOWHERE:
            match spot:
                HOLSTER:
                    held[i] = holster
                    holster.take(i, hand.global_transform)
                    holster = null
                SHEATH:
                    draw_machete(i)
                BACK:
                    unsling(i)
                AMMO:
                    _draw_ammo(i)
            if spot != AMMO:
                _buzz(i, .36, .04)
            continue
        if busy:
            continue
        if _move_support(i, fresh[i]) or (grip_down[i] and not fresh[i]):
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
