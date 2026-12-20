extends SceneTree
## Wardrobe doors: every hinged door loads with its lock state, a free hand finds the
## nearest knob, dragging round the hinge opens the door and moves its collision, a released
## door coasts to a stop, and a locked door only rattles.
var failed := false

func _initialize():
    test.call_deferred()

func fail(message: String) -> void:
    failed = true
    push_error(message)

func finish() -> void:
    print("Door checks completed with ", "failures" if failed else "0 failures")
    quit(1 if failed else 0)

func knob_at(door: Node3D, opening: float) -> Vector3:
    # Where the knob would be with the door open by this angle.
    var turned := door.transform
    turned.basis = Basis(Vector3.UP, door.rest + door.way * opening)
    return door.get_parent().global_transform * turned * door.handle

func test():
    var world = load("res://house.tscn").instantiate()
    root.add_child(world)
    var player: CharacterBody3D = world.get_node("Walker")
    player.set_physics_process(false)
    player.global_position = Vector3(9.2, 0., 1.4)
    var doors: Array = []
    for tick in 72 * 30:
        await physics_frame
        doors = get_nodes_in_group(&"swings")
        if doors.size():
            break
    var locked := doors.filter(func(d): return d.locked)
    print("Wardrobe doors ", doors.size(), ", locked ", locked.size())
    if doors.size() != 21 or locked.size() != 5:
        fail("Expected 21 wardrobe doors with 5 locked")
        finish()
        return
    for door in doors:
        if door.limit < 1.2:
            print("  ", door.name, " opens only to ", roundi(rad_to_deg(door.limit)), " degrees")
    var door: Node3D
    for d in doors:
        if not d.locked and d.limit > 1.5:
            door = d
            break
    var solid: Node3D = door.get_node("Solid").get_child(0)
    var shut_solid := solid.global_position
    # The rig picks this knob for a hand resting on it.
    var rig = world.get_node("Walker/Origin/Hands")
    rig.prepare()
    rig.hands[0].global_position = door.knob() + Vector3(.02, 0, .02)
    await physics_frame
    if rig._knob(0) != door:
        fail("A hand on the knob did not find its door")
    else:
        print("OK a hand on ", door.name, "'s knob finds it")
    # Pull the knob round the hinge to 80 degrees over a second.
    door.grab(door.knob())
    var dt := 1. / 72.
    for step in 73:
        door.drag(knob_at(door, deg_to_rad(80.) * step / 72.), dt)
        await physics_frame
    if absf(rad_to_deg(door.angle) - 80.) > 2.:
        fail("Dragged door reached %.1f degrees, not 80" % rad_to_deg(door.angle))
    elif solid.global_position.distance_to(shut_solid) < .2:
        fail("The door's collision did not move with it")
    else:
        print("OK dragging the knob opens ", door.name, " to ", roundi(rad_to_deg(door.angle)), " degrees and carries its collision")
    # Push it back towards the frame and let go. It should coast shut and stop.
    for step in 10:
        door.drag(knob_at(door, deg_to_rad(80. - 6. * (step + 1))), dt)
        await physics_frame
    door.release()
    for tick in 72 * 4:
        await physics_frame
    if door.is_physics_processing() or door.angle > deg_to_rad(80.) or door.angle < 0.:
        fail("A released door kept moving or left its range")
    else:
        print("OK released door coasted to ", roundi(rad_to_deg(door.angle)), " degrees and stopped")
    # Pushing past the widest swing stops at the limit.
    door.grab(door.knob())
    door.drag(knob_at(door, door.limit + .4), dt)
    door.release()
    if door.angle > door.limit + 1e-4:
        fail("Door opened past its limit")
    else:
        print("OK door stops at its ", roundi(rad_to_deg(door.limit)), " degree limit")
    # A locked door barely moves and rattles.
    var bolt: Node3D = locked[0]
    bolt.grab(bolt.knob())
    var rattled := false
    for step in 40:
        if bolt.drag(knob_at(bolt, deg_to_rad(60.) * step / 39.), dt) > 0.:
            rattled = true
        await physics_frame
    bolt.release()
    if bolt.angle > .02 or not rattled:
        fail("Locked door opened to %.1f degrees or never rattled" % rad_to_deg(bolt.angle))
    else:
        print("OK locked ", bolt.name, " in the ", bolt.get_meta("swing").room, " rattles and stays shut")
    finish()
