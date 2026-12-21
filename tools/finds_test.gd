extends SceneTree
## Finding things and using them, driven through synthetic controllers: finds lie on free
## places and can be reached, ammo and food go away at the chest, the pouch on the belt loads
## both guns by hand, an empty gun clicks, a bandage on the forearm heals, and the shotgun
## slings over the shoulder.
const Loot := preload("res://vr/loot.gd")
const Pickup := preload("res://vr/pickup.gd")
const FREE := [Vector3(-.36, 1.18, -.35), Vector3(.36, 1.18, -.35)]
var failed := false
var rig
var player: CharacterBody3D
var trackers: Array[XRControllerTracker] = []

func _initialize():
    test.call_deferred()

func check(ok: bool, good: String, bad: String) -> void:
    if ok:
        print("OK ", good)
    else:
        failed = true
        push_error(bad)

func track(i: int, frame: Transform3D) -> void:
    trackers[i].set_pose(&"grip", frame, Vector3.ZERO, Vector3.ZERO, XRPose.XR_TRACKING_CONFIDENCE_HIGH)
    trackers[i].set_pose(&"aim", frame, Vector3.ZERO, Vector3.ZERO, XRPose.XR_TRACKING_CONFIDENCE_HIGH)

## Put a hand somewhere in the world, optionally pointing at a target.
func hand(i: int, at: Vector3, facing := Basis.IDENTITY) -> void:
    track(i, Transform3D(facing, at - player.position))
    step()

func step(n := 1) -> void:
    for k in n:
        rig._physics_process(1. / 72.)
        rig._process(1. / 72.)

func grip(i: int, on: bool) -> void:
    trackers[i].set_input(&"grip", 1. if on else 0.)
    step()

func trigger(i: int) -> void:
    trackers[i].set_input(&"trigger", 1.)
    step()
    trackers[i].set_input(&"trigger", 0.)
    step(14)

func rest(i: int) -> void:
    hand(i, player.position + FREE[i])

func chest() -> Vector3:
    return rig.body() * Vector3(0., -.4, -.14)

func test():
    for label in [&"left_hand", &"right_hand"]:
        var t := XRControllerTracker.new()
        t.name = label
        XRServer.add_tracker(t)
        trackers.append(t)
    var world = load("res://house.tscn").instantiate()
    root.add_child(world)
    world.get_node("Horde").process_mode = Node.PROCESS_MODE_DISABLED
    player = world.get_node("Walker")
    player.set_physics_process(false)
    rig = player.get_node("Origin/Hands")
    rig.prepare()
    var head: Node3D = rig.head
    head.position = Vector3(0., 1.62, 0.)
    var finds = world.get_node("Finds")
    var vitals = head.get_node("Vitals")
    var kite = world.get_node("Kite")
    var jackal = world.get_node("Jackal")
    for i in 5:
        await physics_frame
    var counts := [0, 0, 0, 0]
    var house := 0
    for item in finds.items:
        counts[item.kind] += 1
        house += int(item.global_position.x > -60.)
    check(counts == [6, 5, 4, 9] and house == 6, "24 finds are out, 6 of them in the house", "Wrong finds: %s, %d in the house" % [counts, house])

    # Every place in the house has a shelf under it, and an open wardrobe lets a hand in.
    var space := root.get_world_3d().direct_space_state
    var bare := 0
    for spot in JSON.parse_string(FileAccess.get_file_as_string("res://vr/finds_estate.json")):
        var at := Vector3(spot.at[0], spot.at[1], spot.at[2])
        var ray := PhysicsRayQueryParameters3D.create(at + Vector3(0., .1, 0.), at - Vector3(0., .06, 0.), 1)
        ray.hit_from_inside = true
        var hit := space.intersect_ray(ray)
        if not hit or absf(hit.position.y - at.y) > .025:
            bare += 1
    check(bare == 0, "every place in the house has a shelf under it", "%d places have no shelf under them" % bare)
    var inside: Loot
    for item in finds.items:
        if item.global_position.x > -60. and (item.kind == Loot.TIN or not inside):
            inside = item
    var best := INF
    var door: Node3D
    for d: Node3D in get_nodes_in_group(&"swings"):
        if d.knob().distance_to(inside.global_position) < best:
            best = d.knob().distance_to(inside.global_position)
            door = d
    # Straight out of the wardrobe from the find: the way its closed door faces.
    var front: Vector3 = door.global_basis.z
    var from: Vector3 = inside.global_position + front * .55
    rest(0)
    hand(1, from, Basis.looking_at(-front))
    player.position = Vector3(from.x, inside.global_position.y - 1., from.z) + front * .3
    # Face it, so the hips are at the player's sides and not under the reaching hand.
    head.basis = Basis.looking_at(-front)
    rig._turn_body(INF)
    hand(1, from, Basis.looking_at(-front))
    check(rig._candidate(rig.hands[1]) != inside, "a closed door keeps the find out of reach", "The find can be taken through the door")
    for d: Node3D in get_nodes_in_group(&"swings"):
        if d.knob().distance_to(inside.global_position) < 2. and not d.locked:
            d._turn_free(d.limit)
    for i in 3:
        await physics_frame
    hand(1, from, Basis.looking_at(-front))
    check(rig._candidate(rig.hands[1]) == inside, "with the doors open a hand can take it", "The open wardrobe does not give up its find")
    grip(1, true)
    check(rig.held[1] == inside, "the find is in the hand", "Gripping did not take the find")
    var was: int = rig.pack.used()
    rig.held[1] = null
    inside.kind = Loot.TIN
    rig.held[1] = inside
    hand(1, chest())
    grip(1, false)
    check(rig.pack.used() == was + 1 and not inside.visible, "food goes into the pack at the chest", "Food did not go into the pack")

    # Out on the drive with a gun in the right hand.
    head.basis = Basis.IDENTITY
    rig._turn_body(INF)
    player.position = Vector3(0., -.58, 24.)
    rest(0)
    rest(1)
    var gun_at := player.position + Vector3(.18, 1.3, -.42)
    var give := func(gun: Pickup) -> void:
        grip(1, false)
        gun.global_position = gun_at + Vector3(0., 0., -.05)
        gun.freeze = true
        hand(1, gun_at)
        grip(1, true)
    give.call(kite)
    check(rig.held[1] == kite and kite.loaded == 6, "Kite starts with 6 rounds", "Kite is not in the hand with 6 rounds")
    for n in 6:
        trigger(1)
    check(kite.loaded == 0 and not kite.activate(), "six shots empty it and then it clicks", "Kite has %d rounds after six shots" % kite.loaded)
    step(20)
    check(rig.watch.dial.note == "0 | 10", "the watch shows the rounds left", "The watch shows %s" % rig.watch.dial.note)
    hand(0, rig.pouch_at())
    grip(0, true)
    check(rig.feed[0] == 0 and rig.parts[0][0].visible, "the pouch gives a magazine", "No magazine came out of the pouch")
    rest(0)
    step(5)
    check(kite.loaded == 0, "it loads only at the gun", "Kite loaded from a distance")
    hand(0, kite.to_global(Pickup.PORT[0]) - Vector3(0., .06, 0.))
    step(3)
    check(kite.loaded == 10 and rig.ammo.rounds[0] == 0 and rig.feed[0] == rig.EMPTY and not rig.parts[0][0].visible,
        "holding it to the grip loads 10", "Kite has %d rounds after a reload" % kite.loaded)
    grip(0, false)
    hand(0, rig.pouch_at())
    grip(0, true)
    check(rig.feed[0] == rig.EMPTY, "an empty pouch gives nothing", "The empty pouch gave a magazine")
    grip(0, false)
    # Kite goes on the hip and Jackal comes up.
    hand(1, rig.hip(true).origin)
    grip(1, false)
    check(rig.holster == kite, "Kite goes in its holster", "Kite did not holster")
    give.call(jackal)
    check(rig.held[1] == jackal and jackal.loaded == 2, "Jackal starts with 2 shells", "Jackal is not in the hand with 2 shells")
    hand(0, rig.pouch_at())
    grip(0, true)
    check(rig.feed[0] == 1, "the pouch gives a shell for the shotgun", "No shell came out of the pouch")
    hand(0, jackal.to_global(Pickup.PORT[1]) + Vector3(0., -.03, .02))
    step(3)
    check(jackal.loaded == 3, "the first shell goes in", "Jackal has %d shells" % jackal.loaded)
    step(80)
    check(jackal.loaded == 5 and rig.ammo.rounds[1] == 0 and rig.feed[0] == rig.EMPTY, "holding on feeds the rest, one at a time",
        "Jackal has %d shells and %d in the pouch" % [jackal.loaded, rig.ammo.rounds[1]])
    grip(0, false)
    rest(0)
    # Over the shoulder and back.
    hand(1, rig.body() * Vector3(.16, -.06, .14))
    grip(1, false)
    check(rig.slung == jackal and not jackal.visible and rig.held[1] == null, "the shotgun slings over the shoulder", "The shotgun did not sling")
    rest(1)
    hand(1, rig.body() * Vector3(.16, -.06, .14))
    grip(1, true)
    check(rig.held[1] == jackal and jackal.visible and rig.slung == null, "reaching back draws it", "The shotgun did not come back")
    grip(1, false)
    # A torch hand can fetch ammo too.
    rest(1)
    rig.ammo.rounds[0] = 10
    kite.loaded = 1
    hand(1, rig.hip(true).origin)
    grip(1, true)
    hand(1, gun_at)
    rig.active = rig.RILL
    rig.side = 0
    hand(0, rig.pouch_at())
    grip(0, true)
    step(2)
    check(rig.feed[0] == 0 and rig.items[0].visible and rig.items[0].global_position.distance_to(rig.hands[0].global_position) > .2,
        "the torch waits at the chest while its hand reloads", "The torch hand could not fetch ammo")
    grip(0, false)
    rig.active = rig.EMPTY
    grip(1, false)
    rest(1)
    # Boxes of ammo empty into the pouch.
    var boxes: Array = finds.items.filter(func(item) -> bool: return item.kind == Loot.SHELLS)
    var before: int = finds.items.size()
    rig.held[1] = boxes[0]
    boxes[0].take(1, rig.hands[1].global_transform)
    trackers[1].set_input(&"grip", 1.)
    rig.grip_down[1] = true
    hand(1, chest())
    grip(1, false)
    check(rig.ammo.rounds[1] == 5 and finds.items.size() == before - 1, "a box of shells fills the pouch by 5", "The box left %d shells in the pouch" % rig.ammo.rounds[1])
    rig.ammo.rounds[1] = 18
    rig.held[1] = boxes[1]
    boxes[1].take(1, rig.hands[1].global_transform)
    trackers[1].set_input(&"grip", 1.)
    rig.grip_down[1] = true
    hand(1, chest())
    grip(1, false)
    check(rig.ammo.rounds[1] == 20 and boxes[1].amount == 3 and rig.held[1] == null, "a full pouch leaves the rest in the box", "The pouch overfilled")
    # Wounds stay until they are bandaged.
    vitals.hurt(60.)
    for i in 200:
        vitals._process(.05)
    check(vitals.health == 40., "wounds no longer heal by themselves", "Health came back to %s" % vitals.health)
    var gauze = finds.items.filter(func(item) -> bool: return item.kind == Loot.BANDAGE)[0]
    rest(0)
    rig.held[1] = gauze
    gauze.take(1, rig.hands[1].global_transform)
    trackers[1].set_input(&"grip", 1.)
    rig.grip_down[1] = true
    hand(1, rig.hands[0].to_global(rig.FOREARM))
    step(60)
    check(vitals.health == 40., "a bandage takes a moment", "The bandage healed at once")
    step(60)
    check(vitals.health == 85. and rig.held[1] == null and not gauze in finds.items, "then heals 45 and is used up", "Health is %s after a bandage" % vitals.health)
    grip(1, false)

    # The servo's places, once it has loaded.
    player.position = Vector3(-396., -.58, 183.)
    for i in 900:
        await process_frame
        if world.loaded.has(&"station"):
            break
    for i in 5:
        await physics_frame
    space = root.get_world_3d().direct_space_state
    bare = 0
    var buried := 0
    for spot in JSON.parse_string(FileAccess.get_file_as_string("res://vr/finds_station.json")):
        var at := Vector3(spot.at[0], spot.at[1], spot.at[2])
        var ray := PhysicsRayQueryParameters3D.create(at + Vector3(0., .1, 0.), at - Vector3(0., .06, 0.), 1)
        ray.hit_from_inside = true
        var hit := space.intersect_ray(ray)
        if not hit or absf(hit.position.y - at.y) > .025:
            bare += 1
        # From in front of the shelf to the middle of the lowest find.
        var ahead := Basis(Vector3.UP, spot.yaw) * Vector3.BACK
        ray.from = at + Vector3(0., .12, 0.) + ahead * .5
        ray.to = at + Vector3(0., .031, 0.)
        if space.intersect_ray(ray):
            buried += 1
    check(bare == 0 and buried == 0, "every place at the servo has a shelf and can be reached", "%d places have no shelf and %d are blocked" % [bare, buried])
    print("Find checks completed with ", "failures" if failed else "0 failures")
    quit(1 if failed else 0)
