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
    await route("drive to gallery",player.position,[Vector3(0,0,10),Vector3(0,0,4),Vector3(0,3.6,-6.5)])
    await route("down to drive",Vector3(0,3.62,-6.5),[Vector3(0,0,4.55),Vector3(0,-.6,15)])
    await route("rear exit",Vector3(0,.02,-6.5),[Vector3(0,-.6,-17.4)])
    await route("carriage drive to barn", Vector3(0,-.58,28.6), [
        Vector3(-6,-.6,28.1),Vector3(-16,-.6,26.3),Vector3(-23,-.6,22.7),
        Vector3(-28,-.6,15.5),Vector3(-29.6,-.6,-4),Vector3(-33,-.6,-16),
        Vector3(-33,-.57,-27.6)])
    await route("hayloft up and down", Vector3(-33,-.55,-27.6), [
        Vector3(-37.251,-.57,-27.6),Vector3(-37.251,2.65,-36.44),
        Vector3(-37.251,-.57,-27.6)])
    await route("through workshop to garden path", Vector3(-33,-.55,-31.44), [
        Vector3(-24.44,-.57,-31.44),Vector3(-24.44,-.57,-30.4),
        Vector3(-19.24,-.6,-30.4),Vector3(-17.8,-.6,-26.6),Vector3(-12,-.6,-27.2),
        Vector3(-4,-.6,-27.9),Vector3(3,-.6,-25.9),Vector3(12,-.6,-26.6)])
    await route("garden aisles to wicket", Vector3(19,-.58,-23), [
        Vector3(19,-.6,-28.8),Vector3(15,-.6,-28.8),Vector3(23,-.6,-28.8),
        Vector3(19,-.6,-28.8),Vector3(19,-.6,-34.1),Vector3(16.1,-.6,-40.1),
        Vector3(11.49,-.6,-46),Vector3(12,-.6,-57.6)])
    for y in [0.,3.6]:
        var floor_name = "ground" if y == 0. else "upper"
        var front = 5.45 if y == 0. else 5.15
        for side in [-1.,1.]:
            var wing = floor_name + (" west" if side<0 else " east")
            for x in [side*2.75,side*3.17]:
                await route(wing+" beside stairs "+str(x), Vector3(x,y+.02,6.9), [Vector3(x,y,-7.1)])
            if y>0.:
                await route(wing+" front room",Vector3(3.1*side,y+.02,front),[Vector3(6.4*side,y,front)])
            else:
                await route(wing+" from hall",Vector3(3.1*side,y+.02,front),[
                    Vector3(6.1*side,y,front),Vector3(6.25*side,y,2.1),
                    Vector3(6.52 if side>0 else -6.73,y,1.43),
                    Vector3(6.52 if side>0 else -6.73,y,-1.84),
                    Vector3(6.51*side,y,-5.18),Vector3(3.1*side,y,-5.18)])
                await route(wing+" to garden walk",Vector3(3.1*side,y+.02,-5.18),[
                    Vector3(6.6*side,y,-5.18),Vector3(7.*side,y,-7.15),Vector3(10.7*side,y,-7.15),
                    Vector3(10.7*side,y,-11.04)])
            if y > 0.:
                await route(wing+" landing", Vector3(0,y+.02,-6.73),[
                    Vector3(2.95*side,y,-6.75),Vector3(2.95*side,y,-10.93)])
        await route(floor_name+" full passage",Vector3(-12.43,y+.02,-11.04),[
            Vector3(-2.8,y,-11.04),Vector3(0,y,-10.35),Vector3(2.8,y,-10.35),
            Vector3(4.5,y,-11.04),Vector3(12.43,y,-11.04)])
    await route("kitchen both pantry doors and stove",Vector3(6.52,.02,1.62),[
        Vector3(6.52,0,-1.78),Vector3(8.65,0,-1.45),Vector3(9.76,0,-1.45),
        Vector3(11.4,0,-1.78),Vector3(11.41,0,-4.6),Vector3(11.,0,-6.82),
        Vector3(8.82,0,-7.23),Vector3(6.67,0,-7.23)])
    await route("dining circuit and bay",Vector3(6.36,.02,5.45),[
        Vector3(6.36,0,7.88),Vector3(9,0,9.6),Vector3(11.69,0,7.95),
        Vector3(11.69,0,1.7),Vector3(6.36,0,1.7),Vector3(6.36,0,5.45)])
    await route("bedroom and bath",Vector3(-6.39,3.62,8.9),[
        Vector3(-6.73,3.6,1.6),Vector3(-6.73,3.6,-1.6),Vector3(-8.45,3.6,-2.45),
        Vector3(-9.91,3.6,-4.7),Vector3(-8.46,3.6,-7.35),Vector3(-6.57,3.6,-7.35)])
    for y in [0.,3.6]:
        await route("north return "+str(y),Vector3(-6,y+.02,-10.9),[
            Vector3(-6,y,-15.092),Vector3(-9,y,-15.092),Vector3(-6,y,-15.092),
            Vector3(-6,y,-19.225),Vector3(-9,y,-19.225),Vector3(-6,y,-19.225),Vector3(-6,y,-21.14)])
        await route("east wing "+str(y),Vector3(11.8,y+.02,-10.96),[
            Vector3(15.75,y,-10.96),Vector3(15.75,y,-7.33)])
        await route("projecting bay "+str(y),Vector3(-6.49,y+.02,6.671),[
            Vector3(-6.363,y,9.27),Vector3(-9,y,9.43),Vector3(-9,y,13.819)])
    await route("gold room",Vector3(3,3.62,-5.18),[Vector3(9,3.6,-5.18)])
    check_doors(scene.get_node("Estate"))
    check_fixtures(scene.get_node("Estate"))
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
        if not item.name.begins_with("Geometry"):continue
        for i in item.mesh.get_surface_count():
            var mat = item.mesh.surface_get_material(i)
            if mat.resource_name in ["fieldstone","barnwood"] and not mat.get_shader_parameter("relief"):
                push_error("Missing relief map in "+str(item.get_path()))
                failures += 1
            if mat.resource_name == "lawn" and (not mat.get_shader_parameter("track") or not mat.get_shader_parameter("gravel")):
                push_error("Missing lane textures")
                failures += 1
            if mat.resource_name in ["pane","twig"]:
                var sampler = "twigs" if mat.resource_name == "twig" else "dust"
                if not mat.get_shader_parameter(sampler):
                    push_error("Missing texture in "+str(item.get_path()))
                    failures += 1
                continue
            if not mat.get_shader_parameter("irradiance") or not mat.get_shader_parameter("surface"):
                push_error("Missing surface data in "+str(item.get_path()))
                failures += 1
            count += 1
    print("Checked ",count," opaque surfaces")
    if count < 100:failures += 1
    quit(mini(failures,1))

func check_doors(estate: Node3D):
    var space = estate.get_world_3d().direct_space_state
    var query := PhysicsShapeQueryParameters3D.new()
    var count := 0
    for door in estate.get_children():
        if not str(door.name).begins_with("Door_"):continue
        var body = door.get_node("Solid")
        var leaf = body.get_node("Box0")
        query.shape = leaf.shape
        query.exclude = [body.get_rid()]
        for deg in range(0,87,2):
            var swing = Transform3D(Basis(Vector3.UP, deg_to_rad(deg)-PI*.477),Vector3.ZERO)
            query.transform = door.global_transform * swing * leaf.transform
            var hits = space.intersect_shape(query)
            if not hits.is_empty():
                push_error("%s blocked at %d degrees by %s" % [door.name,deg,hits[0].collider.get_path()])
                failures += 1
                break
        count += 1
    if count != 21:
        push_error("Expected 21 doors")
        failures += 1
    print("Swept ",count," doors from closed to open")
    # Reserve both leaves' full swing and standing room in front of the kitchen cupboard.
    var clearance := BoxShape3D.new()
    clearance.size = Vector3(2.05,2.26,1.48)
    query.exclude = []
    query.shape = clearance
    query.transform = Transform3D(Basis.IDENTITY,Vector3(9.181,1.33,-1.654))
    if not space.intersect_shape(query).is_empty():
        push_error("Furniture in pantry clearance")
        failures += 1
    else:
        print("OK pantry clearance")

func check_fixtures(estate: Node3D):
    var space = estate.get_world_3d().direct_space_state
    var query := PhysicsShapeQueryParameters3D.new()
    var base := BoxShape3D.new()
    query.shape = base
    var count := 0
    for room in ["Kitchen","Dining","Parlour","Library","BlueRoom","Bath","Study","Nursery","GoldRoom","Billiards","Twins","Fern","Retreat","Music","NorthHall","BackHall","Scullery","Rose"]:
        var body = estate.get_node(room+"/Solid")
        for item in body.get_children():
            var size = item.shape.size
            # Slice floor-standing furniture below the desk and counter tops.
            if minf(size.x,size.z)<.22 or size.y<.4:continue
            base.size = Vector3(size.x-.01,.03,size.z-.01)
            var pose = item.global_transform
            pose.origin.y += .3-size.y/2.
            query.transform = pose
            for hit in space.intersect_shape(query):
                var owner_id = hit.collider.shape_find_owner(hit.shape)
                var other = hit.collider.shape_owner_get_owner(owner_id)
                if other==item:continue
                push_error("%s at %s overlaps %s" % [room,item.global_position,other.get_path()])
                failures += 1
            count += 1
    print("Checked ",count," furniture footprints")
