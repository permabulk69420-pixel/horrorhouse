extends Node3D
## The player's footsteps. tools/footing.py maps what the estate is floored with: boards,
## tile and stone, rugs and barn straw, plus the gravel paths across the grass. Beyond
## the estate, the road out and Rook Fuel are hard ground.

const FOOTING := preload("res://art/footing.png")
const SPAN := 108.
const OFFSET := Vector2(62.4, 66.6)
enum { WOOD, HARD, RUG, GRASS, GRAVEL }
const SOUNDS := [
    [preload("audio/steps/wood_1.ogg"), preload("audio/steps/wood_2.ogg"), preload("audio/steps/wood_3.ogg")],
    [preload("audio/steps/hard_1.ogg"), preload("audio/steps/hard_2.ogg"), preload("audio/steps/hard_3.ogg"),
        preload("audio/steps/hard_4.ogg"), preload("audio/steps/hard_5.ogg"), preload("audio/steps/hard_6.ogg"),
        preload("audio/steps/hard_7.ogg")],
    [preload("audio/steps/rug_1.ogg"), preload("audio/steps/rug_2.ogg"), preload("audio/steps/rug_3.ogg")],
    [preload("audio/steps/grass_1.ogg"), preload("audio/steps/grass_2.ogg"), preload("audio/steps/grass_3.ogg"),
        preload("audio/steps/grass_4.ogg"), preload("audio/steps/grass_5.ogg"), preload("audio/steps/grass_6.ogg"),
        preload("audio/steps/grass_7.ogg")],
    [preload("audio/steps/gravel_1.ogg"), preload("audio/steps/gravel_2.ogg"), preload("audio/steps/gravel_3.ogg"),
        preload("audio/steps/gravel_4.ogg"), preload("audio/steps/gravel_5.ogg"), preload("audio/steps/gravel_6.ogg"),
        preload("audio/steps/gravel_7.ogg"), preload("audio/steps/gravel_8.ogg"), preload("audio/steps/gravel_9.ogg"),
        preload("audio/steps/gravel_10.ogg"), preload("audio/steps/gravel_11.ogg")],
]
const LEVEL_DB := [-11., -12., -12., -13., -12.]

@onready var walker: CharacterBody3D = get_parent()
var map: Image
var travelled := 0.
var last := Vector3.INF
var left := false
var previous: AudioStream
var voice := AudioStreamPlayer3D.new()

func _ready() -> void:
    map = FOOTING.get_image()
    if map.is_compressed():
        map.decompress()
    voice.unit_size = 3.
    voice.max_distance = 14.
    voice.max_polyphony = 2
    add_child(voice)

## What the given point stands on.
func surface(at: Vector3) -> int:
    var uv := (Vector2(at.x, at.z) + OFFSET) / SPAN
    if uv.x < 0. or uv.y < 0. or uv.x >= 1. or uv.y >= 1.:
        return HARD
    var texel := map.get_pixel(int(uv.x * map.get_width()), int(uv.y * map.get_height()))
    match roundi((texel.g if at.y > 2. else texel.r) * 255.):
        64:
            return WOOD
        128:
            return HARD
        192:
            return RUG
        255:
            return GRASS
    # Stairs and landings between the mapped floors are boards.
    if at.y > -.35:
        return WOOD
    return GRAVEL if texel.b > .45 else GRASS

func _physics_process(delta: float) -> void:
    var here := walker.global_position
    var moved := Vector2(here.x - last.x, here.z - last.z).length() if last != Vector3.INF else 0.
    last = here
    if not walker.is_on_floor() or moved > 1. or delta <= 0.:
        return
    var speed := moved / delta
    # About two steps a second walking and three when running.
    var stride := clampf(.55 + speed * .24, .7, 1.9)
    if speed < .25:
        # Standing still: the first step comes soon after setting off again.
        travelled = minf(travelled, stride * .55)
        return
    travelled += moved
    if travelled < stride:
        return
    travelled -= stride
    _step(here, speed)

func _step(at: Vector3, speed: float) -> void:
    var kind := surface(at)
    var choices: Array = SOUNDS[kind]
    var stream: AudioStream = choices.pick_random()
    if stream == previous and choices.size() > 1:
        stream = choices[(choices.find(stream) + 1) % choices.size()]
    previous = stream
    left = not left
    voice.position = Vector3(-.1 if left else .1, .05, 0.)
    voice.stream = stream
    voice.pitch_scale = randf_range(.93, 1.07)
    voice.volume_db = LEVEL_DB[kind] + lerpf(-6., 3., clampf((speed - .3) / 5.5, 0., 1.))
    voice.play()
