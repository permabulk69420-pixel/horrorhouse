extends Node3D
## The pack, opened from the watch: the Skatepark menu frame (vr/watch/menu_frame.glb) hung in
## front of you, listing what you carry. Point with the right hand's laser and pull the trigger
## on an item to take it out into that hand.

signal chosen(index: int)
signal dismissed

const FRAME := preload("watch/menu_frame.glb")
const PIXELS := Vector2i(960, 616)
const INNER := Vector2(0.668, 0.428)
const FRAME_SCALE := 0.7
const DISTANCE := 0.85
const DROP := 0.12
const FACE_Z := 0.004
const REACH := 3.
const ACCENT := Color("5fd0c0")
const PANEL := Color(0.043, 0.063, 0.078)
const ROW := Color(0.075, 0.105, 0.127)
const ROW_LIT := Color(0.1, 0.17, 0.2)
const TEXT := Color("e9eef0")
const TEXT_DIM := Color("7f9298")
const ROW_HEIGHT := 60
const FONT := 32

var is_open := false
var viewport := SubViewport.new()
var heading: Label
var rows: VBoxContainer
var laser := MeshInstance3D.new()
var dot := MeshInstance3D.new()
var down_was := false

func _ready() -> void:
    visible = false
    var frame: Node3D = FRAME.instantiate()
    frame.scale = Vector3.ONE * FRAME_SCALE
    add_child(frame)
    viewport.size = PIXELS
    viewport.disable_3d = true
    viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    add_child(viewport)
    var back := PanelContainer.new()
    back.set_anchors_preset(Control.PRESET_FULL_RECT)
    var fill := StyleBoxFlat.new()
    fill.bg_color = PANEL
    fill.content_margin_left = 36
    fill.content_margin_right = 36
    fill.content_margin_top = 26
    fill.content_margin_bottom = 26
    back.add_theme_stylebox_override("panel", fill)
    viewport.add_child(back)
    var column := VBoxContainer.new()
    column.add_theme_constant_override("separation", 8)
    back.add_child(column)
    heading = Label.new()
    heading.add_theme_font_size_override("font_size", 28)
    heading.add_theme_color_override("font_color", ACCENT)
    column.add_child(heading)
    var line := ColorRect.new()
    line.color = Color(ACCENT.r, ACCENT.g, ACCENT.b, .45)
    line.custom_minimum_size = Vector2(0, 2)
    column.add_child(line)
    rows = VBoxContainer.new()
    rows.add_theme_constant_override("separation", 8)
    rows.size_flags_vertical = Control.SIZE_EXPAND_FILL
    column.add_child(rows)
    var close_button := _button("Close")
    close_button.pressed.connect(func() -> void: dismissed.emit())
    column.add_child(close_button)

    var paint := StandardMaterial3D.new()
    paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    paint.albedo_texture = viewport.get_texture()
    var plane := QuadMesh.new()
    plane.size = INNER * FRAME_SCALE
    var quad := MeshInstance3D.new()
    quad.mesh = plane
    quad.material_override = paint
    quad.position = Vector3(0, 0, FACE_Z * FRAME_SCALE)
    quad.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    add_child(quad)

    var beam := StandardMaterial3D.new()
    beam.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    beam.albedo_color = ACCENT
    beam.no_depth_test = true
    beam.render_priority = 110
    var rod := CylinderMesh.new()
    rod.top_radius = .0015
    rod.bottom_radius = .0015
    rod.height = 1.
    rod.radial_segments = 6
    laser.mesh = rod
    laser.material_override = beam
    laser.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    laser.top_level = true
    add_child(laser)
    var ball := SphereMesh.new()
    ball.radius = .008
    ball.height = .016
    ball.radial_segments = 8
    ball.rings = 4
    dot.mesh = ball
    dot.material_override = beam
    dot.top_level = true
    add_child(dot)

func _button(text: String) -> Button:
    var button := Button.new()
    button.text = text
    button.alignment = HORIZONTAL_ALIGNMENT_LEFT
    button.custom_minimum_size = Vector2(0, ROW_HEIGHT)
    button.focus_mode = Control.FOCUS_NONE
    button.add_theme_font_size_override("font_size", FONT)
    button.add_theme_color_override("font_color", TEXT)
    button.add_theme_color_override("font_hover_color", Color.WHITE)
    button.add_theme_color_override("font_pressed_color", Color.WHITE)
    button.add_theme_stylebox_override("normal", _row(ROW, 0))
    button.add_theme_stylebox_override("hover", _row(ROW_LIT, 6))
    button.add_theme_stylebox_override("pressed", _row(Color(0.16, 0.3, 0.32), 6))
    return button

static func _row(fill: Color, bar: int) -> StyleBoxFlat:
    var box := StyleBoxFlat.new()
    box.bg_color = fill
    box.border_width_left = bar
    box.border_color = ACCENT
    box.corner_radius_top_left = 8
    box.corner_radius_top_right = 8
    box.corner_radius_bottom_left = 8
    box.corner_radius_bottom_right = 8
    box.content_margin_left = 22
    box.content_margin_right = 22
    return box

## Rebuild the list. `names` and `slots` go in pack order.
func refresh(names: Array, slots: Array, used: int, room: int) -> void:
    heading.text = "PACK  %d / %d SLOTS" % [used, room]
    for child in rows.get_children():
        rows.remove_child(child)
        child.queue_free()
    if names.is_empty():
        var empty := Label.new()
        empty.text = "Empty. Let go of something at your chest to pack it."
        empty.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
        empty.add_theme_font_size_override("font_size", 28)
        empty.add_theme_color_override("font_color", TEXT_DIM)
        rows.add_child(empty)
    for i in names.size():
        var button := _button("%s   ·   %d slot%s" % [names[i], slots[i], "" if slots[i] == 1 else "s"])
        button.pressed.connect(func() -> void: chosen.emit(i))
        rows.add_child(button)

## Hang it in front of `head` (a world transform).
func open(head: Transform3D) -> void:
    var forward := -head.basis.z
    forward.y = 0.
    forward = forward.normalized() if forward.length() > .01 else Vector3.FORWARD
    global_position = head.origin + forward * DISTANCE + Vector3(0., -DROP, 0.)
    global_basis = Basis.looking_at(forward, Vector3.UP)
    visible = true
    is_open = true
    down_was = false

func close() -> void:
    is_open = false
    visible = false
    viewport.push_input(_motion(Vector2(-10, -10)))

## Where a ray meets the panel, in pixels (Vector2.INF if it misses).
static func ray_to_pixel(face: Transform3D, origin: Vector3, direction: Vector3) -> Vector2:
    var inverse := face.affine_inverse()
    var o := inverse * origin
    var d := inverse.basis * direction
    if absf(d.z) < 1e-6:
        return Vector2.INF
    var t := (FACE_Z * FRAME_SCALE - o.z) / d.z
    if t < 0.:
        return Vector2.INF
    var p := o + d * t
    var size := INNER * FRAME_SCALE
    var u := p.x / size.x + .5
    var v := .5 - p.y / size.y
    if u < 0. or u > 1. or v < 0. or v > 1.:
        return Vector2.INF
    return Vector2(u * PIXELS.x, v * PIXELS.y)

static func _motion(at: Vector2) -> InputEventMouseMotion:
    var event := InputEventMouseMotion.new()
    event.position = at
    event.global_position = at
    return event

## Each frame while open: the pointing hand's ray and whether its trigger is down.
func point(origin: Vector3, direction: Vector3, down: bool) -> void:
    if not is_open:
        return
    var pixel := ray_to_pixel(global_transform, origin, direction)
    var hit := pixel != Vector2.INF
    viewport.push_input(_motion(pixel if hit else Vector2(-10, -10)))
    if hit and down != down_was:
        var click := InputEventMouseButton.new()
        click.button_index = MOUSE_BUTTON_LEFT
        click.pressed = down
        click.position = pixel
        click.global_position = pixel
        click.button_mask = MOUSE_BUTTON_MASK_LEFT if down else 0
        viewport.push_input(click)
    elif not hit and down_was and not down:
        var release := InputEventMouseButton.new()
        release.button_index = MOUSE_BUTTON_LEFT
        release.pressed = false
        viewport.push_input(release)
    down_was = down
    var reach := REACH
    if hit:
        var local := global_transform.affine_inverse() * origin
        var local_d := global_transform.affine_inverse().basis * direction
        reach = (FACE_Z * FRAME_SCALE - local.z) / local_d.z
    var end := origin + direction.normalized() * reach
    laser.global_transform = Transform3D(Basis.looking_at(direction.normalized(), Vector3.UP if absf(direction.normalized().y) < .99 else Vector3.BACK) * Basis(Vector3.RIGHT, PI / 2.), origin.lerp(end, .5))
    laser.scale = Vector3(1., reach, 1.)
    dot.global_position = end
    dot.visible = hit
