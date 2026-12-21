extends RefCounted
## Loose ammunition in the pouch on the belt, by gun: pistol rounds, then shotgun shells.

# What the pouch holds, and what is in it at the start.
const MOST := [50, 20]
const START := [10, 3]
var rounds: Array[int] = [START[0], START[1]]

## Put rounds in. Returns how many fitted.
func add(kind: int, count: int) -> int:
    var taken := mini(count, MOST[kind] - rounds[kind])
    rounds[kind] += taken
    return taken

func take(kind: int, count: int) -> void:
    rounds[kind] -= count
