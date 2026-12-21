extends SceneTree
## Stand at Rook Fuel and check the test zombie spawns, pathfinds, attacks, dies and respawns.
var failed := false

func _initialize():
    test.call_deferred()

func fail(message: String) -> void:
    failed = true
    push_error(message)

func flat(a: Vector3, b: Vector3) -> float:
    return Vector2(a.x - b.x, a.z - b.z).length()

func test():
    var world = load("res://house.tscn").instantiate()
    root.add_child(world)
    var player: CharacterBody3D = world.get_node("Walker")
    player.set_physics_process(false)
    player.global_position = Vector3(-400., -.6, 199.)
    var head: Node3D = world.get_node("Walker/Origin/Head")
    var horde = world.get_node("Horde")
    for tick in 72 * 6:
        await physics_frame
        if horde.zombie and horde.region and horde.region.navigation_mesh:
            break
    if not horde.zombie:
        finish("No zombie spawned at the station")
        return
    var polygons: int = horde.region.navigation_mesh.get_polygon_count() if horde.region.navigation_mesh else 0
    print("Navigation mesh polygons ", polygons)
    if polygons < 50:
        fail("Station navigation mesh did not bake")
    var zombie = horde.zombie
    var start := flat(zombie.global_position, head.global_position)
    var attacked := false
    for tick in 72 * 120:
        await physics_frame
        if tick % (72 * 10) == 0:
            print("  t=", tick / 72, " zombie ", zombie.global_position.snappedf(.1), " next ", zombie.agent.get_next_path_position().snappedf(.1))
        if zombie.state == zombie.ATTACK:
            attacked = true
            break
    var reached := flat(zombie.global_position, head.global_position)
    print("Zombie closed from ", snappedf(start, .1), " m to ", snappedf(reached, .1), " m")
    if not attacked:
        finish("Zombie never reached the player")
        return
    print("OK spawn, chase and attack")
    var vitals = world.get_node("Walker/Origin/Head/Vitals")
    for tick in 72 * 2:
        await physics_frame
        if zombie.struck:
            break
    await physics_frame
    if vitals.health >= vitals.MAX:
        fail("The scratch did not hurt the player")
    else:
        print("OK scratch takes the player to ", vitals.health)
    # The arcade shot ray must see the zombie's capsule.
    var space: PhysicsDirectSpaceState3D = zombie.get_world_3d().direct_space_state
    var chest: Vector3 = zombie.global_position + Vector3.UP * 1.1
    var from: Vector3 = chest + (head.global_position - zombie.global_position).normalized() * 3. + Vector3.UP * .1
    var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(from, chest + (chest - from).normalized(), 1 | 4 | 16))
    if hit.get("collider") != zombie:
        fail("Shot ray does not reach the zombie")
    zombie.shot(chest, (chest - from).normalized(), 1)
    zombie.shot(chest, (chest - from).normalized(), 1)
    if not zombie.is_dead() or zombie.collision_layer != 0:
        finish("Two Jackal hits did not kill the zombie")
        return
    print("OK two Jackal hits kill it")
    for tick in 72 * 9:
        await physics_frame
        if horde.zombie and horde.zombie != zombie:
            break
    if not horde.zombie or horde.zombie == zombie:
        finish("No replacement zombie")
        return
    print("OK one zombie at a time, replaced after death")
    var second = horde.zombie
    for cut in 3:
        second.slash(second.global_position + Vector3.UP, 40.)
    if not second.is_dead():
        fail("Three machete cuts did not kill the zombie")
    else:
        print("OK machete cuts kill it")
    for tick in 72 * 9:
        await physics_frame
        if horde.zombie and horde.zombie != second:
            break
    vitals.hurt(500.)
    for tick in 72 * 3:
        await physics_frame
    if horde.zombie or vitals.health != vitals.WAKE or vitals.is_down():
        fail("Going down did not clear the zombie and restore health")
    else:
        print("OK going down clears the attacker and restores health")
    finish("")

func finish(message: String) -> void:
    if message:
        fail(message)
    quit(1 if failed else 0)
