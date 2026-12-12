extends MeshInstance3D
# A single draw of slow-moving dust in the pools of lamplight.
func _ready() -> void:
    var st := SurfaceTool.new()
    var rng := RandomNumberGenerator.new()
    rng.seed = 1859
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    for lamp in [Vector3(0,3.7,1.7),Vector3(0,5.4,-7.3),Vector3(-11.3,1.4,6),
            Vector3(-9.6,1.4,-3.7),Vector3(9,1.7,4.5),Vector3(9,1.6,-4.4),
            Vector3(-11.8,5.3,7.8),Vector3(11,5.3,5.1),Vector3(9,5.3,-5.7),Vector3(0,1.4,10)]:
        for i in 130:
            var point: Vector3 = lamp + Vector3(rng.randf_range(-1.6,1.6),rng.randf_range(-1.2,1.2),rng.randf_range(-1.55,1.55))
            for uv in [Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.ZERO,Vector2.ONE,Vector2.DOWN]:
                st.set_uv(uv)
                st.add_vertex(point)
    mesh = st.commit()
    var specks := ShaderMaterial.new()
    specks.shader = preload("res://motes.gdshader")
    material_override = specks
