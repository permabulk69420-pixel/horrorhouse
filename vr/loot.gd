extends "carry.gd"
## Something to find: a box of pistol rounds or shotgun shells, a bandage or a tin of food.
## It stays exactly where vr/finds.gd put it until a hand takes it.

enum {ROUNDS, SHELLS, BANDAGE, TIN}
const TITLES := ["Pistol rounds", "Shotgun shells", "Bandage", "Tinned food"]
# The grip for each kind in rig.gd's NAMES.
const GRIPS := [4, 5, 6, 7]
const MODELS := [
    [preload("props/finds/rounds.glb")],
    [preload("props/finds/shells.glb")],
    [preload("props/finds/bandage.glb")],
    [preload("props/finds/beans.glb"), preload("props/finds/peaches.glb"), preload("props/finds/broth.glb")],
]
# From the middle of each model to its underside.
const STANDS := [.031, .033, .036, .045]
# Rounds in a box, by kind.
const BOX := [10, 5]
# Too small to make out past this.
const SEEN := 24.

static var paint: ShaderMaterial

var kind := TIN
var look := 0
# Rounds left in a box.
var amount := 0

## One material for every find, the reload parts and the belt.
static func surface() -> ShaderMaterial:
    if not paint:
        paint = Hand.surface(preload("props/finds/color.jpg"), preload("props/finds/normal.png"), preload("props/finds/mr.png"), false)
        paint.set_shader_parameter("pickup", true)
    return paint

func _init(what := TIN, variant := 0) -> void:
    kind = what
    look = variant

func _ready() -> void:
    super()
    pose = GRIPS[kind]
    title = TITLES[kind]
    amount = BOX[kind] if is_ammo() else 0
    mass = .4
    freeze_mode = RigidBody3D.FREEZE_MODE_STATIC
    freeze = true
    _dress(MODELS[kind][look % MODELS[kind].size()].instantiate(), surface())
    display.visibility_range_end = SEEN

func is_ammo() -> bool:
    return kind == ROUNDS or kind == SHELLS
