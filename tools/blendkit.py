"""Shared Blender authoring primitives in metres, with Y up in game space."""

from contextlib import contextmanager
from itertools import product
from math import cos, pi, sin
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
    zinc=2.5,
    enamel=1.79,
    blockwork=2.92,
    slab=3.9,
    shutter=2.4,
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
        name = "brands" if key in ("labels", "electric", "fault") else key
        tex.image = bpy.data.images.load(str(root / "art" / (name + ".jpg")), check_existing=True)
        if key in ("electric", "fault"):
            links.new(tex.outputs[0], shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value = 1.4
        mul = nodes.new("ShaderNodeMixRGB")
        mul.location = (-295, 275)
        mul.blend_type = "MULTIPLY"
        mul.inputs[0].default_value = 1.0
        mul.inputs[2].default_value = (*tint, 1.0)
        links.new(tex.outputs[0], mul.inputs[1])
        links.new(mul.outputs[0], shader.inputs["Base Color"])
        if key in ("barnwood", "fieldstone", "slab"):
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


def save(name, distance=24.0, center=(1.84, 0, 4.1)):
    # Use project-relative texture paths, so this file also works in a clean checkout.
    bpy.context.preferences.filepaths.save_version = 0
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.overlay.show_overlays = False
            view.shading.color_type = "TEXTURE"
            view.shading.show_cavity = True
            view.region_3d.view_distance = distance
            view.region_3d.view_location = center
            view.region_3d.view_rotation = Vector((-14, 25, -8)).to_track_quat("-Z", "Y")
    for img in bpy.data.images:
        if img.source == "FILE":
            img.filepath = "//../art/" + Path(img.filepath).name
    bpy.ops.wm.save_as_mainfile(
        filepath=str(root / "art_source" / name), compress=True, relative_remap=False
    )


# Smooth-shaded parts: rounded boxes, tubes, turned fittings and lofts.


def smooth(ob, angle=0.9):
    ob.data.shade_smooth()
    ob.data.set_sharp_from_angle(angle=angle)
    return ob


def rounded(label, spec, pos, size, r, seg=3, vertical=False, lm=0.0, rot=None):
    """Box with rounded edges and hardened normals, so flat faces stay flat."""
    ob = block(label, spec, pos, size, 0, lm, False, rot)
    me = ob.data
    me.shade_smooth()
    bevel = ob.modifiers.new("Rounded", "BEVEL")
    bevel.width = r
    bevel.segments = seg
    bevel.harden_normals = True
    if vertical:
        # Only the edges along game Y (Blender Z).
        # The square edges stay sharp so the top and bottom do not bend the face normals.
        weight = me.attributes.new("bevel_weight_edge", "FLOAT", "EDGE")
        sharp = me.attributes.new("sharp_edge", "BOOLEAN", "EDGE")
        for e in me.edges:
            a, b = (me.vertices[i].co for i in e.vertices)
            upright = abs(a.x - b.x) < 1e-6 and abs(a.y - b.y) < 1e-6
            weight.data[e.index].value = float(upright)
            sharp.data[e.index].value = not upright
        bevel.limit_method = "WEIGHT"
    else:
        bevel.limit_method = "ANGLE"
        bevel.angle_limit = 0.65
    return ob


def decal(uvs, x, y, z, w, h, key="labels", tint=(1.0, 1.0, 1.0), name="Decal"):
    a, b, c, d = uvs
    points = [(x - w / 2, y - h / 2, z), (x + w / 2, y - h / 2, z), (x + w / 2, y + h / 2, z), (x - w / 2, y + h / 2, z)]
    uv = [(a, 1 - d), (c, 1 - d), (c, 1 - b), (a, 1 - b)]
    ob = part(name, (key, tint), points, [(0, 1, 2, 3)], uv=uv, lm=0.71 if key == "labels" else 0)
    ob["cast"] = False
    return ob


def sweep(label, spec, path, radius, sides=12, caps=(True, True), squash=1.0, up=(0, 1, 0), M=None):
    """Tube along a polyline with continuous UVs. radius may vary per point."""
    pts = [Vector(p) for p in path]
    ref = Vector(up)
    if M is not None:
        pts = [M @ p for p in pts]
        ref = M.to_3x3() @ ref
    radii = list(radius) if isinstance(radius, (list, tuple)) else [radius] * len(pts)
    n = len(pts)
    tangents = []
    for i in range(n):
        t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        tangents.append(t.normalized() if t.length > 1e-9 else tangents[-1])
    if abs(ref.normalized().dot(tangents[0])) > 0.97:
        ref = Vector((1, 0, 0))
    normal = (ref - tangents[0] * ref.dot(tangents[0])).normalized()
    repeat = repeats.get(spec[0], 1)
    verts, uvs, faces = [], [], []
    along = 0.0
    for i, p in enumerate(pts):
        t = tangents[i]
        normal = (normal - t * normal.dot(t)).normalized()
        side = t.cross(normal)
        if i:
            along += (p - pts[i - 1]).length
        for j in range(sides + 1):
            a = 2 * pi * j / sides
            verts.append(tuple(p + radii[i] * (normal * cos(a) + side * sin(a) * squash)))
            uvs.append((2 * pi * max(radii) * j / sides / repeat, along / repeat))
            if i and j < sides:
                q = (i - 1) * (sides + 1) + j
                faces.append((q, q + 1, q + sides + 2, q + sides + 1))
    for cap, i in zip(caps, (0, n - 1)):
        if not cap or radii[i] <= 1e-6:
            continue
        start = len(verts)
        for j in range(sides):
            verts.append(verts[i * (sides + 1) + j])
            uvs.append((cos(2 * pi * j / sides) * radii[i] / repeat, sin(2 * pi * j / sides) * radii[i] / repeat))
        verts.append(tuple(pts[i]))
        uvs.append((0, 0))
        for j in range(sides):
            a, b = start + j, start + (j + 1) % sides
            faces.append((a, b, start + sides) if i else (b, a, start + sides))
    return smooth(part(label, spec, verts, faces, uv=uvs))


def lathe(label, spec, a, b, profile, sides=16, M=None, up=(0, 1, 0), caps=(True, True)):
    """Turned part between points a and b. profile: (fraction along, radius) pairs."""
    a, b = Vector(a), Vector(b)
    path = [a.lerp(b, f) for f, _ in profile]
    return sweep(label, spec, path, [r for _, r in profile], sides, caps, M=M, up=up)


def loft(label, spec, sections, sides=20, M=None, power=3.0):
    """Rounded-rectangle sections (u, width, height, v offset) along local X."""
    verts, uvs, faces = [], [], []
    repeat = repeats.get(spec[0], 1)
    for i, (u, w, h, dv) in enumerate(sections):
        for j in range(sides + 1):
            a = 2 * pi * j / sides
            c, s = cos(a), sin(a)
            # Superellipse: flat sides, round corners.
            y = h / 2 * (abs(c) ** (2 / power)) * (1 if c >= 0 else -1)
            z = w / 2 * (abs(s) ** (2 / power)) * (1 if s >= 0 else -1)
            p = Vector((u, y + dv, z))
            verts.append(tuple(M @ p if M is not None else p))
            uvs.append((j / sides * 0.2 / repeat, u / repeat))
            if i and j < sides:
                q = (i - 1) * (sides + 1) + j
                faces.append((q, q + 1, q + sides + 2, q + sides + 1))
    last = len(sections) - 1
    for i in (0, last):
        start = len(verts)
        for j in range(sides):
            verts.append(verts[i * (sides + 1) + j])
            uvs.append((0, 0))
        u, w, h, dv = sections[i]
        centre = Vector((u, dv, 0))
        verts.append(tuple(M @ centre if M is not None else centre))
        uvs.append((0, 0))
        for j in range(sides):
            a, b = start + j, start + (j + 1) % sides
            faces.append((b, a, start + sides) if i == 0 else (a, b, start + sides))
    return smooth(part(label, spec, verts, faces, uv=uvs))


def spline(ctrl, step=0.045):
    """Catmull-Rom through the control points, resampled to an even spacing."""
    p = [Vector(c) for c in ctrl]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    dense = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1 : i + 3]
        for s in range(24):
            t = s / 24
            dense.append(
                0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3)
            )
    dense.append(p[-2])
    total = sum((dense[i + 1] - dense[i]).length for i in range(len(dense) - 1))
    count = max(2, round(total / step))
    out, acc, i = [dense[0]], 0.0, 0
    for s in range(1, count):
        target = total * s / count
        while acc + (dense[i + 1] - dense[i]).length < target:
            acc += (dense[i + 1] - dense[i]).length
            i += 1
        seg = (dense[i + 1] - dense[i]).length
        out.append(dense[i].lerp(dense[i + 1], (target - acc) / seg))
    out.append(dense[-1])
    return out
