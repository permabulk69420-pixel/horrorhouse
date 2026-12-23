extends SceneTree
## Stand at Rook Fuel and check that a zombie spawns, pathfinds, attacks and dies, and that more
## keep coming until the player leaves.
const Body := preload("res://vr/body.gd")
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
        if horde.zombies and horde.region and horde.region.navigation_mesh:
            break
    if not horde.zombies:
        finish("No zombie spawned at the station")
        return
    var polygons: int = horde.region.navigation_mesh.get_polygon_count() if horde.region.navigation_mesh else 0
    print("Navigation mesh polygons ", polygons)
    if polygons < 50:
        fail("Station navigation mesh did not bake")
    var zombie = horde.zombies[0]
    # The rest come later.
    horde.wait = 1e9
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
    if not zombie.body.asleep:
        fail("The body is simulated though nothing has touched it")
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
    # Shots meet the body where it is. The head hangs well forward of the feet.
    var body = zombie.body
    var space: PhysicsDirectSpaceState3D = zombie.get_world_3d().direct_space_state
    var forward: Vector3 = -zombie.global_basis.z
    for from in [forward * 4. + Vector3.UP * .5, forward.cross(Vector3.UP) * 4.]:
        var crown: Vector3 = body.at[Body.CROWN]
        var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(crown + from, crown - from * .2, 1 | 4 | 16))
        if hit.get("collider") != zombie.flesh or body.struck(hit.position, -from.normalized()).get("kind") != Body.HEAD:
            finish("A shot at the head does not hit the head")
            return
    print("OK shots at the head hit the head, from the front and the side")
    # A round in the chest knocks it back without standing it up straight.
    zombie.state = zombie.CHASE
    zombie.health = 100.
    zombie.anim.play("Shamble")
    var away: Vector3 = -forward
    var before: Vector3 = body.at[Body.NECK]
    zombie.shot([body.at[Body.SPINE].lerp(body.at[Body.NECK], .6)], away, 0)
    var back := 0.
    var tallest := 0.
    for tick in 72:
        await process_frame
        back = maxf(back, (body.at[Body.NECK] - before).dot(away))
        tallest = maxf(tallest, body.at[Body.CROWN].y - zombie.global_position.y)
    if back < .15 or tallest > 1.62 or zombie.health != 66.:
        fail("A chest shot moved it %.2f m back and stood it %.2f m tall" % [back, tallest])
    else:
        print("OK a chest shot knocks it back %.2f m and it stays hunched" % back)
    # A leg gives way.
    var hips: float = body.middle().y
    zombie.shot([body.at[Body.HIP_L].lerp(body.at[Body.KNEE_L], .6)], away, 0)
    var lowest := hips
    for tick in 50:
        await process_frame
        lowest = minf(lowest, body.middle().y)
    if hips - lowest < .1:
        fail("A leg shot dropped its hips only %.2f m" % (hips - lowest))
    else:
        print("OK a leg shot drops its hips %.2f m" % (hips - lowest))
    # The shotgun puts it on the ground and it gets up again.
    zombie.health = 100.
    zombie.shot([body.at[Body.SPINE].lerp(body.at[Body.NECK], .6)], away, 1)
    if zombie.state != zombie.DOWN:
        fail("A Jackal hit did not floor it")
    for tick in 72:
        await process_frame
    var floor_y: float = zombie.global_position.y
    if body.at[Body.NECK].y - floor_y > .5 or body.middle().y - floor_y > .45:
        fail("The floored zombie is not lying down")
    for tick in 72 * 6:
        await process_frame
        if zombie.state == zombie.CHASE or zombie.state == zombie.ATTACK:
            break
    if zombie.state != zombie.CHASE and zombie.state != zombie.ATTACK:
        fail("The zombie did not get up again")
    else:
        print("OK a Jackal hit floors it and it gets up")
    zombie.shot([body.at[Body.NECK]], away, 1)
    if not zombie.is_dead() or zombie.collision_layer != 0:
        finish("Two Jackal hits did not kill the zombie")
        return
    print("OK the second Jackal hit kills it")
    for tick in 72 * 4:
        await process_frame
    var under := 0
    for i in Body.COUNT:
        if body.at[i].y < floor_y - .06 or body.at[i].y > floor_y + .6:
            under += 1
    if not body.settled or under > 0:
        fail("The body did not come to rest on the ground: %d points off it" % under)
    else:
        print("OK the body comes to rest on the ground")
    for tick in 72 * 4:
        await physics_frame
    if horde.zombies.size() != 0:
        fail("The body did not go")
    # One more every 15 seconds.
    horde.wait = .1
    vitals.set_process(false)
    for tick in 72 * 47:
        await physics_frame
        vitals.health = 100.
    if horde.alive() != 4:
        finish("%d zombies after 47 seconds, not 4" % horde.alive())
        return
    print("OK another zombie every 15 seconds: 4 after 47 seconds")
    var second = horde.zombies[0]
    for cut in 3:
        second.slash(second.body.at[Body.SPINE], 40., Vector3.LEFT)
    if not second.is_dead():
        fail("Three machete cuts did not kill the zombie")
    else:
        print("OK machete cuts kill it")
    # Being knocked out sends them back to the edge and does not start the count again.
    vitals.set_process(true)
    horde.wait = 1e9
    var left: int = horde.alive()
    # One of them is on the ground at the time.
    horde.zombies.back().shot([horde.zombies.back().body.at[Body.SPINE]], Vector3.FORWARD, 1)
    vitals.fade = -1.
    vitals.hurt(500.)
    for tick in 72 * 2:
        await physics_frame
    var near := INF
    for other in horde.zombies:
        if not other.is_dead():
            near = minf(near, flat(other.global_position, head.global_position))
    for tick in 72 * 2:
        await physics_frame
    if horde.alive() != left or near < 9. or vitals.health != vitals.WAKE or vitals.is_down():
        fail("Going down left %d of %d zombies, the nearest %.1f m away, and health %s" % [horde.alive(), left, near, vitals.health])
    else:
        print("OK going down sends all %d back, the nearest %.0f m away, and restores health" % [left, near])
    for other in horde.zombies:
        if not other.is_dead() and other.body.at[Body.CROWN].y - other.global_position.y < 1.1:
            fail("One is still lying down after being sent back")
    # Out of range they are gone, and no more come.
    player.global_position = Vector3(-300., -.6, 194.)
    horde.wait = 0.
    for tick in 72 * 3:
        await physics_frame
    if horde.zombies.size():
        fail("Zombies are left after the player has gone")
    else:
        print("OK they are gone once the player leaves the station")
    finish("")

func finish(message: String) -> void:
    if message:
        fail(message)
    quit(1 if failed else 0)
