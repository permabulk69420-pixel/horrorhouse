"""Blender 4.3 background modelling workshop. Run from the project root."""

import json
from contextlib import contextmanager
from math import cos, pi, sin
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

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
            lib[name].append([ob["surface"], points, ns, uv, list(ob["color"])])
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


leg = [
    (0, 0.026),
    (0.025, 0.035),
    (0.05, 0.021),
    (0.22, 0.027),
    (0.27, 0.044),
    (0.31, 0.026),
    (0.34, 0.045),
    (0.41, 0.04),
]
with asset("chair"):
    for side in (-1, 1):
        for z in (-0.21, 0.21):
            post("oak", walnut, side * 0.21, 0, z, leg, 8)
        curl(
            "oak",
            walnut,
            [
                (side * 0.21, 0.38, -0.21),
                (side * 0.23, 0.65, -0.24),
                (side * 0.215, 1.0, -0.3),
                (side * 0.26, 1.09, -0.32),
            ],
            0.032,
        )
        ball("steel", gold, (side * 0.26, 1.09, -0.32), (0.04, 0.04, 0.04), 8)
    block("oak", walnut, (0, 0.414, 0), (0.53, 0.085, 0.52))
    block("hide", velvet, (0, 0.475, 0), (0.5, 0.09, 0.50), 0.044)
    block("oak", walnut, (0, 0.84, -0.278), (0.41, 0.415, 0.055), 0.024, -0.075)
    block("hide", velvet, (0, 0.84, -0.247), (0.36, 0.36, 0.06), 0.028, -0.075)
    curl(
        "oak",
        walnut,
        [
            (-0.23, 1.0, -0.31),
            (-0.15, 1.07, -0.31),
            (0, 1.12, -0.31),
            (0.15, 1.07, -0.31),
            (0.23, 1.0, -0.31),
        ],
        0.041,
    )
    for i in range(-1, 2):
        for j in range(-1, 2):
            ball("steel", gold, (0.107 * i, 0.84 + 0.105 * j, -0.216 - 0.022 * j), (0.012, 0.012, 0.008), 8)


def couch(n):
    w = 0.62 * n
    for s in (-1, 1):
        for z in (-0.32, 0.32):
            post("oak", walnut, s * w * 0.5, 0, z, [(0, 0.046), (0.06, 0.04), (0.11, 0.073), (0.17, 0.05)], 8)
        block("hide", velvet, (s * (w * 0.5 + 0.1), 0.495, 0), (0.215, 0.51, 0.875), 0.099)
        block("hide", velvet, (s * (w * 0.5 + 0.105), 0.733, -0.01), (0.293, 0.195, 0.94), 0.096)
        ball("oak", walnut, (s * (w * 0.5 + 0.105), 0.715, 0.462), (0.098, 0.093, 0.022))
        ball("steel", gold, (s * (w * 0.5 + 0.105), 0.715, 0.481), (0.04, 0.04, 0.012))
    block("oak", walnut, (0, 0.17, 0), (w + 0.36, 0.104, 0.84))
    block("hide", velvet, (0, 0.272, 0), (w + 0.38, 0.168, 0.875), 0.056)
    block("hide", velvet, (0, 0.688, -0.356), (w + 0.38, 0.78, 0.234), 0.11, -0.142)
    for i in range(n):
        x = 0.62 * (i - (n - 1) / 2)
        block("hide", velvet, (x, 0.401, 0.087), (0.618, 0.16, 0.73), 0.078)
    for i in range(n * 4):
        x = (i - (n * 4 - 1) / 2) * 0.154
        for j in range(3):
            y = 0.545 + j * 0.18 + (0.058 if i % 2 else 0)
            z = -0.235 - (y - 0.68) * 0.18
            ball("hide", (0.37, 0.08, 0.08), (x, y, z), (0.021, 0.021, 0.013), 8)
        ball("steel", gold, (x, 0.29, 0.44), (0.012, 0.012, 0.008), 8)
    curl(
        "oak",
        walnut,
        [
            (-w * 0.5 - 0.1, 0.935, -0.43),
            (-w * 0.48, 1.054, -0.43),
            (0, 1.124, -0.43),
            (w * 0.48, 1.054, -0.43),
            (w * 0.5 + 0.1, 0.935, -0.43),
        ],
        0.042,
    )


with asset("settee"):
    couch(3)
with asset("wingback"):
    couch(1)
with asset("lamp"):
    post(
        "steel",
        gold,
        0,
        0,
        0,
        [
            (0, 0.12),
            (0.033, 0.125),
            (0.05, 0.078),
            (0.08, 0.06),
            (0.13, 0.04),
            (0.175, 0.087),
            (0.22, 0.097),
            (0.29, 0.054),
            (0.34, 0.024),
            (0.43, 0.018),
        ],
        16,
    )
    post("glow", (1, 0.705, 0.37), 0, 0, 0, [(0.375, 0.23), (0.395, 0.222), (0.585, 0.13), (0.635, 0.12)], 24)
    for y, r in ((0.38, 0.23), (0.628, 0.121)):
        post("steel", gold, 0, y, 0, [(0, r), (0.013, r)], 24)
    for k in range(10):
        a = k * pi / 5
        sweep(
            "steel",
            gold,
            [(cos(a) * 0.231, 0.38, sin(a) * 0.231, 0.003), (cos(a) * 0.12, 0.633, sin(a) * 0.12, 0.003)],
            5,
        )
    ball("steel", gold, (0, 0.666, 0), (0.026, 0.04, 0.026))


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
with asset("bed"):
    for s in (-1, 1):
        for z in (-1.087, 1.087):
            post(
                "oak",
                walnut,
                s * 0.909,
                0,
                z,
                [
                    (0, 0.076),
                    (0.06, 0.081),
                    (0.12, 0.055),
                    (0.28, 0.086),
                    (0.78, 0.088),
                    (0.85, 0.058),
                    (0.9, 0.084),
                    (0.95, 0.045),
                    (1.1, 0.07),
                    (1.18, 0.046),
                    (2.09, 0.041),
                    (2.16, 0.074),
                    (2.22, 0.048),
                    (2.3, 0.083),
                    (2.36, 0.081),
                ],
                12,
            )
            ball("steel", gold, (s * 0.909, 2.445, z), (0.065, 0.114, 0.065))
        block("oak", walnut, (s * 0.913, 2.32, 0), (0.096, 0.095, 2.24))
        block("oak", walnut, (0, 2.32, s * 1.08), (1.86, 0.095, 0.095))
    block("oak", walnut, (0, 0.345, 0), (1.9, 0.224, 2.2))
    block("oak", walnut, (0, 0.96, -1.09), (1.82, 1.21, 0.12), 0.055)
    block("hide", velvet, (0, 1.125, -1.024), (1.63, 0.724, 0.129), 0.062)
    for j in (-1, 1):
        block("cloth", linen, (j * 0.42, 0.727, -0.736), (0.817, 0.245, 0.526), 0.12, -0.135)
    block("cloth", linen, (0, 0.52, 0), (1.801, 0.237, 2.115), 0.106)
    block("cloth", (0.54, 0.375, 0.253), (0, 0.573, 0.323), (1.927, 0.236, 1.459), 0.116)
    block("cloth", linen, (0, 0.704, -0.305), (1.876, 0.066, 0.256), 0.032)
    block("oak", walnut, (0, 0.575, 1.085), (1.85, 0.586, 0.103))
    for side in (-1, 1):
        curl(
            "oak",
            walnut,
            [
                (0, 1.796, -1.09),
                (0.27 * side, 1.733, -1.09),
                (0.56 * side, 1.575, -1.09),
                (0.91 * side, 1.536, -1.09),
            ],
            0.06,
        )
    ball("oak", walnut, (0, 1.57, -1.091), (0.45, 0.226, 0.067), 20)
    ball("steel", gold, (0, 1.616, -1.018), (0.14, 0.116, 0.025))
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
with asset("table"):
    for s in (-1, 1):
        for j in (-1, 1):
            curl(
                "oak",
                walnut,
                [
                    (0, 0.305, 0),
                    (s * 0.124, 0.126, j * 0.124),
                    (s * 0.212, 0.095, j * 0.212),
                    (s * 0.231, 0.038, j * 0.231),
                ],
                0.036,
            )
    post(
        "oak",
        walnut,
        0,
        0,
        0,
        [
            (0.126, 0.048),
            (0.227, 0.091),
            (0.281, 0.073),
            (0.319, 0.098),
            (0.39, 0.045),
            (0.461, 0.076),
            (0.531, 0.087),
            (0.582, 0.038),
            (0.652, 0.082),
            (0.696, 0.086),
        ],
        14,
    )
    post("oak", walnut, 0, 0, 0, [(0.65, 0.34), (0.678, 0.364), (0.709, 0.41), (0.736, 0.406)], 30)
# Less formal rooms use a spindle double and a narrow iron bedstead.
for name, width, timber in [("spindle", 1.74, True), ("ironbed", 1.14, False)]:
    with asset(name):
        finish_mat = "oak" if timber else "steel"
        tint = walnut if timber else black
        for x in (-width * 0.5, width * 0.5):
            block(finish_mat, tint, (x, 0.324, 0), (0.052, 0.154, 2.016), 0.013)
            for z in (-1.014, 1.014):
                h = 1.37 if z < 0 else 0.819
                post(
                    finish_mat,
                    tint,
                    x,
                    0,
                    z,
                    [
                        (0, 0.043),
                        (0.067, 0.053),
                        (0.143, 0.038),
                        (0.393, 0.042),
                        (0.436, 0.049),
                        (0.489, 0.032),
                        (h - 0.132, 0.028),
                        (h - 0.088, 0.044),
                        (h, 0.037),
                    ],
                )
                ball("steel", gold, (x, h + 0.033, z), (0.061, 0.061, 0.061))
        for z in (-1.014, 1.014):
            h = 1.31 if z < 0 else 0.776
            arch = [
                (width * (i / 12 - 0.5), h + (0.163 if z < 0 else 0.089) * sin(pi * i / 12), z, 0.037)
                for i in range(13)
            ]
            sweep(finish_mat, tint, arch)
            block(finish_mat, tint, (0, 0.464, z), (width, 0.083, 0.068), 0.018)
            for i in range(1, 12):
                x, y, _, _ = arch[i]
                post(
                    finish_mat,
                    tint,
                    x,
                    0,
                    z,
                    [
                        (0.46, 0.016),
                        (0.59, 0.018),
                        (0.6, 0.026),
                        (0.65, 0.019),
                        (y - 0.045, 0.015),
                        (y, 0.021),
                    ],
                    10,
                )
        block("cloth", linen, (0, 0.439, 0), (width - 0.021, 0.232, 1.986), 0.091)
        for s in [-1, 1] if timber else [0]:
            ball("ivory", linen, (width * 0.248 * s, 0.633, -0.683), (0.392, 0.124, 0.249), 20)
        block("cloth", velvet, (0, 0.549, 0.314), (width + 0.063, 0.152, 1.407), 0.074)
        block("ivory", linen, (0, 0.631, -0.302), (width + 0.057, 0.051, 0.173), 0.022)
        for s in (-1, 1):
            for i in range(12):
                block(
                    "cloth",
                    velvet,
                    (s * (width / 2 + 0.016), 0.423 + 0.022 * cos(i * 3), -0.307 + i * 0.113),
                    (0.064, 0.329, 0.137),
                    0.032,
                )

Path("tools/cache").mkdir(exist_ok=True)
Path("tools/cache/props.json").write_text(json.dumps(lib))
