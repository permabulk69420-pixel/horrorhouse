"""Rook Fuel blending dispenser. One editable collection, instanced on both pump islands.

Game space in metres: Y is up from the island top, the two customer faces look along
+Z and -Z and each end carries one nozzle for the face beside it.
"""

from math import atan2, cos, pi, sin

import bpy
from mathutils import Matrix, Vector

import blendkit as k
from blendkit import block, frame, part, solid
from brands import part_rect, rect

red = ("enamel", (1.446, 0.193, 0.128))
door_red = ("enamel", (1.36, 0.2, 0.138))
cream = ("enamel", (1.11, 1.035, 0.876))
dark = ("enamel", (0.127, 0.155, 0.156))
charcoal = ("enamel", (0.2, 0.218, 0.224))
black = ("enamel", (0.063, 0.077, 0.078))
rubber = ("enamel", (0.042, 0.047, 0.05))
yellow = ("enamel", (1.76, 1.085, 0.196))
blue = ("enamel", (0.09, 0.668, 0.694))
metal = ("steel", (0.731, 0.774, 0.816))
alloy = ("steel", (0.95, 0.96, 0.98))
chrome = ("ivory", (0.779, 0.821, 0.838))
glass = ("pane", (1.0, 1.0, 1.0))
lcd = (0.651, 0.812, 0.615)

# Extents of the shell, used by the end fittings.
END = 0.57
HEAD_END = 0.58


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
    repeat = k.repeats.get(spec[0], 1)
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


def lathe(label, spec, a, b, profile, sides=16, M=None, up=(0, 1, 0)):
    """Turned part between points a and b. profile: (fraction along, radius) pairs."""
    a, b = Vector(a), Vector(b)
    path = [a.lerp(b, f) for f, _ in profile]
    return sweep(label, spec, path, [r for _, r in profile], sides, M=M, up=up)


def loft(label, spec, sections, sides=20, M=None, power=3.0):
    """Rounded-rectangle sections (u, width, height, v offset) along local X."""
    verts, uvs, faces = [], [], []
    repeat = k.repeats.get(spec[0], 1)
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


def nozzle_frame(origin, pitch):
    """Body axis pointing towards -X and down by pitch. Columns map nozzle (u, v, w)."""
    f = Vector((-cos(pitch), -sin(pitch), 0))
    up = Vector((-sin(pitch), cos(pitch), 0))
    side = f.cross(up)
    m = Matrix.Identity(4)
    for r in range(3):
        m[r][0], m[r][1], m[r][2], m[r][3] = f[r], up[r], side[r], origin[r]
    return m


def nozzle(M, grip):
    """Automatic nozzle in its own frame: u forward along the body, v up, rear at u = 0."""
    lathe("Nozzle swivel", chrome, (-0.052, 0, 0), (0.004, 0, 0),
          [(0, 0.0175), (0.08, 0.0195), (0.3, 0.0195), (0.38, 0.017), (0.7, 0.017), (0.78, 0.0185), (1, 0.0185)], 12, M)
    # Rubber grip sleeve over the handle, then the cast valve body.
    loft("Nozzle grip", grip, [(0.0, 0.044, 0.05, 0), (0.012, 0.05, 0.058, 0), (0.12, 0.05, 0.06, 0.002),
                               (0.142, 0.046, 0.054, 0.002)], 20, M)
    loft("Nozzle body", alloy, [(0.138, 0.044, 0.05, 0.0), (0.16, 0.054, 0.074, -0.008), (0.205, 0.058, 0.086, -0.012),
                                (0.245, 0.054, 0.078, -0.01), (0.268, 0.042, 0.05, -0.004), (0.282, 0.032, 0.034, -0.002)], 20, M)
    # Bent spout with a collar and the spring at the tip.
    bend = [Vector((0.28, -0.002, 0)), Vector((0.31, -0.002, 0)), Vector((0.345, -0.002, 0))]
    for i in range(1, 6):
        a = 0.42 * i / 5
        bend.append(Vector((0.345 + 0.11 * sin(a), -0.002 - 0.11 * (1 - cos(a)), 0)))
    direction = Vector((cos(0.42), -sin(0.42), 0))
    bend.append(bend[-1] + direction * 0.05)
    bend.append(bend[-1] + direction * 0.012)
    sweep("Spout", chrome, bend, 0.0105, 12, M=M)
    lathe("Spout collar", alloy, (0.272, -0.002, 0), (0.312, -0.002, 0), [(0, 0.019), (0.2, 0.0175), (1, 0.0145)], 12, M)
    end = bend[-1]
    lathe("Spout spring", metal, end - direction * 0.05, end - direction * 0.012,
          [(0, 0.0112), (0.15, 0.0126), (0.5, 0.0126), (0.85, 0.0126), (1, 0.0112)], 12, M)
    # Lever under the grip and the guard looping beneath it.
    lever = [(0.215, -0.04, 0), (0.17, -0.055, 0), (0.1, -0.062, 0), (0.035, -0.058, 0), (0.02, -0.052, 0)]
    sweep("Nozzle lever", metal, lever, 0.0115, 8, squash=0.4, up=(0, 0, 1), M=M)
    guard = spline([(0.24, -0.036, 0), (0.234, -0.066, 0), (0.205, -0.086, 0), (0.1, -0.091, 0),
                    (0.02, -0.083, 0), (-0.006, -0.058, 0), (-0.002, -0.03, 0)], 0.028)
    sweep("Lever guard", alloy, guard, 0.012, 8, squash=0.35, up=(0, 0, 1), M=M)


def end_fittings(grip):
    """Nozzle boot, nozzle and hose loop on the +X end, serving the +Z face."""
    z_nozzle, z_outlet = 0.15, -0.06
    block("Boot plate", charcoal, (END + 0.003, 1.03, z_nozzle), (0.006, 0.28, 0.16), 0.003)
    rounded("Nozzle boot", rubber, (END + 0.055, 1.04, z_nozzle), (0.1, 0.22, 0.12), 0.02, 3)
    rounded("Boot lip", rubber, (END + 0.06, 1.145, z_nozzle), (0.112, 0.022, 0.132), 0.008, 2)
    block("Boot mouth", ("enamel", (0.015, 0.017, 0.018)), (END + 0.06, 1.1565, z_nozzle), (0.07, 0.002, 0.09))
    M = nozzle_frame(Vector((0.838, 1.5, z_nozzle)), 0.96)
    nozzle(M, grip)
    # Overhead outlet, swivel elbow and breakaway, then the hose hanging in a loop.
    lathe("Hose outlet", chrome, (HEAD_END - 0.004, 1.74, z_outlet), (0.642, 1.74, z_outlet),
          [(0, 0.036), (0.08, 0.036), (0.1, 0.024), (0.75, 0.022), (0.8, 0.025), (1, 0.025)], 12, up=(0, 0, 1))
    elbow = [Vector((0.64, 1.74, z_outlet))]
    for i in range(1, 7):
        a = pi / 2 * i / 6
        elbow.append(Vector((0.64 + 0.045 * sin(a), 1.695 + 0.045 * cos(a), z_outlet)))
    sweep("Swivel elbow", chrome, elbow, 0.021, 12, up=(0, 0, 1))
    lathe("Breakaway", chrome, (0.685, 1.69, z_outlet), (0.685, 1.585, z_outlet),
          [(0, 0.021), (0.06, 0.026), (0.3, 0.026), (0.34, 0.0235), (0.62, 0.0235), (0.66, 0.026), (0.94, 0.026), (1, 0.019)], 12, up=(1, 0, 0))
    lathe("Breakaway band", ("enamel", (1.2, 0.17, 0.11)), (0.685, 1.6, z_outlet), (0.685, 1.588, z_outlet),
          [(0, 0.0265), (1, 0.0265)], 12, up=(1, 0, 0))
    rear = M @ Vector((-0.05, 0, 0))
    away = M @ Vector((-0.14, 0, 0))
    # The hose leaves the nozzle upwards and rolls over a 7 cm bend into the loop.
    rise = (away - rear).normalized()
    centre = away + 0.07 * Vector((rise.y, -rise.x, 0))
    start = atan2(away.y - centre.y, away.x - centre.x)
    arc = [centre + 0.07 * Vector((cos(start * (1 - i / 6)), sin(start * (1 - i / 6)), 0)) for i in range(1, 7)]
    hose = spline([rear, away, *arc,
        (1.048, 1.45, 0.146), (1.04, 1.1, 0.138), (1.005, 0.76, 0.12),
        (0.965, 0.45, 0.09), (0.895, 0.31, 0.045), (0.8, 0.295, 0.0), (0.728, 0.39, -0.04),
        (0.695, 0.65, -0.058), (0.686, 1.0, z_outlet), (0.685, 1.4, z_outlet), (0.685, 1.588, z_outlet),
    ], 0.035)
    sweep("Hose", rubber, hose, 0.0165, 10, up=(0, 0, 1))
    # Cuff where the hose meets the nozzle swivel.
    lathe("Hose cuff", black, rear, M @ Vector((-0.085, 0, 0)), [(0, 0.0195), (0.75, 0.0195), (1, 0.0172)], 12, M=None)


def face():
    """Everything on the +Z customer face."""
    zf = 0.26
    rounded("Door", door_red, (0, 0.545, zf + 0.004), (0.94, 0.8, 0.012), 0.007, 2, lm=0.95)
    decal(rect("pump"), 0, 0.7, zf + 0.0105, 0.66, 0.44, name="Pump decal")
    # Recessed vent with angled slats.
    block("Grille", ("enamel", (0.03, 0.035, 0.037)), (0, 0.255, zf + 0.0105), (0.54, 0.16, 0.002))
    for i in range(7):
        block("Louvre", dark, (0, 0.19 + i * 0.0215, zf + 0.0145), (0.52, 0.016, 0.006), 0, rot=Matrix.Rotation(-0.62, 3, "X"))
    for x in (-0.272, 0.272):
        block("Grille frame", charcoal, (x, 0.255, zf + 0.013), (0.012, 0.172, 0.008), 0.002)
    for y in (0.169, 0.341):
        block("Grille frame", charcoal, (0, y, zf + 0.013), (0.556, 0.012, 0.008), 0.002)
    lathe("Door lock", chrome, (0.41, 0.86, zf + 0.009), (0.41, 0.86, zf + 0.022),
          [(0, 0.017), (0.6, 0.017), (0.7, 0.014), (1, 0.014)], 10)
    block("Keyway", black, (0.41, 0.86, zf + 0.0222), (0.004, 0.014, 0.001))

    # Grade buttons below the unit prices on the control band.
    zb = 0.25
    for x, key, spec in [(-0.343, "b91", yellow), (-0.17, "b95", blue), (0.003, "bdsl", red)]:
        rounded("Button bezel", black, (x, 1.06, zb + 0.003), (0.146, 0.094, 0.008), 0.004, 1)
        rounded("Grade button", spec, (x, 1.06, zb + 0.011), (0.126, 0.08, 0.014), 0.007, 2)
        decal(part_rect(key), x, 1.06, zb + 0.0185, 0.108, 0.0755, name="Grade label")
    rounded("Receipt bezel", charcoal, (0.34, 1.06, zb + 0.003), (0.2, 0.05, 0.01), 0.005, 2)
    block("Receipt slot", black, (0.34, 1.06, zb + 0.0085), (0.16, 0.008, 0.002))

    # Sale display and the unit price strip, each recessed behind glass.
    zh = 0.28
    for y, w, h, t, uvs in [(1.6, 0.52, 0.347, 0.034, rect("octane")), (1.315, 0.52, 0.087, 0.02, part_rect("ppu"))]:
        x = -0.17
        block("Display back", black, (x, y, zh + 0.003), (w + 0.02, h + 0.02, 0.006))
        decal(uvs, x, y, zh + 0.0065, w, h, "electric", lcd, "Display")
        for s in (-1, 1):
            rounded("Bezel", dark, (x, y + s * (h + t) / 2, zh + 0.015), (w + 2 * t, t, 0.03), 0.006, 1)
            rounded("Bezel", dark, (x + s * (w + t) / 2, y, zh + 0.015), (t, h, 0.03), 0.006, 1)
        ob = block("Display glass", glass, (x, y, zh + 0.024), (w, h, 0.003))
        ob["cast"] = False

    # Card terminal with a privacy hood.
    rounded("Card terminal", charcoal, (0.34, 1.5, zh + 0.03), (0.25, 0.42, 0.06), 0.016, 3)
    decal(rect("pay"), 0.34, 1.48, zh + 0.0605, 0.21, 0.21, name="Keypad")
    rounded("Privacy hood", charcoal, (0.34, 1.716, zh + 0.06), (0.27, 0.016, 0.12), 0.006, 2)
    for s in (-1, 1):
        rounded("Hood cheek", charcoal, (0.34 + s * 0.128, 1.648, zh + 0.074), (0.014, 0.12, 0.09), 0.004, 1)
    block("Card slot", black, (0.34, 1.33, zh + 0.0605), (0.1, 0.009, 0.002))
    rounded("Card lip", chrome, (0.34, 1.322, zh + 0.063), (0.12, 0.008, 0.008), 0.003, 2)

    # Lightbox on the crown.
    rounded("Lightbox", black, (0, 2.0, 0.315), (0.44, 0.18, 0.05), 0.012, 2)
    decal(rect("wing"), 0, 2.0, 0.3405, 0.32, 0.16, "electric", (0.967, 0.841, 0.732), "Crown logo")


def build(origin=(-1.5, 0.0, -26.0)):
    """Create the editable Dispenser collection away from the forecourt and return it."""
    keep = getattr(k, "group", None), k.basis
    master = bpy.data.collections.new("Dispenser")
    k.scene.collection.children.link(master)
    master.instance_offset = k.to_blender @ Vector(origin)
    k.group, k.basis = master, Matrix.Translation(origin)

    rounded("Plinth", metal, (0, 0.045, 0), (1.2, 0.09, 0.58), 0.012, 2, lm=0.5)
    rounded("Hydraulic cabinet", red, (0, 0.545, 0), (2 * END, 0.91, 0.52), 0.045, 3, True, 0.95)
    rounded("Control band", charcoal, (0, 1.06, 0), (1.1, 0.12, 0.5), 0.04, 3, True, 0.8)
    for y, w, d in [(1.0055, 1.152, 0.532), (1.1155, 1.172, 0.572)]:
        rounded("Trim", chrome, (0, y, 0), (w, 0.011, d), 0.045, 3, True)
    rounded("Head unit", cream, (0, 1.48, 0), (2 * HEAD_END, 0.72, 0.56), 0.05, 3, True, 0.95)
    rounded("Crown band", red, (0, 1.865, 0), (1.2, 0.05, 0.6), 0.055, 3, True, 0.6)
    rounded("Crown", cream, (0, 2.005, 0), (1.26, 0.23, 0.66), 0.035, 3, lm=0.9)
    solid((0, 1.06, 0), (1.18, 2.12, 0.58))
    for a, grip in [(0, blue), (pi, yellow)]:
        with frame(a=a):
            face()
            end_fittings(grip)
            with frame(END + 0.0015, 0, 0, pi / 2):
                decal(part_rect("safety"), -0.03, 0.55, 0, 0.33, 0.19, name="Safety decal")

    k.group, k.basis = keep
    return master


def place(master, label="Dispenser"):
    """Instance the dispenser at the current frame."""
    ob = k.object_at(label, (0, 0, 0))
    ob.instance_type = "COLLECTION"
    ob.instance_collection = master
    ob.empty_display_size = 0.3
    return ob
