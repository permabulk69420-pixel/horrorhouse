"""Models of the finds, the reload parts and the belt.

Run from the project root: blender --background --factory-startup --python tools/finds.py
Writes art_source/Finds.blend and one GLB per model to vr/props/finds. Every model shares
the atlas from tools/finds_art.py. Game space: metres, Y up. An item's origin is where the
hand grips it, in the frame of the hand: -Z points ahead and +Y up.
"""

import sys
from math import atan2, cos, hypot, pi, sin
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path.cwd() / "tools"))
from finds_art import rect

OUT = Path("vr/props/finds")


class Model:
    """Triangles and quads with atlas UVs. Points are in game space."""

    def __init__(self):
        self.v, self.f, self.uv, self.soft = [], [], [], []

    def face(self, points, uv, soft=False):
        i = len(self.v)
        self.v += [tuple(p) for p in points]
        self.f.append(tuple(range(i, i + len(points))))
        self.uv.append(uv)
        self.soft.append(soft)

    def quad(self, tile, a, b, c, d, soft=False, crop=(0, 0, 1, 1)):
        """Corners from the bottom left, anticlockwise from outside."""
        u0, v0, u1, v1 = rect(tile)
        at = lambda s, t: (u0 + (u1 - u0) * s, v0 + (v1 - v0) * t)
        x0, y0, x1, y1 = crop
        self.face((a, b, c, d), (at(x0, y1), at(x1, y1), at(x1, y0), at(x0, y0)), soft)

    def turn(self, m):
        self.v = [tuple(m @ Vector(p)) for p in self.v]
        return self

    def add(self, other):
        n = len(self.v)
        self.v += other.v
        self.f += [tuple(i + n for i in f) for f in other.f]
        self.uv += other.uv
        self.soft += other.soft
        return self

    def lathe(self, tile, rings, n=20, crop=(0, 0, 1, 1), soft=True, wind=1):
        """Rings of (radius, y, v): v runs down the tile, u once round."""
        u0, v0, u1, v1 = rect(tile)
        for (r0, y0, t0), (r1, y1, t1) in zip(rings, rings[1:]):
            for i in range(n):
                a, b = 2 * pi * i / n, 2 * pi * (i + 1) / n
                s0, s1 = (crop[0] + (crop[2] - crop[0]) * k / n for k in (i, i + 1))
                p = [(r0 * sin(a), y0, r0 * cos(a)), (r0 * sin(b), y0, r0 * cos(b)),
                     (r1 * sin(b), y1, r1 * cos(b)), (r1 * sin(a), y1, r1 * cos(a))]
                w = [(u0 + (u1 - u0) * s, v0 + (v1 - v0) * t) for s, t in ((s0, t0), (s1, t0), (s1, t1), (s0, t1))]
                if r0 < 1e-6:
                    p, w = p[1:], w[1:]
                elif r1 < 1e-6:
                    p, w = p[:3], w[:3]
                if wind < 0:
                    p, w = p[::-1], w[::-1]
                self.face(p, w, soft)
        return self

    def disc(self, tile, r, y, up=1, n=20, inner=0.0):
        """A flat round end mapped from the middle of a square tile."""
        u0, v0, u1, v1 = rect(tile)
        for i in range(n):
            a, b = 2 * pi * i / n, 2 * pi * (i + 1) / n
            p = [(0, y, 0), (r * sin(a), y, r * cos(a)), (r * sin(b), y, r * cos(b))]
            w = [((u0 + u1) / 2 + (u1 - u0) / 2 * x / r, (v0 + v1) / 2 + (v1 - v0) / 2 * z / r) for x, _, z in p]
            if up < 0:
                p, w = p[::-1], w[::-1]
            self.face(p, w)
        return self

    def block(self, centre, size, front, side, top, bottom, bevel=0.0012):
        """A box with front on +-X, side on +-Z and eased vertical edges."""
        x, y, z = (k / 2 for k in size)
        b = bevel
        cx, cy, cz = centre
        P = lambda i, j, k: (cx + i, cy + j, cz + k)
        self.quad(front, P(x, -y, z - b), P(x, -y, b - z), P(x, y, b - z), P(x, y, z - b))
        self.quad(front, P(-x, -y, b - z), P(-x, -y, z - b), P(-x, y, z - b), P(-x, y, b - z))
        self.quad(side, P(b - x, -y, z), P(x - b, -y, z), P(x - b, y, z), P(b - x, y, z))
        self.quad(side, P(x - b, -y, -z), P(b - x, -y, -z), P(b - x, y, -z), P(x - b, y, -z))
        e = (0.0, 0.0, 0.03, 1.0)
        self.quad(front, P(x - b, -y, z), P(x, -y, z - b), P(x, y, z - b), P(x - b, y, z), crop=e)
        self.quad(front, P(x, -y, b - z), P(x - b, -y, -z), P(x - b, y, -z), P(x, y, b - z), crop=e)
        self.quad(front, P(b - x, -y, -z), P(-x, -y, b - z), P(-x, y, b - z), P(b - x, y, -z), crop=e)
        self.quad(front, P(-x, -y, z - b), P(b - x, -y, z), P(b - x, y, z), P(-x, y, z - b), crop=e)
        if top:
            self.quad(top, P(-x, y, z), P(x, y, z), P(x, y, -z), P(-x, y, -z))
        if bottom:
            self.quad(bottom, P(-x, -y, -z), P(x, -y, -z), P(x, -y, z), P(-x, -y, z))
        return self


def cartridge(r, base, rise, n=10):
    """The brass head of a round standing in a box, primer up."""
    m = Model()
    m.lathe("brass", [(r, base, 0.6), (r, base + rise - 0.0006, 0.2), (r - 0.0006, base + rise, 0.1)], n)
    return m.disc("primer", r - 0.0006, base + rise, 1, n)


def open_box(size, wall, front, side, inside, flap):
    """A card box with its lid tucked back, wall thickness and a tray inside."""
    x, y, z = (k / 2 for k in size)
    m = Model().block((0, 0, 0), size, front, side, None, "kraft")
    ix, iz, floor = x - wall, z - wall, y - 0.011
    # Rim, inner walls and the tray's top.
    for s in (-1, 1):
        a = [(s * x, y, z), (s * x, y, -z), (s * ix, y, -iz), (s * ix, y, iz)]
        m.quad("kraft", *(a if s > 0 else a[::-1]))
        a = [(-x, y, s * z), (x, y, s * z), (ix, y, s * iz), (-ix, y, s * iz)]
        m.quad("kraft", *(a if s > 0 else a[::-1]))
        a = [(s * ix, floor, -iz), (s * ix, floor, iz), (s * ix, y, iz), (s * ix, y, -iz)]
        m.quad("kraft", *(a if s > 0 else a[::-1]))
        a = [(ix, floor, s * iz), (-ix, floor, s * iz), (-ix, y, s * iz), (ix, y, s * iz)]
        m.quad("kraft", *(a if s > 0 else a[::-1]))
    m.quad(inside, (-ix, floor, iz), (ix, floor, iz), (ix, floor, -iz), (-ix, floor, -iz))
    # The lid folds back over the left side.
    t = flap
    a, b = Vector((-x, y, 0)), Vector((-x - t * sin(0.5), y + t * cos(0.5), 0))
    up = Vector((cos(0.5), sin(0.5), 0)) * 0.0008
    zed = Vector((0, 0, z - 0.001))
    m.quad(front, a - zed + up, a + zed + up, b + zed + up, b - zed + up, crop=(0, 0, 1, 0.3))
    m.quad("kraft", a + zed - up, a - zed - up, b - zed - up, b + zed - up)
    return m, floor


def rounds():
    m, floor = open_box((0.04, 0.062, 0.096), 0.0012, "rounds_front", "rounds_side", "tray", 0.038)
    for i in range(5):
        for s in (-1, 1):
            m.add(cartridge(0.0062, floor, 0.0045, 8).turn(Matrix.Translation((s * 0.0088, 0, (i - 2) * 0.0176))))
    return m


def shells():
    m, floor = open_box((0.05, 0.066, 0.078), 0.0012, "shells_front", "shells_side", "tray", 0.044)
    for i, (px, pz) in enumerate([(-0.0118, -0.0245), (-0.0118, 0), (-0.0118, 0.0245), (0.0118, -0.0125), (0.0118, 0.0125)]):
        m.add(cartridge(0.0108, floor, 0.0085, 12).turn(Matrix.Translation((px, 0, pz))))
    return m


def bandage():
    m = Model()
    r, h = 0.0285, 0.036
    m.lathe("gauze", [(r - 0.004, -h, 0.02), (r - 0.0012, -h + 0.0015, 0.05), (r, -h + 0.004, 0.08), (r, -0.021, 0.32)], 22)
    m.lathe("gauze", [(r, 0.021, 0.62), (r, h - 0.004, 0.9), (r - 0.0012, h - 0.0015, 0.94), (r - 0.004, h, 0.98)], 22)
    m.lathe("gauze", [(r, -0.021, 0.32), (r + 0.0009, -0.021, 0.34)], 22)
    m.lathe("wrapper", [(r + 0.0009, -0.021, 1.0), (r + 0.0009, 0.021, 0.0)], 22)
    m.lathe("gauze", [(r + 0.0009, 0.021, 0.6), (r, 0.021, 0.62)], 22)
    m.disc("spiral", r - 0.004, h, 1, 22).disc("spiral", r - 0.004, -h, -1, 22)
    # The loose end of the roll.
    a, k = 0.4, r + 0.0016
    w = 0.3
    p = [(k * sin(a), k * cos(a)), (k * sin(a + w), k * cos(a + w)), ((k + 0.004) * sin(a + 2 * w), (k + 0.004) * cos(a + 2 * w))]
    for (x0, z0), (x1, z1) in zip(p, p[1:]):
        for y0, y1, c in ((0.022, h - 0.002, (0.1, 0.7, 0.3, 0.9)), (-h + 0.002, -0.022, (0.1, 0.1, 0.3, 0.3))):
            m.quad("gauze", (x0, y0, z0), (x1, y0, z1), (x1, y1, z1), (x0, y1, z0), True, c)
            m.quad("gauze", (x1, y0, z1), (x0, y0, z0), (x0, y1, z0), (x1, y1, z1), True, c)
    return m


def tin(label):
    m = Model()
    r, h, seam = 0.0355, 0.045, 0.0012
    n = 26
    steel = "lid"
    crop = (0.1, 0.1, 0.9, 0.9)
    # Rolled seams top and bottom, the label between them, and ribs pressed under it.
    m.lathe(steel, [(r - 0.003, -h, 0.2), (r + seam, -h, 0.24), (r + seam, -h + 0.0028, 0.3), (r, -h + 0.0036, 0.34)], n, crop)
    body = [(r, -h + 0.0036, 1.0)]
    for k in range(5):
        y = -0.018 + k * 0.009
        t = lambda q: 0.5 - q / (2 * (h - 0.0036))
        body += [(r, y - 0.0022, t(y - 0.0022)), (r - 0.0009, y, t(y)), (r, y + 0.0022, t(y + 0.0022))]
    body.append((r, h - 0.0036, 0.0))
    m.lathe(label, body, n)
    m.lathe(steel, [(r, h - 0.0036, 0.34), (r + seam, h - 0.0028, 0.3), (r + seam, h, 0.24), (r - 0.0012, h, 0.2), (r - 0.0012, h - 0.0028, 0.18)], n, crop)
    m.disc("lid", r - 0.0012, h - 0.0028, 1, n)
    return m.disc("lid", r - 0.003, -h, -1, n)


def bullet(m, at, r, length):
    """A round lying along -Z."""
    q = Model()
    q.lathe("brass", [(r * 0.9, 0, 0.1), (r, 0.0008, 0.2), (r, length * 0.62, 0.8)], 10)
    q.lathe("lead", [(r * 0.94, length * 0.62, 0.2), (r * 0.9, length * 0.78, 0.4), (r * 0.6, length * 0.93, 0.7), (0, length, 0.9)], 10)
    q.disc("primer", r * 0.9, 0, -1, 10)
    return m.add(q.turn(Matrix.Translation(at) @ Matrix.Rotation(-pi / 2, 4, "X")))


def mag():
    """Kite's magazine, gripped near its foot with the open end up."""
    m = Model()
    lean = Matrix.Translation((0, 0.012, 0)) @ Matrix.Rotation(-0.16, 4, "X")
    m.block((0, 0, 0), (0.0215, 0.098, 0.031), "steel", "steel", "tray", None, 0.002)
    m.block((0, -0.0525, -0.001), (0.0265, 0.009, 0.038), "steel", "steel", "steel", "steel", 0.002)
    # Feed lips either side of the top round.
    for s in (-1, 1):
        m.block((s * 0.0088, 0.052, 0.004), (0.0028, 0.008, 0.02), "steel", "steel", "steel", None, 0.0004)
    # Witness holes show brass.
    for s in (-1, 1):
        for k in range(4):
            y, z = -0.026 + k * 0.018, 0.0045
            d = 0.0027
            p = [(s * 0.01085, y + d * sin(a), z - s * d * cos(a)) for a in [i * pi / 4 for i in range(8)]]
            u0, v0, u1, v1 = rect("brass")
            m.face(p, [((u0 + u1) / 2, (v0 + v1) / 2)] * 8)
    bullet(m, (0, 0.0535, 0.0135), 0.0049, 0.028)
    return m.turn(lean)


def shell():
    """One 12 gauge shell lying along -Z, brass to the rear."""
    m = Model()
    r = 0.0104
    m.lathe("brass", [(r * 1.08, 0, 0.1), (r * 1.08, 0.0014, 0.15), (r * 1.01, 0.002, 0.2), (r * 1.01, 0.0165, 0.8), (r, 0.017, 0.85)], 14)
    m.lathe("hull", [(r, 0.017, 0.95), (r, 0.058, 0.05), (r * 0.9, 0.0605, 0.0)], 14)
    m.disc("primer", r * 1.08, 0, -1, 14)
    # The star crimp dips towards the middle.
    m.lathe("hull", [(r * 0.9, 0.0605, 0.1), (r * 0.2, 0.0578, 0.3), (0, 0.0578, 0.4)], 14, soft=False)
    return m.turn(Matrix.Translation((0, 0, 0.03)) @ Matrix.Rotation(-pi / 2, 4, "X"))


# The belt hangs in the body frame: the waist under the head, -Z ahead. rig.gd puts the hips
# at HIP and the ammo pouch at POUCH in the same frame.
HIP = (0.2, 0.0, -0.06)
POUCH = (-0.085, -0.03, -0.136)
WAIST = (0.205, 0.16, 0.05)  # half width, half depth, z of the middle


def waist(w):
    """A point on the strap and its outward direction: a rounded oblong, flatter than an ellipse."""
    a, b, zc = WAIST
    e = 2 / 3
    x = a * abs(sin(w)) ** e * (1 if sin(w) > 0 else -1)
    z = -b * abs(cos(w)) ** e * (1 if cos(w) > 0 else -1)
    nx, nz = abs(x / a) ** 2 / a * (1 if x > 0 else -1), abs(z / b) ** 2 / b * (1 if z > 0 else -1)
    l = hypot(nx, nz)
    return x, z + zc, nx / l, nz / l


def shape(m, tile, outline, thick, place, inner=None):
    """A sheet of leather: a flat outline extruded, with a worn cut edge."""
    lo = [min(p[k] for p in outline) for k in (0, 1)]
    hi = [max(p[k] for p in outline) for k in (0, 1)]
    u0, v0, u1, v1 = rect(tile)
    uv = [(u0 + (u1 - u0) * (x - lo[0]) / (hi[0] - lo[0]), v1 - (v1 - v0) * (y - lo[1]) / (hi[1] - lo[1])) for x, y in outline]
    h = thick / 2
    m.face([place @ Vector((x, y, h)) for x, y in outline], uv)
    m.face([place @ Vector((x, y, -h)) for x, y in outline][::-1], uv[::-1])
    for i, (a, b) in enumerate(zip(outline, outline[1:] + outline[:1])):
        m.quad("edge", place @ Vector((*a, -h)), place @ Vector((*b, -h)), place @ Vector((*b, h)), place @ Vector((*a, h)), crop=(0, 0.4, 0.5, 0.5))


def rounded(w, h, r, n=4, y0=0.0):
    pts = []
    for cx, cy, a0 in ((w / 2 - r, y0 + h - r, 0), (r - w / 2, y0 + h - r, pi / 2), (r - w / 2, y0 + r, pi), (w / 2 - r, y0 + r, 3 * pi / 2)):
        pts += [(cx + r * cos(a0 + i * pi / 2 / n), cy + r * sin(a0 + i * pi / 2 / n)) for i in range(n + 1)]
    return pts


def tube(m, tile, rings, caps=(True, True), inside=0.0, lip="edge", depth=0.8):
    """Join rings of points lying round a common axis. `inside` adds an inner wall that far in."""
    n = len(rings[0])
    total = len(rings) - 1
    for j in range(total):
        for i in range(n):
            k = (i + 1) % n
            c = (i / n, 1 - (j + 1) / total, (i + 1) / n, 1 - j / total)
            m.quad(tile, rings[j][i], rings[j][k], rings[j + 1][k], rings[j + 1][i], True, c)
    if caps[0]:
        u0, v0, u1, v1 = rect("leather")
        m.face(rings[0][::-1], [((u0 + u1) / 2 + 0.02 * cos(i), (v0 + v1) / 2 + 0.02 * sin(i)) for i in range(n)])
    if inside:
        top = rings[-1]
        mid = sum((Vector(p) for p in top), Vector()) / n
        deep = Vector(rings[0][0]) - Vector(top[0])
        deep = (sum((Vector(p) for p in rings[0]), Vector()) / n - mid) * depth
        rim = [Vector(p) + (mid - Vector(p)).normalized() * inside for p in top]
        for i in range(n):
            k = (i + 1) % n
            m.quad(lip, top[i], top[k], rim[k], rim[i], crop=(0, 0.3, 0.4, 0.4))
            m.quad("dark", rim[i], rim[k], rim[k] + deep, rim[i] + deep)
        m.face([p + deep for p in rim], [rect("dark")[:2]] * n)


def strap(m):
    n, h, t = 48, 0.021, 0.0022
    for i in range(n):
        p = []
        for k in (i, i + 1):
            w = 2 * pi * k / n
            x, z, nx, nz = waist(w)
            p.append((x, z, nx * t, nz * t))
        (x0, z0, i0, k0), (x1, z1, i1, k1) = p
        s = (i % 12) / 12
        crop = (s, 0.05, s + 1 / 12, 0.2)
        out = [(x0 + i0, z0 + k0), (x1 + i1, z1 + k1)]
        inn = [(x0 - i0, z0 - k0), (x1 - i1, z1 - k1)]
        # Outside, inside, top and bottom.
        m.quad("leather", (out[1][0], -h, out[1][1]), (out[0][0], -h, out[0][1]), (out[0][0], h, out[0][1]), (out[1][0], h, out[1][1]), True, crop)
        m.quad("leather", (inn[0][0], -h, inn[0][1]), (inn[1][0], -h, inn[1][1]), (inn[1][0], h, inn[1][1]), (inn[0][0], h, inn[0][1]), True, crop)
        m.quad("edge", (out[0][0], h, out[0][1]), (inn[0][0], h, inn[0][1]), (inn[1][0], h, inn[1][1]), (out[1][0], h, out[1][1]), crop=(0, 0.4, 0.5, 0.5))
        m.quad("edge", (inn[0][0], -h, inn[0][1]), (out[0][0], -h, out[0][1]), (out[1][0], -h, out[1][1]), (inn[1][0], -h, inn[1][1]), crop=(0, 0.4, 0.5, 0.5))


def bar(m, tile, a, b, r, n=8):
    a, b = Vector(a), Vector(b)
    q = Model().lathe(tile, [(0, 0, 0.1), (r, 0, 0.2), (r, (b - a).length, 0.8), (0, (b - a).length, 0.9)], n)
    m.add(q.turn(Matrix.Translation(a) @ (b - a).to_track_quat("Y", "X").to_matrix().to_4x4()))


def buckle(m):
    z = WAIST[2] - WAIST[1] - 0.006
    x0, x1, y = 0.012, 0.064, 0.027
    tilt = Matrix.Translation((0.038, 0, z)) @ Matrix.Rotation(-0.03, 4, "Y") @ Matrix.Translation((-0.038, 0, 0))
    q = Model()
    for p, r in ((((x0, -y, 0), (x0, y, 0)), 0.0032), (((x1, -y, 0), (x1, y, 0)), 0.0032), (((x0, y, 0), (x1, y, 0)), 0.0032), (((x0, -y, 0), (x1, -y, 0)), 0.0032)):
        bar(q, "brass", *p, r)
    bar(q, "brass", (x1, 0, 0), (x0 - 0.003, 0, -0.002), 0.0024)
    m.add(q.turn(tilt))


def pouch(m):
    """Two open pockets side by side: magazines on the left, shells on the right."""
    x, y, z = POUCH
    place = Matrix.Translation((x, y, z)) @ Matrix.Rotation(0.1, 4, "Y")
    for cx, w in ((-0.029, 0.05), (0.029, 0.056)):
        rings = []
        for h, grow, bulge in ((-0.052, -0.004, 0.0), (-0.046, 0.0, 0.002), (-0.01, 0.001, 0.003), (0.03, 0.0, 0.0)):
            d = 0.021 + bulge
            ring = [(px + cx, h, pz) for px, pz in rounded(w + 2 * grow, 2 * d, 0.012, 3, -d)]
            # Anticlockwise from above.
            rings.append([place @ Vector((p[0], p[1], -p[2])) for p in ring])
        tube(m, "pouch", rings, caps=(True, False), inside=0.003)
    # Backing sheet and two loops over the strap.
    back = place @ Matrix.Translation((0, 0, 0.0215))
    shape(m, "holster", rounded(0.126, 0.1, 0.012, 3, -0.048), 0.003, back)
    for s in (-1, 1):
        shape(m, "leather", rounded(0.024, 0.058, 0.006, 2, -0.0), 0.003, place @ Matrix.Translation((s * 0.042, -0.0, 0.0255)))


def hip_frame(side, tilt, roll):
    """The frame the pistol or machete hangs in at a hip: -Z down."""
    return Matrix.Translation((side * HIP[0], HIP[1], HIP[2])) @ Matrix.Rotation(-pi / 2 + tilt, 4, "X") @ roll


def holster(m):
    """A sleeve round Kite's barrel and guard, with a flap of leather to the belt."""
    q = Model()
    rings = []
    # Down the barrel towards the muzzle. Kite's bore is 5 cm above the grip in its own frame.
    for z, lo, hi, w in ((-0.15, 0.03, 0.074, 0.0165), (-0.146, 0.022, 0.08, 0.0205), (-0.09, 0.012, 0.0815, 0.0215), (-0.055, -0.001, 0.0815, 0.0225), (-0.028, -0.002, 0.081, 0.023)):
        ring = [(px, py, z) for px, py in rounded(2 * w, hi - lo, min(0.012, w * 0.7), 3, lo)]
        rings.append(ring)
    tube(q, "holster", rings, caps=(True, False), inside=0.0026, depth=0.14)
    # Backing against the hip, on the inner side, rising to the belt.
    back = Matrix.Translation((-0.0235, 0, 0)) @ Matrix.Rotation(-pi / 2, 4, "Y")
    shape(q, "holster", [(p[0], p[1]) for p in rounded(0.15, 0.092, 0.018, 3, -0.006)], 0.003, back @ Matrix.Translation((-0.075, 0, 0)))
    m.add(q.turn(hip_frame(1, 0, Matrix.Rotation(-0.12, 4, Vector((0, 0, -1))))))


def scabbard(m):
    q = Model()
    outline = [(-0.118, -0.031, 0.034), (-0.2, -0.031, 0.034), (-0.3, -0.036, 0.036), (-0.36, -0.039, 0.038), (-0.405, -0.034, 0.038), (-0.432, -0.018, 0.034), (-0.446, 0.0, 0.026)]
    rings = []
    for z, lo, hi in reversed(outline):
        w = 0.0095 if z > -0.44 else 0.006
        rings.append([(px, py, z) for px, py in rounded(2 * w, hi - lo, w * 0.8, 2, lo)])
    tube(q, "holster", rings, caps=(True, False), inside=0.0026, depth=0.2)
    # A band round the throat, and the frog behind it that hangs it from the belt.
    band = [[(px + 0.004, py, z) for px, py in rounded(0.031, 0.071, 0.009, 2, -0.034)] for z in (-0.15, -0.122)]
    tube(q, "leather", band, caps=(False, False))
    frog = Matrix.Translation((0.0212, 0.0, -0.066)) @ Matrix.Rotation(-pi / 2, 4, "Y")
    shape(q, "leather", rounded(0.17, 0.044, 0.01, 3, -0.022), 0.003, frog)
    m.add(q.turn(hip_frame(-1, 0.3, Matrix.Rotation(0.12, 4, Vector((0, 0, -1))))))


def belt():
    m = Model()
    strap(m)
    buckle(m)
    pouch(m)
    holster(m)
    scabbard(m)
    return m


def build(name, model, bounds=()):
    """Mesh object, empties for the colliders and a GLB, all in game axes."""
    group = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(group)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x, -z, y) for x, y, z in model.v], [], model.f)
    layer = mesh.uv_layers.new(name="UVMap")
    i = 0
    for poly, uv, soft in zip(mesh.polygons, model.uv, model.soft):
        poly.use_smooth = True
        for u, v in uv:
            layer.data[i].uv = (u, 1 - v)
            i += 1
    ob = bpy.data.objects.new(name, mesh)
    group.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    weld = ob.modifiers.new("Weld", "WELD")
    weld.merge_threshold = 2e-5
    bpy.ops.object.modifier_apply(modifier="Weld")
    bpy.ops.object.shade_smooth_by_angle(angle=0.7)
    for m in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    # Tangents need triangles or quads.
    tri = ob.modifiers.new("Triangulate", "TRIANGULATE")
    tri.min_vertices = 5
    bpy.ops.object.modifier_apply(modifier="Triangulate")
    mesh.materials.append(paint)
    ob.name = "Display"
    made = [ob]
    for k, (centre, size) in enumerate(bounds):
        e = bpy.data.objects.new("Bounds%02d" % k, None)
        e.empty_display_type = "CUBE"
        e.location = (centre[0], -centre[2], centre[1])
        e.scale = (size[0], size[2], size[1])
        e.parent = ob
        group.objects.link(e)
        made.append(e)
    e = bpy.data.objects.new("Primary", None)
    e.parent = ob
    group.objects.link(e)
    made.append(e)
    bpy.ops.object.select_all(action="DESELECT")
    for o in made:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(OUT / (name + ".glb")), export_format="GLB", use_selection=True, export_yup=True,
                              export_tangents=True, export_materials="NONE", export_animations=False, export_apply=False)
    print(name, len(mesh.polygons), "faces", len(mesh.vertices), "vertices")
    # Blender names must be unique across the file; the export keeps the short ones.
    for o in made:
        o.name = name + " " + o.name
    ob.location.x = build.x
    build.x += 0.16 if name != "belt" else 0.5


build.x = 0.0
bpy.ops.wm.read_factory_settings(use_empty=True)
paint = bpy.data.materials.new("Finds")
paint.use_nodes = True
image = paint.node_tree.nodes.new("ShaderNodeTexImage")
image.image = bpy.data.images.load(str((OUT / "color.jpg").resolve()))
paint.node_tree.links.new(image.outputs[0], paint.node_tree.nodes["Principled BSDF"].inputs[0])
box = lambda x, y, z: (((0, 0, 0), (x, y, z)),)
build("rounds", rounds(), box(0.041, 0.063, 0.097))
build("shells", shells(), box(0.051, 0.067, 0.079))
build("bandage", bandage(), box(0.052, 0.072, 0.052))
for label in ("beans", "peaches", "broth"):
    build(label, tin(label), box(0.064, 0.09, 0.064))
build("mag", mag())
build("shell", shell())
build("belt", belt())
bpy.ops.file.make_paths_relative() if bpy.data.filepath else None
bpy.ops.wm.save_as_mainfile(filepath=str(Path("art_source/Finds.blend").resolve()), compress=True)
