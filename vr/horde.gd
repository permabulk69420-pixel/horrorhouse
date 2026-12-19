extends Node3D
## Test spawner for Rook Fuel: one zombie at a time while the player is at the servo.
## A navigation mesh is baked from the station's colliders each time the area streams in.

const Zombie := preload("zombie.gd")
const CENTRE := Vector3(-400., -.6, 183.)
const ACTIVE := 70.
const RESPAWN := 6.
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
var zombie: Zombie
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

## The view is black: clear the attacker and give the player a head start.
func _knocked_out() -> void:
    _clear()
    wait = 10.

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
    if zombie and zombie.is_dead():
        wait -= delta
        if wait <= 0.:
            _clear()
        return
    if not zombie:
        wait -= delta
        if wait <= 0.:
            _spawn()

func _spawn() -> void:
    var from := head.global_position
    var choices := SPAWNS.filter(func(p: Vector3): return from.distance_to(p) > 12. and from.distance_to(p) < 32.)
    if choices.is_empty():
        choices = SPAWNS.filter(func(p: Vector3): return from.distance_to(p) > 12.)
    zombie = Zombie.new()
    zombie.name = "Zombie"
    add_child(zombie)
    zombie.global_position = choices.pick_random()
    zombie.look_at(Vector3(from.x, zombie.global_position.y, from.z))
    zombie.chase(head, hands, vitals)
    wait = RESPAWN

func _clear() -> void:
    if zombie:
        zombie.queue_free()
        zombie = null
