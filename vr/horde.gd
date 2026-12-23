extends Node3D
## Test spawner for Rook Fuel: while the player is at the servo another zombie comes every 15
## seconds, up to 20 at once. They are all gone once the player has left.
## A navigation mesh is baked from the station's colliders each time the area streams in.

const Zombie := preload("zombie.gd")
const CENTRE := Vector3(-400., -.6, 183.)
const ACTIVE := 70.
# Seconds between one zombie and the next, and before a body goes.
const EVERY := 15.
const REMAINS := 6.
const MOST := 20
# Inside the lot fence: the road ends, the yard, the west lot and behind the shop.
const SPAWNS := [Vector3(-418., -.5, 197.), Vector3(-383., -.5, 167.), Vector3(-382., -.5, 197.),
    Vector3(-419., -.5, 177.), Vector3(-406., -.5, 157.)]

@onready var world := get_parent()
@onready var player: CharacterBody3D = $"../Walker"
@onready var head: Node3D = $"../Walker/Origin/Head"
@onready var vitals: Node = $"../Walker/Origin/Head/Vitals"
var hands: Array[XRController3D] = []
var region: NavigationRegion3D
var station: Node
var zombies: Array[Zombie] = []
var wait := 2.

func _ready() -> void:
    # Match the default map to the baked cell size.
    var map := get_world_3d().navigation_map
    NavigationServer3D.map_set_cell_size(map, .2)
    NavigationServer3D.map_set_cell_height(map, .1)
    var xr := XRServer.find_interface("OpenXR")
    if xr and xr.is_initialized():
        hands = [$"../Walker/Origin/Left", $"../Walker/Origin/Right"]
    vitals.down.connect(_knocked_out)

## How many are still up, or could get up.
func alive() -> int:
    return zombies.filter(func(z: Zombie): return not z.is_dead()).size()

## The view is black: send them all back to the edge of the lot. There are as many as before.
func _knocked_out() -> void:
    var spots := SPAWNS.filter(func(p: Vector3): return head.global_position.distance_to(p) > 12.)
    var n := 0
    for zombie in zombies:
        if zombie.is_dead():
            continue
        # Loose groups, a metre or so apart.
        var around := Vector2.from_angle(n * 2.4) * .75 * sqrt(n / spots.size())
        var at: Vector3 = spots[n % spots.size()] + Vector3(around.x, 0., around.y)
        var near := NavigationServer3D.map_get_closest_point(get_world_3d().navigation_map, at)
        zombie.send(Vector3(near.x, at.y, near.z) if near.distance_to(at) < 4. else at)
        n += 1
    wait = maxf(wait, 10.)

func _bake(area: Node) -> void:
    station = area
    var mesh := NavigationMesh.new()
    mesh.agent_radius = .4
    mesh.agent_height = 1.7
    # Paths go round the 12 cm pump islands. The shop and garage floors are 3 cm up.
    mesh.agent_max_climb = .1
    mesh.cell_size = .2
    mesh.cell_height = .1
    mesh.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
    mesh.geometry_collision_mask = 1
    mesh.filter_baking_aabb = AABB(CENTRE + Vector3(-32., -2., -30.), Vector3(64., 6., 62.))
    var source := NavigationMeshSourceGeometryData3D.new()
    NavigationServer3D.parse_source_geometry_data(mesh, source, area)
    NavigationServer3D.bake_from_source_geometry_data_async(mesh, source, func():
        if is_instance_valid(region):
            region.navigation_mesh = mesh)
    if not region:
        region = NavigationRegion3D.new()
        add_child(region)
    region.navigation_mesh = null

func _process(delta: float) -> void:
    var area: Node = world.loaded.get(&"station")
    if area != station:
        if area:
            _bake(area)
        else:
            station = null
            _clear()
    var near := area != null and player.global_position.distance_to(CENTRE) < ACTIVE
    if not near:
        _clear()
        return
    for zombie: Zombie in zombies.duplicate():
        # Its timer starts again when it dies.
        if zombie.is_dead() and zombie.timer > REMAINS:
            zombies.erase(zombie)
            zombie.queue_free()
    var count := alive()
    Zombie.crowd = maxi(count, 1)
    wait -= delta
    if wait <= 0. and count < MOST:
        _spawn()
        wait = EVERY

func _spawn() -> void:
    var from := head.global_position
    # Nobody in the way.
    var free := SPAWNS.filter(func(p: Vector3): return zombies.all(func(z: Zombie): return z.global_position.distance_to(p) > 1.2))
    var choices := free.filter(func(p: Vector3): return from.distance_to(p) > 12. and from.distance_to(p) < 32.)
    if choices.is_empty():
        choices = free.filter(func(p: Vector3): return from.distance_to(p) > 12.)
    if choices.is_empty():
        choices = SPAWNS
    var zombie := Zombie.new()
    add_child(zombie)
    zombies.append(zombie)
    zombie.global_position = choices.pick_random()
    zombie.look_at(Vector3(from.x, zombie.global_position.y, from.z))
    zombie.chase(head, hands, vitals)

func _clear() -> void:
    for zombie in zombies:
        zombie.queue_free()
    zombies.clear()
    wait = 2.
