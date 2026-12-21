extends RefCounted
## What the player carries. Things go in by letting go of them at the chest and come back out
## through the watch. Each kind takes a number of slots. A bigger bag will add room later.

# Slots and the name shown on the watch, by the item's node name.
const SLOTS := {"Kite": 1, "Jackal": 2}
const NAMES := {"Kite": "Kite pistol", "Jackal": "Jackal shotgun"}

var room := 6
var items: Array[Node3D] = []

static func size_of(item: Node3D) -> int:
    return SLOTS.get(String(item.name), 1)

static func title(item: Node3D) -> String:
    return NAMES.get(String(item.name), String(item.name))

func used() -> int:
    var total := 0
    for item in items:
        total += size_of(item)
    return total

func fits(item: Node3D) -> bool:
    return used() + size_of(item) <= room

func add(item: Node3D) -> void:
    items.append(item)

func remove(item: Node3D) -> void:
    items.erase(item)
