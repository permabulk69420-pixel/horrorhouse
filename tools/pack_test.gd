extends SceneTree
## The watch, pack and hips: the watch sits on the left wrist, a fingertip on its glass taps
## it, letting go at the chest packs an item, a full pack refuses more, pointing at the pack's
## panel takes an item out into the right hand, the pistol holsters on the right hip and the
## machete sheathes on the left.
var failed := false

func _initialize():
    test.call_deferred()

func fail(message: String) -> void:
    failed = true
    push_error(message)

func check(ok: bool, good: String, bad: String) -> void:
    if ok:
        print("OK ", good)
    else:
        fail(bad)

func test():
    var world = load("res://house.tscn").instantiate()
    root.add_child(world)
    world.get_node("Horde").process_mode = Node.PROCESS_MODE_DISABLED
    var player: CharacterBody3D = world.get_node("Walker")
    player.set_physics_process(false)
    var rig = world.get_node("Walker/Origin/Hands")
    rig.prepare()
    for hand in rig.hands:
        hand.visible = true
    for i in 5:
        await physics_frame
    var head: Node3D = rig.head
    var watch = rig.watch
    check(watch.get_parent() == rig.hands[0].model and watch.face != null, "the watch is on the left wrist", "The watch is not on the left hand")
    var glass: Transform3D = watch.face.global_transform
    check(watch.tapped(glass * Vector3(0, .005, 0)), "a fingertip on the glass taps it", "Touching the glass did not tap")
    check(not watch.tapped(glass * Vector3(0, .005, 0)), "it waits to be lifted before tapping again", "The watch tapped twice without lifting")
    watch.tapped(glass * Vector3(0, .06, 0))
    check(watch.tapped(glass * Vector3(0, .005, 0)), "it taps again once lifted", "The watch did not re-arm after lifting")
    var top := head.global_position
    var ahead := -head.global_basis.z
    ahead.y = 0.
    ahead = ahead.normalized()
    check(rig.at_chest(top + Vector3(0, -.4, 0) + ahead * .1) and not rig.at_chest(top + ahead * .5) and not rig.at_chest(top + Vector3(0, -.05, 0)),
        "only the chest and stomach pack things", "The chest zone is in the wrong place")
    var kite = world.get_node("%Kite")
    var jackal = world.get_node("%Jackal")
    for gun in [kite, jackal]:
        gun.take(0, rig.hands[0].global_transform)
        rig._stow(0, gun)
    check(rig.pack.used() == 3 and not kite.visible and kite.owner_hand == rig.STORED and kite.collision_layer == 0,
        "both guns packed, 3 of 6 slots", "Packing did not hide and hold the guns (%d slots)" % rig.pack.used())
    rig.hands[0].global_position = kite.global_position
    check(rig._candidate(rig.hands[0]) == null, "a packed item cannot be grabbed", "A packed item can still be grabbed")
    rig.pack.room = 3
    check(not rig.pack.fits(kite), "a full pack refuses more", "A full pack still accepts items")
    rig.pack.room = 6
    rig.open_pack()
    for i in 4:
        await process_frame
    var menu = rig.menu
    var first: Button = menu.rows.get_child(0)
    check(menu.is_open and menu.rows.get_child_count() == 2 and "Kite" in first.text, "the pack lists Kite and Jackal", "The pack panel does not list the guns")
    # Point at the first row's middle and pull the trigger.
    var pixel := first.get_global_rect().get_center()
    var size: Vector2 = menu.INNER * menu.FRAME_SCALE
    var spot: Vector3 = menu.global_transform * Vector3((pixel.x / menu.PIXELS.x - .5) * size.x, (.5 - pixel.y / menu.PIXELS.y) * size.y, menu.FACE_Z * menu.FRAME_SCALE)
    var from: Vector3 = spot + menu.global_basis.z * .6
    menu.point(from, spot - from, false)
    await process_frame
    menu.point(from, spot - from, true)
    await process_frame
    menu.point(from, spot - from, false)
    await process_frame
    check(rig.held[1] == kite and kite.visible and kite.owner_hand == 1 and rig.pack.used() == 2 and not menu.is_open,
        "pointing at Kite takes it out into the right hand", "Choosing Kite did not put it in the right hand")
    # Holster Kite on the right hip: it hangs there, barrel down, and can be drawn again.
    rig.held[1] = null
    rig.put_in_holster(kite)
    rig._hips()
    var right_hip: Transform3D = rig.hip(true)
    check(rig.holster == kite and kite.visible and kite.global_position.distance_to(right_hip.origin) < .01 and (-kite.global_basis.z).y < -.9,
        "Kite hangs barrel-down at the right hip", "The holstered pistol is not at the right hip")
    check(rig.near_hip(right_hip.origin + Vector3(.05, .05, 0), true) and not rig.near_hip(top + Vector3(0, -.4, 0) + ahead * .1, true),
        "only a hand at the hip reaches the holster", "The hip reach is in the wrong place")
    # The machete waits on the left hip until drawn, and goes back when sheathed.
    rig.sheathe()
    rig._hips()
    var left_hip: Transform3D = rig.hip(false)
    check(rig.sheath.visible and rig.sheath.global_position.distance_to(left_hip.origin) < .01, "the machete is sheathed on the left hip", "The sheathed machete is not on the left hip")
    rig.draw_machete(1)
    rig._hips()
    check(rig.active == rig.KESTREL and rig.side == 1 and not rig.sheath.visible, "drawing puts it in the right hand and empties the sheath", "Drawing the machete did not work")
    rig.sheathe()
    rig._hips()
    check(rig.active == rig.EMPTY and rig.sheath.visible, "sheathing puts it back", "Sheathing the machete did not work")
    print("Pack checks completed with ", "failures" if failed else "0 failures")
    quit(1 if failed else 0)
