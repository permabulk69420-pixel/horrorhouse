extends MeshInstance3D
## Player health. A red vignette just in front of the eyes flashes on a hit, then settles to a
## faint edge that stays until a bandage heals the wound. At zero the view fades to black,
## `down` fires and the player comes to, badly hurt.

signal down

const MAX := 100.
# What the player comes to with after going down.
const WAKE := 50.
const SHADER := """
shader_type spatial;
render_mode unshaded, depth_test_disabled, cull_disabled, shadows_disabled;
uniform float flash;
uniform float hurt;
uniform float black;
void fragment() {
    // The headset sees out to about .65 from the middle at the sides and .9 in the corners.
    float edge = smoothstep(.18, .78, length(UV - .5) * 2.);
    ALBEDO = mix(vec3(.55, 0., 0.), vec3(0.), black);
    ALPHA = clamp(max(black, edge * (flash * .9 + hurt * .55)), 0., 1.);
}
"""

var health := MAX
var since_hit := 99.
var flash := 0.
var fade := -1.
var paint := ShaderMaterial.new()

func _ready() -> void:
    var quad := QuadMesh.new()
    quad.size = Vector2(1., 1.)
    mesh = quad
    position = Vector3(0., 0., -.3)
    paint.shader = Shader.new()
    paint.shader.code = SHADER
    paint.render_priority = Material.RENDER_PRIORITY_MAX
    material_override = paint
    cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    _show()

func hurt(amount: float) -> void:
    if fade >= 0.:
        return
    health = maxf(0., health - amount)
    since_hit = 0.
    flash = 1.
    if health <= 0.:
        fade = 0.

func is_down() -> bool:
    return fade >= 0.

func _process(delta: float) -> void:
    flash = move_toward(flash, 0., delta * 1.8)
    since_hit += delta
    if fade >= 0.:
        # 1.2 s to black, hold, then 1.2 s back.
        var was := fade
        fade += delta
        if was < 1.6 and fade >= 1.6:
            health = WAKE
            down.emit()
        if fade > 2.8:
            fade = -1.
    _show()

func heal(amount: float) -> void:
    health = minf(MAX, health + amount)

func _show() -> void:
    var black := 0.
    if fade >= 0.:
        black = clampf(fade / 1.2, 0., 1.) if fade < 1.6 else clampf((2.8 - fade) / 1.2, 0., 1.)
    paint.set_shader_parameter("flash", flash)
    # Strong right after a hit, then only a reminder.
    paint.set_shader_parameter("hurt", (1. - health / MAX) * lerpf(1., .4, smoothstep(2., 8., since_hit)))
    paint.set_shader_parameter("black", black)
    visible = flash > 0. or health < MAX or black > 0.
