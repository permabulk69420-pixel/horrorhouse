"""Author the Blender carriage house and garden kit. Run manually to reset the .blend."""

from contextlib import contextmanager
from itertools import product
from math import atan2, cos, hypot, pi, sin
from pathlib import Path
from random import Random

import bpy
from mathutils import Matrix, Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
root = Path.cwd()
rng = Random(1887)
tau = pi * 2
basis = Matrix.Identity(4)
X, Y, Z = (Vector(a) for a in [(1, 0, 0), (0, 1, 0), (0, 0, 1)])
to_blender = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
materials = {}
repeats = dict(
    barnwood=1.85,
    fieldstone=2.85,
    steel=0.72,
    roof=2.35,
    straw=1.47,
    iron=0.72,
    paint=1.45,
    oak=1.25,
    floor=3.10,
    stone=2.40,
    brick=2.4,
)
# Components have independent pivots and baked tints. One shader per finish at runtime.
siding = ("barnwood", (1.38, 0.79, 0.64))
board = ("barnwood", (1.14, 1.04, 0.91))
red = ("barnwood", (1.64, 0.68, 0.45))
timber = ("barnwood", (0.79, 0.73, 0.72))
trim = ("paint", (0.87, 0.91, 0.89))
sand = ("fieldstone", (1.04, 1.05, 0.99))
slate = ("roof", (0.91, 0.94, 1))
iron = ("steel", (0.37, 0.39, 0.45))
rust = ("steel", (0.81, 0.63, 0.49))
oak = ("oak", (1.14, 1.09, 1.03))
hay = ("straw", (1.47, 1.14, 0.66))
rope = ("straw", (0.86, 0.67, 0.52))
glass = ("pane", (1.0, 1.0, 1.0))
bulb = ("glow", (1.0, 0.68, 0.30))


def finish(spec):
    if spec in materials:
        return materials[spec]
    key, tint = spec
    mat = bpy.data.materials.new(key.title())
    mat["surface"], mat["tint"] = key, tint
    mat.diffuse_color = (*[min(1.0, v * 0.4) for v in tint], 1)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    if key in ["glow", "pane"]:
        shader.inputs["Base Color"].default_value = (*tint, 1)
        if key == "glow":
            shader.inputs["Emission Color"].default_value = (*tint, 1)
            shader.inputs["Emission Strength"].default_value = 3
        else:
            shader.inputs["Alpha"].default_value = 0.23
    else:
        tex = nodes.new("ShaderNodeTexImage")
        tex.location = (-650, 280)
        tex.image = bpy.data.images.load(str(root / "art" / (key + ".jpg")), check_existing=True)
        mul = nodes.new("ShaderNodeMixRGB")
        mul.location = (-295, 275)
        mul.blend_type = "MULTIPLY"
        mul.inputs[0].default_value = 1.0
        mul.inputs[2].default_value = (*tint, 1.0)
        links.new(tex.outputs[0], mul.inputs[1])
        links.new(mul.outputs[0], shader.inputs["Base Color"])
        if key in ("barnwood", "fieldstone"):
            packed = nodes.new("ShaderNodeTexImage")
            packed.location = (-925, -125)
            packed.image = bpy.data.images.load(
                str(root / "art" / (key + "_relief.jpg")), check_existing=True
            )
            packed.image.colorspace_settings.name = "Non-Color"
            channels = nodes.new("ShaderNodeSeparateColor")
            channels.location = (-619, -114)
            links.new(packed.outputs[0], channels.inputs[0])
            links.new(channels.outputs[2], shader.inputs["Roughness"])
            xy = nodes.new("ShaderNodeCombineColor")
            xy.location = (-439, -168)
            links.new(channels.outputs[0], xy.inputs[0])
            links.new(channels.outputs[1], xy.inputs[1])
            xy.inputs[2].default_value = 1.0
            normal = nodes.new("ShaderNodeNormalMap")
            normal.location = (-250, -163)
            links.new(xy.outputs[0], normal.inputs["Color"])
            links.new(normal.outputs[0], shader.inputs["Normal"])
    materials[spec] = mat
    return mat


@contextmanager
def frame(x=0, y=0, z=0, a=0):
    global basis
    last = basis
    basis = basis @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, "Y")
    yield
    basis = last


def section(name, kit="", origin=(0, 0, 0)):
    global group, basis
    group = bpy.data.collections.new(name)
    scene.collection.children.link(group)
    group["kit"] = kit
    basis = Matrix.Translation(origin)
    group.instance_offset = to_blender @ Vector(origin)


def object_at(label, location, mesh=None, rotation=None):
    ob = bpy.data.objects.new(label, mesh)
    group.objects.link(ob)
    tr = basis @ Matrix.Translation(location)
    if rotation is not None:
        tr = tr @ rotation.to_4x4()
    ob.matrix_world = to_blender @ tr @ to_blender.inverted()
    return ob


def solid(pos, size, pitch=0):
    ob = object_at("Collision", pos)
    ob.empty_display_type = "CUBE"
    ob.empty_display_size = 0.05
    ob["size"], ob["pitch"] = size, pitch
    ob.hide_set(True)


def part(label, spec, points, faces, center=(0, 0, 0), rot=None, bevel=0, lm=0, uv=None):
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata([(x, -z, y) for x, y, z in points], [], faces)
    mesh.materials.append(finish(spec))
    mesh.update()
    layer = mesh.uv_layers.new(name="Grain")
    repeat = repeats.get(spec[0], 1)
    spans = [max(axis) - min(axis) for axis in zip(*points)]
    du, dv = rng.random(), rng.random()
    for face in mesh.polygons:
        nx, nz, ny = map(abs, face.normal)
        i, j = (0, 2) if ny > max(nx, nz) else ((2, 1) if nx > nz else (0, 1))
        # The scan has vertical planks. Align the grain with the length of
        # each sleeper, rail and worktop board, including the bevel faces.
        if spec[0] == "barnwood" and spec != siding and spans[i] > spans[j]:
            i, j = j, i
        if spec == slate and j == 2:
            if len(mesh.materials) == 1:
                mesh.materials.append(finish(timber))
            if face.normal.z < 0:
                face.material_index = 1
            else:
                i, j = j, i
        for k in face.loop_indices:
            ix = mesh.loops[k].vertex_index
            v = points[ix]
            if uv:
                coord = uv[ix]
            elif spec == glass:
                coord = (0.5 + v[i] / max(1.0e-6, abs(v[i]) * 2), 0.5 + v[j] / max(0.0001, abs(v[j]) * 2))
            else:
                coord = (du + v[i] / repeat, dv + v[j] / repeat)
            layer.data[k].uv = coord
    ob = object_at(label, center, mesh, rot)
    ob["density"] = lm
    if bevel:
        edge = ob.modifiers.new("Worn edges", "BEVEL")
        edge.width = bevel
        edge.segments = 1
        edge.limit_method = "ANGLE"
        edge.angle_limit = 0.65
    return ob


sides = [(0, 3, 2, 1), (4, 5, 6, 7), (1, 2, 6, 5), (0, 4, 7, 3), (2, 3, 7, 6), (0, 1, 5, 4)]


def block(label, spec, pos, size, bevel=0, lm=0, collider=False, rot=None):
    w, h, d = [a * 0.5 for a in size]
    pts = [(x, y, z) for z in (-d, d) for x, y in [(-w, -h), (w, -h), (w, h), (-w, h)]]
    if collider:
        solid(pos, size)
    return part(label, spec, pts, sides, pos, rot, bevel, lm)


def beam(a, b, w, d=None, spec=timber, label="Oak brace", bevel=0.007):
    v = Vector(b) - Vector(a)
    y = v.normalized()
    # Keep the local Y and hence the grain along the timber.
    x = y.cross(Z if abs(y.z) < 0.99 else X).normalized()
    rot = Matrix((x, y, x.cross(y))).transposed()
    block(label, spec, (Vector(a) + Vector(b)) * 0.5, (w, v.length, d or w), bevel, rot=rot)


def roundbar(a, b, r, spec=iron, r2=None, n=10, label="Fitting"):
    v = Vector(b) - Vector(a)
    rot = Y.rotation_difference(v).to_matrix()
    pts = [
        (rad * cos(tau * i / n), h, rad * sin(tau * i / n))
        for h, rad in [(-v.length / 2, r), (v.length / 2, r if r2 is None else r2)]
        for i in range(n)
    ]
    faces = [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    faces += [tuple(range(n)), tuple(reversed(range(n, n * 2)))]
    part(label, spec, pts, faces, (Vector(a) + Vector(b)) * 0.5, rot)


def ring(center, r, t, depth, spec=iron, n=32, label="Hoop"):
    # Ring in XY, with separate inner and outer faces.
    pts = [
        (rad * cos(tau * i / n), rad * sin(tau * i / n), z)
        for i in range(n)
        for rad, z in [(r - t, -depth / 2), (r, -depth / 2), (r, depth / 2), (r - t, depth / 2)]
    ]
    faces = []
    for i, j in product(range(n), range(4)):
        b = (i + 1) % n * 4
        k = (j + 1) % 4
        faces.append((4 * i + j, b + j, b + k, 4 * i + k))
    part(label, spec, pts, faces, center)


def lantern(x, y, z, energy=6.0, reach=6.0, hang=0):
    with frame(x, y, z):
        if hang:
            roundbar((0, 0.32, 0), (0, hang, 0), 0.014)
        else:
            beam((0, 0.39, -0.45), (0, 0.39, 0.06), 0.044, 0.044, iron, "Sconce", 0)
            roundbar((0, 0.28, 0), (0, 0.396, 0), 0.022)
        # The non-shadowing housing contains the baked light.
        start = len(group.objects)
        roundbar((0, -0.20, 0), (0, 0.19, 0), 0.116, bulb, 0.151, 8, "Amber glass")
        for i in range(8):
            a = tau * i / 8
            roundbar(
                (0.115 * cos(a), -0.21, 0.115 * sin(a)),
                (0.154 * cos(a), 0.19, 0.154 * sin(a)),
                0.012,
                iron,
                n=5,
            )
        for h, t, b, c in [
            (-0.28, -0.21, 0.04, 0.155),
            (-0.21, -0.185, 0.15, 0.15),
            (0.18, 0.21, 0.196, 0.202),
            (0.21, 0.30, 0.192, 0.045),
            (0.30, 0.348, 0.045, 0.04),
        ]:
            roundbar((0, h, 0), (0, t, 0), b, iron, c, 8, "Lantern cap")
        for ob in list(group.objects)[start:]:
            ob["cast"] = False
        light = bpy.data.lights.new("Lamplight", "POINT")
        light.energy = 80 * energy
        light.color = (1.0, 0.462, 0.16)
        ob = object_at("Light", (0, 0, 0), light)
        ob["lamp"] = (energy, reach)


def sash(x, y, z, w=1.56, h=1.63):
    with frame(x, y, z):
        block("Old glass", glass, (0, 0, 0), (w, h, 0.014))
        solid((0, 0, 0), (w, h, 0.04))
        for s in [-1, 1]:
            block("Jamb", timber, (s * w / 2, 0, 0), (0.144, h + 0.16, 0.37), 0.012)
            block(
                "Stone sill" if s < 0 else "Lintel",
                trim,
                (0, s * h / 2, 0.024),
                (w + 0.28, 0.115, 0.428),
                0.009,
            )
            block("Glazing bar", trim, (s * w / 6, 0, 0), (0.046, h, 0.096), 0.004)
            block("Glazing bar", trim, (0, s * h / 6, 0), (w, 0.044, 0.105), 0.004)


def wall(length, height, openings, foot=0.53):
    """Cut the wall and its exact collision spans at the door and sash openings."""
    left = -length / 2
    for a, b, bottom, top in sorted(openings) + [(length / 2, length / 2, 0, height)]:
        for u, v, low, high in [(left, a, 0, height), (a, b, 0, bottom), (a, b, top, height)]:
            if v - u < 0.01 or high - low < 0.01:
                continue
            c = (u + v) / 2
            solid((c, (low + high) / 2, 0), (v - u, high - low, 0.24))
            if low < foot:
                block(
                    "Fieldstone footing",
                    sand,
                    (c, (low + foot) / 2, 0),
                    (v - u, foot - low, 0.352),
                    lm=0.56,
                )
                block("Drip sill", timber, (c, foot + 0.029, 0), (v - u, 0.083, 0.323), 0.007)
                low = foot
            block("Clapboards", siding, (c, (low + high) / 2, 0), (v - u, high - low, 0.24), lm=0.58)
            for i in range(round(u / 0.615), round(v / 0.615) + 1):
                x = i * 0.615
                if u + 0.045 < x < v - 0.045:
                    block(
                        "Board batten", red, (x, (low + high) / 2, 0.139), (0.062, high - low, 0.051), 0.005
                    )
        if bottom > 0.1:
            sash((a + b) / 2, (bottom + top) / 2, 0, b - a, top - bottom)
        left = b


def infill(label, points, side, steps):
    # Barycentric rows carry light past the beams on a sloping gable. A single
    # triangle samples only the three corners, all buried within the rafters.
    a, b, c = map(Vector, points)
    pts, faces = [], []
    for y in range(steps + 1):
        row = len(pts)
        for x in range(steps + 1 - y):
            pts.append(a + ((b - a) * x + (c - a) * y) / steps)
            k = row + x
            if x < steps - y:
                faces.append((k, k + 1, k + steps + 1 - y))
            if x < steps - y - 1:
                faces.append((k + 1, k + steps + 2 - y, k + steps + 1 - y))
    if (b - a).cross(c - a).z * side < 0:
        faces = [f[::-1] for f in faces]
    part(label, siding, pts, faces)


def gable(rear):
    z = -8 if rear else 8
    with frame(0, 0, z, pi if rear else 0):
        if rear:
            wall(12, 5.4, [(x - 0.84, x + 0.84, 1.03, 2.59) for x in (-3.55, 0, 3.55)])
        else:
            wall(12, 5.4, [(-2.02, 2.02, 0, 4.15), (-5.05, -3.59, 1.27, 2.98), (3.59, 5.05, 1.27, 2.98)])
            for s in [-1, 1]:
                block("Carriage post", timber, (s * 2.10, 2.09, 0.05), (0.24, 4.18, 0.56), 0.014)
                block("Post shoe", sand, (s * 2.10, 0.289, 0.06), (0.33, 0.58, 0.65), 0.017)
                beam((s * 2.09, 3.51, 0.242), (s * 1.48, 4.15, 0.242), 0.17, 0.21, board)
                lantern(s * 2.71, 2.84, 0.623, 8.2, 7.8)
                for y in [0.98, 3.32]:
                    roundbar((s * 2.09, y - 0.19, 0.35), (s * 2.09, y + 0.19, 0.35), 0.059, iron, n=12)
            block("Carriage lintel", board, (0, 4.15, 0.12), (5.38, 0.31, 0.47), 0.017, lm=0.53)
        # One continuous gable, battened above the tie beam.
        for s in [1, -1]:
            pts = [(-6, 5.4, s * 0.12), (6, 5.4, s * 0.12), (0, 9.64, s * 0.12)]
            infill("Gable end", pts, s, 21)
            beam((6 * s, 5.36, 0.21), (0, 9.61, 0.21), 0.234, 0.22, board)
            beam((6 * s, 5.24, -0.19), (0, 9.51, -0.19), 0.215, 0.25)
            for i in range(1, 10):
                h = 4.2 - i * 0.435
                if i >= 3:
                    block("Gable batten", red, (i * 0.615 * s, 5.4 + h / 2, 0.139), (0.068, h, 0.056))
            beam((3.65 * s, 5.36, 0.19), (1.65 * s, 7.625, 0.19), 0.155, 0.19, timber)
            block("Hay door jamb", board, (s * 1.51, 5.98, 0.216), (0.153, 3.049, 0.258), 0.008)
            with frame(0.692 * s, 5.938, 0.226):
                block("Loft shutter", red, (0, 0, 0), (1.354, 2.688, 0.136), 0.009, 0.54)
                for a in [-1, 1]:
                    block("Shutter rail", board, (0, a * 1.18, 0.104), (1.36, 0.159, 0.093), 0.009)
                    beam((s * 0.628, a * 1.12, 0.105), (-s * 0.628, -a * 1.12, 0.105), 0.124, 0.076, board)
                    block("Shutter iron", iron, (s * 0.44, a * 0.971, 0.11), (0.73, 0.088, 0.067), 0.006)
        for y in [4.53, 7.374]:
            block("Hay door lintel", timber, (0, y, 0.157), (3.31, 0.167, 0.34), 0.011)
        for s in [-1, 1]:
            block("Tie beam", timber, (s * 3.84, 5.34, 0.153), (4.67, 0.25, 0.31), 0.011)
        ring((0, 8.23, 0.204), 0.522, 0.087, 0.177, trim)
        roundbar((0, 8.23, 0.127), (0, 8.23, 0.172), 0.466, iron, n=32, label="Bullseye")
        for i in range(-3, 4):
            width = (0.453**2 - (i * 0.117) ** 2) ** 0.5 * 2
            block(
                "Louvre",
                timber,
                (0, 8.23 + i * 0.117, 0.216),
                (width, 0.061, 0.098),
                0.006,
                rot=Matrix.Rotation(0.5, 3, "X"),
            )
        if not rear:
            lantern(0, 5.878, 1.113, 5.885, 6.96, 1.747)
            block("Hay hoist", board, (0, 7.645, 0.722), (0.199, 0.245, 2.54), 0.013)
            for s in (-1, 1):
                beam((s * 1.48, 7.334, 0.342), (0, 7.623, 1.54), 0.112, 0.112, board)
            with frame(0, 7.35, 1.81, pi * 0.5):
                ring((0, 0, 0), 0.197, 0.045, 0.086, iron, 20, "Sheave")
                for s in (-1, 1):
                    block("Pulley cheek", iron, (0, 0.158, 0.073 * s), (0.10, 0.48, 0.04), 0.008)
                roundbar((0, 0, -0.116), (0, 0, 0.116), 0.041, rust)
                for s in [-1, 1]:
                    roundbar((s * 0.179, 0, 0), (s * 0.179, -2.12 - s * 0.24, 0), 0.024, rope)

                # A loose teardrop of rope beneath the sheave.
                def loop(t):
                    return (0.18 * cos(t), -2.12 - 0.24 * cos(t) - 0.313 * sin(t), 0)

                for i in range(10):
                    roundbar(loop(i * pi / 10), loop((i + 1) * pi / 10), 0.023, rope, n=6)


section("BarnWalls")
gable(False)
gable(True)
for s in [-1, 1]:
    with frame(6 * s, 0, 0, s * pi / 2):
        openings = (
            [(-2.81, -0.31, 0, 2.61)]
            if s == 1
            else [(x - 0.862, x + 0.862, 1.157, 2.926) for x in [-5.72, -1.94, 1.94, 5.72]]
        )
        wall(15.76, 5.4, openings)
        if s == 1:
            for x in [-2.84, -0.28]:
                block("Workshop jamb", timber, (x, 1.332, 0), (0.176, 2.664, 0.414), 0.008)
            block("Workshop threshold", board, (-1.56, 2.62, 0), (2.86, 0.177, 0.454), 0.012)
        for j in [-1, 1]:
            block("Corner", timber, (j * 7.969, 2.73, 0.017), (0.35, 5.46, 0.392), 0.011)
block(
    "Stable cobbles", ("stone", (0.83, 0.78, 0.71)), (0, -0.092, 0), (12, 0.25, 16), lm=0.7, collider=True
)

# Each leaf has an independent collection. Both stay pinned open for the static bake.
for s in [-1, 1]:
    section("BarnDoorL" if s < 0 else "BarnDoorR")
    with frame(2.09 * s, 0, 8.35, s * 1.944):
        with frame(-s * 0.985, 2.01, 0):
            block("Ledged carriage door", red, (0, 0, 0), (1.966, 3.87, 0.137), 0.012, 0.65, True)
            for k in [-1, 1]:
                for edge in [-1, 1]:
                    block("Stile", board, (edge * 0.906, 0, k * 0.082), (0.128, 3.84, 0.079), 0.009)
                for h in [-1.81, 0, 1.81]:
                    block("Rail", board, (0, h, k * 0.09), (1.79, 0.139, 0.076), 0.009)
                for b in [-1, 1]:
                    beam(
                        (s * 0.876, b * 1.776, k * 0.089),
                        (-s * 0.876, b * 0.054, k * 0.089),
                        0.137,
                        0.065,
                        board,
                    )
                for h in [-1.03, 1.31]:
                    block("Strap hinge", iron, (s * 0.365, h, k * 0.128), (1.337, 0.093, 0.045), 0.007)
                    for dx in [-0.237, 0.171, 0.68, 0.913]:
                        roundbar((s * dx, h, 0.151 * k), (s * dx, h, 0.171 * k), 0.029, rust, n=8)
                ring((-0.72 * s, -0.692, 0.151 * k), 0.136, 0.028, 0.047, rust, n=16, label="Door pull")
                roundbar((-0.72 * s, -0.574, 0.052 * k), (-0.72 * s, -0.574, 0.195 * k), 0.046, iron)

section("BarnRoof")
pitch = atan2(4.24, 6)
for s in [-1, 1]:
    block(
        "Slate roof",
        slate,
        (s * 3.34, 7.28, 0),
        (6.68 / cos(pitch), 0.186, 17.48),
        rot=Matrix.Rotation(-s * pitch, 3, "Z"),
        lm=0.34,
    )
    block("Wall plate", timber, (6 * s, 5.24, 0), (0.35, 0.294, 17.037), 0.02)
    block("Eaves fascia", trim, (6.623 * s, 4.87, 0), (0.165, 0.297, 17.52), 0.013)
    for j in [-1, 1]:
        beam((6.754 * s, 4.776, 8.768 * j), (0, 9.624, 8.768 * j), 0.247, 0.167, trim, "Bargeboard")
        beam((6.44 * s, 4.755, 8.6 * j), (0, 9.342, 8.6 * j), 0.126, 0.123, timber, "Shadow line")
    for i in range(-11, 12):
        beam((s * 6.65, 4.756, i * 0.755), (0, 9.46, i * 0.755), 0.132, 0.125, board, "Common rafter", 0)
    for j in range(1, 4):
        block("Purlin", board, (s * 1.62 * j, 9.244 - 1.145 * j, 0), (0.18, 0.221, 16.9), 0.009)
roundbar((0, 9.687, -8.87), (0, 9.687, 8.87), 0.153, iron, n=12, label="Ridge cap")

# Slatted bell-cote, swept copper cap and a crescent wind vane.
with frame(0, 9.1, -0.336):
    block("Cupola", timber, (0, 0.69, 0), (1.872, 1.9, 1.872), lm=0.35)
    for y, d in [(0.82, 2.12), (0.94, 2.032), (2.192, 2.038), (2.322, 2.29)]:
        block("Cornice", trim, (0, y, 0), (d, 0.131, d), 0.021)
    for i in range(4):
        with frame(a=pi / 2 * i):
            block("Corner post", trim, (0.895, 1.56, 0.895), (0.18, 1.23, 0.18), 0.011)
            for j in range(8):
                block(
                    "Vent",
                    board,
                    (0, 1.061 + j * 0.14, 0.954),
                    (1.664, 0.09, 0.214),
                    0.005,
                    rot=Matrix.Rotation(0.507, 3, "X"),
                )
            for y, a, h, b in [
                (2.38, 1.28, 2.66, 0.82),
                (2.66, 0.82, 3.062, 0.411),
                (3.062, 0.411, 3.822, 0.057),
            ]:
                part(
                    "Copper cap",
                    ("steel", (0.36, 0.527, 0.469)),
                    [(-a, y, a), (a, y, a), (b, h, b), (-b, h, b)],
                    [(0, 1, 2, 3)],
                )
    roundbar((0, 3.6, 0), (0, 4.96, 0), 0.046, iron, 0.016)
    roundbar((0, 3.746, 0), (0, 3.882, 0), 0.114, rust, 0.074)
    beam((-0.867, 4.396, 0), (0.873, 4.396, 0), 0.038, 0.04, iron, "Vane", 0)
    for s in [-1, 1]:
        beam((-0.81, 4.396, 0), (-0.51, 4.396 + s * 0.177, 0), 0.042, 0.041, iron, "Vane", 0)
        for x in [0.474, 0.61, 0.745]:
            beam((x, 4.396, 0), (x + 0.195, 4.396 + s * 0.235, 0), 0.081, 0.041, iron, "Vane", 0)


section("BarnFrame")
for z in [-7.68, -4.0, 0, 4.0, 7.68]:
    high = z < -2
    tie = 6.022 if high else 5.16
    block("Tie", board, (0, tie, z), (9.09 if high else 11.86, 0.282, 0.267), 0.011, 0.34)
    block("King post", timber, (0, (9.35 + tie) / 2, z), (0.245, 9.63 - tie, 0.241), 0.012)
    block("King post strap", iron, (0, tie, z), (0.269, 0.456, 0.299), 0.008)
    for s in [-1, 1]:
        block("Principal post", timber, (5.706 * s, 2.65, z), (0.312, 5.3, 0.302), 0.012, 0.39, True)
        beam((s * 5.71, 4.994, z), (0, 9.251, z), 0.231, 0.204, board, "Principal rafter")
        if not high:
            beam((s * 5.721, 3.88, z), (s * 4.412, 5.18, z), 0.19, 0.19, board, "Knee brace")
        beam((0, tie + 0.129, z), (s * 3.276, 6.812, z), 0.183, 0.176, timber)
        for h in [4.55, 4.768]:
            block("Strap", iron, (s * 5.706, h, z), (0.332, 0.087, 0.32), 0.004)
lantern(0.157, 3.639, 3.924, 9.8, 9.8, 1.524)
lantern(1.15, 2.391, -4.218, 6.9, 7.45, 0.78)

section("BarnLoft")
# Ramp and individual treads share the same rise. A 1.52 m clear stair runs up the west side.
rise, run, landing = 3.217, 6.52, -2.23
sx, floor = -4.251, 0.033
block(
    "Hayloft",
    ("floor", (1.045, 0.972, 0.87)),
    (0, 3.153, -5.055),
    (11.58, 0.194, 5.65),
    lm=0.68,
    collider=True,
)
for z in [-7.68, -6.64, -5.59, -4.54, -3.489, -2.405]:
    block("Loft joist", timber, (0, 2.958, z), (11.55, 0.209, 0.194), 0.009)
for j in range(20):
    dy, dz = rise / 20, run / 20
    y, z = floor + dy * (j + 1), landing + run - dz * (j + 0.5)
    block("Tread", board, (sx, y - 0.043, z), (1.598, 0.086, dz + 0.021), 0.009, 0.58)
    block("Riser", timber, (sx, y - 0.107, z + dz / 2 - 0.045), (1.542, 0.149, 0.068), 0.003)
angle = atan2(rise, run)
solid(
    (sx, floor + rise / 2 - 0.084 / cos(angle), landing + run / 2), (1.585, 0.168, hypot(rise, run)), angle
)
for side in [-1, 1]:
    x = sx + side * 0.801
    for h, w in [(-0.096, 0.172), (0.604, 0.063), (1.05, 0.095)]:
        beam((x, floor + h, landing + run), (x, 3.25 + h, landing), w, w, board, "Stair rail")
    for j in range(11):
        z = landing + run * j / 10
        size = 0.119 if j % 5 == 0 else 0.063
        block("Stanchion", board, (x, 3.749 - rise * j / 10, z), (size, 1.227, size), 0.006)
    solid((x, 1.632 + floor + 0.352, landing + run / 2), (0.112, 1.08, hypot(run, rise)), angle)
for x0, x1 in [(-5.758, sx - 0.801), (sx + 0.801, 5.758)]:
    for h in [3.57, 3.897, 4.297]:
        block("Loft rail", board, ((x0 + x1) * 0.5, h, -2.306), (x1 - x0, 0.081, 0.103), 0.009)
    count = round((x1 - x0) / 1.3)
    for i in range(1, count + 1):
        x = x0 + (x1 - x0) * i / count
        block("Rail post", timber, (x, 3.734, -2.306), (0.136, 1.279, 0.149), 0.011)
    solid(((x0 + x1) / 2, 3.77, -2.306), (x1 - x0, 1.08, 0.132))
lantern(1.963, 5.026, -5.51, 6.82, 7.16, 2.70)

section("Workshop")
with frame(8.4, 0, 0):
    for s in [-1, 1]:
        with frame(0, 0, 5.16 * s, 0 if s == 1 else pi):
            wall(4.8, 3.016, [(-0.862, 0.862, 0.983, 2.612)])
            v = -s * 2.4
            for side in [-1, 1]:
                pts = [(-v, 3.016, 0.12 * side), (v, 3.016, 0.12 * side), (v, 4.43, 0.12 * side)]
                infill("Lean to", pts, side, 11)
            beam((-v, 3.004, 0.163), (v, 4.43, 0.163), 0.155, 0.156, board, "Rake")
    with frame(2.4, 0, 0, pi / 2):
        wall(
            10.08,
            3.016,
            [(-3.51, -1.682, 0, 2.481), (-0.19, 1.42, 1.078, 2.517), (2.58, 4.19, 1.078, 2.517)],
        )
        for x in [-3.538, -1.658]:
            block("Door casing", timber, (x, 1.3, 0.031), (0.143, 2.6, 0.41), 0.007)
        block("Head", trim, (-2.59, 2.52, 0.038), (2.133, 0.17, 0.437), 0.009)
        lantern(-1.114, 2.236, 0.593, 5.35, 6.3)
    block(
        "Pavers",
        ("brick", (0.68, 0.697, 0.715)),
        (0, -0.05, 0),
        (4.8, 0.166, 10.32),
        lm=0.72,
        collider=True,
    )
    block(
        "Lean-to roof",
        slate,
        (0.211, 3.681, 0),
        (5.52, 0.151, 11.37),
        lm=0.43,
        rot=Matrix.Rotation(-atan2(1.414, 4.8), 3, "Z"),
    )
    for i in range(11):
        z = i * 1.104 - 5.52
        beam((-2.31, 4.274, z), (2.846, 2.75, z), 0.16, 0.155, board, "Rafter")
    block("Eave", trim, (2.847, 2.841, 0), (0.136, 0.259, 11.371), 0.012)
    block("Apron", timber, (0.092, 0.747, -4.574), (3.6, 0.215, 0.66), 0.017)
    for j in range(4):
        block("Table top", board, (0.092, 0.877, -4.896 + j * 0.241), (3.86, 0.103, 0.233), 0.009, lm=0.64)
    solid((0.092, 0.477, -4.534), (3.804, 0.906, 0.941))
    for s in [-1, 1]:
        for z in [-4.794, -4.28]:
            block("Trestle", board, (0.092 + s * 1.505, 0.451, z), (0.176, 0.812, 0.16), 0.014)
        beam((s * 1.594, 0.174, -4.28), (s * 1.003, 0.687, -4.28), 0.085)
    beam((-1.56, 0.32, -4.593), (1.66, 0.32, -4.593), 0.105)
    # Braced shelves along the west wall. Old jars and stoneware above the worktop.
    for y in [0.52, 1.077, 1.632, 2.187]:
        block("Shelf", board, (-1.976, y, -2.117), (0.561, 0.079, 3.09), 0.006, 0.533)
        for j in range(rng.randint(3, 6)):
            x, z = rng.uniform(-2.08, -1.91), -3.36 + j * 0.436 + rng.uniform(-0.064, 0.109)
            h, r = rng.uniform(0.14, 0.265), rng.uniform(0.064, 0.127)
            glaze = rng.choice([rust, ("paint", (0.91, 0.777, 0.57)), ("steel", (0.217, 0.596, 0.482))])
            neck = rng.uniform(0.041, 0.133)
            roundbar((x, y + 0.041, z), (x, y + h, z), r, glaze, r * 0.95, 14, "Stoneware")
            roundbar((x, y + h, z), (x, y + h + 0.045, z), r * 0.95, glaze, r * 0.438, 14, "Shoulder")
            roundbar((x, y + h + 0.04, z), (x, y + h + neck, z), r * 0.427, glaze, n=14)
            roundbar((x, y + h + neck - 0.014, z), (x, y + h + neck + 0.012, z), r * 0.493, iron, n=14)
    for x in [-2.189, -1.747]:
        for z in [-3.58, -0.673]:
            block("Upright", timber, (x, 1.183, z), (0.089, 2.34, 0.093), 0.005)
    solid((-1.976, 1.182, -2.123), (0.561, 2.296, 3.083))
    lantern(0.113, 2.548, -3.266, 6.44, 6.65, 1.061)
    for x, r, h in [(-1.28, 0.148, 0.261), (-0.959, 0.107, 0.191), (1.51, 0.122, 0.271)]:
        roundbar((x, 0.932, -4.631), (x, 0.932 + h, -4.631), r, rust, r * 0.91, 16, "Tin")
        roundbar((x, 0.921 + h, -4.631), (x, 0.96 + h, -4.631), r * 0.966, iron, n=16)
    for j in range(4):
        block(
            "Offcut",
            board,
            (0.587, 0.968 + j * 0.083, -4.524),
            (0.815 - j * 0.063, 0.076, 0.259),
            0.01,
            rot=Matrix.Rotation(rng.uniform(-0.178, 0.23), 3, "Y"),
        )

# Reusable models live alongside the carriage house, outside its bounds.
section("Wagon wheel", "wheel", (15, 0, 0))


def wheel():
    with frame(y=0.794):
        ring((0, 0, 0), 0.79, 0.031, 0.117, iron, 36, "Iron tyre")
        ring((0, 0, 0), 0.761, 0.092, 0.099, board, 36, "Felloe")
        for j in range(14):
            a = j * tau / 14
            roundbar(
                (0.118 * cos(a), 0.118 * sin(a), 0),
                (0.697 * cos(a), 0.697 * sin(a), 0),
                0.042,
                oak,
                0.026,
                8,
                "Turned spoke",
            )
        for a, b, r, t in [
            (-0.164, 0.164, 0.131, timber),
            (-0.146, -0.113, 0.144, iron),
            (0.114, 0.151, 0.145, iron),
            (-0.18, 0.191, 0.075, rust),
            (0.185, 0.202, 0.041, iron),
        ]:
            roundbar((0, 0, a), (0, 0, b), r, t, n=16, label="Nave")


wheel()
solid((0, 0.794, 0), (1.567, 1.58, 0.235))

section("BarnCart")
# A high-wheeled two-shaft dray pulled to the side of the central aisle.
with frame(3.719, 0.033, 4.122, -0.076):
    roundbar((-1.218, 0.794, 0), (1.218, 0.794, 0), 0.067, iron, n=12, label="Axle")
    solid((0, 0.847, 0), (2.266, 1.645, 2.324))
    for j in range(7):
        block("Wagon boards", board, ((j - 3) * 0.216, 1.037, 0), (0.212, 0.103, 2.315), 0.007)
    for side in [-1, 1]:
        with frame(side * 1.037, 0, 0, side * pi / 2):
            wheel()
        beam((side * 0.561, 0.894, -1.208), (side * 0.561, 0.894, 1.22), 0.143, 0.164, board, "Runner")
        beam((side * 0.571, 0.904, 1.16), (side * 0.477, 0.673, 3.115), 0.097, 0.117, board, "Shaft")
        roundbar((side * 0.486, 0.69, 2.956), (side * 0.464, 0.644, 3.312), 0.056, timber, 0.042, n=12)
        solid((side * 0.537, 0.792, 2.221), (0.143, 0.313, 2.142))
        block("Prop", timber, (side * 0.564, 0.478, 0.927), (0.152, 0.957, 0.14), 0.009)
        for z in [-1.046, 0, 1.046]:
            block("Stake", timber, (side * 0.799, 1.374, z), (0.086, 0.771, 0.117), 0.007)
            for y in [1.192, 1.566]:
                roundbar((side * 0.834, y, z), (side * 0.86, y, z), 0.031, rust, n=7)
        for j in range(3):
            block("Side", red, (side * 0.739, 1.196 + j * 0.182, 0), (0.062, 0.177, 2.29), 0.007)
            block("Tailboard", board, (0, 1.196 + j * 0.182, side * 1.109), (1.405, 0.172, 0.062), 0.006)
        for x in [-0.537, 0.537]:
            block("Iron stay", iron, (x, 1.392, side * 1.159), (0.081, 0.613, 0.047), 0.007)
        for y in [0.866, 0.916]:
            block("Axle bracket", iron, (side * 0.556, y, 0), (0.158, 0.045, 0.306), 0.006)


section("Coopered cask", "barrel", (17, 0, 0))
profile = [(0, 0.312), (0.162, 0.354), (0.397, 0.38), (0.608, 0.38), (0.882, 0.348), (1.016, 0.312)]
for i in range(16):
    p = []
    for h, r in profile:
        for a in [(i + 0.019) * tau / 16, (i + 0.981) * tau / 16]:
            p.append((r * cos(a), h, r * sin(a)))
    # Fit each bowed stave to the hoops. A second skin closes the seams.
    uv = [(a * 0.118 + i * 0.142, h) for h, r in profile for a in [0, 1]]
    part(
        "Stave",
        rng.choice([board, board, red, timber]),
        p,
        [(n, n + 2, n + 3, n + 1) for n in range(0, 10, 2)],
        uv=uv,
    )
for (a, r), (b, t) in zip(profile, profile[1:]):
    roundbar((0, a, 0), (0, b, 0), r - 0.007, timber, t - 0.007, 16, "Core")
for y, r, b in [(0.04, 0.339, 0.353), (0.236, 0.377, 0.388), (0.752, 0.385, 0.376), (0.917, 0.35, 0.339)]:
    roundbar((0, y, 0), (0, y + 0.051, 0), r, iron, b, 16, "Iron hoop")
roundbar((0, 1.006, 0), (0, 1.019, 0), 0.296, board, n=16, label="Head")
roundbar((0.125, 1.011, 0), (0.125, 1.043, 0), 0.034, timber, n=10, label="Bung")
solid((0, 0.514, 0), (0.66, 1.028, 0.66))

section("Bale", "bale", (19, 0, 0))
block("Hay", hay, (0, 0.316, 0), (1.24, 0.632, 0.767), 0.071, 0.48, True)
for x in [-0.36, 0.36]:
    block("Binder twine", rope, (x, 0.315, 0), (0.034, 0.652, 0.784), 0.012)
for i in range(36):
    x, z = rng.uniform(-0.51, 0.51), rng.uniform(-0.284, 0.284)
    beam(
        (x, 0.607, z),
        (x + rng.uniform(-0.16, 0.16), rng.uniform(0.634, 0.711), z + 0.064),
        0.011,
        0.011,
        hay,
        "Loose straw",
        0,
    )

section("Garden bed", "bed", (22, 0, 0))
# Ground-relative origin at the centre of a 3.2 x 1.4 metre bed.
for s in [-1, 1]:
    for j in range(3):
        block("Sleeper", board, (0, 0.081 + j * 0.162, s * 0.663), (3.196, 0.157, 0.091), 0.012, 0.55)
        block("End", timber, (s * 1.548, 0.081 + j * 0.162, 0), (0.095, 0.157, 1.23), 0.009)
    for x in [-1.443, 0, 1.443]:
        block("Stake", timber, (x, 0.293, s * 0.749), (0.122, 0.621, 0.105), 0.013)
        for h in [0.112, 0.408]:
            roundbar((x, h, s * 0.783), (x, h, s * 0.827), 0.028, rust, n=7)
block("Topsoil", ("soil", (0.47, 0.392, 0.344)), (0, 0.206, 0), (3.051, 0.408, 1.311), lm=0.67)
for i in range(7):
    block(
        "Furrow", ("soil", (0.546, 0.431, 0.348)), (0, 0.392, (i - 3) * 0.161), (2.961, 0.084, 0.144), 0.039
    )
solid((0, 0.248, 0), (3.226, 0.5, 1.478))

section("Garden pier", "pier", (25, 0, 0))
for y, w, h, m, b in [
    (0.155, 0.856, 0.31, sand, 0.033),
    (0.328, 0.756, 0.105, sand, 0.023),
    (1.406, 0.682, 2.117, sand, 0.019),
    (2.431, 0.729, 0.105, sand, 0.011),
    (2.542, 0.846, 0.135, sand, 0.023),
    (2.649, 0.771, 0.119, sand, 0.035),
]:
    block("Pier", m, (0, y, 0), (w, h, w), b, 0.385)
solid((0, 1.34, 0), (0.72, 2.68, 0.72))

section("Garden wicket", "wicket", (28, 0, 0))
for i in range(-5, 6):
    x = i * 0.15
    h = 2.12 + 0.39 * (1.0 - (x / 0.854) ** 2)
    block("Pale", board, (x, h / 2, 0), (0.145, h, 0.106), 0.011, 0.49)
for s in [-1, 1]:
    for h in [0.251, 1.85]:
        block("Rail", timber, (0, h, s * 0.089), (1.64, 0.156, 0.093), 0.012)
    beam((-0.747, 0.312, s * 0.092), (0.751, 1.806, s * 0.092), 0.144, 0.089, board)
    for y in [0.482, 1.649]:
        block("Strap", iron, (-0.451, y, 0.147 * s), (0.858, 0.081, 0.046), 0.006)
        for x in [-0.117, -0.478, -0.722]:
            roundbar((x, y, 0.162 * s), (x, y, 0.186 * s), 0.026, rust, n=7)
    ring((0.596, 1.028, 0.156 * s), 0.103, 0.024, 0.036, rust, n=16)
    roundbar((0.596, 1.111, 0.05 * s), (0.596, 1.111, 0.179 * s), 0.052, iron)
solid((0, 1.142, 0), (1.705, 2.284, 0.165))

# Use project-relative texture paths, so this file also works in a clean checkout.
bpy.context.preferences.filepaths.save_version = 0
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        view = area.spaces.active
        view.overlay.show_overlays = False
        view.shading.color_type = "TEXTURE"
        view.shading.show_cavity = True
        view.region_3d.view_distance = 24.0
        view.region_3d.view_location = (1.84, 0, 4.1)
        view.region_3d.view_rotation = Vector((-14, 25, -8)).to_track_quat("-Z", "Y")
for img in bpy.data.images:
    if img.source == "FILE":
        img.filepath = "//../art/" + Path(img.filepath).name
bpy.ops.wm.save_as_mainfile(
    filepath=str(root / "art_source/CarriageHouse.blend"), compress=True, relative_remap=False
)
