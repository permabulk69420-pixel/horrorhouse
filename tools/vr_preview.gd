extends SceneTree
## Simulated controller transforms. Use --headless for the small rig check
## or run with a display for three views of the same poses in the house.
var rig
var cam: Camera3D
var player: CharacterBody3D
var failures := 0
var render := DisplayServer.get_name() != "headless"

func _initialize():
    run.call_deferred()

func check(valid: bool, message: String):
    if not valid:
        push_error(message)
        failures += 1

func picture(file: String, center: Vector3, offset: Vector3, fov: float):
    if not render:
        return
    cam.fov = fov
    var target := player.position + center
    cam.look_at_from_position(target + offset, target)
    for i in 3:
        await RenderingServer.frame_post_draw
    root.get_texture().get_image().save_png("/tmp/morrow-" + file + ".png")

func run():
    var house = load("res://house.tscn").instantiate()
    root.add_child(house)
    player = house.get_node("Walker")
    player.set_physics_process(false)
    player.position = Vector3(-3.35, 0, 3.32)
    rig = player.get_node("Origin/Hands")
    rig.prepare()
    if render:
        cam = Camera3D.new()
        cam.near = .012
        root.add_child(cam)
        cam.current = true

    for i in 2:
        var hand = rig.hands[i]
        check(hand.joints.size() == 16, "Expected all finger tracks")
        hand.visible = true
        hand.position = Vector3(.26*i-.13, 1.50, -.39)
        hand.rotation.z = (-1 if i else 1)*.92
    rig.update_visuals(1., Vector2(.24,.1), Vector2(.15,.1))
    check(rig.active == rig.EMPTY, "Expected empty hands at launch")
    await picture("hands",Vector3(0,1.50,-.39),Vector3(0,.25,.22),49)

    var origin := Vector3(.17, 1.59, -.36)
    rig.hands[1].transform = Transform3D(Basis.IDENTITY, origin)
    rig.hands[0].position = Vector3(-.30,1.14,-.27)
    rig.cycle(1)
    rig.update_visuals(1., Vector2.ZERO, Vector2.ZERO)
    check(rig.items[0].visible and not rig.items[1].visible,"First selection")
    await picture("kite",origin+Vector3(0,.002,-.046),Vector3(-.332,.12,.058),34)
    rig.cycle(1)
    for i in [1,0]:
        if i == 0:
            rig.cycle(i)
        var other = rig.hands[1-i]
        rig.hands[i].transform = Transform3D(Basis.IDENTITY,origin)
        other.transform = rig.hands[i].transform * rig.contacts[1]
        rig.update_visuals(1., Vector2.ONE, Vector2.ZERO)
        check(rig.items[1].visible and not rig.items[0].visible, "Second selection")
        var marker = rig.items[1].get_node("Display/Primary")
        check(marker.global_position.is_equal_approx(rig.hands[i].global_position), "Marker alignment")
        check(other.correction.is_equal_approx(rig.poses[1].Secondary[1-i].offset), "Second hand fit")
        if i == 1:
            await picture("jackal",origin+Vector3(0,.015,-.196),Vector3(-.57,.122,.15),53)
        other.position += Vector3(.31,0,0)
        rig.update_visuals(1., Vector2.ONE, Vector2.ZERO)
        check(other.correction.is_equal_approx(Transform3D.IDENTITY), "Release on separation")
    rig.hands[0].visible = false
    rig.update_visuals(1., Vector2.ZERO, Vector2.ZERO)
    check(not rig.items[1].visible, "Hide when untracked")
    rig.cycle(0)
    check(rig.active == rig.EMPTY, "Cycle back to empty")
    print("Avatar checks completed with ", failures, " failures")
    quit(int(failures > 0))
