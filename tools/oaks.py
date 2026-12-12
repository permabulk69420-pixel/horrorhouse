"""Make the editable oak collections in art_source/Oaks.blend, once.

Run blender -b -t 4 --factory-startup --python-exit-code 1 -P tools/oaks.py
to regenerate the source. Normal bakes read the saved asset collections.
"""

import math
from math import atan2, cos, pi, sin, tau
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.name = "The winter garden"
Z = Vector((0, 0, 1))
# Location in the game, crown height, girth radius, first arm direction,
# prevailing lean, number of high forks and direction of a healed scar.
SITES = [
    ("Gatekeeper", -15.79, 20.95, 15.37, 0.61, 18, -42, 3, 7),
    ("The Warden", 10.137, 18.57, 15.1, 0.68, 192, 65, 3, 207),
    ("Lantern Oak", -6.28, 24.37, 13.1, 0.65, 21, 158, 3, -29),
    ("The Widow", 7.92, 25.28, 15.864, 0.58, 146, 34, 2, 167),
    ("Pilgrim", -20.61, 6.21, 17.2, 0.72, 84, 18, 4, 0),
    ("Split Crown", 19.837, 7.887, 14.66, 0.56, 178, -51, 2, None),
    ("The Crook", 22.778, 0.773, 13.78, 0.51, 152, 103, 3, -115),
    ("Belltower", -18.63, -11.3, 16.273, 0.55, -117, 201, 3, None),
    ("The Sentinel", 8.121, -18.911, 13.921, 0.63, 9, 36, 4, -119),
    ("North Wind", -1.183, -22.927, 16.713, 0.57, 68, 113, 2, -64),
]


def horizontal(a):
    return Vector((cos(a), sin(a), 0))


def material(name, image):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.location = (-360, 250)
    tex.image = bpy.data.images.load(str(Path("art", image).resolve()))
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if name == "twig":
        mat.node_tree.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 0.91
    return mat


BARK = material("oak_bark", "oak_bark.jpg")
TWIG = material("twig", "twig.png")


class Skin:
    """Tube sections with a continuous transported normal and grain along the wood."""

    def __init__(self):
        self.verts, self.faces, self.uv = [], [], []
        self.guides = []

    def branch(self, points, radii, sides, flutes=0.0, caps=False, scar=None):
        start = len(self.verts)
        dist = 0.0
        u = None
        repeats = max(0.09, radii[0] * tau / 1.22)
        if repeats > 1.0:
            repeats = round(repeats)
        for i, (p, r) in enumerate(zip(points, radii)):
            direction = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
            if u is None:
                u = direction.orthogonal().normalized()
            v = direction.cross(u).normalized()
            u = v.cross(direction)
            t = i / (len(points) - 1)
            for j in range(sides):
                angle = tau * j / sides
                ray = u * cos(angle) + v * sin(angle)
                a = angle + 0.31 * sin(t * 4)
                warp = flutes * (
                    0.079 * sin(a * 3 + t * 4) + 0.052 * sin(a * 5 - t * 3) + 0.072 * cos(a * 8 + t * 2)
                )
                if scar is not None:
                    # Sculpt an old frost split, including a raised lip around the hollow.
                    az = atan2(ray.y, ray.x) - scar + 0.15 * sin(3.6 * p.z)
                    d = math.hypot(2.0 * sin(0.5 * az) / 0.39, (p.z - 1.64) / 0.71)
                    warp += 0.185 * math.exp(-(((d - 1.0) / 0.23) ** 2)) - 0.72 * math.exp(-1.52 * d**4)
                self.verts.append(p + ray * r * (1 + warp))
            if i:
                h = dist + (p - points[i - 1]).length / 2.44
                a0 = len(self.verts) - 2 * sides
                for j in range(sides):
                    a, b = a0 + j, a0 + (j + 1) % sides
                    lo, hi = repeats * j / sides, repeats * (j + 1) / sides
                    self.faces.append((a, b, b + sides, a + sides))
                    self.uv.append(((lo, dist), (hi, dist), (hi, h), (lo, h)))
                    # Retain the original growth direction for the fused sculpt's UVs.
                    self.guides.append((points[i - 1], p, u, v, repeats, dist))
                dist = h
        if caps:
            end = len(self.verts) - sides
            for base, sign in [(start, -1), (end, 1)]:
                self.faces.append(tuple(base + j for j in range(sides)[::sign]))
                self.uv.append([(0.0, 0.0)] * sides)
                self.guides.append(self.guides[-sides])

    def spray(self, p, axis, width, tile):
        # Small twig clusters at fixed orientations in space, never billboards.
        a = len(self.verts)
        self.verts.extend([p - width, p + width, p + axis + width, p + axis - width])
        self.faces.append((a, a + 1, a + 2, a + 3))
        u, v = (tile % 2) * 0.5, (1 - tile // 2) * 0.5
        self.uv.append(
            [(u + 0.002, v + 0.001), (u + 0.498, v + 0.001), (u + 0.498, v + 0.498), (u + 0.002, v + 0.498)]
        )

    def object(self, collection, label, mat, fuse=False):
        data = bpy.data.meshes.new(label)
        data.from_pydata(self.verts, [], self.faces)
        data.update()
        ob = bpy.data.objects.new(label, data)
        collection.objects.link(ob)
        if fuse:
            self.sculpt(ob)
        data = ob.data
        data.materials.append(mat)
        uv = data.uv_layers.new(name="Grain")
        for face, coords in zip(data.polygons, self.uv):
            face.use_smooth = True
            for i, co in zip(face.loop_indices, coords):
                uv.data[i].uv = co
        data.update()
        ob.location = collection.instance_offset
        return ob

    def sculpt(self, ob):
        # Voxel union gives the roots, hollows and large forks a single skin.
        # Smooth before decimation so the silhouette, rather than the voxel
        # grid, determines where Blender keeps vertices.
        context = bpy.context
        context.view_layer.objects.active = ob
        ob.select_set(True)
        ob.data.remesh_voxel_size = 0.046
        ob.data.use_remesh_preserve_volume = True
        bpy.ops.object.voxel_remesh()
        smooth = ob.modifiers.new("Heal joints", "SMOOTH")
        smooth.factor = 0.77
        smooth.iterations = 4
        bpy.ops.object.modifier_apply(modifier=smooth.name)
        collapse = ob.modifiers.new("Retain flutes", "DECIMATE")
        collapse.ratio = min(1.0, 4280 / sum(len(f.vertices) - 2 for f in ob.data.polygons))
        collapse.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=collapse.name)
        ob.select_set(False)
        # Project around the closest pre-union guide, resolving angular wraps
        # within each triangle so seams never smear an entire bark repeat.
        source = BVHTree.FromPolygons(self.verts, self.faces)
        data = ob.data
        self.uv = []
        for face in data.polygons:
            a, b, u, v, repeat, y = self.guides[source.find_nearest(face.center)[2]]
            tangent = (b - a).normalized()
            coords = []
            for k in face.vertices:
                p = data.vertices[k].co - a
                s = atan2(v.dot(p), u.dot(p)) / tau
                if coords:
                    s += round(coords[0][0] - s)
                coords.append((s, y + tangent.dot(p) / 2.44))
            self.uv.append([(x * repeat, y) for x, y in coords])


def generate(index, site, near=True):
    name, x, z, h, radius, angle, lean, forks, scar = site
    collection = bpy.data.collections.new(name)
    scene.collection.children.link(collection)
    collection.instance_offset = (x, -z, 0.0)
    collection.asset_mark()
    collection["oak"] = index
    collection["radius"] = radius
    collection["height"] = h
    collection["foreground"] = near
    core, wood, sprays = Skin(), Skin(), Skin()
    rng = Random(4203 + index * 911 + (0 if near else 213))
    U = rng.uniform
    phase = math.radians(angle)
    tilt = horizontal(math.radians(lean))
    across = Z.cross(tilt)
    scale = h / 15.0
    # In the garden turn branches up or to the side as they approach
    # masonry. Keep each tip and its spray clear of the player routes.
    limits = []
    if near:
        for x0, x1, z0, z1 in [
            (-14.3, 14.3, -13.5, 13.2),
            (-14.25, -3.92, -23.66, 19.06),
            (13, 23, -13.3, -3.81),
        ]:
            delta = Vector((x - min(x1, max(x0, x)), min(z1, max(z0, z)) - z, 0))
            assert delta.length > 1.5
            limits.append((delta.normalized(), delta.length))

    def clear(p):
        for axis, distance in limits:
            if p.z < 13.8 and distance + axis.dot(p) < 1.48:
                return False
        if near and p.z < 4.6 and z - p.y > 12 and abs(x + p.x) < 2.8:
            return False
        return p.z > 2.15

    def spray(p, d, size):
        axis = d.normalized() * size
        if near and not clear(p + axis):
            return
        u = d.orthogonal().normalized()
        v = d.normalized().cross(u)
        a = U(0, tau)
        width = (u * cos(a) + v * sin(a)) * (size * U(0.39, 0.59))
        sprays.spray(p - axis * 0.033, axis, width, rng.choices(range(4), weights=(3, 4, 3, 2))[0])

    # Fork low, then spread into broad uneven tiers. Alternate long lantern
    # limbs, weather-broken elbows and upright fingers of the crown.
    def arm(p, d, length, count, lift, sweep):
        points = [p]
        along = d.normalized()
        side = Z.cross(along).normalized()
        beat = U(-pi, pi)
        for k in range(count):
            f = (k + 0.5) / count
            offset = sin(f * 6 + beat) * sweep + U(-0.20, 0.20)
            bend = along + side * offset + Z * (lift * (2 * f - 0.7) + U(-0.24, 0.24))
            step = length / count * U(0.78, 1.22)
            q = points[-1] + bend.normalized() * step
            if not clear(q):
                q = points[-1] + Z * step
            if not clear(q):
                break
            points.append(q)
            along = along.lerp(bend.normalized(), 0.24)
        return points

    def fork(points, k, yaw, reach, size):
        p = points[k]
        d = (p - points[k - 1]).normalized()
        n = d.orthogonal().normalized()
        d2 = (d * 0.52 + n * cos(yaw) + d.cross(n) * sin(yaw) + Z * 0.31).normalized()
        child = arm(p, d2, reach, 5 if near else 2, U(0.11, 0.76), 0.39)
        if len(child) < 2:
            return
        wood.branch(
            child, [size * (1 - 0.95 * i / (len(child) - 1)) for i in range(len(child))], 5 if near else 3
        )
        tail = child[-1] - child[-2]
        spray(child[-1], tail, U(1.15, 2.04) * scale if near else U(2.72, 4.36) * scale)
        if not near:
            spray(child[-1], tail + Z * 0.6, 3.22 * scale)
            return
        for j in range(3):
            idx = min(len(child) - 1, j + 2)
            base = child[idx]
            vec = (base - child[idx - 1]).normalized()
            cross = vec.orthogonal().normalized()
            phi = yaw + j * 2.36
            tip = vec + (cross * cos(phi) + vec.cross(cross) * sin(phi)) * 1.23
            tips = arm(base, tip, reach * U(0.31, 0.63), 3, 0.28, 0.47)
            if len(tips) < 2:
                continue
            wood.branch(
                tips,
                [max(0.014, size * 0.35) * (1 - 0.9 * i / (len(tips) - 1)) for i in range(len(tips))],
                3,
            )
            spray(tips[-1], tips[-1] - tips[-2], U(0.77, 1.59) * scale)
            if rng.random() < 0.43:
                spray(tips[-2], tip + Z * U(-0.67, 0.69), U(0.71, 1.23) * scale)

    def spine(t):
        return (
            Z * (h * t)
            + tilt * (h * t * (0.10 + 0.15 * sin(t * 11.2 - 0.94)))
            + across * (h * t * 0.10 * sin(t * 18 + phase))
        )

    if near:
        # The collar, radiating buttresses and exposed roots overlap before
        # the sculpt pass. Several roots resurface before sinking into soil.
        for j in range(9):
            a = phase + j * tau / 9 + U(-0.18, 0.18)
            ray = horizontal(a)
            transverse = Z.cross(ray)
            span = radius * U(2.93, 4.91)
            bend = U(-0.43, 0.43)
            base = radius * U(0.38, 0.66)
            path, radii = [], []
            for f, height, width in [
                (0.12, 2.1, 0.61),
                (0.30, 1.03, 1.0),
                (0.41, 0.57, 0.85),
                (0.61, 0.21, 0.61),
                (0.76, 0.11, 0.42),
                (0.9, 0.08, 0.31),
                (1.0, -0.24, 0.18),
            ]:
                path.append(
                    ray * (f * span)
                    + Z * height * radius
                    + transverse * (bend * sin(7 * f) + U(-0.08, 0.08))
                )
                radii.append(base * width)
            core.branch(path, radii, 10, 0.61, True)
        # Extra rings in the sculpt around the frost split.
        rings = [0.065 + i * 0.008 for i in range(13)]
        times = [-0.027, 0.0, 0.029, 0.06, *rings, 0.26, 0.31, 0.385, 0.426, 0.465]
        sizes = [
            1.67,
            1.49,
            1.22,
            1.1,
            *(1.1 - (f - 0.06) * 1.51 for f in rings),
            0.91,
            0.95,
            0.77,
            0.61,
            0.38,
        ]
        core.branch(
            [spine(t) for t in times],
            [radius * r for r in sizes],
            48,
            1.08,
            True,
            None if scar is None else math.radians(scar),
        )
        for j in range(3):
            a = phase + 2.28 * j + U(-0.38, 0.38)
            d = horizontal(a)
            t = U(0.145, 0.226)
            p = spine(t)
            core.branch(
                [p, p + d * radius + Z * 0.19, p + d * radius * U(1.3, 1.75) + Z * 0.38],
                [radius * 0.46, radius * 0.31, radius * 0.17],
                10,
                0.6,
                True,
            )
    else:
        wood.branch(
            [spine(t) for t in (-0.022, 0.072, 0.214, 0.32, 0.415, 0.48)],
            [radius * f for f in (1.47, 1.0, 0.97, 0.82, 0.66, 0.22)],
            6,
            0.78,
        )

    count = 9 + forks if near else 7
    for j in range(count):
        top = j >= count - forks
        step = j / max(1, count - forks)
        az = phase + 2.39996 * j + U(-0.31, 0.31)
        if top:
            az = phase + tau * (j - count + forks) / forks
        ray = horizontal(az)
        base = spine(0.416 if top else 0.211 + 0.187 * step)
        if top:
            d = ray * U(0.24, 0.65) + Z
            reach = h * U(0.48, 0.67)
            r = radius * U(0.37, 0.525)
        else:
            d = ray + Z * (0.02 + step * 0.68 + U(-0.12, 0.16))
            reach = h * U(0.35, 0.495)
            r = radius * U(0.295, 0.47)
        if j == 0 and near and index == 2:
            d, reach, r = horizontal(0.34) + Z * 0.38, 7.68, 0.345
        if j == 0 and near and index == 3:
            d, reach, r = horizontal(2.68) + Z * 0.21, 6.1, 0.315
        path = arm(base, d, reach, 10 if near else 5, U(0.17, 0.64) if not top else 0.096, U(0.23, 0.56))
        if len(path) < 5:
            continue
        n = len(path) - 1
        radii = [r * (1.0 - 0.96 * k / n) ** 0.82 * (1.0 + 0.10 * cos(2.4 * k)) for k in range(n + 1)]
        if near:
            core.branch(path[:4], radii[:4], 12, 0.68, True)
            wood.branch(path[2:], [radii[2] * 0.77] + radii[3:], 8, 0.58)
        else:
            wood.branch(path, radii, 4)
        spray(path[-1], path[-1] - path[-2], scale * (1.72 if near else 3.45))
        for k in range(5 if near else 2):
            idx = min(n, (3 if near else 2) + round(k * 1.53))
            rot = U(-0.66, 0.66) + 2.38 * k + az
            fork(path, idx, rot, reach * U(0.29, 0.49), min(radii[idx] * 0.91, r * 0.412))

    if near:
        core.object(collection, name + " • trunk", BARK, True)
    wood.object(collection, name + " • crown", BARK)
    sprays.object(collection, name + " • twigs", TWIG)
    print(name, sum(len(p.vertices) - 2 for ob in collection.objects for p in ob.data.polygons), flush=True)


for i, spec in enumerate(SITES):
    generate(i, spec)
for i in range(5):
    generate(
        i, (f"Skyline {i}", -36.0, -24.0 + i * 12, 15.0, 0.357, 62 * i, 139 * i, 2 + (i % 2), None), False
    )
bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=str(Path("art_source/Oaks.blend").resolve()), compress=True)
