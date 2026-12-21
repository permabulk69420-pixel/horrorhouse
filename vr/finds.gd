extends Node3D
## Puts things to find on free places in the house wardrobes and around Rook Fuel, shuffled
## every game. tools/spots.py works the places out from the scenery.

const Loot := preload("loot.gd")
# How many of each kind, and where they may turn up. The better haul is at the servo.
const HOUSE := {Loot.ROUNDS: 2, Loot.SHELLS: 1, Loot.BANDAGE: 1, Loot.TIN: 2}
const SERVO := {Loot.ROUNDS: 4, Loot.SHELLS: 4, Loot.BANDAGE: 3, Loot.TIN: 7}
const LIKELY := {
    Loot.ROUNDS: ["counter", "garage", "stockroom"],
    Loot.SHELLS: ["counter", "garage", "stockroom"],
    Loot.BANDAGE: ["shop", "counter"],
    Loot.TIN: ["shop", "stockroom"],
}

@onready var rig: Node3D = $"../Walker/Origin/Hands"
var rng := RandomNumberGenerator.new()
var items: Array[Loot] = []

func _ready() -> void:
    rng.randomize()
    scatter("res://vr/finds_estate.json", HOUSE)
    scatter("res://vr/finds_station.json", SERVO)

func scatter(path: String, counts: Dictionary) -> void:
    var free: Array = JSON.parse_string(FileAccess.get_file_as_string(path))
    var rooms := {}
    for spot in free:
        rooms.get_or_add(spot.place, []).append(spot)
    for kind: int in counts:
        for n in counts[kind]:
            # A room first and then a place in it, so a big room does not get everything.
            var names := rooms.keys().filter(func(room: String) -> bool:
                return not rooms[room].is_empty() and (counts == HOUSE or room in LIKELY[kind]))
            if names.is_empty():
                return
            var places: Array = rooms[names[rng.randi() % names.size()]]
            var spot: Dictionary = places.pop_at(rng.randi() % places.size())
            _put(kind, spot)

func _put(kind: int, spot: Dictionary) -> void:
    var item := Loot.new(kind, rng.randi() % 3)
    # The label is on the model's +X side. Face it out of the shelf, a little askew.
    var turn := float(spot.yaw) - PI / 2. + rng.randf_range(-.4, .4)
    item.transform = Transform3D(Basis(Vector3.UP, turn), Vector3(spot.at[0], spot.at[1] + Loot.STANDS[kind], spot.at[2]))
    add_child(item)
    items.append(item)
    rig.pickups.append(item)

## Used up or put away for good.
func use_up(item: Loot) -> void:
    items.erase(item)
    rig.pickups.erase(item)
    item.queue_free()
