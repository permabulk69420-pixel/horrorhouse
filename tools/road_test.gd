extends SceneTree
## Traverse the real connecting road at the game's 72 Hz physics step.
var player
var world
var length_m := 0.
var failed := false

func _initialize():
    test.call_deferred()

func walk_to(x: float,z: float) -> void:
    if failed: return
    for tick in 1300:
        await physics_frame
        var d := Vector2(x-player.position.x,z-player.position.z)
        if d.length() < .105:
            return
        if absf(player.position.y+.6)>.26:
            break
        var at: Vector3 = player.position
        player.walk(Vector2(d.x,-d.y).normalized(),0.,1./72.)
        length_m += at.distance_to(player.position)
    failed = true
    push_error("Route blocked at %s towards (%s, %s)" % [player.position,x,z])

func test():
    world = load("res://house.tscn").instantiate()
    root.add_child(world)
    player = world.get_node("Walker")
    player.set_physics_process(false)
    var home: WeakRef = weakref(world.get_node("Estate"))
    var targets = [
        [0,40],[0,62],[0,80],[-21,80],[-48,80],[-72,80],[-86,84],[-101,94],
        [-113,103],[-125,110],[-144,117],[-165,117],[-184,114],[-205,115],
        [-218,122],[-233,135],[-253,159],[-272,178],[-290,191],[-305,196],
        [-332,199],[-356,199],[-378,199],[-400,199]]
    for p in targets: await walk_to(p[0],p[1])
    print("Outbound ",snappedf(length_m,.1)," m, resident ",world.loaded.keys())
    if home.get_ref() or not world.has_node("Station") or world.has_node("Approach"):
        push_error("Estate did not stream out at Rook Fuel")
        failed = true
    var stop = weakref(world.get_node("Station")) if world.has_node("Station") else null
    # Drive lane, shop entrance, between gondolas, back room, service bay.
    for p in [[-400,183],[-400,175],[-403.86,174],[-403.86,169.6],
            [-407.1,169.6],[-410.2,169.6],[-410.2,164.45],[-405,164.45],
            [-405,161.78],[-395,161.78],[-395,165],[-394.19,171.8],
            [-393.42,175],[-391,192],[-400,199]]:
        await walk_to(p[0],p[1])
    if not failed: print("OK Rook forecourt, shop, stockroom and garage")
    targets.reverse()
    for p in targets: await walk_to(p[0],p[1])
    await walk_to(0,28.6)
    if not world.has_node("Estate") or (stop and stop.get_ref()) or world.get_node("Visibility").batches.is_empty():
        push_error("Failed to restore estate visibility or release station")
        failed = true
    if not failed: print("OK return through gate, resident ",world.loaded.keys())
    quit(1 if failed else 0)
