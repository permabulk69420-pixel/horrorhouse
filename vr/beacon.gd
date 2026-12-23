extends Node3D
## The light at Morrow Head. It still turns. Up close the beams are two long cones that sweep
## round the tower. From anywhere else the sky shader draws them, so you can see it working
## from the house. Shaders read where it points from the `beacon` global.

const LANTERN := Vector3(13., 0., 322.)
# One flash every six seconds from the two faces of the lens.
const PERIOD := 12.
const REACH := 88.
const BEAM := """
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;
#include "res://daylight.gdshaderinc"
uniform sampler2D haze : repeat_enable, filter_linear_mipmap;
varying vec3 at;
void vertex() {
    at = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz;
}
void fragment() {
    // Bright along the middle, gone at the rim, so that the cone has no edge.
    float core = pow(clamp(abs(dot(normalize(NORMAL), VIEW)), 0., 1.), 2.2);
    float far = UV.y;
    float drift = texture(haze, at.xz * .021 + vec2(TIME * .012, at.y * .05)).r;
    float level = mix(.30, .055, day_amount()) * (1. + .5 * gloom);
    float near = smoothstep(1.5, 9., length(VERTEX));
    ALBEDO = vec3(1., .86, .62) * core * near * level * (.45 + 1.1 * drift) * exp(-far * 2.3) * (1. - smoothstep(.72, 1., far)) * exposure;
}
"""
const FLARE := """
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, fog_disabled, shadows_disabled;
#include "res://daylight.gdshaderinc"
global uniform vec4 beacon;
varying float glare;
void vertex() {
    vec3 here = MODEL_MATRIX[3].xyz;
    vec3 cam = MAIN_CAM_INV_VIEW_MATRIX[3].xyz;
    vec2 to = normalize(cam.xz - here.xz + vec2(.001));
    // It dazzles as it passes over you.
    glare = pow(abs(dot(to, beacon.xy)), 90.);
    float size = 2.6 + 9. * glare;
    vec4 middle = VIEW_MATRIX * vec4(here, 1.);
    middle.xy += VERTEX.xy * size;
    middle.z += 2.4;
    POSITION = PROJECTION_MATRIX * middle;
}
void fragment() {
    float r = length(UV * 2. - 1.);
    float soft = pow(max(0., 1. - r), 2.6);
    float hot = pow(max(0., 1. - r), 14.) * 2.4;
    ALBEDO = vec3(1., .84, .56) * (soft * (.22 + 1.1 * glare) + hot * (.35 + 2. * glare)) * mix(1., .35, day_amount()) * exposure;
}
"""

@onready var world: Node = get_parent()
var turned := 0.
var height := 34.
var optic: Node3D
var beams := Node3D.new()
var flare := MeshInstance3D.new()
var drive := AudioStreamPlayer3D.new()

func _ready() -> void:
    position = LANTERN
    beams.visible = false
    add_child(beams)
    var paint := ShaderMaterial.new()
    paint.shader = Shader.new()
    paint.shader.code = BEAM
    paint.set_shader_parameter("haze", load("res://art/cloud.jpg"))
    var cone := _cone()
    for i in 2:
        var beam := MeshInstance3D.new()
        beam.mesh = cone
        beam.material_override = paint
        beam.rotation.y = PI * i
        beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        beams.add_child(beam)
    var quad := QuadMesh.new()
    quad.size = Vector2(2., 2.)
    flare.mesh = quad
    flare.material_override = ShaderMaterial.new()
    flare.material_override.shader = Shader.new()
    flare.material_override.shader.code = FLARE
    flare.extra_cull_margin = 30.
    flare.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    flare.visible = false
    add_child(flare)
    drive.stream = load("res://vr/audio/sea/lamp_drive.ogg")
    drive.stream.loop = true
    drive.unit_size = 5.
    drive.max_distance = 34.
    drive.volume_db = -8.
    add_child(drive)

## An open cone along +X, a ring of quads with UV.y running out along it.
func _cone() -> ArrayMesh:
    var st := SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    var sides := 28
    var rings := [0., .06, .18, .4, .7, 1.]
    for r in rings.size():
        var far: float = rings[r]
        var wide := .75 + 4.6 * far
        for s in sides + 1:
            var a := TAU * s / sides
            st.set_uv(Vector2(float(s) / sides, far))
            st.set_normal(Vector3(-.052, cos(a), sin(a)).normalized())
            st.add_vertex(Vector3(1.3 + far * REACH, cos(a) * wide, sin(a) * wide))
    for r in rings.size() - 1:
        for s in sides:
            var i := r * (sides + 1) + s
            for k in [i, i + 1, i + sides + 1, i + 1, i + sides + 2, i + sides + 1]:
                st.add_index(k)
    return st.commit()

func _process(delta: float) -> void:
    turned = fposmod(turned + TAU * delta / PERIOD, TAU)
    var there: Node = world.loaded.get(&"headland")
    var near := there != null
    if near != flare.visible:
        beams.visible = near
        flare.visible = near
        optic = there.find_child("Lens", false, false) if near else null
        if optic:
            height = optic.position.y
        if near and world.audio:
            drive.play()
        else:
            drive.stop()
    for part: Node3D in [beams, flare, drive]:
        part.position.y = height
    beams.rotation.y = -turned
    if optic:
        optic.rotation.y = -turned
    RenderingServer.global_shader_parameter_set(&"beacon", Vector4(cos(turned), sin(turned), 1., height))
