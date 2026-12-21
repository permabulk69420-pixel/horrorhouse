extends Node3D
## The watch on the left wrist, from the Skatepark game (vr/watch/watch.glb, made for the same
## hand model and placed at its origin). Its round screen shows the time on a 24-hour ring
## with the daylight marked, the weather, and how full the pack is.
## Tapping the glass with the right index fingertip opens the pack (vr/pack_menu.gd).

const MODEL := preload("watch/watch.glb")
const PIXELS := 256
const BACKGROUND := Color(0.02, 0.04, 0.05)
const CAPTION := Color("6fb7ad")
const BRIGHT := Color("f8f4e8")
const NIGHT_RING := Color("13263a")
const DAY_RING := Color("8d979b")
const SUN := Color("f6e7c1")
const MOON := Color("c9dcf2")
const CLOUD := Color("a9b6bc")
const STORM_CLOUD := Color("66727a")
const DROP := Color("6fb7ad")
const BOLT := Color("f2d36b")
const HURT := Color("d8402f")
# A tap: the fingertip is over the glass and has come down to it. It cannot tap again until
# it has been lifted clear. Metres, in the glass's frame with +Y out of it.
const POKE_RADIUS := 0.03
const POKE_DEPTH := 0.012
const POKE_FLOOR := -0.02
const POKE_CLEAR := 0.04
const POKE_AWAY := 0.06

## The drawn face.
class Face extends Control:
    var minutes := -1
    var weather := -1
    var note := ""
    var health := 1.

    ## Noon at the top, midnight at the bottom, six in the morning on the left.
    static func angle(time: float) -> float:
        return PI / 2. + time / (24. * 60.) * TAU

    func _draw() -> void:
        var middle := size / 2.
        draw_circle(middle, PIXELS / 2., BACKGROUND)
        # The day: a ring that is light where it is daylight and dark at night.
        var radius := 111.
        for i in 96:
            var from := i * 15.
            var light := Weather.light_at(from + 7.5)
            draw_arc(middle, radius, angle(from), angle(from + 15.) + .01, 4,
                NIGHT_RING.lerp(DAY_RING, light), 13., true)
        for hour in [0, 6, 12, 18]:
            var direction := Vector2.from_angle(angle(hour * 60.))
            draw_line(middle + direction * 95., middle + direction * 101., CAPTION, 3., true)
        # The sun or the moon on the ring at the time now.
        var now := Vector2.from_angle(angle(minutes)) * radius + middle
        var day := Weather.light_at(minutes)
        if day > .5:
            draw_circle(now, 14., Color(SUN, .25), true, -1., true)
            draw_circle(now, 9.5, SUN, true, -1., true)
        else:
            draw_circle(now, 10., MOON, true, -1., true)
            draw_circle(now + Vector2(4.5, -3.), 8.5, NIGHT_RING, true, -1., true)
        _weather(middle + Vector2(0., -64.))
        var font := ThemeDB.fallback_font
        var text := "%02d:%02d" % [(minutes / 60) % 24, minutes % 60]
        draw_string(font, Vector2(0., 152.), text, HORIZONTAL_ALIGNMENT_CENTER, PIXELS, 66, BRIGHT)
        draw_string(font, Vector2(0., 194.), note, HORIZONTAL_ALIGNMENT_CENTER, PIXELS, 28, CAPTION)
        # Health: a bar that empties and reddens.
        var bar := Rect2(middle.x - 38., 206., 76., 8.)
        draw_rect(bar, NIGHT_RING)
        draw_rect(Rect2(bar.position, Vector2(bar.size.x * health, bar.size.y)), HURT if health < .35 else (BOLT if health < .7 else CAPTION))

    func _cloud(at: Vector2, colour: Color) -> void:
        for puff in [Vector3(-13., 3., 9.), Vector3(-2., -5., 12.), Vector3(12., 2., 9.5)]:
            draw_circle(at + Vector2(puff.x, puff.y), puff.z, colour, true, -1., true)
        draw_rect(Rect2(at + Vector2(-22., 2.), Vector2(43., 9.5)), colour)

    func _weather(at: Vector2) -> void:
        draw_set_transform(at, 0., Vector2(1.35, 1.35))
        if weather == Weather.OVERCAST:
            if Weather.light_at(minutes) < .5:
                draw_circle(Vector2(10., -9.), 9., MOON, true, -1., true)
            _cloud(Vector2.ZERO, CLOUD)
        elif weather == Weather.RAINING:
            _cloud(Vector2(0., -6.), CLOUD)
            for x in [-12., 0., 12.]:
                draw_line(Vector2(x, 10.), Vector2(x - 4., 21.), DROP, 2.5, true)
        else:
            _cloud(Vector2(0., -6.), STORM_CLOUD)
            for x in [-15., 15.]:
                draw_line(Vector2(x, 10.), Vector2(x - 4., 21.), DROP, 2.5, true)
            draw_colored_polygon(PackedVector2Array([Vector2(3., 0.), Vector2(-6., 14.), Vector2(1., 14.),
                Vector2(-4., 28.), Vector2(9., 9.), Vector2(2., 9.), Vector2(8., 0.)]), BOLT)
        draw_set_transform(Vector2.ZERO)

var face: Node3D
var viewport := SubViewport.new()
var dial := Face.new()
var armed := true

func _ready() -> void:
    var art: Node3D = MODEL.instantiate()
    add_child(art)
    face = art.find_child("watch_face", true, false)
    for mesh: MeshInstance3D in art.find_children("*", "MeshInstance3D", true, false):
        mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    viewport.size = Vector2i(PIXELS, PIXELS)
    viewport.disable_3d = true
    viewport.transparent_bg = false
    viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
    add_child(viewport)
    dial.set_anchors_preset(Control.PRESET_FULL_RECT)
    viewport.add_child(dial)
    var screen: MeshInstance3D = art.find_child("Watch_Screen", true, false)
    var paint := StandardMaterial3D.new()
    paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    paint.albedo_texture = viewport.get_texture()
    screen.material_override = paint

## minutes: minutes past midnight. weather: Weather.OVERCAST, RAINING or THUNDER_STORM.
## note: the line under the time. health: 0 to 1. Redraws only when something shown has changed.
func show_status(minutes: int, weather: int, note: String, health: float) -> void:
    if minutes == dial.minutes and weather == dial.weather and note == dial.note and is_equal_approx(health, dial.health):
        return
    dial.minutes = minutes
    dial.weather = weather
    dial.note = note
    dial.health = health
    dial.queue_redraw()
    viewport.render_target_update_mode = SubViewport.UPDATE_ONCE

## Is a fingertip, in the glass's own frame, on the glass?
static func poke_hit(local: Vector3) -> bool:
    return Vector2(local.x, local.z).length() < POKE_RADIUS and local.y < POKE_DEPTH and local.y > POKE_FLOOR

static func poke_clear(local: Vector3) -> bool:
    return local.y > POKE_CLEAR or Vector2(local.x, local.z).length() > POKE_AWAY

## `tip`: the right index fingertip in the world. True on the frame it taps the glass.
func tapped(tip: Vector3) -> bool:
    var local := face.global_transform.affine_inverse() * tip
    if armed and poke_hit(local):
        armed = false
        return true
    if not armed and poke_clear(local):
        armed = true
    return false
