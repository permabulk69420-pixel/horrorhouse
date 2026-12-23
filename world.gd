extends Node3D
## Each area has its own meshes, colliders, lamp sprites and baked lightmap.
## Keep only filenames here so a PackedScene cannot pin the estate in memory.
const PATH := "res://art/%s.scn"
var loaded := {}
var pending := {}
var parked := {}
var audio := DisplayServer.get_name() != "headless" and not "--script" in OS.get_cmdline_args()
@onready var player: CharacterBody3D = $Walker
@onready var culler = $Visibility

func _ready() -> void:
    if audio: $Wind.play()
    # The initial floor and exit are ready before the first physics tick.
    for area in [&"estate", &"approach"]:
        _attach(area, load(PATH % area))

func _attach(area: StringName, source: PackedScene) -> void:
    var section := source.instantiate() as Node3D
    add_child(section)
    loaded[area] = section
    if area == &"estate":
        culler.bind_estate(section)
    elif area == &"station" and audio:
        for p in [Vector3(-383.17,4.05,191.47), Vector3(-413.68,1.12,166.814)]:
            var hum := AudioStreamPlayer3D.new()
            hum.stream = load("res://art/ballast.ogg")
            hum.position = p
            hum.volume_db = -17.
            hum.unit_size = 3.2
            hum.max_distance = 15.
            section.add_child(hum)
            hum.play()

func _detach(area: StringName) -> void:
    if area == &"estate":
        culler.bind_estate(null)
    var section: Node3D = loaded[area]
    loaded.erase(area)
    section.queue_free()

func _area(area: StringName, wanted: bool, urgent: bool) -> void:
    var path := PATH % area
    if loaded.has(area):
        if not wanted:
            _detach(area)
        return
    if pending.has(area):
        var state := ResourceLoader.load_threaded_get_status(path)
        if state == ResourceLoader.THREAD_LOAD_IN_PROGRESS and not urgent:
            return
        # Even a cancelled trip must collect the thread's reference.
        var result := ResourceLoader.load_threaded_get(path) as PackedScene
        pending.erase(area)
        if result and wanted:
            _attach(area, result)
            return
    if wanted:
        # A teleport, respawn or late loader must never leave a floor gap.
        if urgent or ResourceLoader.load_threaded_request(path, "PackedScene") != OK:
            _attach(area, load(path))
        else:
            pending[area] = true

func _process(_delta: float) -> void:
    var p := player.global_position
    # The route only folds in Z. Gate, junction and station streaming thresholds
    # include a buffer beyond the 95 m camera range and 20 m of hysteresis.
    var west := -p.x
    # Past the crossroads the lane runs south to Morrow Head, out of sight of all the rest.
    var south := p.z if west < 72. + maxf(0., p.z - 180.) else 0.
    _area(&"estate", west < (191. if loaded.has(&"estate") else 171.) and south < (166. if loaded.has(&"estate") else 148.),
        west < 62. and south < 62.)
    _area(&"approach", west < (205. if loaded.has(&"approach") else 185.) and south < (318. if loaded.has(&"approach") else 300.),
        west < 88. and south < 206.)
    var exit := p.z > (17. if loaded.has(&"cutting") else 32.) or west > 53.
    _area(&"cutting", exit and south < (196. if loaded.has(&"cutting") else 180.), west > 57. and south < 100.)
    _area(&"station", west > (218. if loaded.has(&"station") else 238.) and south < 100., west > 340. and south < 100.)
    _area(&"headland", south > (84. if loaded.has(&"headland") else 98.), south > 190.)
    # Park unattended props before their support surface leaves the world.
    for item: RigidBody3D in get_tree().get_nodes_in_group(&"loose"):
        var far := p.distance_squared_to(item.global_position) > 80.*80.
        if far and not item.freeze:
            item.freeze = true
            parked[item] = true
        elif not far and parked.erase(item):
            item.freeze = false
    var away := smoothstep(29.,65.,p.z)
    $Timbers.volume_db = lerpf(-10.,-64.,away)
    # The wind rises in a storm, even close to the house.
    $Wind.volume_db = lerpf(-64.,-16.,maxf(away, .8*%Weather.storm))
