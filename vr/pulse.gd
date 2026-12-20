extends Node3D
## One gun's short-lived effects: the report, a muzzle flash with a brief unshadowed light,
## a smoke puff, the tracer, and sparks, dust and bullet holes where the shot lands.

const Ribbon := preload("ribbon.gd")
const Puffs := preload("puffs.gd")
const CUES := [
    [preload("audio/guns/kite_1.ogg"), preload("audio/guns/kite_2.ogg"), preload("audio/guns/kite_3.ogg")],
    [preload("audio/guns/jackal_1.ogg"), preload("audio/guns/jackal_2.ogg"), preload("audio/guns/jackal_3.ogg")],
]
## What a shot struck.
enum { WALL, LOOSE, FLESH }
# Per gun, Kite then Jackal.
const FLASH := [Vector2(.14, .075), Vector2(.32, .17)]
const GLOW := [2.6, 4.2]
const PUFFS := [5, 10]
const PELLETS := [0, 6]
const POOL := 24
const FLASH_TIME := .05
const LIGHT_TIME := .075

const FLAME := """
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
uniform float fade = 1.;
uniform float seed = 0.;
void fragment() {
    float body;
    if (COLOR.r < .5) {
        // Petals along the barrel: UV.y runs from the muzzle to the tip.
        float t = UV.y;
        float s = abs(UV.x * 2. - 1.);
        float width = pow(1. - t, .55) * (.42 + .58 * sin(min(t * 1.7, 1.) * 1.5708));
        width *= .78 + .22 * sin(t * 23. + seed * 17.);
        body = smoothstep(width, width * .15, s) * pow(1. - t, 1.2);
    } else {
        // The star seen down the barrel.
        vec2 p = UV * 2. - 1.;
        float r = length(p);
        float a = atan(p.y, p.x);
        float petals = .32 + .68 * pow(abs(sin(a * 2.5 + seed * 7.)), 3.);
        body = max(smoothstep(petals, 0., r) * .8, smoothstep(.32, 0., r));
    }
    float glow = body * fade;
    // Writing ALPHA puts this in the transparent pass, where blend_add applies.
    ALBEDO = mix(vec3(1., .36, .07), vec3(1., .88, .58), smoothstep(.25, .9, glow)) * 2.2;
    ALPHA = clamp(glow, 0., 1.);
}
"""

const HOLE := """
shader_type spatial;
render_mode unshaded, depth_draw_never, shadows_disabled, fog_disabled;
void fragment() {
    vec2 p = UV * 2. - 1.;
    float r = length(p);
    float a = atan(p.y, p.x);
    float edge = .62 + .05 * sin(a * 7.) + .04 * sin(a * 13. + 1.7);
    float core = smoothstep(edge * .46, edge * .32, r);
    float scorch = smoothstep(edge, edge * .4, r);
    ALBEDO = vec3(.018, .016, .014);
    ALPHA = max(core, scorch * .42);
}
"""

var trace := Ribbon.new(Color("ffb362"), .003, .022)
var flash := MeshInstance3D.new()
var flame := ShaderMaterial.new()
var light := OmniLight3D.new()
var smoke := Puffs.new(16, false)
var sparks := Puffs.new(16, true)
var dust := Puffs.new(12, false)
var sound := AudioStreamPlayer3D.new()
var holes: Array[MeshInstance3D] = []
var next_hole := 0
var age := 0.
var kind := 0

func _ready() -> void:
    top_level = true
    global_transform = Transform3D.IDENTITY
    for node in [trace, flash, light, smoke, sparks, dust, sound]:
        add_child(node)
    sound.max_polyphony = 4
    sound.unit_size = 4.
    sound.max_distance = 60.
    sound.volume_db = 0.
    flame.shader = Shader.new()
    flame.shader.code = FLAME
    flash.mesh = _flame_mesh()
    flash.material_override = flame
    flash.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    flash.hide()
    light.light_color = Color(1., .72, .42)
    light.omni_range = 6.
    light.omni_attenuation = 1.4
    light.light_specular = 0.
    light.shadow_enabled = false
    light.hide()
    smoke.tint = Color(.42, .42, .43, .16)
    smoke.grow = Vector2(.02, .11)
    smoke.drag = 2.2
    smoke.pull = Vector3(0., .06, 0.)
    dust.grow = Vector2(.015, .085)
    dust.drag = 2.
    dust.pull = Vector3(0., -.4, 0.)
    sparks.drag = .3
    sparks.pull = Vector3(0., -9.8, 0.)
    var hole_paint := ShaderMaterial.new()
    hole_paint.shader = Shader.new()
    hole_paint.shader.code = HOLE
    var quad := QuadMesh.new()
    quad.size = Vector2.ONE
    for i in POOL:
        var hole := MeshInstance3D.new()
        hole.mesh = quad
        hole.material_override = hole_paint
        hole.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        hole.hide()
        add_child(hole)
        holes.append(hole)
    set_process(false)

## Two crossed petals along -Z and a star facing down the barrel, all in a unit-sized frame.
func _flame_mesh() -> ArrayMesh:
    var st := SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    for across in [Vector3.RIGHT, Vector3.UP]:
        var corners := [-across * .5, across * .5, across * .5 + Vector3.FORWARD, -across * .5 + Vector3.FORWARD]
        var uvs := [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]
        for i in [0, 1, 2, 0, 2, 3]:
            st.set_color(Color.BLACK)
            st.set_uv(uvs[i])
            st.add_vertex(corners[i])
    var star := [Vector3(-.7, -.7, -.01), Vector3(.7, -.7, -.01), Vector3(.7, .7, -.01), Vector3(-.7, .7, -.01)]
    var star_uv := [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]
    for i in [0, 1, 2, 0, 2, 3]:
        st.set_color(Color.WHITE)
        st.set_uv(star_uv[i])
        st.add_vertex(star[i])
    return st.commit()

## Fire from `start` along `direction`. The shot ends at `destination`, with `normal` set
## when it hit something, and `struck` saying what kind of thing that was.
func play(gun: int, start: Vector3, destination: Vector3, normal: Vector3, direction: Vector3, struck: int) -> void:
    kind = gun
    age = 0.
    set_process(true)
    var cues: Array = CUES[kind]
    sound.position = start
    sound.stream = cues.pick_random()
    sound.pitch_scale = randf_range(.95, 1.05)
    if DisplayServer.get_name() != "headless":
        sound.play()
    trace.connect_points(start, destination)
    var aim := Basis.looking_at(direction, Vector3.UP if absf(direction.y) < .98 else Vector3.BACK)
    var size: Vector2 = FLASH[kind] * randf_range(.85, 1.15)
    flash.transform = Transform3D(aim.rotated(direction, randf() * TAU) * Basis.from_scale(Vector3(size.y, size.y, size.x)), start)
    flame.set_shader_parameter("seed", randf() * 10.)
    flash.show()
    light.position = start + direction * .12
    light.show()
    smoke.burst(start, direction, PUFFS[kind], 12., Vector2(.7, 1.6), Vector2(.6, .9))
    if normal.length_squared() > .5:
        var at := destination + normal * .01
        dust.tint = Color(.3, .03, .02, .65) if struck == FLESH else Color(.42, .38, .32, .4)
        dust.burst(at, normal, 5 if kind == 0 else 9, 38., Vector2(.3, 1.), Vector2(.4, .7))
        if struck != FLESH:
            sparks.burst(at, normal, 10, 60., Vector2(1.4, 3.8), Vector2(.2, .35))
        if struck == WALL:
            _hole(destination, normal, .028 if kind == 0 else .02)
            # Jackal's pellets spread wider the further they travel.
            var spread := clampf(start.distance_to(destination) * .025, .035, .22)
            var flat := Basis(Quaternion(Vector3.BACK, normal.normalized()))
            for i in PELLETS[kind]:
                var off := Vector2.from_angle(randf() * TAU) * sqrt(randf()) * spread
                _hole(destination + flat * Vector3(off.x, off.y, 0.), normal, .016)
    _process(0.)

func _hole(at: Vector3, normal: Vector3, size: float) -> void:
    var hole := holes[next_hole]
    next_hole = (next_hole + 1) % POOL
    var face := Basis(Quaternion(Vector3.BACK, normal.normalized()))
    hole.transform = Transform3D(face.rotated(normal.normalized(), randf() * TAU) * Basis.from_scale(Vector3.ONE * size * randf_range(.85, 1.2)), at + normal * .002)
    hole.show()

func _process(delta: float) -> void:
    age += delta
    var burn := maxf(0., 1. - age / FLASH_TIME)
    flash.visible = burn > 0.
    flame.set_shader_parameter("fade", burn)
    var glow := maxf(0., 1. - age / LIGHT_TIME)
    light.visible = glow > 0.
    light.light_energy = GLOW[kind] * glow * glow
    if age > .048:
        trace.hide()
    if age > LIGHT_TIME and age > .048:
        set_process(false)
