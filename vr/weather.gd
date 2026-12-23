class_name Weather
extends Node3D
## The time of day and the weather. Days are always overcast. Now and then a storm rolls
## in: rain, wind, and often thunder and lightning. Everything that draws reads the global
## shader values set here (daylight.gdshaderinc). The watch shows the time and weather.

## Real seconds for one hour of game time. A whole day takes 48 minutes.
const HOUR_SECONDS := 120.
## The game starts in the afternoon.
const START := 16. * 60.
## Minutes past midnight. Light comes up between dawn and morning and goes between dusk
## and night.
const DAWN := 5.5 * 60.
const MORNING := 7. * 60.
const DUSK := 18. * 60.
const NIGHT := 19.5 * 60.
## The first storm comes soon after the start, then at random.
const FIRST_STORM := START + 35.
## Real seconds for a storm to build up or clear.
const BUILD := 70.
## Drops in the rain box around the player.
const DROPS := 4000
## How much brighter everything looks indoors by day, once the eyes have adjusted.
const INDOOR_EXPOSURE := 1.6

const NIGHT_MIST := Vector3(.015, .028, .051)
const DAY_MIST := Vector3(.36, .38, .40)
const STORM_MIST := Vector3(.16, .17, .19)
const RAIN := preload("res://vr/audio/weather/rain.ogg")
const ROOF := preload("res://vr/audio/weather/rain_roof.ogg")
const THUNDER := [
    preload("res://vr/audio/weather/thunder_near.ogg"),
    preload("res://vr/audio/weather/thunder_mid.ogg"),
    preload("res://vr/audio/weather/thunder_far.ogg"),
]
const AREAS := ["room", "approach", "cutting", "station", "headland", "east", "suncrest"]

enum { OVERCAST, RAINING, THUNDER_STORM }

var minutes := START
## How much storm there is now, 0 to 1. Rain starts at about .15.
var storm := 0.
var storm_due := FIRST_STORM
var storm_until := FIRST_STORM + 150.
var thundery := true
var wind := Vector2.ZERO
var wet := 0.
## Under a roof, 0 to 1, eased so the rain sound turns over smoothly.
var sheltered := 0.
var exposure := 1.
var rng := RandomNumberGenerator.new()
var audio := DisplayServer.get_name() != "headless" and not "--script" in OS.get_cmdline_args()

var sky: ShaderMaterial
var rain_mesh := MeshInstance3D.new()
var rain_paint := ShaderMaterial.new()
var fall := 0.
var drift := Vector2.ZERO
var cloud_drift := Vector2.ZERO
var rain_out := AudioStreamPlayer.new()
var rain_in := AudioStreamPlayer.new()
var thunder: Array[AudioStreamPlayer] = []
var roofs: Array[Image] = []
var rects: Array[Vector4] = []
# Height codes in the shelter maps: steps to the metre and how far below zero they start.
var codes: Array[Vector2] = []

# Lightning: when the next one strikes, and the pulses of the current one.
var next_strike := 8.
var pulses: Array[Vector2] = []
var strike_time := 0.
var strike_power := 0.
# Direction (radians) and which of the four bolt shapes. Distant strikes show no bolt.
var bolt_heading := 0.
var bolt_shape := 0
var bolt_shown := false
var rumbles: Array[Vector3] = []


func _ready() -> void:
    rng.seed = 1897
    var environment: Environment = (get_node("../Night") as WorldEnvironment).environment
    sky = environment.sky.sky_material as ShaderMaterial
    sky.set_shader_parameter(&"bolts", preload("res://vr/weather/bolts.png"))
    _build_rain()
    for area in AREAS:
        var rect := Vector4.ZERO
        var image: Image = null
        var code := Vector2(8., 4.)
        var info := load("res://vr/%s_shelter.json" % area) as JSON
        var map := load("res://vr/%s_shelter.png" % area) as Texture2D
        if info and map:
            var data: Dictionary = info.data
            rect = Vector4(data.x, data.z, data.width * data.step, data.depth * data.step)
            code = Vector2(data.get("scale", 8.), data.get("base", 4.))
            image = map.get_image()
            rain_paint.set_shader_parameter("shelter_" + area, map)
            rain_paint.set_shader_parameter("rect_" + area, rect)
        rects.append(rect)
        codes.append(code)
        roofs.append(image)
    for player in [rain_out, rain_in]:
        player.volume_db = -80.
        add_child(player)
    rain_out.stream = RAIN
    rain_in.stream = ROOF
    for i in 3:
        var player := AudioStreamPlayer.new()
        add_child(player)
        thunder.append(player)
    _apply(0.)


func _build_rain() -> void:
    var arrays := []
    arrays.resize(Mesh.ARRAY_MAX)
    var seeds := PackedVector3Array()
    var corners := PackedVector2Array()
    var colours := PackedColorArray()
    var indices := PackedInt32Array()
    var random := RandomNumberGenerator.new()
    random.seed = 1911
    for i in DROPS:
        var seed := Vector3(random.randf(), random.randf(), random.randf())
        var colour := Color(random.randf(), random.randf(), 0., 1.)
        for corner in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]:
            seeds.append(seed)
            corners.append(corner)
            colours.append(colour)
        var base := i * 4
        indices.append_array([base, base + 1, base + 2, base, base + 2, base + 3])
    arrays[Mesh.ARRAY_VERTEX] = seeds
    arrays[Mesh.ARRAY_TEX_UV] = corners
    arrays[Mesh.ARRAY_COLOR] = colours
    arrays[Mesh.ARRAY_INDEX] = indices
    var mesh := ArrayMesh.new()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
    # The vertex shader places every drop around the eye. Never cull the box.
    mesh.custom_aabb = AABB(Vector3(-1e5, -1e5, -1e5), Vector3(2e5, 2e5, 2e5))
    rain_paint.shader = preload("res://vr/rain.gdshader")
    rain_mesh.mesh = mesh
    rain_mesh.material_override = rain_paint
    rain_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    rain_mesh.name = "Rain"
    add_child(rain_mesh)


## 0 at night, 1 in the day, at a given time.
static func light_at(time: float) -> float:
    var t := fposmod(time, 24. * 60.)
    return smoothstep(DAWN, MORNING, t) * (1. - smoothstep(DUSK, NIGHT, t))


## What the watch shows.
func kind() -> int:
    if storm > .55 and thundery:
        return THUNDER_STORM
    if storm > .15:
        return RAINING
    return OVERCAST


func rain_amount() -> float:
    return smoothstep(.12, .7, storm)


## The height of the first roof above a point, or -INF under open sky.
func roof_over(point: Vector3) -> float:
    for i in rects.size():
        var rect := rects[i]
        var image := roofs[i]
        if not image or rect.z <= 0.:
            continue
        var u := (point.x - rect.x) / rect.z
        var v := (point.z - rect.y) / rect.w
        if u < 0. or v < 0. or u >= 1. or v >= 1.:
            continue
        var code := image.get_pixel(int(u * image.get_width()), int(v * image.get_height())).r * 255.
        if code >= .5:
            return code / codes[i].x - codes[i].y
    return -INF


func _process(delta: float) -> void:
    minutes += delta * 60. / HOUR_SECONDS
    _schedule()
    var target := 1. if minutes >= storm_due and minutes < storm_until else 0.
    storm = move_toward(storm, target, delta / BUILD)
    var camera := get_viewport().get_camera_3d()
    var eye := camera.global_position if camera else Vector3.ZERO
    sheltered = move_toward(sheltered, 1. if roof_over(eye) > eye.y else 0., delta * 1.5)
    # Eyes take a couple of seconds to adjust after coming in from outside.
    var adjusted := lerpf(1., INDOOR_EXPOSURE, sheltered * light_at(minutes))
    exposure = move_toward(exposure, adjusted, delta * .35)
    _lightning(delta)
    _apply(delta)
    _sound(delta)


## Plan the next storm once the last one has passed.
func _schedule() -> void:
    if minutes < storm_until:
        return
    storm_due = storm_until + rng.randf_range(4., 14.) * 60.
    storm_until = storm_due + rng.randf_range(1.5, 4.) * 60.
    thundery = rng.randf() < .65
    var heading := rng.randf() * TAU
    wind = Vector2(cos(heading), sin(heading)) * rng.randf_range(1.2, 3.)


func _lightning(delta: float) -> void:
    strike_time += delta
    if thundery and storm > .55:
        next_strike -= delta
        if next_strike <= 0.:
            _strike()
            next_strike = rng.randf_range(6., 26.) / lerpf(.6, 1., storm)
    # Thunder follows at the speed of sound.
    for i in range(rumbles.size() - 1, -1, -1):
        var rumble := rumbles[i]
        rumble.x -= delta
        rumbles[i] = rumble
        if rumble.x <= 0.:
            rumbles.remove_at(i)
            if audio:
                _thunder(rumble.y, rumble.z)


func _strike() -> void:
    var distance := lerpf(.4, 6., pow(rng.randf(), 1.4))
    strike_power = clampf(1.5 / (.5 + distance), .15, 1.)
    strike_time = 0.
    pulses.clear()
    var t := 0.
    for i in rng.randi_range(2, 4):
        pulses.append(Vector2(t, rng.randf_range(.5, 1.)))
        t += rng.randf_range(.05, .14)
    bolt_heading = rng.randf() * TAU
    bolt_shape = rng.randi_range(0, 3)
    bolt_shown = distance < 4.
    rumbles.append(Vector3(distance * 2.9, distance, rng.randf()))


func _flash() -> float:
    var amount := 0.
    for pulse in pulses:
        var since := strike_time - pulse.x
        if since >= 0.:
            amount += pulse.y * exp(-since / .06)
    return minf(amount, 1.2) * strike_power


func _thunder(distance: float, pick: float) -> void:
    var player: AudioStreamPlayer = null
    for candidate in thunder:
        if not candidate.playing:
            player = candidate
            break
    if not player:
        return
    var index := 0 if distance < 1.3 else (1 if distance < 3.2 else 2)
    player.stream = THUNDER[index]
    player.pitch_scale = lerpf(.92, 1.08, pick)
    player.volume_db = lerpf(-3., -15., distance / 6.) - 4. * sheltered
    player.play()


func _apply(delta: float) -> void:
    var day := light_at(minutes)
    var gloom := storm
    var pulse := _flash()
    var flash := pulse * lerpf(1., .45, day)
    RenderingServer.global_shader_parameter_set(&"daylight", day)
    RenderingServer.global_shader_parameter_set(&"gloom", gloom)
    RenderingServer.global_shader_parameter_set(&"flash", flash)
    var lit := DAY_MIST.lerp(STORM_MIST, gloom)
    RenderingServer.global_shader_parameter_set(&"mist", (NIGHT_MIST * (1. - .25 * gloom)).lerp(lit, day))
    var rain := rain_amount()
    wet = clampf(wet + delta * (rain * .03 - (1. - rain) * lerpf(.002, .006, day)), 0., 1.)
    RenderingServer.global_shader_parameter_set(&"wet", wet)
    RenderingServer.global_shader_parameter_set(&"exposure", exposure)
    # Clouds drift faster in a storm.
    cloud_drift += Vector2(.0021, .0009) * delta * (1. + 3. * storm)
    sky.set_shader_parameter(&"drift", cloud_drift)
    sky.set_shader_parameter(&"storm", storm)
    var shown := clampf(pulse * 1.6, 0., 1.) if bolt_shown else 0.
    sky.set_shader_parameter(&"bolt", Vector3(bolt_heading, bolt_shape, shown))
    var gust := wind * (1. + .35 * sin(minutes * 1.7))
    fall = fposmod(fall + delta * 8.5, 1100.)
    drift = Vector2(fposmod(drift.x + delta * gust.x, 1600.), fposmod(drift.y + delta * gust.y, 1600.))
    rain_mesh.visible = rain > 0.
    rain_paint.set_shader_parameter(&"amount", rain)
    rain_paint.set_shader_parameter(&"fall", fall)
    rain_paint.set_shader_parameter(&"drift", drift)
    rain_paint.set_shader_parameter(&"wind", gust)


func _sound(_delta: float) -> void:
    if not audio:
        return
    var rain := rain_amount()
    var outside := rain * (1. - sheltered)
    var inside := rain * sheltered
    _level(rain_out, outside, -9.)
    _level(rain_in, inside, -7.)


static func _level(player: AudioStreamPlayer, amount: float, loudest: float) -> void:
    if amount < .01:
        if player.playing:
            player.stop()
        return
    if not player.playing:
        player.play(randf() * 20.)
    player.volume_db = loudest + linear_to_db(amount)
