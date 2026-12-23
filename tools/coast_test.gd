extends SceneTree
## Walk the lane to Morrow Head and all round it with the real player capsule: the station, down
## to the jetty and the cave and back. Then step off the cliff and wake up on the beach.
var player: CharacterBody3D
var world
var failed := false
var length_m := 0.

func _initialize():
    test.call_deferred()

func fail(message: String) -> void:
    failed = true
    push_error(message)

func walk_to(x: float, z: float, label := "") -> bool:
    var best := INF
    var stuck := 0
    for tick in 2600:
        await physics_frame
        var d := Vector2(x - player.position.x, z - player.position.z)
        if d.length() < .16:
            return true
        if d.length() < best - .01:
            best = d.length()
            stuck = 0
        else:
            stuck += 1
        if stuck > 90 or player.position.y < -13.6:
            break
        var at := player.position
        player.walk(Vector2(d.x, -d.y).normalized(), 0., 1. / 72.)
        length_m += at.distance_to(player.position)
    fail("Blocked at %s on the way to (%s, %s) %s" % [player.position.snapped(Vector3.ONE * .01), x, z, label])
    return false

func route(label: String, points: Array) -> void:
    for p in points:
        if not await walk_to(p[0], p[1], label):
            # Carry on from the far end, so that one block does not hide the next.
            var end := Vector3(points[-1][0], 0., points[-1][1])
            var low := end + Vector3.UP * (-7. if player.position.y < -8. else 9.)
            var hit := player.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(low, low + Vector3.DOWN * 12., 1))
            player.position = hit.position + Vector3.UP * .1 if hit else low
            player.velocity = Vector3.ZERO
            return
    print("OK ", label, "  y ", snappedf(player.position.y, .01))

func test():
    world = load("res://house.tscn").instantiate()
    root.add_child(world)
    world.get_node("Weather").set_process(false)
    player = world.get_node("Walker")
    player.set_physics_process(false)
    await route("lane", [[0, 40], [0, 62], [0, 80], [0, 100], [0, 120], [0, 132], [1.5, 148], [5.8, 158], [9.5, 168], [10.6, 180], [9.4, 194],
        [3.5, 206], [-.8, 216], [-2.5, 226], [-2, 236], [-2, 243], [0, 252]])
    print("resident ", world.loaded.keys(), "  ", snappedf(length_m, 1.), " m")
    if world.loaded.has(&"estate") or world.loaded.has(&"cutting") or not world.loaded.has(&"headland"):
        fail("The wrong areas are loaded at the station: %s" % [world.loaded.keys()])
    await route("to the tower", [[1, 256], [5, 268], [9, 284], [11.5, 300], [12.6, 311]])
    await route("round the tower", [[5, 313], [2.5, 322], [6, 331], [13, 333], [20, 331], [23.5, 322], [21, 312], [16, 303]])
    await route("lookout", [[24, 312], [25, 330], [17, 333], [6, 333.4]])
    await route("engine house and back", [[2.5, 322], [6, 310], [14, 296], [22.8, 293], [23.2, 296.3], [26.5, 296.3], [28.2, 296.3], [28.4, 299], [28.2, 296.3], [24, 296.3]])
    await route("graves", [[23, 296], [22.6, 291], [27, 288.6], [31, 288], [38, 286]])
    await route("cottage door", [[31, 288], [16, 289], [9.2, 284], [5.4, 270], [3, 261], [0, 256.5], [-4, 261], [-7, 264.6], [-12.4, 268], [-13.29, 269.6]])
    await route("cottage rooms", [[-13.29, 272.4], [-13.2, 274.07], [-14.8, 274.07], [-15.4, 273.4], [-14.8, 274.07], [-13.2, 274.07], [-13.2, 273.47], [-11.4, 273.47], [-11.35, 274.4], [-9.63, 274.6],
        [-9.63, 276.4], [-8.33, 277.6], [-8.33, 280.6]])
    await route("round the cottage", [[-4.6, 281.6], [-2.2, 276], [-1.6, 268], [-3, 265.6], [-12, 267.4]])
    await route("top of the stairs", [[-17, 266.8], [-22.8, 268], [-23.6, 279], [-25.4, 290], [-28.6, 292.8]])
    await route("down the stairs", [[-30.2, 292.5], [-31.3, 291.4], [-30.4, 275.5], [-30.8, 274.3], [-32, 273.9], [-44.8, 266.6], [-46.4, 266.8]])
    await route("jetty", [[-44.5, 269.3], [-41, 270.8], [-40.9, 274], [-46, 274], [-60, 274], [-72, 274]])
    await route("boat shed", [[-60, 274], [-41, 274], [-44.4, 280], [-44.6, 287], [-41.5, 287], [-39.4, 285.4], [-37.5, 285.4], [-39.4, 285.4], [-41.5, 287], [-44.6, 287]])
    await route("beach and ledge", [[-44.6, 280], [-43.6, 291], [-43.2, 294], [-42.7, 297], [-45.3, 304], [-45.4, 311], [-39, 319.4], [-28, 324.9], [-17, 327.9], [-8, 330.4], [-1.6, 330.9]])
    await route("cave", [[1.4, 326], [2.9, 318], [5.4, 311], [8.6, 308]])
    await route("back up", [[5.4, 311], [2.9, 318], [1.4, 326], [-1.6, 330.9], [-8, 330.4], [-17, 327.9], [-28, 324.9], [-39, 319.4], [-45.4, 311], [-45.3, 304], [-42.7, 297],
        [-43.2, 294], [-43.6, 291], [-44.6, 280], [-41, 274], [-41, 271], [-44.5, 269.3], [-46.4, 266.8], [-44.8, 266.6], [-32, 273.9], [-30.8, 274.3], [-30.4, 275.5], [-31.3, 291.4], [-30.2, 292.5], [-28.6, 292.8]])
    # Off the edge at the point.
    player.position = Vector3(12., 7., 346.)
    var vitals = player.vitals
    for i in 72 * 9:
        await physics_frame
        player.walk(Vector2.ZERO, 0., 1. / 72.)
    if player.position.distance_to(player.WASHED_UP) > 3. or not player.is_on_floor():
        fail("After falling into the sea the player is at %s" % player.position)
    else:
        print("OK washed up on the beach, health ", vitals.health)
    quit(1 if failed else 0)
