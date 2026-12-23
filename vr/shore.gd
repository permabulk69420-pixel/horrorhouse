extends Node3D
## The sound of the sea round Morrow Head: surf in the cove, the swell at the foot of the
## cliffs, the cave, gulls by day, and the fog signal in thick weather.

const CLOSE := Vector3(-47., -13., 281.)
const CAVE := Vector3(9., -11., 322.)
const HORN := Vector3(31.5, 11., 303.)
const GULLS := [preload("audio/sea/gull_1.ogg"), preload("audio/sea/gull_2.ogg"), preload("audio/sea/gull_3.ogg"),
    preload("audio/sea/gull_4.ogg"), preload("audio/sea/gull_5.ogg")]

@onready var world: Node = get_parent()
@onready var player: CharacterBody3D = $"../Walker"
@onready var weather: Weather = $"../Weather"
var surf := AudioStreamPlayer3D.new()
var swell := AudioStreamPlayer.new()
var cave := AudioStreamPlayer3D.new()
var horn := AudioStreamPlayer3D.new()
var splash := AudioStreamPlayer.new()
var gulls: Array[AudioStreamPlayer3D] = []
var next_gull := 4.
var next_blast := 25.
var wet_feet := false

func _ready() -> void:
    for pair in [[surf, "surf", CLOSE, 9., 75.], [cave, "cave", CAVE, 5., 26.], [horn, "foghorn", HORN, 60., 520.]]:
        var voice: AudioStreamPlayer3D = pair[0]
        voice.stream = load("res://vr/audio/sea/%s.ogg" % pair[1])
        voice.stream.loop = voice != horn
        voice.position = pair[2]
        voice.unit_size = pair[3]
        voice.max_distance = pair[4]
        add_child(voice)
    # The horn loses its top on the way to you.
    horn.attenuation_filter_cutoff_hz = 1800.
    swell.stream = load("res://vr/audio/sea/swell.ogg")
    swell.stream.loop = true
    swell.volume_db = -80.
    add_child(swell)
    splash.stream = load("res://vr/audio/sea/splash.ogg")
    splash.volume_db = -5.
    add_child(splash)
    for i in 2:
        var gull := AudioStreamPlayer3D.new()
        gull.unit_size = 11.
        gull.max_distance = 90.
        add_child(gull)
        gulls.append(gull)

func _process(delta: float) -> void:
    if not world.audio:
        return
    var p := player.global_position
    var near: bool = world.loaded.has(&"headland")
    for voice in [surf, cave, swell]:
        if near != voice.playing:
            if near:
                voice.play(randf() * 30.)
            else:
                voice.stop()
    if near:
        # Louder towards the edge and below it, and in a storm. Quieter indoors.
        var out := smoothstep(170., 325., p.z)
        var low := smoothstep(3., -9., p.y)
        var level := clampf(out * .55 + low * .5, 0., 1.) * (1. + .8 * weather.storm) * (1. - .6 * weather.sheltered * (1. - low))
        swell.volume_db = lerpf(swell.volume_db, linear_to_db(maxf(level, .0005)) - 9., minf(1., delta * 2.))
        surf.volume_db = -5. + 4. * weather.storm
    _birds(delta, near, p)
    _signal(delta, p)
    var under := p.z > 196. and p.x > -110. and p.y < -13.9
    if under and not wet_feet:
        splash.play()
    wet_feet = under

func _birds(delta: float, near: bool, p: Vector3) -> void:
    next_gull -= delta
    if next_gull > 0.:
        return
    next_gull = randf_range(5., 17.)
    # They roost at night and keep down in a storm.
    if not near or p.z < 190. or Weather.light_at(weather.minutes) < .3 or weather.storm > .5:
        return
    var gull: AudioStreamPlayer3D = gulls[0] if not gulls[0].playing else gulls[1]
    var a := randf() * TAU
    gull.position = Vector3(p.x + cos(a) * randf_range(10., 30.), randf_range(9., 24.), clampf(p.z + sin(a) * 26., 260., 350.))
    gull.stream = GULLS.pick_random()
    gull.pitch_scale = randf_range(.9, 1.08)
    gull.volume_db = randf_range(-9., -2.)
    gull.play()

## Nobody is there to work it, but it sounds: every minute or two at night and in storms.
func _signal(delta: float, p: Vector3) -> void:
    next_blast -= delta
    if next_blast > 0.:
        return
    next_blast = randf_range(70., 130.)
    if p.z < 34. or p.x < -110.:
        return
    if weather.storm > .35 or Weather.light_at(weather.minutes) < .25:
        horn.play()
