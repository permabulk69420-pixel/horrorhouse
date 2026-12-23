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
# The middle of the lane every 4 m from z = 128. See tools/coast.py.
const LANE := [0.0, 0.02, 0.21, 0.54, 0.98, 1.5, 2.62, 4.54, 6.69, 8.53, 9.5, 9.83, 10.11, 10.32, 10.45, 10.5, 9.88, 8.33, 6.33, 4.34, 2.66, 0.71, -1.14, -2.33, -2.49, -2.38, -2.21, -2.0, -1.69, -1.24, -0.66, 0.0]
const LEVEL_DB := [-11., -12., -12., -13., -12.]

@onready var walker: CharacterBody3D = get_parent()
var map: Image
var ways: Image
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
    if at.z > 128. and at.x > -110.:
        return _coast(at)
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

## The lane to Morrow Head, the station and the shore.
func _coast(at: Vector3) -> int:
    if at.y < -10.9 or at.x < -28.8 and at.y < 4.1:
        var stairs := at.y > -11.75 and at.x < -28.8 and at.z > 264. and at.z < 295.
        var jetty := at.x < -43. and at.z > 270.5 and at.z < 277.5 and at.y > -11.95
        var shed := absf(at.x + 36.5) < 4.2 and absf(at.z - 287.) < 3.1
        return WOOD if stairs or jetty or shed else GRAVEL
    # Cottage: boards in the sitting room and bedroom, flags in the rest.
    var home := Vector2(at.x + 12.5, at.z - 275.)
    if absf(home.x) < 6.4 and absf(home.y) < 3.7:
        return WOOD if home.x < -1.67 else HARD
    if absf(at.x - 31.5) < 4.9 and absf(at.z - 297.) < 3.4 or absf(at.x - 19.) < 1.6 and absf(at.z - 303.5) < 1.6:
        return HARD
    if at.z < 243.:
        var k := clampf((at.z - 128.) / 4., 0., LANE.size() - 1.01)
        if absf(at.x - lerpf(LANE[int(k)], LANE[int(k) + 1], k - floorf(k))) < 3.3:
            return HARD
    if at.z < 196.:
        return GRASS
    if not ways:
        ways = preload("res://art/ways.png").get_image()
        if ways.is_compressed():
            ways.decompress()
    var x := clampi(int((at.x + 92.) / 184. * ways.get_width()), 0, ways.get_width() - 1)
    var z := clampi(int((at.z - 196.) / 160. * ways.get_height()), 0, ways.get_height() - 1)
    return GRAVEL if ways.get_pixel(x, z).r > .4 else GRASS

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
