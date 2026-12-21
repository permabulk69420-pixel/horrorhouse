extends RefCounted
## What the player carries. Things go in by letting go of them at the chest and come back out
## through the watch. Each kind takes a number of slots. A bigger bag will add room later.

var room := 6
var items: Array[Node3D] = []

func used() -> int:
    var total := 0
    for item in items:
        total += item.slots
    return total

func fits(item: Node3D) -> bool:
    return used() + item.slots <= room

func add(item: Node3D) -> void:
    items.append(item)

func remove(item: Node3D) -> void:
    items.erase(item)
