extends Node3D
## Reusable, short-lived world-space arcade effects. No dynamic shadow lights.
const Ribbon := preload("ribbon.gd")
const CUES := [preload("audio/kite.wav"), preload("audio/jackal.wav")]
var trace := Ribbon.new(Color("ffb362"), .003, .022)
var spark := MeshInstance3D.new()
var flash := MeshInstance3D.new()
var sound := AudioStreamPlayer3D.new()
var age := 0.
var gain := 1.

func _ready() -> void:
    top_level = true
    global_transform = Transform3D.IDENTITY
    add_child(trace)
    add_child(spark)
    add_child(flash)
    add_child(sound)
    sound.max_polyphony = 4
    sound.max_distance = 32.
    sound.volume_db = -7.
    var light := StandardMaterial3D.new()
    light.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    light.albedo_color = Color("fff2b7")
    light.cull_mode = BaseMaterial3D.CULL_DISABLED
    var burst := ImmediateMesh.new()
    burst.surface_begin(Mesh.PRIMITIVE_TRIANGLES, light)
    for i in 11:
        var spoke := Vector3.RIGHT.rotated(Vector3.FORWARD, i*TAU/11.)
        var edge := spoke.cross(Vector3.FORWARD)*.005
        burst.surface_add_vertex(spoke*.014 + edge)
        burst.surface_add_vertex(spoke*(.053 + .076*absf(sin(i*9.7))) + Vector3.BACK*.038)
        burst.surface_add_vertex(spoke*.014 - edge)
    burst.surface_end()
    spark.mesh = burst
    var core := SphereMesh.new()
    core.radius = .032
    core.height = .064
    core.radial_segments = 10
    core.rings = 5
    core.material = light
    flash.mesh = core
    for piece in [spark, flash]:
        piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    hide()
    set_process(false)

func play(kind: int, start: Vector3, destination: Vector3, normal: Vector3) -> void:
    age = 0.
    gain = 1. + kind*.35
    show()
    set_process(true)
    sound.position = start
    if sound.stream != CUES[kind]:
        sound.stream = CUES[kind]
    sound.pitch_scale = randf_range(.96, 1.04)
    if DisplayServer.get_name() != "headless":
        sound.play()
    trace.connect_points(start, destination)
    flash.position = start
    spark.visible = normal.length_squared() > .5
    if spark.visible:
        spark.position = destination + normal*.009
        spark.basis = Basis(Quaternion(Vector3.BACK, normal.normalized()))
        spark.rotate_object_local(Vector3.BACK, randf()*TAU)
    _process(0.)

func _process(delta: float) -> void:
    age += delta
    flash.visible = age < .042
    flash.scale = Vector3.ONE * gain * maxf(.01, 1. - age/.042)
    if age > .048:
        trace.hide()
    spark.scale = Vector3.ONE * gain * maxf(.01, sin(minf(1., age/.15) * PI))
    if age >= .15:
        hide()
        set_process(false)
