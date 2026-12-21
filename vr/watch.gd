extends Node3D
## The watch on the left wrist, from the Skatepark game (vr/watch/watch.glb, made for the same
## hand model and placed at its origin). Its screen shows the time and how full the pack is.
## Tapping the glass with the right index fingertip opens the pack (vr/pack_menu.gd).

const MODEL := preload("watch/watch.glb")
const PIXELS := 256
const BACKGROUND := Color(0.02, 0.04, 0.05)
const CAPTION := Color("6fb7ad")
const BRIGHT := Color("f8f4e8")
# A tap: the fingertip is over the glass and has come down to it. It cannot tap again until
# it has been lifted clear. Metres, in the glass's frame with +Y out of it.
const POKE_RADIUS := 0.03
const POKE_DEPTH := 0.012
const POKE_FLOOR := -0.02
const POKE_CLEAR := 0.04
const POKE_AWAY := 0.06

var face: Node3D
var viewport := SubViewport.new()
var clock: Label
var load_label: Label
var armed := true

func _ready() -> void:
    var art: Node3D = MODEL.instantiate()
    add_child(art)
    face = art.find_child("watch_face", true, false)
    for mesh: MeshInstance3D in art.find_children("*", "MeshInstance3D", true, false):
        mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    viewport.size = Vector2i(PIXELS, PIXELS)
    viewport.disable_3d = true
    viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    add_child(viewport)
    var backdrop := ColorRect.new()
    backdrop.color = BACKGROUND
    backdrop.set_anchors_preset(Control.PRESET_FULL_RECT)
    viewport.add_child(backdrop)
    var column := VBoxContainer.new()
    column.set_anchors_preset(Control.PRESET_FULL_RECT)
    column.alignment = BoxContainer.ALIGNMENT_CENTER
    column.add_theme_constant_override("separation", 4)
    viewport.add_child(column)
    clock = _label("", 92, BRIGHT)
    column.add_child(clock)
    load_label = _label("", 40, CAPTION)
    column.add_child(load_label)
    var screen: MeshInstance3D = art.find_child("Watch_Screen", true, false)
    var paint := StandardMaterial3D.new()
    paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    paint.albedo_texture = viewport.get_texture()
    screen.material_override = paint

static func _label(text: String, size: int, colour: Color) -> Label:
    var label := Label.new()
    label.text = text
    label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    label.add_theme_font_size_override("font_size", size)
    label.add_theme_color_override("font_color", colour)
    return label

## minutes: minutes past midnight. used / room: pack slots.
func show_status(minutes: int, used: int, room: int) -> void:
    var text := "%02d:%02d" % [(minutes / 60) % 24, minutes % 60]
    if clock.text != text:
        clock.text = text
    text = "PACK %d/%d" % [used, room]
    if load_label.text != text:
        load_label.text = text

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
