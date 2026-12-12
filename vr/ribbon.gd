extends MeshInstance3D
## Thin, depth-tested, stereo-safe line with a round endpoint. Also reused
## for short game effects. Only transforms change while tracking a controller.
var point: MeshInstance3D

func _init(tint := Color("ffe1a9"), radius := .00165, dot := .010) -> void:
    visible = false
    cast_shadow = SHADOW_CASTING_SETTING_OFF
    var paint := StandardMaterial3D.new()
    paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    paint.disable_fog = true
    paint.albedo_color = Color(tint, .72)
    var line := CylinderMesh.new()
    line.height = 1.
    line.radial_segments = 7
    line.rings = 0
    line.top_radius = radius
    line.bottom_radius = radius*.50
    line.material = paint
    mesh = line
    var bead := SphereMesh.new()
    bead.height = dot * 2.
    bead.radius = dot
    bead.radial_segments = 10
    bead.rings = 5
    bead.material = paint
    point = MeshInstance3D.new()
    point.mesh = bead
    point.cast_shadow = SHADOW_CASTING_SETTING_OFF
    point.top_level = true
    add_child(point)

func connect_points(a: Vector3, b: Vector3) -> void:
    var diff := b - a
    var length := diff.length()
    visible = length > .012
    if not visible:
        return
    var facing := Basis(Quaternion(Vector3.UP, diff / length))
    facing.y *= length
    global_transform = Transform3D(facing, (a + b)*.5)
    point.global_position = b
