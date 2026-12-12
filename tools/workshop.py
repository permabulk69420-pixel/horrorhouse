"""Blender 4.3 background modelling workshop. Run from the project root."""

import json
from contextlib import contextmanager
from math import cos, pi, sin
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
lib = {}
gold = (1.46, 1.14, 0.64)
walnut = (0.78, 0.72, 0.68)
black = (0.18, 0.21, 0.24)
velvet = (0.62, 0.13, 0.14)
linen = (1.0, 0.92, 0.74)
ivory = (0.93, 0.96, 0.91)


def game(v):
    return (v.x, v.z, -v.y)


def blender(p):
    return (p[0], -p[2], p[1])


@contextmanager
def asset(name):
    global group
    group = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(group)
    lib[name] = []
    yield
    deps = bpy.context.evaluated_depsgraph_get()
    for ob in group.objects:
        eo = ob.evaluated_get(deps)
        mesh = eo.to_mesh()
        mesh.calc_loop_triangles()
        for tri in mesh.loop_triangles:
            points = [game(mesh.vertices[i].co) for i in tri.vertices]
            ns = [game(mesh.corner_normals[i].vector) for i in tri.loops]
            k = max(range(3), key=lambda i: abs(game(tri.normal)[i]))
            uv = [(p[0 if k != 0 else 2], -p[1 if k != 1 else 2]) for p in points]
            lib[name].append([ob["surface"], points, ns, uv, list(ob["color"]), False])
        eo.to_mesh_clear()
    print(name, len(lib[name]))


def finish(bm, mat, tint, smooth=True):
    mesh = bpy.data.meshes.new(mat)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(mat, mesh)
    ob["surface"] = mat
    ob["color"] = tint
    group.objects.link(ob)
    for f in mesh.polygons:
        f.use_smooth = smooth
    if smooth:
        ob.modifiers.new("Soft highlights", "WEIGHTED_NORMAL")
    return ob


def block(mat, t, p, d, b=0.02, tilt=0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        x, y, z = game(v.co)
        v.co = blender((x * d[0] + p[0], y * d[1] + p[1], z * d[2] + p[2] + tilt * y))
    if b:
        bmesh.ops.bevel(
            bm, geom=bm.edges[:], offset=min(*[s * 0.46 for s in d], b), segments=5, affect="EDGES"
        )
    return finish(bm, mat, t, b != 0)


def ball(mat, t, p, d, n=12):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=n, v_segments=max(5, n // 2), radius=1)
    for v in bm.verts:
        v.co = blender(tuple(a * b + c for a, b, c in zip(game(v.co), d, p)))
    finish(bm, mat, t)


def sweep(mat, t, path, n=14, flat=1):
    bm = bmesh.new()
    last = None
    for i, (x, y, z, r) in enumerate(path):
        axis = (Vector(path[min(i + 1, len(path) - 1)][:3]) - Vector(path[max(0, i - 1)][:3])).normalized()
        u = axis.cross(Vector((0, 0, 1))).normalized()
        if u.length < 0.1:
            u = Vector((1, 0, 0))
        v = axis.cross(u)
        loop = [
            bm.verts.new(
                blender(Vector((x, y, z)) + u * r * cos(a * 2 * pi / n) + v * r * flat * sin(a * 2 * pi / n))
            )
            for a in range(n)
        ]
        if last:
            for k in range(n):
                bm.faces.new((last[k - 1], last[k], loop[k], loop[k - 1]))
        else:
            bm.faces.new(loop[::-1])
        last = loop
    bm.faces.new(last)
    finish(bm, mat, t)


def post(mat, t, x, y, z, profile, n=14, flat=1):
    sweep(mat, t, [(x, y + a, z, r) for a, r in profile], n, flat)


def curl(mat, t, points, r, n=12):
    p = list(map(Vector, points))
    path = []
    for i in range(len(p) - 1):
        for k in range(6):
            a, b, c, d = p[max(0, i - 1)], p[i], p[i + 1], p[min(i + 2, len(p) - 1)]
            f = k / 6
            v = (
                2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f**3
            ) * 0.5
            path.append((*v, r))
    sweep(mat, t, path + [(*p[-1], r)], n)


def vessel(mat, tint, profile, rx=1, rz=1, lift=0, segments=40):
    """Lathe a wall that folds over the lip. The final ring faces up inside."""
    bm = bmesh.new()
    prev = None
    for y, r in profile:
        loop = []
        for a in range(segments):
            phase = a * 2 * pi / segments
            point = (rx * r * cos(phase), y + lift * max(0, y - 0.245) * cos(phase), rz * r * sin(phase))
            loop.append(bm.verts.new(blender(point)))
        if prev:
            for k in range(segments):
                bm.faces.new((prev[k - 1], prev[k], loop[k], loop[k - 1]))
        else:
            bm.faces.new(loop[::-1])
        prev = loop
    bm.faces.new(loop)
    assert all(edge.is_manifold for edge in bm.edges)
    finish(bm, mat, tint)


with asset("vase"):
    vessel(
        "porcelain",
        (0.415, 0.615, 0.794),
        [
            (0, 0.075),
            (0.022, 0.082),
            (0.05, 0.067),
            (0.109, 0.116),
            (0.152, 0.129),
            (0.207, 0.135),
            (0.26, 0.111),
            (0.29, 0.065),
            (0.33, 0.056),
            (0.36, 0.056),
            (0.38, 0.08),
            (0.394, 0.082),
            (0.402, 0.074),
            (0.402, 0.069),
            (0.392, 0.066),
            (0.386, 0.067),
            (0.36, 0.045),
            (0.325, 0.044),
            (0.288, 0.054),
            (0.252, 0.097),
            (0.205, 0.124),
            (0.142, 0.114),
            (0.062, 0.056),
        ],
    )
    for y, r in ((0.02, 0.081), (0.21, 0.135)):
        post("steel", gold, 0, y, 0, [(0, r), (0.009, r)], 32)
with asset("tub"):
    for side in (-1, 1):
        for z in (-0.231, 0.231):
            x = 0.563 * side
            post(
                "steel",
                gold,
                x,
                0,
                z,
                [
                    (0, 0.048),
                    (0.018, 0.065),
                    (0.044, 0.075),
                    (0.078, 0.05),
                    (0.123, 0.043),
                    (0.18, 0.074),
                    (0.217, 0.099),
                ],
                16,
            )
            for i in range(3):
                ball("steel", gold, (x + side * 0.041, 0.054, z + (i - 1) * 0.037), (0.053, 0.046, 0.021))
    # The rolled edge returns to the inner bowl. Both bottom faces are level.
    vessel(
        "porcelain",
        ivory,
        [
            (0.138, 0.635),
            (0.143, 0.71),
            (0.164, 0.763),
            (0.203, 0.811),
            (0.266, 0.836),
            (0.356, 0.862),
            (0.536, 0.921),
            (0.619, 0.962),
            (0.642, 0.989),
            (0.658, 1),
            (0.675, 1),
            (0.689, 0.991),
            (0.699, 0.976),
            (0.701, 0.956),
            (0.694, 0.936),
            (0.679, 0.92),
            (0.644, 0.905),
            (0.553, 0.857),
            (0.344, 0.797),
            (0.278, 0.753),
            (0.243, 0.687),
            (0.22, 0.613),
            (0.214, 0.532),
            (0.214, 0.433),
        ],
        0.958,
        0.44,
        0.237,
        80,
    )
with asset("horse"):
    for z in (-0.186, 0.186):
        curl(
            "oak",
            walnut,
            [(-0.707, 0.164, z), (-0.515, 0.086, z), (0, 0.046, z), (0.515, 0.086, z), (0.707, 0.164, z)],
            0.034,
        )
        for x in (-1, 1):
            sweep(
                "paint",
                linen,
                [
                    (0.426 * x, 0.088, z, 0.047),
                    (0.32 * x, 0.323, z * 0.85, 0.042),
                    (0.25 * x, 0.51, z * 0.55, 0.076),
                ],
            )
    ball("paint", linen, (0, 0.524, 0), (0.454, 0.159, 0.169), 20)
    sweep("paint", linen, [(0.265, 0.543, 0, 0.143), (0.264, 0.777, 0, 0.126), (0.343, 0.931, 0, 0.092)])
    ball("paint", linen, (0.451, 0.894, 0), (0.196, 0.114, 0.096))
    ball("hide", velvet, (-0.05, 0.648, 0), (0.243, 0.085, 0.2))
    for s in (-1, 1):
        ball("oak", black, (0.441, 0.931, s * 0.093), (0.022, 0.022, 0.009))
        ball("paint", linen, (0.31, 1.0, s * 0.064), (0.036, 0.085, 0.032))
    curl("oak", walnut, [(-0.341, 0.55, 0), (-0.506, 0.51, 0), (-0.576, 0.233, 0), (-0.65, 0.204, 0)], 0.047)
    for i in range(6):
        ball("oak", walnut, (0.121 + 0.006 * i * i, 0.655 + 0.059 * i, 0), (0.084, 0.078, 0.077), 8)


def furniture():
    """Evaluate the editable Blender collections in metres relative to their asset origins."""
    path = Path("art_source/Morrow.blend").resolve()
    with bpy.data.libraries.load(str(path), link=False, assets_only=True) as (source, loaded):
        loaded.collections = source.collections
    expected = {"bed", "spindle", "ironbed", "chair", "settee", "wingback", "table", "lamp"}
    missing = expected.difference(c["prop"] for c in loaded.collections)
    if missing:
        raise ValueError(f"Missing furniture in {path}: {sorted(missing)}")
    for collection in loaded.collections:
        bpy.context.scene.collection.children.link(collection)
    deps = bpy.context.evaluated_depsgraph_get()
    for collection in loaded.collections:
        name = collection["prop"]
        assert name not in lib
        lib[name] = []
        base = Matrix.Rotation(-collection.get("yaw", 0), 4, "Z") @ Matrix.Translation(
            -collection.instance_offset
        )
        for ob in collection.all_objects:
            if ob.type not in {"MESH", "CURVE"} or ob.hide_render:
                continue
            eo = ob.evaluated_get(deps)
            mesh = eo.to_mesh()
            mesh.calc_loop_triangles()
            transform = base @ eo.matrix_world
            normal = transform.to_3x3().inverted().transposed()
            points = [game(transform @ v.co) for v in mesh.vertices]
            normals = [game((normal @ n.vector).normalized()) for n in mesh.corner_normals]
            layer = mesh.uv_layers.active
            uv = [(e.uv.x, 1.0 - e.uv.y) for e in layer.data] if layer else []
            order = (0, 2, 1) if transform.is_negative else (0, 1, 2)
            for tri in mesh.loop_triangles:
                if tri.area < 1e-11:
                    continue
                mat = mesh.materials[tri.material_index]
                ps = [points[tri.vertices[i]] for i in order]
                ns = [normals[tri.loops[i]] for i in order]
                coords = [uv[tri.loops[i]] for i in order] if uv else [(x + z, -y) for x, y, z in ps]
                lib[name].append([mat["surface"], ps, ns, coords, list(mat["tint"]), bool(ob.get("detail"))])
            eo.to_mesh_clear()
        print(name, len(lib[name]), "distant", sum(not f[5] for f in lib[name]))


furniture()
Path("tools/cache").mkdir(exist_ok=True)
Path("tools/cache/props.json").write_text(json.dumps(lib))
