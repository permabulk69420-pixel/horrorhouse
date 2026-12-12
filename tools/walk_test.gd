extends SceneTree
# Exercise the real CharacterBody3D at Quest's target physics rate.
var player
var failures := 0
const STEP := 1.0/72.0

func _initialize():
    test.call_deferred()

func route(label: String, start: Vector3, points: Array):
    player.position = start
    player.travel = Vector3.ZERO
    player.velocity = Vector3.ZERO
    for i in 8:
        await physics_frame
        player.walk(Vector2.ZERO,0.,STEP)
    for goal in points:
        var reached := false
        for i in 800:
            await physics_frame
            var offset: Vector3 = goal - player.position
            offset.y = 0
            if offset.length() < .07:
                reached = absf(player.position.y-goal.y)<.21
                break
            player.walk(Vector2(offset.x,-offset.z).normalized(),0.,STEP)
        if not reached:
            failures += 1
            print("BLOCKED ",label,": ",player.position," heading to ",goal)
            for j in player.get_slide_collision_count():
                var hit = player.get_slide_collision(j)
                print(hit.get_collider().get_path()," ",hit.get_position()," ",hit.get_normal())
            return
    print("OK ",label)

func test():
    var scene = load("res://house.tscn").instantiate()
    root.add_child(scene)
    player = scene.get_node("Walker")
    player.set_physics_process(false)
    await route("drive to gallery",player.position,[Vector3(0,0,4.51),Vector3(0,3.6,-4.32)])
    await route("down to drive",Vector3(0,3.62,-4.51),[Vector3(0,0,4.55),Vector3(0,-.6,11.2)])
    await route("rear exit",Vector3(0,.02,-4.3),[Vector3(0,-.6,-9.4)])
    for s in [-1,1]:
        await route("downstairs front "+str(s),Vector3(0,.02,4.51),[Vector3(s*2.19,0,3.59),Vector3(s*4.01,0,3.59)])
        await route("downstairs rear "+str(s),Vector3(0,.02,-4.669),[Vector3(s*2.239,0,-3.18),Vector3(s*4.104,0,-3.18)])
        await route("gallery rear "+str(s),Vector3(0,3.62,-4.53),[Vector3(s*2.326,3.6,-3.18),Vector3(s*4.29,3.6,-3.18)])
        await route("gallery front "+str(s),Vector3(0,3.62,-4.53),[Vector3(s*2.325,3.6,-4.4),Vector3(s*2.325,3.6,3),Vector3(s*4.118,3.6,3)])
    for y in [0.,3.6]:
        for x in [-4.482,4.34]:
            await route("connecting door "+str(Vector2(x,y)),Vector3(x,y+.02,1.45),[Vector3(x,y,-1.48)])
    # Room-scale tracking and yaw must not move the viewer around a remote pivot.
    player.position = Vector3(0,-.59,15)
    player.travel = Vector3.ZERO
    player.velocity = Vector3.ZERO
    player.head.position.x = .304
    var before: Vector3 = player.head.global_position
    for i in 42:
        await physics_frame
        player.walk(Vector2.ZERO,1.,STEP)
    var after: Vector3 = player.head.global_position
    if before.distance_to(after)>.025 or absf(player.rotation.y + 42.*STEP*player.TURN)>.005:
        push_error("Incorrect turn pivot")
        failures += 1
    else:
        print("OK tracked offset and turn pivot")
    var count := 0
    for item in scene.get_node("Estate").find_children("*","MeshInstance3D"):
        if item.name != "Geometry":continue
        for i in item.mesh.get_surface_count():
            var mat = item.mesh.surface_get_material(i)
            if mat.resource_name == "pane":continue
            if not mat.get_shader_parameter("irradiance") or not mat.get_shader_parameter("surface"):
                push_error("Missing surface data in "+str(item.get_path()))
                failures += 1
            count += 1
    print("Checked ",count," opaque surfaces")
    if count < 100:failures += 1
    quit(mini(failures,1))
