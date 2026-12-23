extends SceneTree
## Synthetic OpenXR-style trackers exercise the real XRController3D inputs.
## With a display, also capture the same poses under the estate's lighting.
var rig
var cam: Camera3D
var player: CharacterBody3D
var panel
var trackers: Array[XRControllerTracker] = []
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
    print(file, " ", Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),
        " triangles, ", Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), " calls")

func track(i: int, frame: Transform3D):
    # Exaggerate the device-specific pitch and offset of the forward ray.
    # A regression to either unmodified input will visibly miss this frame.
    var grip := frame.rotated_local(Vector3.RIGHT, deg_to_rad(63.))
    trackers[i].set_pose(&"grip", grip, Vector3.ZERO, Vector3.ZERO, XRPose.XR_TRACKING_CONFIDENCE_HIGH)
    trackers[i].set_pose(&"aim", frame.translated_local(Vector3(0,.036,-.07)),
        Vector3.ZERO, Vector3.ZERO, XRPose.XR_TRACKING_CONFIDENCE_HIGH)
    rig._track_hand(i)
    check(rig.hands[i].visible and rig.hands[i].transform.is_equal_approx(frame), "Combined controller pose")

func press(i: int, button := &"ax_button"):
    trackers[i].set_input(button, true)
    trackers[i].set_input(button, false)
    rig._process(1.)

func check_wrist(side: int):
    # The wrist belongs on the outer side of the controller, towards the
    # viewer. A hand rolled under the prop can still have perfect contacts.
    var wrist: Vector3 = rig.hands[side].model.position
    var outward := wrist.x if side else -wrist.x
    check(outward > .04 and absf(wrist.y) < .04 and wrist.z > .02, "Unexpected avatar wrist roll")

func step_input():
    rig._physics_process(1./72.)
    rig._process(1.)

func yard_checks():
    cam.transform = Transform3D(Basis.IDENTITY, Vector3(0,1.64,0))
    player.position = Vector3(.90,-.60,27.16)
    var small = rig.pickups[0]
    var large = rig.pickups[1]
    check(small.boxes.size() == 2 and large.boxes.size() == 4, "Authored collision proxies")
    for frame in 36:
        await physics_frame
    check(absf(small.position.y-.219)<.015 and absf(large.position.y-.225)<.015, "Both props settle on the lid")
    var hand := Vector3(.20,1.31,-.32)
    var free := Transform3D(Basis.IDENTITY, Vector3(-.36,1.18,-.15))
    track(0,free)
    track(1,Transform3D(Basis.looking_at(small.position-player.position-hand), hand))
    step_input()
    check(rig.hints[1].visible and rig.hints[1].point.global_position.distance_to(small.position)<.045, "Pickup tether")
    await picture("trunk",Vector3(.14,.89,-.82),Vector3(-.20,.75,.91),67)
    cam.transform = Transform3D(Basis.IDENTITY, Vector3(0,1.64,0))
    track(1,Transform3D(Basis.looking_at(large.position-player.position-hand), hand))
    step_input()
    check(rig.hints[1].point.global_position.distance_to(large.position)<.045, "Prefer the pointed-at item")
    var blocked := Vector3(.13,.45,-.62)
    track(1,Transform3D(Basis.looking_at(small.position-player.position-blocked), blocked))
    step_input()
    check(not rig.hints[1].visible, "No grab through the trunk")
    track(1,Transform3D(Basis.IDENTITY, Vector3(.1,1.90,.2)))
    step_input()
    check(not rig.hints[1].visible, "No distant pickup prompt")
    var grip := Transform3D(Basis.IDENTITY, Vector3(.23,1.45,-.36))
    track(1,Transform3D(Basis.looking_at(small.position-player.position-hand), hand))
    trackers[1].set_input(&"grip", 1.)
    step_input()
    check(rig.held[1] == small and small.freeze and not rig.hints[1].visible, "Grab with the right grip")
    track(1,grip)
    trackers[1].invalidate_pose(&"aim")
    step_input()
    check(small.global_transform.is_equal_approx(rig.hands[1].global_transform), "Forward pose dropout")
    check(small.display.get_node("Primary").global_position.is_equal_approx(rig.hands[1].global_position), "Marker alignment")
    await picture("kite",grip.origin+Vector3(0,.002,-.046),Vector3(-.332,.12,.058),34)
    press(0)
    check(rig.held[1]==small and rig.side==0 and rig.beam.is_visible_in_tree(), "Independent torch")
    press(0)
    press(0)
    trackers[1].set_input(&"trigger", 1.)
    step_input()
    check(small.cooldown > 0. and small.pulse.visible, "Trigger starts a game pulse")
    for i in 18:
        step_input()
    check(small.cooldown == 0., "Held trigger must not repeat")
    trackers[1].set_input(&"trigger", 0.)
    trackers[1].set_input(&"grip", 0.)
    step_input()
    check(rig.held[1] == null and not small.freeze, "Drop reactivates physics")
    for frame in 65:
        await physics_frame
    check(small.position.y < .34 and small.position.y > -.65, "Drop hits the scene")
    cam.transform = Transform3D(Basis.IDENTITY, Vector3(0,1.64,0))
    for side in [1,0]:
        var start: Vector3 = large.position-player.position+Vector3(-.05,.22,.14)
        track(side, Transform3D(Basis.looking_at(large.position-player.position-start),start))
        track(1-side,free)
        trackers[side].set_input(&"grip",1.)
        step_input()
        check(rig.held[side] == large, "Grab Jackal, side " + str(side))
        large.loaded = 5
        track(side,grip)
        step_input()
        var second: Transform3D = large.contact.global_transform
        second.origin -= player.position
        track(1-side,second)
        trackers[1-side].set_input(&"grip",1.)
        step_input()
        check(rig.support == 1-side, "Second controller attached")
        check(rig.hands[1-side].correction.is_equal_approx(rig.poses[1].Secondary[1-side].offset), "Second hand fit")
        if side == 1:
            await picture("jackal",grip.origin+Vector3(0,.015,-.196),Vector3(-.57,.122,.15),53)
        trackers[side].set_input(&"trigger",1.)
        step_input()
        trackers[side].set_input(&"trigger",0.)
        for n in 18:
            step_input()
        check(large.needs_cycle and not large.activate(), "A second pulse requires a complete animation")
        track(1-side,second.translated_local(large.travel))
        for n in 3:
            step_input()
        check(large.at_end and large.slider.position.is_equal_approx(large.travel), "Slider follows the second hand")
        track(1-side,second)
        for n in 3:
            step_input()
        check(not large.needs_cycle and large.slider.position.is_zero_approx(), "Complete gesture")
        track(1-side,free)
        trackers[1-side].set_input(&"grip",0.)
        step_input()
        check(rig.support==rig.EMPTY and rig.hands[1-side].correction.is_equal_approx(Transform3D.IDENTITY), "Release on separation")
        check(large.activate(), "New pulse after gesture")
        press(side)
        for n in 36:
            step_input()
        check(not large.needs_cycle and not large.at_end, "One-handed alternate")
        if side == 1:
            # Carry samples one grip pose per rendered frame, even under SpaceWarp.
            await physics_frame
            track(side,Transform3D(Basis.IDENTITY,Vector3(-.95,1.32,-.12)))
            step_input()
            trackers[side].set_input(&"grip",0.)
            step_input()
            for frame in 82:
                await physics_frame
            check(large.position.y > -.64 and large.position.y < -.43, "Loose body rests on drive")
        else:
            trackers[side].invalidate_pose(&"grip")
            step_input()
            check(rig.held[side]==large and not large.display.visible, "Short tracking loss keeps ownership")
            for n in 36:
                step_input()
            check(rig.held[side]==null and not large.freeze and large.display.visible, "Tracking timeout drops to world")
            trackers[side].set_input(&"grip",0.)
    cam.transform = Transform3D(Basis.IDENTITY, Vector3(0,1.64,0))

func run():
    for label in [&"left_hand", &"right_hand"]:
        var t := XRControllerTracker.new()
        t.name = label
        XRServer.add_tracker(t)
        trackers.append(t)
    var house = load("res://house.tscn").instantiate()
    root.add_child(house)
    player = house.get_node("Walker")
    player.set_physics_process(false)
    player.position = Vector3(-3.35, 0, 3.32)
    rig = player.get_node("Origin/Hands")
    rig.prepare()
    cam = player.get_node("Origin/Head")
    cam.near = .012
    panel = cam.get_node("Performance")
    check(not panel.visible and not panel.is_processing(), "Overlay hidden at launch")
    var culling = house.get_node("Visibility")
    check(culling.enabled and not culling.batches.is_empty(), "Missing visibility bake")
    check(culling.cell(Vector3(0, 10, 0)) == culling.ALL, "Outside the grid must show everything")
    var lower: int = culling.cell(Vector3(.02, 1.6, 5.))
    check(culling.cell(Vector3(-.02, 1.6, 5.), lower) == lower, "Head motion buffer")
    check(culling.cell(Vector3(.02, 5.2, 5.), lower) != lower, "Upper floor visibility")
    for i in 2:
        check(rig.hands[i].joints.size() == 16, "Expected all finger tracks")
        track(i, Transform3D(Basis(Vector3.BACK, (-1 if i else 1)*.92), Vector3(.26*i-.13, 1.50, -.39)))
    rig.update_visuals(1., Vector2(.24,.1), Vector2(.15,.1))
    check(rig.active == rig.EMPTY and not rig.beam.is_visible_in_tree(), "Expected empty hands at launch")
    await picture("hands",Vector3(0,1.50,-.39),Vector3(0,.25,.22),49)

    var origin := Vector3(.17, 1.59, -.36)
    var level := Transform3D(Basis.IDENTITY, origin)
    var low := Transform3D(Basis.IDENTITY, Vector3(-.30,1.14,-.27))
    await yard_checks()
    player.position = Vector3(-3.35,0,3.32)
    track(1,level)
    track(0,level)
    step_input()
    press(0)
    check(rig.beam.is_visible_in_tree(), "Torch available on the left")
    check_wrist(0)
    track(0,low)
    track(1,level)
    press(1)
    check(rig.active == rig.RILL and rig.side == 1 and rig.beam.is_visible_in_tree(), "Torch transfer")
    check_wrist(1)
    await picture("rill",origin+Vector3(0,0,-.033),Vector3(-.215,.223,.368),25)

    # View along the darker upper hallway with identical camera placement.
    player.position = Vector3(3.23,3.6,-6.92)
    var forward := Basis.looking_at(Vector3(.77,-.11,.93))
    var eye := Vector3(0,1.64,0)
    track(1,Transform3D(forward,eye + forward * Vector3(.205,-.15,-.35)))
    track(0,Transform3D(forward,eye + forward * Vector3(-.26,-.55,-.2)))
    rig._process(1.)
    var offset := forward * Vector3.BACK
    var center := eye - offset
    await picture("beam",center,offset,65)
    press(1,&"by_button")
    check(not rig.beam.is_visible_in_tree(), "B turns off light")
    await picture("dark",center,offset,65)
    press(1,&"by_button")
    press(0,&"by_button")
    check(panel.visible and panel.is_processing() and rig.beam.is_visible_in_tree(), "Independent toggles")
    await picture("overlay",center,offset,65)
    if render:
        check(panel.values.size() == 4 and panel.values[2] != "0" and panel.values[3] != "0", "Viewport counters")
        print("Panel ", panel.values)
    press(0, &"primary_click")
    culling._process(0.)
    check(not culling.enabled and culling.eye_cell == culling.ALL, "Compare without room culling")
    for mesh in culling.batches:
        check(mesh.visible and mesh.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON,
            "Comparison must restore every static draw group")
    press(0,&"by_button")
    check(not panel.visible and not panel.is_processing(), "Y hides overlay")
    culling._process(0.)
    check(culling.enabled and culling.eye_cell >= 0, "Closing the overlay restores culling")
    check(culling.batches.any(func(mesh): return not mesh.visible), "No batches hidden from gallery")
    check(house.get_node("Estate/Stair/Geometry").visible, "Stair opening must remain visible")
    trackers[1].invalidate_pose(&"grip")
    rig._process(1.)
    check(not rig.hands[1].visible and not rig.beam.is_visible_in_tree(), "Tracking loss hides torch")

    player.position = Vector3(-3.35,0,3.32)
    track(0,low)
    track(1,level)
    press(1)
    check(rig.items[1].visible and not rig.beam.is_visible_in_tree(), "Last selection hides beam")
    check_wrist(1)
    await picture("kestrel",origin+Vector3(0,0,-.117),Vector3(-.34,.23,.31),37)
    press(0)
    check(rig.side == 0 and rig.active == 3, "Left transfer")
    check_wrist(0)
    press(0)
    check(rig.active == rig.EMPTY, "Cycle back to empty")
    for tracker in trackers:
        XRServer.remove_tracker(tracker)
    print("Avatar checks completed with ", failures, " failures")
    quit(int(failures > 0))
