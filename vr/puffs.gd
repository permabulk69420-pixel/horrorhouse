extends MultiMeshInstance3D
## A small pool of particles moved by script: soft billboard puffs for smoke and dust, or
## bright streaks that fly and fall for sparks. One draw call, no restart artefacts.

var streaks := false
var tint := Color.WHITE
var grow := Vector2(.02, .1)
var drag := 2.
var pull := Vector3.ZERO
var pos := PackedVector3Array()
var vel := PackedVector3Array()
var age := PackedFloat32Array()
var life := PackedFloat32Array()
var next := 0
var hidden := Transform3D(Basis.from_scale(Vector3.ZERO), Vector3.ZERO)

func _init(count: int, as_streaks: bool) -> void:
    streaks = as_streaks
    multimesh = MultiMesh.new()
    multimesh.transform_format = MultiMesh.TRANSFORM_3D
    multimesh.use_colors = true
    multimesh.mesh = _streak() if streaks else _puff()
    multimesh.instance_count = count
    for i in count:
        multimesh.set_instance_transform(i, hidden)
        multimesh.set_instance_color(i, Color(0, 0, 0, 0))
    pos.resize(count)
    vel.resize(count)
    age.resize(count)
    life.resize(count)
    life.fill(0.)
    cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    top_level = true
    set_process(false)

func _puff() -> QuadMesh:
    var soft := GradientTexture2D.new()
    soft.fill = GradientTexture2D.FILL_RADIAL
    soft.fill_from = Vector2(.5, .5)
    soft.fill_to = Vector2(.5, 0.)
    soft.gradient = Gradient.new()
    soft.gradient.set_color(0, Color(1, 1, 1, 1))
    soft.gradient.set_color(1, Color(1, 1, 1, 0))
    soft.width = 64
    soft.height = 64
    var paint := StandardMaterial3D.new()
    paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    paint.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
    paint.vertex_color_use_as_albedo = true
    paint.albedo_texture = soft
    paint.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
    var quad := QuadMesh.new()
    quad.material = paint
    return quad

func _streak() -> ArrayMesh:
    # Two crossed strips one unit long up +Y, so a streak shows from any side.
    var paint := StandardMaterial3D.new()
    paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    paint.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
    paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    paint.vertex_color_use_as_albedo = true
    paint.cull_mode = BaseMaterial3D.CULL_DISABLED
    var st := SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    for across in [Vector3(.5, 0, 0), Vector3(0, 0, .5)]:
        var corners := [-across, across, across + Vector3.UP, -across + Vector3.UP]
        for i in [0, 1, 2, 0, 2, 3]:
            st.add_vertex(corners[i])
    var mesh := st.commit()
    mesh.surface_set_material(0, paint)
    return mesh

## Throw n particles from `at` within `spread` degrees of `direction`.
func burst(at: Vector3, direction: Vector3, n: int, spread: float, speed: Vector2, lifetime: Vector2) -> void:
    var axis := direction.normalized()
    var side := axis.cross(Vector3.UP if absf(axis.y) < .95 else Vector3.RIGHT).normalized()
    for k in n:
        var i := next
        next = (next + 1) % life.size()
        var tilt := deg_to_rad(spread) * sqrt(randf())
        var heading := axis.rotated(side, tilt).rotated(axis, randf() * TAU)
        pos[i] = at
        vel[i] = heading * randf_range(speed.x, speed.y)
        age[i] = 0.
        life[i] = randf_range(lifetime.x, lifetime.y)
    _process(0.)
    set_process(true)

func _process(delta: float) -> void:
    var alive := false
    for i in life.size():
        if life[i] <= 0.:
            continue
        age[i] += delta
        var t := age[i] / life[i]
        if t >= 1.:
            life[i] = 0.
            multimesh.set_instance_transform(i, hidden)
            continue
        alive = true
        vel[i] = vel[i] * exp(-drag * delta) + pull * delta
        pos[i] += vel[i] * delta
        var fade := 1. - t
        if streaks:
            var speed := vel[i].length()
            var length := clampf(speed * .012, .006, .05)
            var up := vel[i] / maxf(speed, .001)
            var basis := Basis(Quaternion(Vector3.UP, up)) * Basis.from_scale(Vector3(.004, length, .004))
            multimesh.set_instance_transform(i, Transform3D(basis, pos[i] - up * length))
            multimesh.set_instance_color(i, Color(1., lerpf(.35, .85, fade), lerpf(.05, .45, fade), fade))
        else:
            var size := lerpf(grow.x, grow.y, 1. - (1. - t) * (1. - t))
            multimesh.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * size), pos[i]))
            multimesh.set_instance_color(i, Color(tint.r, tint.g, tint.b, tint.a * fade * minf(1., t * 12.)))
    if not alive:
        set_process(false)
