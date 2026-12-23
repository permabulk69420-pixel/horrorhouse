extends SceneTree
## Working the guns with two hands, driven through synthetic controllers: Jackal fires with a
## hand resting on its pump, wants a whole stroke between shots and spreads less when it is
## steadied, its pellets add up on the zombie, and Kite's slide is thrown back and comes home.
const Body := preload("res://vr/body.gd")
const GRIP := Transform3D(Basis.IDENTITY, Vector3(.16, 1.32, -.3))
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

func step(n := 1) -> void:
    for k in n:
        rig._physics_process(1. / 72.)
        rig._process(1. / 72.)

func input(i: int, what: StringName, on: bool) -> void:
    trackers[i].set_input(what, 1. if on else 0.)
    step()

func fire() -> bool:
    var before: int = rig.held[1].loaded
    input(1, &"trigger", true)
    input(1, &"trigger", false)
    step(12)
    return rig.held[1].loaded == before - 1

## The left hand, this far back (metres) from where it first took the pump.
func pump(back: float, over := 8) -> void:
    var from: Transform3D = trackers[0].get_pose(&"grip").transform
    var to := Transform3D(Basis.IDENTITY, resting + Vector3(0., 0., back))
    for k in over:
        track(0, from.interpolate_with(to, (k + 1.) / over))
        step()

var resting: Vector3

func test():
    for label in [&"left_hand", &"right_hand"]:
        var t := XRControllerTracker.new()
        t.name = label
        XRServer.add_tracker(t)
        trackers.append(t)
    var world = load("res://house.tscn").instantiate()
    root.add_child(world)
    player = world.get_node("Walker")
    player.set_physics_process(false)
    var horde = world.get_node("Horde")
    horde.process_mode = Node.PROCESS_MODE_DISABLED
    rig = player.get_node("Origin/Hands")
    rig.prepare()
    player.get_node("Origin/Head").position = Vector3(0., 1.64, 0.)
    player.position = Vector3(.9, -.6, 27.)
    for i in 10:
        await physics_frame
    var kite = world.get_node("%Kite")
    var jackal = world.get_node("%Jackal")
    var hold := func(gun):
        rig.held[1] = gun
        gun.take(1, rig.hands[1].global_transform)
        rig.pressed[1] = false
    track(0, Transform3D(Basis.IDENTITY, Vector3(-.4, 1.1, -.2)))
    track(1, GRIP)
    trackers[1].set_input(&"grip", 1.)
    step()

    # Kite.
    hold.call(kite)
    var most := 0.
    input(1, &"trigger", true)
    for k in 14:
        most = maxf(most, kite.breech.position.z)
        step()
    input(1, &"trigger", false)
    check(most > .03 and kite.breech.position.z == 0., "Kite's slide is thrown back %d mm and comes home" % roundi(most * 1000.),
        "Kite's slide went back %.3f m and stopped at %.3f" % [most, kite.breech.position.z])
    kite.store(rig.STORED)

    # Jackal, with the left hand on its pump.
    hold.call(jackal)
    jackal.loaded = 5
    step(2)
    resting = jackal.contact.global_position - player.position + Vector3(.01, -.015, 0.)
    track(0, Transform3D(Basis.IDENTITY, resting))
    step()
    input(0, &"grip", true)
    check(rig.support == 0 and jackal.braced, "a second hand takes the pump", "The left hand did not take the pump")
    pump(.035)
    check(jackal.shown == 0. and not jackal.needs_cycle, "the pump is locked until the gun is fired", "The pump moved before a shot")
    pump(-.02)
    pump(.012)
    check(fire(), "it fires with the hand on the pump, 12 mm from where it took hold", "It would not fire with a hand on the pump")
    check(not fire(), "it does not fire again before it is pumped", "It fired twice without a pump")
    pump(.012 + .05)
    pump(.012)
    check(jackal.needs_cycle and not fire(), "half a stroke does not load it", "Half a stroke loaded it")
    var shots := 0
    var rest := .012
    # How far each stroke pulls back, and how far from its last place the hand ends up. Nobody's
    # goes back to quite the same one.
    for stroke: Vector2 in [Vector2(.092, -.01), Vector2(.078, .015), Vector2(.15, .005)]:
        pump(rest + stroke.x)
        check(jackal.at_end, "%d mm back opens it" % roundi(stroke.x * 1000.), "%.3f m back did not open it" % stroke.x)
        rest += stroke.y
        pump(rest)
        step(3)
        if not jackal.needs_cycle and jackal.shown == 0. and rig.support == 0 and fire():
            shots += 1
    check(shots == 3, "three more rounds, pumped without letting go", "Only %d of 3 rounds went off" % shots)

    # Spread, by the holes in a wall 6 m off.
    var wall := StaticBody3D.new()
    var shape := CollisionShape3D.new()
    shape.shape = BoxShape3D.new()
    shape.shape.size = Vector3(12., 12., .2)
    wall.add_child(shape)
    root.add_child(wall)
    wall.global_position = jackal.fx.global_position + Vector3(0., 0., -6.1)
    for i in 3:
        await physics_frame
    var wide := []
    for braced in [false, true]:
        var total := 0.
        jackal.braced = braced
        for k in 40:
            jackal.loaded = 5
            jackal.needs_cycle = false
            jackal.cooldown = 0.
            jackal.pulse.next_hole = 0
            jackal.activate()
            var middle: Vector3 = jackal.pulse.holes[0].position
            for n in range(1, 7):
                total += middle.distance_to(jackal.pulse.holes[n].position) / 240.
        wide.append(total)
    check(wide[1] > .02 and wide[1] < wide[0] * .5, "at 6 m its pellets land %d cm out in one hand and %d cm in two" % [roundi(wide[0] * 100.), roundi(wide[1] * 100.)],
        "Spread %.2f m in one hand and %.2f in two" % wide)
    wall.free()

    # Pellets on the zombie.
    var zombie = horde.Zombie.new()
    root.add_child(zombie)
    zombie.global_position = Vector3(0., 40., 0.)
    for i in 4:
        await process_frame
    var chest: Vector3 = zombie.body.at[Body.SPINE].lerp(zombie.body.at[Body.NECK], .5)
    zombie.shot([chest, chest], Vector3.FORWARD, 1, 7)
    check(is_equal_approx(zombie.health, 80.) and zombie.state != zombie.DOWN, "two pellets of seven hurt it a little",
        "Two pellets left it at %.0f, state %d" % [zombie.health, zombie.state])
    zombie.shot([chest, chest, chest, chest, chest], Vector3.FORWARD, 1, 7)
    check(is_equal_approx(zombie.health, 30.) and zombie.state == zombie.DOWN, "five of seven put it down",
        "Five more left it at %.0f, state %d" % [zombie.health, zombie.state])
    for tracker in trackers:
        XRServer.remove_tracker(tracker)
    quit(1 if failed else 0)
