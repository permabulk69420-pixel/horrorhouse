extends SceneTree

var district := "estate"
var lightmap := "light"
var estate := Node3D.new()
var file: FileAccess
var meta: Dictionary
var surfaces := {}
var rooms := {}
const SWING := preload("res://vr/swing.gd")

func read_meta():
    return JSON.parse_string(file.get_buffer(file.get_32()).get_string_from_utf8())

func vec(v: Array) -> Vector3:
    return Vector3(v[0],v[1],v[2])

func child(parent, node, label):
    node.name = label
    parent.add_child(node)
    node.owner = estate
    return node

func buffer(kind: int, count: int, stride: int):
    # Packed arrays have an eight-byte variant header followed by the raw data.
    var bytes := PackedByteArray()
    bytes.resize(8)
    bytes.encode_u32(0, kind)
    bytes.encode_u32(4, count)
    bytes.append_array(file.get_buffer(count * stride * 4))
    return bytes_to_var(bytes)

func tree_lods(arrays: Array) -> Dictionary:
    # Godot simplifies the fused Blender mesh offline. Keep a generous floor
    # so the upper branches still join the twig cards at a distance.
    var source := ImporterMesh.new()
    source.add_surface(Mesh.PRIMITIVE_TRIANGLES, arrays)
    source.generate_lods(60.0, 180.0, [])
    if source.get_surface_lod_count(0) > 0:
        # Use only the first reduction. The coarser levels lose the narrow
        # forks. The error here controls the projected size of the transition.
        var indices := source.get_surface_lod_indices(0, 0)
        if indices.size() > arrays[Mesh.ARRAY_INDEX].size() * .4:
            return {.024: indices}
    return {}

func material(key):
    if surfaces.has(key):
        return surfaces[key]
    var info = meta.materials[key]
    var m := ShaderMaterial.new()
    m.resource_name = key
    if key=="twig":
        m.shader = load("res://twig.gdshader")
        m.set_shader_parameter("twigs",load("res://art/twig.png"))
        surfaces[key] = m
        return m
    if key=="pane":
        m.shader = load("res://glass.gdshader")
        m.set_shader_parameter("dust",load("res://art/cloud.jpg"))
        surfaces[key] = m
        return m
    if key == "headland":
        m.shader = load("res://headland.gdshader")
        for pair in [["turf","soil"],["gravel","gravel"],["rock","cliff"],["relief","cliff_relief"],["shingle","shingle"]]:
            m.set_shader_parameter(pair[0],load("res://art/"+pair[1]+".jpg"))
        m.set_shader_parameter("ways",load("res://art/ways.png"))
        m.set_shader_parameter("irradiance",load("res://art/"+lightmap+".png"))
        m.set_shader_parameter("irradiance_day",load("res://art/"+lightmap+"_day.png"))
        surfaces[key] = m
        return m
    if key == "sea":
        m.shader = load("res://sea.gdshader")
        m.set_shader_parameter("ripple",load("res://art/ripple.png"))
        m.set_shader_parameter("shore",load("res://art/shore.png"))
        surfaces[key] = m
        return m
    if key in ["electric","fault"]:
        m.shader = load("res://tube.gdshader")
        var sheet := "suncrest" if district == "suncrest" else "brands"
        m.set_shader_parameter("surface",load("res://art/"+sheet+".jpg"))
        m.set_shader_parameter("failing",key == "fault")
        surfaces[key] = m
        return m
    var tex = "ivory" if key in ["glass","glow"] else key
    if key in ["bitumen","slab"]:
        m.shader = load("res://paving.gdshader")
        m.set_shader_parameter("forecourt",district == "station")
        m.set_shader_parameter("relief",load("res://art/"+key+"_relief.jpg"))
    elif key in ["fieldstone","barnwood","lawn"]:
        m.shader = load("res://landscape.gdshader")
        if key == "lawn":
            tex = "soil"
            m.set_shader_parameter("lawn",true)
            m.set_shader_parameter("gravel",load("res://art/gravel.jpg"))
            m.set_shader_parameter("track",load("res://art/track.jpg"))
        else:
            m.set_shader_parameter("relief",load("res://art/"+key+"_relief.jpg"))
    else:
        m.shader = load("res://finish.gdshader")
        m.set_shader_parameter("mode",1 if key=="glow" else (2 if key=="glass" else 0))
    if district == "suncrest":
        m.set_shader_parameter("plaza", true)
    if key == "labels": tex = "brands"
    if key == "iron": tex = "steel"
    if key in ["gilt","porcelain","crystal"]: tex = "ivory" if key != "gilt" else "steel"
    m.set_shader_parameter("surface",load("res://art/"+tex+(".png" if key=="portraits" else ".jpg")))
    m.set_shader_parameter("irradiance",load("res://art/"+lightmap+".png"))
    m.set_shader_parameter("irradiance_day",load("res://art/"+lightmap+"_day.png"))
    m.set_shader_parameter("gain",vec(info[1]))
    if not key in ["bitumen","slab"]: m.set_shader_parameter("polish",info[2])
    if key in ["gilt","porcelain","crystal","steel"]:
        m.set_shader_parameter("mode",3)
    surfaces[key] = m
    return m

func _initialize():
    var args := OS.get_cmdline_user_args()
    if args.size():
        district = args[0]
        lightmap = district + "_light"
    file = FileAccess.open("res://tools/cache/"+district+".bin",FileAccess.READ)
    estate.name = district.capitalize()
    if district in ["east", "suncrest"]:
        estate.set_meta("probes", load("res://vr/"+district+"_light.png"))
    meta = read_meta()
    var groups: Array = []
    if district == "estate":
        var vis := FileAccess.open("res://tools/cache/visibility.bin", FileAccess.READ)
        var layout: Dictionary = JSON.parse_string(vis.get_buffer(vis.get_32()).get_string_from_utf8())
        groups = layout.groups
        layout.erase("groups")
        estate.set_meta("visibility_grid", layout)
        estate.set_meta("visibility_rows", vis.get_buffer(vis.get_length() - vis.get_position()))
    var group_meshes := {}
    var surface_id := 0
    while file.get_position() < file.get_length():
        var header = read_meta()
        var room: String = header[0]
        var n := int(header[2])
        if not rooms.has(room):
            var section = child(estate,Node3D.new(),room)
            if meta.hinges.has(room):
                section.position = vec(meta.hinges[room][0])
                section.rotation.y = meta.hinges[room][1]
            if meta.get("swings", {}).has(room):
                # Wardrobe doors the hands can swing. vr/swing.gd reads this.
                section.set_meta("swing", meta.swings[room])
                section.set_script(SWING)
                section.add_to_group(&"swings", true)
            rooms[room] = section
        var zone = rooms[room]
        var group := int(groups[surface_id]) if not groups.is_empty() else 0
        surface_id += 1
        var key := room + "_" + str(group)
        if not group_meshes.has(key):
            var label := "Geometry" if not zone.has_node("Geometry") else "Geometry_" + str(group)
            var geometry = child(zone, MeshInstance3D.new(), label)
            geometry.mesh = ArrayMesh.new()
            geometry.set_meta("visibility_group", group)
            group_meshes[key] = geometry.mesh
        var mesh: ArrayMesh = group_meshes[key]
        var arrays = []
        arrays.resize(Mesh.ARRAY_MAX)
        arrays[Mesh.ARRAY_VERTEX] = buffer(TYPE_PACKED_VECTOR3_ARRAY,n,3)
        arrays[Mesh.ARRAY_NORMAL] = buffer(TYPE_PACKED_VECTOR3_ARRAY,n,3)
        arrays[Mesh.ARRAY_TEX_UV] = buffer(TYPE_PACKED_VECTOR2_ARRAY,n,2)
        arrays[Mesh.ARRAY_TEX_UV2] = buffer(TYPE_PACKED_VECTOR2_ARRAY,n,2)
        arrays[Mesh.ARRAY_COLOR] = buffer(TYPE_PACKED_COLOR_ARRAY,n,4)
        arrays[Mesh.ARRAY_INDEX] = buffer(TYPE_PACKED_INT32_ARRAY,header[3],1)
        if header[1] in ["fieldstone","barnwood","slab","bitumen"]:
            # Generate MikkTSpace once, only on the normal-mapped surfaces.
            var source := ArrayMesh.new()
            source.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
            var builder := SurfaceTool.new()
            builder.create_from(source,0)
            builder.generate_tangents()
            arrays[Mesh.ARRAY_TANGENT] = builder.commit_to_arrays()[Mesh.ARRAY_TANGENT]
        if meta.hinges.has(room):
            arrays[Mesh.ARRAY_VERTEX] = zone.transform.affine_inverse() * arrays[Mesh.ARRAY_VERTEX]
            for j in n:
                arrays[Mesh.ARRAY_NORMAL][j] = zone.basis.inverse()*arrays[Mesh.ARRAY_NORMAL][j]
        var lods := {}
        if room.begins_with("Oak") and header[1] == "oak_bark":
            lods = tree_lods(arrays)
        elif header[4] > 0:
            # Retain upholstery piping, trim and brass hardware in close views.
            lods[.014] = buffer(TYPE_PACKED_INT32_ARRAY,header[4],1)
        mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], lods)
        mesh.surface_set_material(mesh.get_surface_count()-1,material(header[1]))
    assert(groups.is_empty() or surface_id == groups.size())
    for key in meta.bodies:
        var zone = rooms[key]
        var body = child(zone,StaticBody3D.new(),"Solid")
        for shape in meta.bodies[key]:
            var box = child(body, CollisionShape3D.new(),"Box"+str(body.get_child_count()))
            box.shape = BoxShape3D.new()
            box.shape.size = vec(shape[1])
            box.transform = zone.transform.affine_inverse() * Transform3D(Basis.from_euler(Vector3(shape[3],shape[2],0.0)),vec(shape[0]))
    for ground in meta.get("collider", []):
        # Ground that boxes cannot follow.
        var body = child(estate, StaticBody3D.new(), ground[0] + "Solid")
        var hull = child(body, CollisionShape3D.new(), "Mesh")
        var points := PackedVector3Array()
        var flat := PackedFloat32Array(ground[1])
        points.resize(flat.size() / 3)
        for i in points.size():
            # Godot's front faces run clockwise. Solid only from the front.
            var j: int = i - i % 3 + [0, 2, 1][i % 3]
            points[j] = Vector3(flat[i*3], flat[i*3+1], flat[i*3+2])
        hull.shape = ConcavePolygonShape3D.new()
        hull.shape.set_faces(points)
    var halos = child(estate,MeshInstance3D.new(),"Halos")
    var st = SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    st.set_custom_format(0,SurfaceTool.CUSTOM_R_FLOAT)
    for halo in meta.halos:
        var color = halo[2]
        for uv in [Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.ZERO,Vector2.ONE,Vector2.DOWN]:
            st.set_uv(uv)
            st.set_color(Color(color[0],color[1],color[2]))
            st.set_custom(0,Color(halo[1]*2.,0.,0.))
            st.add_vertex(vec(halo[0]))
    halos.mesh = st.commit()
    halos.material_override = ShaderMaterial.new()
    halos.material_override.shader = load("res://glow.gdshader")
    halos.extra_cull_margin = 2.
    var scene := PackedScene.new()
    assert(scene.pack(estate)==OK)
    var err = ResourceSaver.save(scene,"res://art/"+district+".scn",ResourceSaver.FLAG_COMPRESS)
    print(estate.name," saved: ",error_string(err))
    estate.free()
    quit(err)
