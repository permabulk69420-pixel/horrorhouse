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
        "gate":[Vector3(0,1.04,28.6),Vector3(0,3.974,7)],
        "lane":[Vector3(-29.49,1.04,-1.3),Vector3(-32.62,2.53,-23.03)],
        "carriage":[Vector3(-26.42,1.04,-14.73),Vector3(-32.25,3.57,-27.48)],
        "hoist":[Vector3(-35.731,1.04,-14.62),Vector3(-31.946,3.38,-26.42)],
        "dray":[Vector3(-34.26,1.04,-26.52),Vector3(-30.18,.992,-29.681)],
        "barn":[Vector3(-33.38,1.04,-24.04),Vector3(-32.8,1.83,-33.8)],
        "hayloft":[Vector3(-36.71,4.29,-36.26),Vector3(-31.8,2.42,-31.717)],
        "bench":[Vector3(-24.16,1.04,-33.49),Vector3(-25.13,.827,-37.51)],
        "beds":[Vector3(17.88,1.04,-23.59),Vector3(18.74,.119,-29.68)],
        "garden":[Vector3(19.9,1.04,-32.64),Vector3(16.14,.782,-25.921)],
        "wicket":[Vector3(9.98,1.04,-54.86),Vector3(12.14,.916,-58.49)],
        "wall":[Vector3(-12.21,1.04,28.76),Vector3(-6.17,.841,31.38)],
        "ironwork":[Vector3(6.45,1.04,28.7),Vector3(9.3,1.02,31.51)],
        "steps":[Vector3(.81,1.04,15.49),Vector3(0,-.17,13.19)],
        "treads":[Vector3(.62,1.55,4.51),Vector3(0,.78,1.25)],
        "oak":[Vector3(-4.28,1.05,21.766),Vector3(-10.49,4.31,16.142)],
        "root":[Vector3(7.369,.84,18.151),Vector3(10.26,.959,18.584)],
        "stair":[Vector3(.53,1.62,7.52),Vector3(0,2.81,-1.3)],
        "side":[Vector3(-3.29,1.64,6.36),Vector3(-2.73,1.47,-2.77)],
        "landing":[Vector3(-1.45,5.24,-7.93),Vector3(0,3.41,4.52)],
        "gallery":[Vector3(3.23,5.24,-6.92),Vector3(1.94,4.95,4.52)],
        "passage":[Vector3(-11.51,5.24,-11.69),Vector3(-.82,4.94,-10.26)],
        "parlour":[Vector3(-6.62,1.58,2.53),Vector3(-11.211,1.37,6.2)],
        "kitchen":[Vector3(5.88,1.58,-6.989),Vector3(10.117,1.27,-3.159)],
        "pantry":[Vector3(11.41,1.63,-3.047),Vector3(9.201,1.36,-.71)],
        "bath":[Vector3(-6.921,5.22,-2.33),Vector3(-10.036,4.72,-5.72)],
        "basin":[Vector3(-7.113,5.21,-7.683),Vector3(-6.61,4.632,-8.362)],
        "taps":[Vector3(-10.172,5.03,-3.221),Vector3(-11.23,4.338,-4.395)],
        "dining":[Vector3(5.75,1.58,1.41),Vector3(9.343,1.141,5.894)],
        "goblet":[Vector3(9.836,1.469,3.974),Vector3(9.33,1.,3.76)],
        "range":[Vector3(10.98,1.6,-6.769),Vector3(12.77,1.017,-4.586)],
        "entry":[Vector3(1.56,1.53,11.79),Vector3(-1.43,1.64,9.15)],
        "sconce":[Vector3(3.21,5.21,-1.462),Vector3(4.15,5.58,-.51)],
        "woods":[Vector3(-1.93,1.01,20.274),Vector3(-6.14,3.45,26.)],
        "branches":[Vector3(-3.314,1.121,20.433),Vector3(-7.109,3.808,24.172)],
        "sink":[Vector3(9.859,1.54,-6.906),Vector3(8.315,1.31,-8.333)],
        "moon":[Vector3(-3.71,5.19,-10.81),Vector3(4.187,4.936,-11.329)],
        "door":[Vector3(-6.5,5.21,3.11),Vector3(-6.617,4.976,-1.712)],
        "court":[Vector3(-6.433,1.051,26.7),Vector3(1.1,4.5,7.201)],
        "embers":[Vector3(-11.34,1.286,5.362),Vector3(-12.9,1.108,6.183)],
        "foyer":[Vector3(-2.863,1.62,7.39),Vector3(1.849,2.609,-.1)],
        "desk":[Vector3(-8.5,5.17,7.923),Vector3(-11.22,4.916,10.96)],
        "supper":[Vector3(10.314,1.612,3.694),Vector3(9.512,.914,3.92)],
        "lustre":[Vector3(2.437,5.19,2.07),Vector3(0,4.83,1.57)],
        "gateback":[Vector3(0,1.04,24.65),Vector3(0,1.18,31)],
        "west":[Vector3(-19,1.06,19.7),Vector3(-5,3.653,6.733)],
        "rear":[Vector3(4.7,1.1,-24.5),Vector3(0,3.264,-11.68)],
        "piano":[Vector3(-8.118,1.59,14.331),Vector3(-5.11,1.21,13.53)],
        "gramophone":[Vector3(-8.17,1.52,2.27),Vector3(-10.11,1.38,.398)],
        "library":[Vector3(-7.76,1.59,-1.533),Vector3(-10.231,1.25,-5.67)],
        "nursery":[Vector3(6.14,5.19,2.065),Vector3(9.614,4.76,6.785)],
        "blue":[Vector3(-7.793,5.17,2.61),Vector3(-11.19,4.99,6.923)],
        "poster":[Vector3(-8.884,5.08,5.114),Vector3(-11.816,4.71,6.02)],
        "upholstery":[Vector3(-9.297,1.37,7.904),Vector3(-7.578,.682,6.209)],
        "fern":[Vector3(-8.37,5.19,-15.07),Vector3(-12.21,4.65,-15.862)],
        "twins":[Vector3(-11.897,5.19,-18.339),Vector3(-10.25,4.47,-21.68)],
        "music":[Vector3(-8.94,1.54,11.91),Vector3(-6.65,1.31,15.56)],
        "north":[Vector3(-5.96,5.18,-11.292),Vector3(-6.27,4.92,-19.58)],
        "rose":[Vector3(16.141,5.21,-5.49),Vector3(20.631,4.71,-6.91)],
        "study":[Vector3(-8.344,1.6,-19.3),Vector3(-11.31,1.27,-21.561)],
        "gold":[Vector3(5.982,5.21,-1.913),Vector3(9.189,4.84,-5.853)],
        "porch":[Vector3(-.871,1.15,17.783),Vector3(-.15,1.89,9)],
    }
    var outside = {
        "outbound":[Vector3(0,1.05,29.6),Vector3(0,1.343,44.5)],
        "turn":[Vector3(0,1.05,66.1),Vector3(1.268,1.456,79.8)],
        "junction":[Vector3(-2,1.05,80.48),Vector3(-18,1.649,79.43)],
        "east":[Vector3(124,1.04,58),Vector3(144,2,45)],
        "pylon":[Vector3(331,1.04,53),Vector3(356,6,60)],
        "suncrest":[Vector3(386,1.04,61),Vector3(419,6.6,51)],
        "carpark":[Vector3(372,1.04,74),Vector3(418,4.64,55)],
        "trolleys":[Vector3(390,1.04,69),Vector3(396,1.88,72)],
        "plaza":[Vector3(398,1.04,41),Vector3(418,5.73,54)],
        "shutters":[Vector3(410,1.04,51),Vector3(418,2.13,54)],
        "shops":[Vector3(406,1.04,73),Vector3(421,3.3,83)],
        "loading":[Vector3(490,1.04,39),Vector3(475,3.26,53)],
        "firestairs":[Vector3(424,1.04,118),Vector3(444,3.9,105)],
        "roof":[Vector3(420.56,11.54,73),Vector3(391,1.8,61)],
        "bend":[Vector3(-100,1.05,93.34),Vector3(-115,1.22,104)],
        "bridge":[Vector3(-157,1.045,118.32),Vector3(-176,1.22,115.4)],
        "arrival":[Vector3(-341,1.04,198.1),Vector3(-383,3.71,193)],
        "station":[Vector3(-370.4,1.04,199.5),Vector3(-391.8,2.84,186)],
        "roadside":[Vector3(-376.62,1.04,204.6),Vector3(-395.42,2.75,185.6)],
        "islands":[Vector3(-397.72,1.04,196.92),Vector3(-401.9,2.14,179.5)],
        "dispensers":[Vector3(-397.845,1.04,188.46),Vector3(-395.63,1.13,185.18)],
        "shop":[Vector3(-404.661,1.07,169.1),Vector3(-410.763,.71,165.862)],
        "counter":[Vector3(-405.146,1.06,164.264),Vector3(-400.889,.785,167.933)],
        "garage":[Vector3(-393.135,1.06,172.281),Vector3(-390.823,.816,164.419)],
        "truck":[Vector3(-412.067,1.06,190.4),Vector3(-416.673,.57,184.167)],
        "shopfront":[Vector3(-408.45,1.045,176.6),Vector3(-406.033,1.899,170.97)],
        "return":[Vector3(0,1.045,47.67),Vector3(0,2.18,11.)],
    }
    views.merge(outside)
    camera.far=95.
    var args := OS.get_cmdline_user_args()
    if args.has("--night"):
        args.remove_at(args.find("--night"))
        var weather: Weather = scene.get_node("Weather")
        weather.set_process(false)
        weather.minutes = 22. * 60.
        weather.wet = 1.
        weather._apply(0.)
    var compare := args.has("--tree-cost")
    if compare:
        args.remove_at(args.find("--tree-cost"))
        for part in scene.get_node("Estate").find_children("Geometry*", "MeshInstance3D"):
            var zone := str(part.get_parent().name)
            if zone.begins_with("Oak") or zone.begins_with("Grove") or zone.begins_with("Wood"):
                part.layers = 1 << 19
    for key in views:
        if args.size() and not key in args:continue
        if key in outside:
            var walker = scene.get_node("Walker")
            walker.set_physics_process(false)
            walker.position=views[key][0]-Vector3.UP*1.64
            scene._process(0.)
            while not scene.pending.is_empty():
                await process_frame
        camera.look_at_from_position(views[key][0],views[key][1])
        for i in 3:await RenderingServer.frame_post_draw
        root.get_texture().get_image().save_png("/tmp/"+key+".png")
        # All geometry submitted by this scene uses triangle lists.
        var draws = Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
        var triangles = Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)
        print("%s drew %d triangles in %d calls" % [key, triangles, draws])
        if compare:
            # Count the actual submitted tree groups, including the understory
            # and the LOD chosen by the renderer, with identical camera poses.
            camera.set_cull_mask_value(20, false)
            for i in 3:await RenderingServer.frame_post_draw
            triangles -= Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)
            draws -= Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
            print("%s trees %d triangles in %d calls" % [key, triangles, draws])
            camera.set_cull_mask_value(20, true)
    quit()
