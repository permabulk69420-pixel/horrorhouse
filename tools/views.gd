extends SceneTree

func _initialize():
    run.call_deferred()

func run():
    var scene = load("res://house.tscn").instantiate()
    root.add_child(scene)
    var camera := Camera3D.new()
    root.add_child(camera)
    camera.current = true
    camera.fov = 68
    var views = {
        "gateback":[Vector3(0,1.04,16.2),Vector3(0,1.18,22)],
        "west":[Vector3(-15,1.06,15),Vector3(-3,3.653,4.73)],
        "rear":[Vector3(4.7,1.1,-15.6),Vector3(0,3.264,-5.68)],
        "piano":[Vector3(4.11,5.21,3.625),Vector3(6.33,4.92,1.03)],
        "music":[Vector3(-5.15,1.52,2.27),Vector3(-6.99,1.38,.398)],
        "gate":[Vector3(0,1.04,20),Vector3(0,3.51,4)],
        "stair":[Vector3(.36,1.62,5.27),Vector3(0,2.68,-.72)],
        "landing":[Vector3(-.98,5.24,-4.93),Vector3(0,3.61,4.52)],
        "parlour":[Vector3(-3.82,1.58,1.41),Vector3(-7.52,1.29,5.02)],
        "library":[Vector3(-5.48,1.59,-1.61),Vector3(-6.87,1.25,-4.31)],
        "dining":[Vector3(3.71,1.58,1.12),Vector3(6.4,1.2,4.35)],
        "nursery":[Vector3(4.14,5.19,1.18),Vector3(6.4,4.76,4.97)],
        "blue":[Vector3(-4.46,5.17,1.28),Vector3(-6.4,4.99,5.15)],
        "kitchen":[Vector3(4.08,1.58,-1.53),Vector3(7.52,1.31,-4.24)],
        "bath":[Vector3(-3.84,5.22,-1.02),Vector3(-6.74,4.96,-3.86)],
        "study":[Vector3(3.86,5.21,-1.16),Vector3(6.48,4.84,-3.85)],
        "porch":[Vector3(-.871,1.15,12.88),Vector3(-.15,1.89,6)],
    }
    for key in views:
        if OS.get_cmdline_user_args().size() and not key in OS.get_cmdline_user_args():continue
        camera.look_at_from_position(views[key][0],views[key][1])
        for i in 3:await RenderingServer.frame_post_draw
        root.get_texture().get_image().save_png("/tmp/"+key+".png")
        print(key," draws ",Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)," primitives ",Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
    quit()
