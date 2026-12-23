extends SceneTree
## Use the real capsule, including the loader and the ramp colliders under the fire stair.
var world
var player
var failed := false
var distance_m := 0.

func _initialize():
    run.call_deferred()

func check(ok: bool, message: String):
    if not ok:
        failed = true
        push_error(message)

func walk_to(x: float, z: float):
    if failed:
        return
    for tick in 1500:
        await physics_frame
        var d := Vector2(x - player.position.x, z - player.position.z)
        if d.length() < .11:
            return
        var before: Vector3 = player.position
        player.walk(Vector2(d.x, -d.y).normalized() * (3. if d.length() > 2. else 1.), 0., 1./72.)
        distance_m += before.distance_to(player.position)
        if player.position.y < -.74 or before.distance_to(player.position) > .2:
            break
    check(false, "Stopped at %s on the way to (%s, %s)" % [player.position, x, z])

func site(points: Array):
    # As in tools/suncrest.py, +Z points out from the centre towards the road.
    for p in points:
        await walk_to(420. - p[1], 54. + p[0])

func run():
    world = load("res://house.tscn").instantiate()
    root.add_child(world)
    player = world.get_node("Walker")
    player.set_physics_process(false)
    var weather: Weather = world.get_node("Weather")
    weather.set_process(false)
    var home: WeakRef = weakref(world.get_node("Estate"))
    var lane := [
        [0,40],[0,60],[0,80],[24,80],[48,80],[72,79.7],[84,78.5],[96,75.8],[108,69.5],
        [132,52.3],[144,45.2],[156,41.6],[168,40.1],[180,40.6],[192,43.1],[204,48.4],
        [228,65],[240,69.1],[252,68.1],[276,59.2],[288,54.9],[300,53],[324,53.5],[336,54]]
    for p in lane:
        await walk_to(p[0], p[1])
        if p[0] < 200:
            check(not world.loaded.has(&"suncrest"), "Centre loaded near home")
    await site([[0,72],[0,51],[0,31],[0,14],[0,3]])
    print("Main doors after ", snappedf(distance_m,.1), " m, resident ", world.loaded.keys())
    check(not home.get_ref() and world.loaded.has(&"suncrest") and world.loaded.size() <= 2,
        "Wrong areas at Suncrest: %s" % [world.loaded.keys()])
    if failed:
        quit(1)
        return
    var centre: WeakRef = weakref(world.loaded[&"suncrest"])
    var probes: WeakRef = weakref(world.loaded[&"suncrest"].get_meta("probes"))
    check(probes.get_ref().get_size() == Vector2(336,1512), "Wrong day/night probe layout")
    check(weather.roof_over(Vector3(414,1,54)) > 4., "No rain cover under the main canopy")
    check(weather.roof_over(Vector3(389,1,54)) < 1., "Central drive wrongly covered")
    var space = player.get_world_3d().direct_space_state
    var door = space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(417,1,54), Vector3(422,1,54), 1))
    check(not door.is_empty(), "Walk-through main entrance")
    await site([[0,5],[19,5],[42,5],[53.62,5],[53.62,-9],[53.62,-18],[53.62,-26.25],[53.62,-33.5]])
    check(weather.roof_over(Vector3(448,11.54,84)) < 11., "Open roof marked as sheltered")
    check(absf(player.position.y-9.9) < .12, "Wrong height on the landing: %s" % player.position)
    await site([[48,-33.5],[30,-33.5]])
    # A loose item this far east used to be returned to the trunk at the house.
    var kite = world.get_node("%Kite")
    var hand := Transform3D(Basis.IDENTITY, player.global_position + Vector3(.55,1.,0.))
    kite.take(1, hand)
    kite.drop(player.global_position + Vector3.UP * 1.64, true)
    for tick in 72:
        await physics_frame
        kite.tick(1./72.)
    check(absf(kite.global_position.y - 9.9) < .15, "Dropped gear did not settle on the roof")
    await site([[30,-2],[30,-33.5],[53.62,-33.5],[53.62,-18],[53.62,-8]])
    check(absf(player.position.y+.6) < .12, "Wrong height below the fire stair")
    await site([[61,-8],[61,-64],[34,-64],[0,-64],[-35,-64],[-61,-64],[-61,13],
        [-61,31],[-41,31],[0,31],[42,31],[61,31],[61,49],[0,49],[0,72]])
    if not failed:
        print("OK roof up and down, loading bays, perimeter and parking aisles")
    else:
        quit(1)
        return
    lane.reverse()
    for p in lane:
        await walk_to(p[0], p[1])
    await walk_to(0, 28.6)
    # Do not keep the road or plaza in memory once well inside the gates.
    await walk_to(0, 14.)
    await process_frame
    check(not world.loaded.has(&"east"), "East road still loaded inside the estate")
    check(world.has_node("Estate") and not probes.get_ref() and not centre.get_ref() and not world.pending.has(&"suncrest"),
        "Failed to release Suncrest and restore the estate")
    if not failed:
        print("OK return to driveway")
    quit(1 if failed else 0)
