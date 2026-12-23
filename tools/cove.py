"""The cove under Morrow Head and the station grounds: cliff stairs, jetty, boat shed, wreck,
cave fittings, gates, walls, signs and yard litter. Writes art_source/Cove.blend.

The cove kits are modelled where they stand (each collection's origin is its anchor); the
grounds kits sit in a row far out of the way, each about its own base centre.
"""

import sys
from contextlib import contextmanager
from math import atan2, ceil, cos, degrees, hypot, pi, sin
from pathlib import Path
from random import Random

import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path.cwd() / "tools"))
import blendkit as bk
from blendkit import (X, Y, Z, beam, block, bulb, finish, frame, glass, lantern, part, rng,
                      roundbar, section, smooth, solid, sweep, tau)
import coast as c

# ---------------------------------------------------------------- finishes
def grey(surface, k, warm=(1.0, 0.99, 0.96)):
    """One hue per family: pieces differ in brightness alone."""
    return (surface, tuple(round(k * w, 3) for w in warm))


deckw = grey("barnwood", 1.07)  # salt-bleached walking timber
deck2 = grey("barnwood", 0.93)
oldw = grey("barnwood", 0.74)  # structural timber
darkw = grey("barnwood", 0.52)
wetw = grey("barnwood", 0.34)
weedw = ("barnwood", (0.20, 0.30, 0.16))
freshw = ("barnwood", (1.30, 1.10, 0.86))  # splintered breaks
tar = grey("barnwood", 0.33)
tarred = grey("barnwood", 0.24)
rust = ("steel", (0.78, 0.55, 0.40))
rustd = ("steel", (0.46, 0.32, 0.25))
iron = ("steel", (0.30, 0.32, 0.37))
galv = ("steel", (0.62, 0.68, 0.74))
whitew = ("ivory", (1.12, 1.09, 0.99))  # old whitewash
greyp = ("ivory", (0.66, 0.65, 0.60))  # weathered white board
greenp = ("paint", (1.05, 1.05, 1.05))  # peeling teal
bluep = ("paint", (0.85, 0.85, 0.85))
redp = ("enamel", (0.52, 0.11, 0.07))
creamp = ("enamel", (0.82, 0.79, 0.66))
orange = ("enamel", (0.86, 0.32, 0.06))
yellowp = ("enamel", (0.80, 0.60, 0.10))
blacke = ("enamel", (0.07, 0.07, 0.08))
dstone = grey("slab", 1.18, (1.0, 1.0, 0.98))  # dressed stone
stone1 = grey("slab", 1.02, (1.0, 1.0, 0.98))
stone2 = grey("slab", 0.82, (1.0, 1.0, 0.98))
stone3 = grey("slab", 1.11, (1.0, 1.0, 0.98))
rock = ("shale", (1.05, 1.08, 1.10))
rubber = ("hide", (0.13, 0.14, 0.17))
ropec = ("straw", (0.82, 0.66, 0.46))
netc = ("cloth", (0.22, 0.34, 0.28))
netb = ("cloth", (0.16, 0.20, 0.30))
canvas = ("ivory", (0.27, 0.34, 0.24))
sheetc = ("enamel", (0.80, 0.80, 0.76))
wool = ("cloth", (0.45, 0.16, 0.12))
wax = ("ivory", (1.15, 1.05, 0.82))
weed = ("cloth", (0.10, 0.17, 0.05))
barn = ("ivory", (0.80, 0.80, 0.72))
coal = ("shale", (0.20, 0.20, 0.23))
soilc = ("soil", (0.62, 0.50, 0.42))
dark = ("enamel", (0.015, 0.015, 0.018))


def V(x, y, z):
    return Vector((x, y, z))


# ---------------------------------------------------------------- the land, for clearances
_raw = np.load("tools/cache/headland_raw.npz")
_tree = BVHTree.FromPolygons([tuple(map(float, p)) for p in _raw["v"]], [tuple(int(i) for i in f) for f in _raw["t"]])


def land_below(x, y, z):
    """Height of the first rock under a point; the beach where the mesh has nothing."""
    hit = _tree.ray_cast((x, y, z), (0, -1, 0))[0]
    return float(hit.y) if hit is not None else float(c.beach(x, z))


def rock_along(p, d, far=8.0):
    hit, _, _, dist = _tree.ray_cast(tuple(p), tuple(Vector(d).normalized()), far)
    return (Vector(hit), dist) if hit is not None else (None, None)


# ---------------------------------------------------------------- shape helpers
def mesh(label, spec, verts, faces, bevel=0, lm=0.0, closed=True, shade=False, center=(0, 0, 0), rot=None):
    """A part from raw points. Closed shells are turned to face outward."""
    verts = [Vector(v) for v in verts]
    if closed:
        mid = sum(verts, Vector()) / len(verts)
        vol = 0.0
        for f in faces:
            a = verts[f[0]] - mid
            for i in range(1, len(f) - 1):
                vol += a.dot((verts[f[i]] - mid).cross(verts[f[i + 1]] - mid))
        if vol < 0:
            faces = [tuple(f[::-1]) for f in faces]
    ob = part(label, spec, [tuple(v) for v in verts], [tuple(f) for f in faces], center, rot, bevel, lm)
    if shade:
        smooth(ob)
    return ob


def prism(label, spec, poly, y0, y1, bevel=0, lm=0.0):
    """Extrude a convex outline [(x, z)] from y0 to y1."""
    n = len(poly)
    verts = [(x, y0, z) for x, z in poly] + [(x, y1, z) for x, z in poly]
    faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    faces += [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    return mesh(label, spec, verts, faces, bevel, lm)


def clip(poly, axis, value, keep_below):
    out = []
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        a = (p[axis] <= value) == keep_below
        b = (q[axis] <= value) == keep_below
        if a:
            out.append(p)
        if a != b:
            t = (value - p[axis]) / (q[axis] - p[axis])
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def planks(poly, top, thick, width, spec=(deckw, deck2), along=1, gap=0.014, bevel=0.007, skip=(), lm=0.0):
    """Boards filling an outline. along: the axis the outline is sliced on (0 = x, 1 = z)."""
    lo = min(p[along] for p in poly)
    hi = max(p[along] for p in poly)
    n = max(1, round((hi - lo) / width))
    w = (hi - lo) / n
    for i in range(n):
        if i in skip:
            continue
        s = clip(clip(poly, along, lo + i * w + gap / 2, False), along, lo + (i + 1) * w - gap / 2, True)
        if len(s) > 2:
            j = rng.uniform(-0.004, 0.004)
            prism("Plank", spec[rng.randrange(len(spec))], s, top - thick + j, top + j, bevel, lm)


def plank(a, b, width, thick, spec=oldw, bevel=0.007, up=(0, 1, 0), label="Timber"):
    """A board from a to b, `thick` measured along `up`."""
    a, b = Vector(a), Vector(b)
    d = b - a
    y = d.normalized()
    u = Vector(up)
    if abs(y.dot(u)) > 0.98:
        u = Vector((1, 0, 0))
    z = (u - y * u.dot(y)).normalized()
    x = y.cross(z)
    return block(label, spec, (a + b) / 2, (width, d.length, thick), bevel, rot=Matrix((x, y, z)).transposed())


def bolt(p, axis, r=0.022, spec=rust):
    """A domed head standing proud: five sides and a face, no hidden back."""
    p, a = Vector(p), Vector(axis).normalized()
    u = a.orthogonal().normalized()
    w = a.cross(u)
    verts = [p + (u * cos(tau * i / 5) + w * sin(tau * i / 5)) * k + a * h for k, h in ((r * 1.45, 0), (r, 0.022)) for i in range(5)]
    faces = [(i, (i + 1) % 5, (i + 1) % 5 + 5, i + 5) for i in range(5)] + [(5, 6, 7, 8, 9)]
    ob = mesh("Bolt", spec, verts, faces, closed=False)
    _face_out(ob, p - a * 0.02)


def hbar(a, b, r, spec=iron, n=6, label="Rod"):
    roundbar(a, b, r, spec, n=n, label=label)


def torus(label, spec, center, axis, R, r, n=20, sides=8, squash=1.0):
    center, axis = Vector(center), Vector(axis).normalized()
    u = axis.orthogonal().normalized()
    w = axis.cross(u)
    verts, faces = [], []
    for i in range(n):
        a = tau * i / n
        radial = u * cos(a) + w * sin(a)
        for j in range(sides):
            b = tau * j / sides
            verts.append(center + radial * (R + r * cos(b)) + axis * (r * sin(b) * squash))
    for i in range(n):
        for j in range(sides):
            p, q = i * sides + j, (i + 1) % n * sides + j
            faces.append((p, q, q - j + (j + 1) % sides, p - j + (j + 1) % sides))
    return mesh(label, spec, verts, faces, shade=True)


def rope(path, r=0.02, spec=ropec, sides=6, label="Rope"):
    sweep(label, spec, path, r, sides, (True, True))


def sag(a, b, drop, n=8):
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, i / n) - Y * (4 * drop * (i / n) * (1 - i / n)) for i in range(n + 1)]


def chain(path, spec=rust, link=0.13, wide=0.052, r=0.009):
    """Alternate open links seen face-on and edge-on, walked along a polyline."""
    pts = [Vector(p) for p in path]
    lengths = [(q - p).length for p, q in zip(pts, pts[1:])]
    total = sum(lengths)
    count = max(2, round(total / (link * 0.76)))

    def at(s):
        for (p, q), n in zip(zip(pts, pts[1:]), lengths):
            if s <= n or q == pts[-1]:
                return p.lerp(q, min(1.0, s / max(n, 1e-6)))
            s -= n

    for k in range(count):
        a, b = at(total * k / count), at(total * (k + 1) / count)
        d = (b - a).normalized()
        mid = (a + b) / 2
        side = d.cross(Y)
        if side.length < 0.1:
            side = d.cross(X)
        side.normalize()
        up = side.cross(d).normalized()
        h = link / 2
        if k % 2:
            # Edge-on link: a flat bar.
            roundbar(mid - d * h, mid + d * h, r * 1.15, spec, n=4, label="Link")
            continue
        outer = [(-h, 0), (-h * 0.62, wide / 2), (h * 0.62, wide / 2), (h, 0), (h * 0.62, -wide / 2), (-h * 0.62, -wide / 2)]
        inner = [(x * 0.66, y * 0.42) for x, y in outer]
        verts = [mid + d * x + up * y + side * (s * r * 0.8) for s in (1, -1) for ring_ in (outer, inner) for x, y in ring_]
        faces = []
        for i in range(6):
            j = (i + 1) % 6
            faces.append((i, j, 6 + j, 6 + i))  # front
            faces.append((12 + i, 18 + i, 18 + j, 12 + j))  # back
        ob = mesh("Link", spec, verts, faces, closed=False)
        _face_out(ob, mid)


def _face_out(ob, centre):
    """Point each face of an open shell away from a point (in part-local game coords)."""
    m = ob.data
    cb = Vector((centre.x, -centre.z, centre.y))
    bm = bmesh.new()
    bm.from_mesh(m)
    bm.normal_update()
    flip = [f for f in bm.faces if f.normal.dot(f.calc_center_median() - cb) < 0]
    bmesh.ops.reverse_faces(bm, faces=flip)
    bm.to_mesh(m)
    bm.free()


def stone(p, size, spec=stone1, jit=0.02, bevel=0.0, rot=None):
    """An irregular block: a box with its corners knocked about."""
    w, h, d = [s / 2 for s in size]
    pts = []
    for z in (-d, d):
        for x, y in [(-w, -h), (w, -h), (w, h), (-w, h)]:
            pts.append((x + rng.uniform(-jit, jit), y + rng.uniform(-jit, jit), z + rng.uniform(-jit, jit)))
    return part("Stone", spec, pts, bk.sides, p, rot, bevel)


def lump(p, r, spec=rock, sq=(1, 0.7, 1), n=7, rings=4, jit=0.25, label="Rock", soft=0.0):
    """A closed irregular boulder or pebble."""
    verts = [(0, -r * sq[1], 0)]
    for i in range(1, rings):
        a = -pi / 2 + pi * i / rings
        for j in range(n):
            b = tau * (j + 0.5 * (i % 2)) / n
            k = r * (1 + rng.uniform(-jit, jit))
            verts.append((k * cos(a) * cos(b) * sq[0], k * sin(a) * sq[1], k * cos(a) * sin(b) * sq[2]))
    verts.append((0, r * sq[1], 0))
    faces = [(0, 1 + (j + 1) % n, 1 + j) for j in range(n)]
    for i in range(rings - 2):
        for j in range(n):
            a, b = 1 + i * n + j, 1 + i * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    top = len(verts) - 1
    faces += [(top, 1 + (rings - 2) * n + j, 1 + (rings - 2) * n + (j + 1) % n) for j in range(n)]
    ob = mesh(label, spec, verts, faces, center=p)
    if soft:
        smooth(ob, soft)


def wallbox(a, b, y0, y1, thick=0.12):
    """Collision for a wall or rail between two ground points."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    with frame((a[0] + b[0]) / 2, (y0 + y1) / 2, (a[1] + b[1]) / 2, atan2(dx, dz)):
        solid((0, 0, 0), (thick, y1 - y0, hypot(dx, dz)))


def ramp(top, bottom, width, thick=0.2):
    """One smooth collision slope from the bottom point up to the top point."""
    top, bottom = Vector(top), Vector(bottom)
    d = bottom - top
    run = hypot(d.x, d.z)
    rise = -d.y
    ang = atan2(rise, run)
    mid = (top + bottom) / 2
    with frame(mid.x, mid.y, mid.z, atan2(d.x, d.z)):
        # Set in by half the thickness square to the slope, so the walking face runs
        # exactly from end to end, with a hair of overlap on to the floors it joins.
        solid((0, -cos(ang) * thick / 2, -sin(ang) * thick / 2), (width, thick, hypot(run, rise) + 0.06), ang)


# ================================================================ 1. cliff stairs
RISE = 0.17


def handrail(a, b, broken=(), post_every=1.7, ends=(True, True), depth=0.24):
    """Posts, rails and balusters along a line of walking surface from a to b."""
    a, b = Vector(a), Vector(b)
    d = b - a
    flat = hypot(d.x, d.z)
    n = max(1, round(flat / post_every))
    side = d.cross(Y).normalized()
    for i in range(n + 1):
        if (i == 0 and not ends[0]) or (i == n and not ends[1]):
            continue
        p = a + d * (i / n)
        block("Rail post", oldw, p + Y * (0.53 - depth / 2), (0.09, 1.06 + depth, 0.09), 0.008)
        for s in (-1, 1):
            q = p + side * (0.046 * s) - Y * 0.1
            bolt(q, side * s, 0.017)
    plank(a + Y * 1.075, b + Y * 1.075, 0.11, 0.06, deck2, 0.012, label="Handrail")
    plank(a + Y * 0.56, b + Y * 0.56, 0.035, 0.09, oldw, 0.005, label="Mid rail")
    count = int(flat / 0.27)
    for i in range(1, count):
        t = i / count
        if min(abs(t * n - k) for k in range(n + 1)) * flat / n < 0.1:
            continue
        p = a + d * t
        if i in broken:
            h = rng.uniform(0.12, 0.34)
            block("Broken baluster", oldw, p + Y * (h / 2 - 0.02), (0.034, h, 0.034))
            block("Splinter", freshw, p + Y * (h + 0.015), (0.012, 0.06, 0.02))
            if rng.random() < 0.6:
                block("Hanging stub", oldw, p + Y * 0.93, (0.034, 0.24, 0.034), 0,
                      rot=Matrix.Rotation(rng.uniform(-0.25, 0.25), 3, "X"))
        else:
            block("Baluster", oldw, p + Y * 0.5, (0.036, 1.11, 0.036))


def flight(top, bottom, missing=(), broken=((), ())):
    """An open-tread timber flight from `top` down to `bottom` (walking surface points)."""
    top, bottom = Vector(top), Vector(bottom)
    d = bottom - top
    L, H = hypot(d.x, d.z), -d.y
    n = round(H / RISE)
    going, rise = L / n, H / n
    with frame(top.x, top.y, top.z, atan2(d.x, d.z)):
        # Local: +z runs downhill, the walking line falls from (0,0,0) to (0,-H,L).
        for j in range(n):
            s = going * (j + 1)
            z, y = L - s, -H + rise * (j + 1)
            if j == n - 1:
                z += going * 0.25
            if j in missing:
                # One end of the board still hangs from its bolts.
                for x0, x1 in [(-0.66, -0.47), (0.55, 0.66)]:
                    block("Tread stump", oldw, ((x0 + x1) / 2, y - 0.025, z + 0.06), (x1 - x0, 0.045, 0.14), 0.004)
                    block("Splinters", freshw, (x1 + 0.03 if x0 < 0 else x0 - 0.03, y - 0.026, z + 0.05), (0.07, 0.016, 0.05))
                continue
            sp = (deckw, deck2)[rng.random() < 0.35]
            tilt = Matrix.Rotation(rng.uniform(-0.006, 0.006), 3, "Z")
            for k in (-1, 1):
                block("Tread", sp, (rng.uniform(-0.006, 0.006), y - 0.025, z + k * going * 0.26),
                      (1.38, 0.048, going * 0.48), 0.008, rot=tilt)
                for x in (-0.61, 0.61):
                    part("Screw", rustd, [(x - 0.012, y + 0.002, z + k * going * 0.26), (x, y + 0.002, z + k * going * 0.26 + 0.012), (x + 0.012, y + 0.002, z + k * going * 0.26), (x, y + 0.002, z + k * going * 0.26 - 0.012)], [(0, 1, 2, 3)])
        for s in (-1, 1):
            x = s * 0.715
            plank((x, -0.11, -0.04), (x, -H - 0.11, L + 0.05), 0.072, 0.29, oldw, 0.012, label="Stringer")
            handrail((s * 0.787, 0, 0), (s * 0.787, -H, L), broken[0 if s < 0 else 1], depth=0.3)
            for i in range(round(L / 1.5) + 1):
                t = (i + 0.3) / (round(L / 1.5) + 0.6)
                bolt((x + s * 0.036, -H * t - 0.11, L * t), (s, 0, 0), 0.017)
    ramp(top, bottom, 1.5)
    side = d.cross(Y).normalized()
    for s in (-1, 1):
        off = side * (s * 0.8)
        ramp(top + off + Y * 1.12, bottom + off + Y * 1.12, 0.1, 1.12)


def bent(x, z, y, half, axis, tie=True, foot_spec=stone2):
    """A pair of posts from the ground up to a cap beam at height y; returns the two feet."""
    axis = Vector(axis).normalized()
    ends = []
    for s in (-1, 1):
        p = V(x, y, z) + axis * (half * s)
        g = land_below(p.x, y - 0.3, p.z)
        g = max(g, -13.4)
        plank((p.x, g + 0.1, p.z), (p.x, y - 0.1, p.z), 0.17, 0.17, oldw, 0.014, up=(0, 0, 1), label="Trestle post")
        stone((p.x, g + 0.04, p.z), (0.44, 0.34, 0.44), foot_spec, 0.035, 0.02)
        block("Post shoe", rust, (p.x, g + 0.29, p.z), (0.186, 0.14, 0.186), 0.006)
        ends.append((Vector((p.x, g + 0.2, p.z)), p))
    a, b = V(x, y - 0.08, z) - axis * (half + 0.2), V(x, y - 0.08, z) + axis * (half + 0.2)
    plank(a, b, 0.15, 0.17, darkw, 0.012, label="Cap beam")
    (f0, t0), (f1, t1) = ends
    face = axis.cross(Y).normalized()
    height = y - max(f0.y, f1.y)
    stages = max(1, round(height / 3.6)) if height > 1.3 else 0
    for k in range(stages):
        lo = max(f0.y, f1.y) + height * k / stages + 0.15
        hi = max(f0.y, f1.y) + height * (k + 1) / stages - 0.3
        for i, (p, q) in enumerate([(t0, t1), (t1, t0)]):
            o = face * (0.11 if i else -0.11)
            u, v = V(p.x, lo, p.z) + o, V(q.x, hi, q.z) + o
            plank(u, v, 0.11, 0.05, darkw, 0.006, up=face, label="Brace")
            for e in (u, v):
                bolt(e + o * 0.24, o, 0.018)
        if k:
            plank(V(t0.x, lo - 0.22, t0.z) + face * 0.11, V(t1.x, lo - 0.22, t1.z) + face * 0.11, 0.12, 0.05,
                  darkw, 0.006, up=face, label="Waling")
    if tie:
        # Iron tie back into the cliff.
        start = t1 if t1.x > t0.x else t0
        for h in ([y - 0.5] + ([y - 4.4] if height > 6 else [])):
            s = V(start.x, h, start.z)
            hit, dist = rock_along(s, (1, 0, 0), 6.0)
            if hit is not None and dist > 0.25:
                hbar(s, hit + V(0.1, 0, 0), 0.028, rust, 8, "Tie rod")
                block("Wall plate", rustd, hit - V(0.06, 0, 0), (0.06, 0.3, 0.3), 0.008)
                for dy in (-0.09, 0.09):
                    for dz in (-0.09, 0.09):
                        bolt(hit + V(-0.09, dy, dz), (-1, 0, 0), 0.018)
                block("Strap", rust, s, (0.2, 0.08, 0.2), 0.006)
    return ends


def braces_between(prev, cur):
    """Diagonals along the run, between the outer posts of two bents."""
    for k in (0, 1):
        (f0, t0), (f1, t1) = prev[k], cur[k]
        base = max(f0.y, f1.y)
        top = min(t0.y, t1.y)
        if top - base > 1.6:
            a, b = V(t0.x, base + 0.2, t0.z), V(t1.x, min(t1.y - 0.35, base + 4.2), t1.z)
            plank(a, b, 0.05, 0.12, darkw, 0.006, label="Long brace")


def cliff_stairs():
    section("CliffStairs", origin=(-30.5, 0, 292))
    with frame(30.5, 0, -292):
        top_y = round(float(c.ground(-30, 293)), 3)
        land_y = -3.6
        T1, B1 = V(-31.3, top_y, 291.0), V(-30.4, land_y, 275.6)
        T2 = V(-31.6, land_y, 274.2)
        foot_y = land_below(-45.0, -8.0, 266.5) + 0.02
        B2 = V(-45.0, foot_y, 266.5)

        # -- top platform, level with the turf --
        deck = [(-32.2, 291.0), (-28.3, 291.0), (-28.3, 293.9), (-32.2, 293.9)]
        planks(deck, top_y, 0.06, 0.2, along=0)
        for z in (291.12, 292.45, 293.78):
            plank((-32.2, top_y - 0.15, z), (-28.3, top_y - 0.15, z), 0.09, 0.18, oldw, 0.01, label="Joist")
        solid((-30.25, top_y - 0.12, 292.45), (3.9, 0.24, 2.9))
        for x in (-32.17, -28.33):
            plank((x, top_y - 0.16, 291.0), (x, top_y - 0.16, 293.9), 0.08, 0.2, darkw, 0.01)
        handrail((-32.16, top_y, 291.05), (-32.16, top_y, 293.85))
        handrail((-32.16, top_y, 293.85), (-28.36, top_y, 293.85), broken=(7, 8), ends=(False, True))
        handrail((-30.46, top_y, 291.05), (-28.36, top_y, 291.05))
        wallbox((-32.24, 291.0), (-32.24, 293.9), top_y, top_y + 1.15)
        wallbox((-32.2, 293.94), (-28.3, 293.94), top_y, top_y + 1.15)
        wallbox((-30.5, 290.98), (-28.3, 290.98), top_y, top_y + 1.15)
        # A boardwalk on to the grass: no step anywhere between turf and platform.
        end_x, end_y = -26.2, float(c.ground(-26.2, 292.5)) - 0.02
        L = end_x + 28.3
        tilt = atan2(end_y - top_y, L)
        count = 8
        for k in range(count):
            t = (k + 0.5) / count
            block("Threshold board", (deckw, deck2)[k % 3 == 1], (-28.3 + L * t, top_y + (end_y - top_y) * t - 0.03, 292.45),
                  (L / count - 0.012, 0.055, 2.15), 0.009, rot=Matrix.Rotation(tilt, 3, "Z"))
        for z in (291.55, 293.35):
            plank((-28.35, top_y - 0.11, z), (end_x, end_y - 0.11, z), 0.1, 0.11, darkw, 0.01)
        ramp((end_x, end_y, 292.45), (-28.3, top_y, 292.45), 2.3)
        a = bent(-31.6, 291.5, top_y - 0.24, 0.62, (1, 0, 0))
        b = bent(-31.0, 293.4, top_y - 0.24, 0.9, (1, 0, 0))
        braces_between(a, b)

        # -- flight one, down the face --
        flight(T1, B1, missing={31}, broken=((9, 23, 24), (38,)))
        d = B1 - T1
        side = d.cross(Y).normalized()
        prev = a
        for t in (0.21, 0.42, 0.62, 0.82):
            p = T1 + d * t
            cur = bent(p.x, p.z, p.y - 0.34, 0.72, side if side.x > 0 else -side)
            braces_between(prev, cur)
            prev = cur

        # -- the landing --
        d2 = (B2 - T2)
        d2h = Vector((d2.x, 0, d2.z)).normalized()
        n2 = Vector((-d2h.z, 0, d2h.x))
        ta, tb = T2 + n2 * -0.78, T2 + n2 * 0.78
        if ta.z < tb.z:
            ta, tb = tb, ta
        outline = [(-31.19, 275.66), (-29.6, 275.57), (-29.45, 273.95), (-30.15, 273.1), (tb.x, tb.z), (ta.x, ta.z)]
        planks(outline, land_y, 0.06, 0.2, along=0)
        for i in range(len(outline)):
            p, q = outline[i], outline[(i + 1) % len(outline)]
            plank((p[0], land_y - 0.17, p[1]), (q[0], land_y - 0.17, q[1]), 0.08, 0.2, darkw, 0.01, label="Rim joist")
        for i in (1, 2, 3, 5):
            p, q = outline[i], outline[(i + 1) % len(outline)]
            handrail((p[0], land_y, p[1]), (q[0], land_y, q[1]), broken=(3,) if i == 3 else ())
            wallbox(p, q, land_y, land_y + 1.15)
        with frame(T2.x, land_y - 0.13, T2.z, atan2(-d2h.x, -d2h.z)):
            # local +z runs back up from the head of flight two
            lat = -1 if Vector((d2h.z, 0, -d2h.x)).dot(B1 - T2) > 0 else 1
            solid((-0.13 * lat, 0, 1.2), (2.2, 0.26, 2.4))
        land_bent = bent(-30.5, 275.0, land_y - 0.25, 0.75, (1, 0, 0))
        land_bent2 = bent(-30.9, 273.6, land_y - 0.25, 0.7, (1, 0, 0))
        braces_between(prev, land_bent)
        braces_between(land_bent, land_bent2)

        # -- flight two, out to the shingle --
        flight(T2, B2, missing={12, 29}, broken=((17,), (5, 6, 33)))
        side = d2.cross(Y).normalized()
        prev = land_bent2
        for t in (0.25, 0.49, 0.72):
            p = T2 + d2 * t
            cur = bent(p.x, p.z, p.y - 0.34, 0.72, side if side.x > 0 else -side, tie=False)
            braces_between(prev, cur)
            prev = cur
        # A flat stone to step on to.
        stone((B2.x + d2h.x * 0.45, foot_y - 0.13, B2.z + d2h.z * 0.45), (1.6, 0.22, 1.1), stone2, 0.06, 0.03,
              rot=Matrix.Rotation(atan2(d2h.x, d2h.z), 3, "Y"))
        slab_y = foot_y - 0.02
        with frame(B2.x, slab_y - 0.1, B2.z, atan2(d2h.x, d2h.z)):
            solid((0, 0, 0.27), (1.6, 0.2, 0.7))
        far = B2 + d2h * 1.6
        ramp((B2.x + d2h.x * 0.6, slab_y, B2.z + d2h.z * 0.6), (far.x, min(slab_y - 0.04, land_below(far.x, -8.0, far.z) - 0.02), far.z), 1.6)



# ================================================================ small gear shared by jetty, shed and yard
def pile(x, z, top, bottom=-14.9, r=0.165, lean=(0.0, 0.0)):
    """A sea pile: silvered above, barnacled at the tide, green with weed below."""
    def at(y):
        k = (top - y)
        return V(x + lean[0] * k, y, z + lean[1] * k)

    cuts = [(top, -11.72, oldw, r), (-11.72, -12.22, wetw, r * 1.03), (-12.22, bottom, weedw, r * 1.07)]
    for a, b, spec, radius in cuts:
        if a > b:
            roundbar(at(b), at(a), radius, spec, radius * 0.99, 9, "Pile")
    if top > -11.5:
        roundbar(at(top - 0.02), at(top + 0.035), r * 1.08, rustd, r * 0.9, 9, "Pile cap")
        torus("Pile band", rustd, at(top - 0.2), Y, r + 0.006, 0.014, 9, 3)
    for _ in range(6):
        y = rng.uniform(-12.3, -11.78)
        a = rng.uniform(0, tau)
        out = V(cos(a), 0, sin(a))
        base = at(y) + out * (r * 1.02)
        roundbar(base - out * 0.006, base + out * rng.uniform(0.012, 0.028), rng.uniform(0.022, 0.045), barn, 0.006, 4, "Barnacle")
    for _ in range(5):
        a = rng.uniform(0, tau)
        out = V(cos(a), 0, sin(a))
        p = at(rng.uniform(-12.35, -12.1)) + out * (r * 1.08)
        q = p - Y * rng.uniform(0.18, 0.45) + out * rng.uniform(0.01, 0.09)
        t = out.cross(Y) * rng.uniform(0.02, 0.045)
        mesh("Weed", weed, [p - t, p + t, q + out * 0.012, p + out * 0.02], [(0, 1, 2), (0, 2, 3), (1, 3, 2), (0, 3, 1)])


def tyre(p, axis):
    torus("Tyre", rubber, p, axis, 0.29, 0.105, 16, 7, 1.15)
    torus("Rim bead", blacke, p, axis, 0.19, 0.025, 14, 4)


def coil(x, y, z, r=0.32, turns=5, thick=0.024):
    pts = []
    for i in range(turns * 16 + 1):
        a = tau * i / 16
        k = r - (i / 16) * thick * 1.25
        layer = 0.5 * thick * (i // 16 % 2)
        pts.append((x + k * cos(a) + rng.uniform(-0.006, 0.006), y + thick + layer, z + k * sin(a) + rng.uniform(-0.006, 0.006)))
    pts += [(x + r * 0.2, y + thick * 2.4, z + 0.1), (x + r * 1.25, y + thick, z + 0.25), (x + r * 1.7, y + thick, z + 0.05)]
    rope(pts[:-4] + bk.spline(pts[-4:], 0.09), thick, ropec, 5, "Coiled rope")


def fishbox(x, y, z, a=0.0, spec=bluep):
    with frame(x, y, z, a):
        block("Box floor", deck2, (0, 0.03, 0), (0.74, 0.025, 0.44))
        for s in (-1, 1):
            for h in (0.075, 0.175):
                block("Box slat", spec, (0, h, s * 0.215), (0.76, 0.085, 0.022), 0.004)
            block("Box end", spec, (s * 0.37, 0.125, 0), (0.028, 0.19, 0.43), 0.004)
            block("Hand slot", dark, (s * 0.386, 0.17, 0), (0.004, 0.035, 0.13))
            for t in (-1, 1):
                block("Corner iron", rust, (s * 0.372, 0.125, t * 0.212), (0.04, 0.2, 0.036))


def lobster_pot(x, y, z, a=0.0):
    with frame(x, y, z, a):
        L, w, h = 0.78, 0.29, 0.34
        for u in (-0.2, 0.0, 0.2):
            block("Pot slat", darkw, (0, 0.022, u), (L + 0.03, 0.02, 0.07))
        for s in (-1, 1):
            block("Pot bearer", oldw, (s * (L / 2 - 0.03), 0.006, 0), (0.05, 0.022, 0.6))
        arc = [(w * cos(pi * i / 8), 0.035 + h * sin(pi * i / 8)) for i in range(9)]
        for u in (-L / 2, 0, L / 2):
            sweep("Pot bow", darkw, [(u, yy, zz) for zz, yy in arc], 0.014, 4, (False, False))
        for i in range(1, 8):
            zz, yy = arc[i]
            roundbar((-L / 2, yy, zz), (L / 2, yy, zz), 0.0045, netb, n=3, label="Netting")
        for u in (-0.29, -0.145, 0.145, 0.29):
            sweep("Netting", netb, [(u, yy, zz) for zz, yy in arc], 0.0045, 3, (False, False))
        for s in (-1, 1):
            torus("Funnel eye", darkw, (s * (L / 2 - 0.09), 0.19, 0), X, 0.075, 0.009, 10, 4)
            for i in (1, 3, 5, 7):
                zz, yy = arc[i]
                roundbar((s * L / 2, yy, zz), (s * (L / 2 - 0.09), 0.19 + (yy - 0.19) * 0.25, zz * 0.25), 0.0045, netb, n=3, label="Netting")
        roundbar((0, 0.035 + h, 0), (0.05, 0.06 + h, 0.13), 0.01, ropec, n=4, label="Lanyard")


def lifebuoy(x, y, z, axis=(1, 0, 0)):
    a = Vector(axis).normalized()
    u = a.orthogonal().normalized()
    w = a.cross(u)
    for q in range(4):
        pts = [V(x, y, z) + (u * cos(tau * (q + i / 6) / 4) + w * sin(tau * (q + i / 6) / 4)) * 0.3 for i in range(7)]
        sweep("Lifebuoy", orange if q % 2 else creamp, pts, 0.062, 8, (False, False), up=tuple(a))
    grab = []
    for i in range(17):
        r = 0.38 + 0.03 * (i % 4 == 2) - 0.01 * (i % 4 == 0) * 6
        grab.append(V(x, y, z) + (u * cos(tau * i / 16) + w * sin(tau * i / 16)) * r)
    rope(grab, 0.011, ropec, 4, "Grab line")


def bollard(x, y, z):
    bk.lathe("Bollard", iron, (x, y, z), (x, y + 0.42, z),
             [(0, 0.17), (0.08, 0.16), (0.16, 0.095), (0.6, 0.085), (0.76, 0.14), (0.9, 0.145), (1, 0.06)], 12)
    for i in range(4):
        a = tau * (i + 0.5) / 4
        bolt((x + 0.135 * cos(a), y + 0.028, z + 0.135 * sin(a)), (0, 1, 0), 0.016)


def shrouded_body(x, y, z, a=0.0):
    """A shape under an old tarpaulin, lashed twice, one boot showing."""
    with frame(x, y, z, a):
        # u along the body, half width, height of the ridge
        prof = [(-1.02, 0.1, 0.04), (-0.93, 0.27, 0.17), (-0.78, 0.2, 0.25), (-0.66, 0.22, 0.17), (-0.5, 0.37, 0.27),
                (-0.3, 0.38, 0.29), (-0.05, 0.31, 0.21), (0.15, 0.35, 0.25), (0.4, 0.28, 0.17), (0.62, 0.25, 0.14),
                (0.82, 0.22, 0.12), (0.9, 0.24, 0.23), (1.0, 0.2, 0.09)]
        cross = [(-1.0, 0.0), (-0.9, 0.12), (-0.66, 0.55), (-0.36, 0.93), (0, 1.0), (0.34, 0.9), (0.68, 0.5), (0.92, 0.1), (1.0, 0.0)]
        n, verts, faces = len(cross), [], []
        fine = []
        for i, p0 in enumerate(prof):
            fine.append(p0)
            if i < len(prof) - 1:
                p1 = prof[i + 1]
                fine.append(tuple((a + b) / 2 for a, b in zip(p0, p1)))
        for i, (u, w, h) in enumerate(fine):
            for j, (cz, cy) in enumerate(cross):
                fold = 1 + 0.09 * sin(j * 2.7 + i * 1.9) * (0 < j < n - 1)
                verts.append((u + rng.uniform(-0.015, 0.015), 0.012 + h * cy * fold, w * cz * (1.12 if j in (0, n - 1) else 1) * fold))
            if i:
                for j in range(n - 1):
                    q = (i - 1) * n + j
                    faces.append((q, q + n, q + n + 1, q + 1))
        faces += [tuple(range(n)), tuple(range(len(verts) - 1, len(verts) - n - 1, -1))]
        mesh("Tarpaulin", canvas, verts, faces, closed=False, shade=True)
        for u, w, h in (prof[5], prof[9]):
            rope([(u, 0.02 + h * cy * 1.07, w * cz * 1.04) for cz, cy in cross], 0.012, ropec, 5, "Lashing")
        # The boot.
        rounded_boot = [(0.98, 0.1, 0.05, 0.085), (1.08, 0.11, 0.05, 0.1), (1.14, 0.12, 0.075, 0.12), (1.17, 0.11, 0.135, 0.1)]
        sweep("Boot", ("hide", (0.45, 0.4, 0.4)), [(u, yy, zz) for u, _, zz, yy in rounded_boot], [0.065, 0.062, 0.064, 0.045], 8)
        block("Boot sole", blacke, (1.19, 0.115, 0.14), (0.04, 0.17, 0.11), 0.012, rot=Matrix.Rotation(0.25, 3, "Y"))


def hand_crane(x, y, z, a=0.0):
    with frame(x, y, z, a):
        block("Crane base", rustd, (0, 0.03, 0), (0.62, 0.06, 0.62), 0.012)
        for sx in (-0.23, 0.23):
            for sz in (-0.23, 0.23):
                bolt((sx, 0.06, sz), (0, 1, 0), 0.028)
        bk.lathe("Crane post", iron, (0, 0.05, 0), (0, 2.25, 0), [(0, 0.15), (0.05, 0.11), (0.94, 0.085), (1, 0.1)], 12)
        tip = V(1.75, 2.62, 0)
        for s in (-1, 1):
            plank((0.02, 0.75, s * 0.1), tip + V(0, 0, s * 0.045), 0.06, 0.1, rust, 0.008, label="Jib")
        hbar((0, 2.24, 0), tip + V(0, 0.02, 0), 0.02, rustd, 6, "Stay")
        for p, r in ((tip, 0.11), (V(0.02, 2.3, 0), 0.085)):
            torus("Sheave", iron, p, Z, r, 0.022, 12, 5)
            hbar(p - Z * 0.09, p + Z * 0.09, 0.022, rustd, 8, "Pin")
        for s in (-1, 1):
            block("Cheek plate", rustd, (0.0, 0.98, s * 0.17), (0.34, 0.34, 0.025), 0.006)
            torus("Gear", iron, (0.05, 0.98, s * 0.215), Z, 0.13 if s > 0 else 0.07, 0.022, 14, 4)
        roundbar((0.05, 0.98, -0.15), (0.05, 0.98, 0.15), 0.085, rustd, n=12, label="Drum")
        roundbar((0.05, 0.98, -0.11), (0.05, 0.98, 0.11), 0.102, rope_dark, n=12, label="Wound line")
        hbar((0.05, 0.98, -0.3), (0.05, 0.98, 0.3), 0.022, iron, 8, "Axle")
        hbar((0.05, 0.98, 0.29), (0.05, 0.72, 0.31), 0.02, iron, 6, "Crank")
        hbar((0.05, 0.72, 0.3), (0.05, 0.72, 0.47), 0.025, darkw, 8, "Grip")
        rope([(0.05, 1.08, 0.0), (0.02, 2.39, 0.0), (tip.x, tip.y + 0.12, 0), (tip.x + 0.115, tip.y, 0)], 0.011, rope_dark, 4, "Fall")
        hook_y = 1.45
        chain([(tip.x + 0.115, tip.y, 0), (tip.x + 0.115, hook_y, 0)], rust, 0.1, 0.045)
        bk.lathe("Swivel", iron, (tip.x + 0.115, hook_y - 0.12, 0), (tip.x + 0.115, hook_y, 0), [(0, 0.02), (0.4, 0.05), (1, 0.02)], 8)
        sweep("Hook", iron, [(tip.x + 0.115 + dx, hook_y + dy, 0) for dx, dy in [(0, -0.1), (0.005, -0.2), (0.06, -0.27), (0.11, -0.22), (0.105, -0.16)]],
              [0.022, 0.022, 0.024, 0.019, 0.008], 7)
    solid((x, y + 0.7, z), (0.5, 1.4, 0.55))


rope_dark = ("straw", (0.45, 0.36, 0.24))


# ================================================================ 2. jetty
def jetty():
    section("Jetty", origin=(-45, -11.0, 274))
    with frame(45, 11.0, -274):
        D = -11.0
        shaft = [(-72.0, 272.7), (-45.0, 272.7), (-45.0, 275.3), (-72.0, 275.3)]
        head = [(-76.0, 271.0), (-72.0, 271.0), (-72.0, 277.0), (-76.0, 277.0)]
        gone = {23, 57, 58, 96}
        planks(shaft, D, 0.065, 0.205, along=0, skip=gone, gap=0.018)
        planks(head, D, 0.065, 0.205, along=0, gap=0.018)
        w = 27.0 / round(27.0 / 0.205)
        for i in sorted(gone):
            x = -72.0 + (i + 0.5) * w
            if i == 57:
                continue
            # A cracked board: one half left, sagging.
            block("Cracked plank", deck2, (x, D - 0.07, 274.75), (w - 0.02, 0.055, 1.05), 0.008,
                  rot=Matrix.Rotation(0.09, 3, "X"))
            block("Split end", freshw, (x, D - 0.03, 273.98), (w * 0.4, 0.025, 0.17), rot=Matrix.Rotation(0.12, 3, "Y"))
        solid((-58.5, D - 0.12, 274.0), (27.0, 0.24, 2.6))
        solid((-74.0, D - 0.12, 274.0), (4.0, 0.24, 6.0))
        for z in (272.85, 274.0, 275.15):
            plank((-72.0, D - 0.17, z), (-45.0, D - 0.17, z), 0.14, 0.2, darkw, 0.012, label="Stringer")
        for z in (271.2, 272.6, 274.0, 275.4, 276.8):
            plank((-76.0, D - 0.17, z), (-72.0, D - 0.17, z), 0.14, 0.2, darkw, 0.012, label="Stringer")
        xs = [-45.25] + [-48.0 - 3.0 * i for i in range(8)]
        prev = None
        for i, x in enumerate(xs):
            feet = []
            for s in (-1, 1):
                z = 274 + s * 1.13
                lean = (rng.uniform(-0.012, 0.012), s * rng.uniform(0.0, 0.035))
                if i == 4 and s > 0:
                    lean = (0.09, 0.06)
                top = D + 0.62 if i % 2 == 0 and i else D - 0.45
                pile(x, z + s * 0.17 if top > D else z, top, lean=lean)
                feet.append(z)
                if top > D:
                    for dy in (-0.33, -0.55):
                        bolt((x, D + dy + 0.22, z + s * 0.34), (0, 0, s), 0.02)
            plank((x, D - 0.37, 272.45), (x, D - 0.37, 275.55), 0.2, 0.2, darkw, 0.015, label="Bearer")
            if x < -46:
                for k, o in ((0, -0.19), (1, 0.19)):
                    a, b = (x + o, D - 0.52, feet[k]), (x + o, -12.55, feet[1 - k])
                    plank(a, b, 0.14, 0.05, wetw, 0.006, up=(1, 0, 0), label="Cross brace")
                    bolt((x + o * 1.15, D - 0.62, feet[k] - (0.1 if k else -0.1)), (o, 0, 0), 0.022)
            if prev is not None and i % 2:
                for s in (-1, 1):
                    plank((prev, D - 0.5, 274 + s * 0.95), (x, -12.4, 274 + s * 0.95), 0.05, 0.13, wetw, 0.006, label="Long brace")
            prev = x
        for x in (-72.2, -74.1, -75.85):
            for z in (271.15, 274.0, 276.85):
                corner = x < -75 and z != 274.0
                pile(x, z, D + 0.75 if z != 274.0 else D - 0.45, r=0.19 if corner else 0.17,
                     lean=(-0.02 if x < -75 else 0, 0.02 * (z - 274) / 2.85))
            plank((x, D - 0.37, 271.0), (x, D - 0.37, 277.0), 0.2, 0.2, darkw, 0.015, label="Bearer")
            for a, b in ((271.15, 274.0), (274.0, 276.85)):
                plank((x + 0.19, D - 0.52, a), (x + 0.19, -12.5, b), 0.14, 0.05, wetw, 0.006, up=(1, 0, 0), label="Cross brace")
        # -- kick rails --
        def kick(a, b):
            a, b = Vector(a), Vector(b)
            d = (b - a)
            n = max(1, round(d.length / 1.5))
            plank(a + Y * 0.155, b + Y * 0.155, 0.13, 0.11, oldw, 0.016, label="Kick rail")
            for i in range(n):
                p = a + d * ((i + 0.5) / n)
                block("Chock", darkw, (p.x, D + 0.05, p.z), (0.16, 0.1, 0.16))
                bolt((p.x, D + 0.21, p.z), (0, 1, 0), 0.02)

        for x0, x1 in ((-72.0, -62.1), (-61.3, -45.0)):
            kick((x0, D, 272.77), (x1, D, 272.77))
        kick((-72.0, D, 275.23), (-60.65, D, 275.23))
        kick((-59.35, D, 275.23), (-45.0, D, 275.23))
        for a, b in (((-72.0, 272.66), (-45.0, 272.66)), ((-72.0, 275.34), (-45.0, 275.34))):
            wallbox(a, b, D, D + 1.05)
        # -- head rails: posts and two rails, broken along the south --
        def guard(a, b, n, broken=False):
            a, b = Vector(a), Vector(b)
            for i in range(n + 1):
                p = a.lerp(b, i / n)
                short = broken and i in (2,)
                h = 0.32 if short else 1.0
                block("Guard post", oldw, (p.x, D + h / 2 - 0.1, p.z), (0.11, h + 0.2, 0.11), 0.012)
                if short:
                    block("Splinters", freshw, (p.x, D + h + 0.04, p.z), (0.03, 0.11, 0.05), 0, rot=Matrix.Rotation(0.2, 3, "Z"))
            for i in range(n):
                p, q = a.lerp(b, i / n), a.lerp(b, (i + 1) / n)
                if broken and i in (1, 2):
                    continue
                for h in (0.55, 0.98):
                    plank(p + Y * h, q + Y * h, 0.09, 0.07, deck2, 0.012, label="Guard rail")
            if broken:
                p, q = a.lerp(b, 1 / n), a.lerp(b, 2 / n)
                plank(p + Y * 0.98, p.lerp(q, 0.8) + Y * 0.1 + Vector((0, 0, 0.16)), 0.09, 0.07, deck2, 0.012)
                plank(p + Y * 0.55, p.lerp(q, 0.3) + Y * 0.5, 0.09, 0.07, deck2, 0.012)

        guard((-75.92, D, 271.08), (-72.08, D, 271.08), 3)
        guard((-75.92, D, 276.92), (-72.08, D, 276.92), 4, True)
        guard((-75.92, D, 271.08), (-75.92, D, 276.92), 4)
        guard((-72.08, D, 271.08), (-72.08, D, 272.7), 1)
        guard((-72.08, D, 275.3), (-72.08, D, 276.92), 1)
        for a, b in (((-76.06, 270.94), (-72.0, 270.94)), ((-76.06, 277.06), (-72.0, 277.06)), ((-76.06, 270.94), (-76.06, 277.06)),
                     ((-72.0, 270.94), (-72.0, 272.66)), ((-72.0, 275.34), (-72.0, 277.06))):
            wallbox(a, b, D, D + 1.1)
        # -- the walk up from the shingle --
        foot = land_below(-41.5, -8.0, 274.0) - 0.01
        top, bot = V(-45.0, D, 274), V(-41.5, foot, 274)
        d = bot - top
        ang = atan2(-d.y, d.x)
        for i in range(17):
            p = top + d * ((i + 0.5) / 17)
            block("Ramp board", (deckw, deck2)[i % 3 == 1], (p.x, p.y - 0.035, p.z), (0.198, 0.055, 2.2), 0.008,
                  rot=Matrix.Rotation(-ang, 3, "Z"))
            if i % 2:
                block("Cleat", darkw, (p.x, p.y + 0.004, p.z), (0.05, 0.03, 2.0), 0.006, rot=Matrix.Rotation(-ang, 3, "Z"))
        for z in (273.0, 275.0):
            plank(top + V(0, -0.14, z - 274), bot + V(0, -0.14, z - 274), 0.1, 0.16, darkw, 0.01)
        ramp(top + Y * 0.01, bot + Y * 0.01, 2.2)
        # -- ladder to the water, south side --
        for x in (-60.32, -59.68):
            sweep("Ladder stile", rust, [(x, D + 0.02, 275.05), (x, D + 0.55, 275.2), (x, D + 0.72, 275.36), (x, D + 0.55, 275.52),
                                        (x, D, 275.56), (x, -13.6, 275.62)], 0.027, 8)
            for y in (D - 0.14, D - 1.1):
                hbar((x, y, 275.57), (x, y, 275.28), 0.018, rustd, 6, "Stand-off")
        for i in range(8):
            y = D - 0.12 - i * 0.29
            hbar((-60.32, y, 275.565 + i * 0.006), (-59.68, y, 275.565 + i * 0.006), 0.016, rust if i % 3 else weedw, 7, "Rung")
        # -- fenders, bollards, gear --
        for x, z, s in ((-51, 275.42, 1), (-57, 275.42, 1), (-66, 275.42, 1), (-54, 272.58, -1), (-69, 272.58, -1)):
            y = D - 0.72 + rng.uniform(-0.08, 0.08)
            tyre((x + rng.uniform(-0.2, 0.2), y, z + s * 0.12), (0, 0, 1))
            chain([(x - 0.18, D + 0.0, z - s * 0.02), (x - 0.08, D - 0.1, z + s * 0.14), (x, y + 0.33, z + s * 0.12)], rust, 0.11, 0.045)
        for x, z in ((-50.0, 272.95), (-64.0, 275.05), (-75.45, 272.2), (-75.45, 275.6)):
            bollard(x, D, z)
            solid((x, D + 0.2, z), (0.3, 0.42, 0.3))
        coil(-74.75, D, 272.15, 0.34)
        rope([(-75.45, D + 0.2, 272.34), (-75.2, D + 0.03, 272.45), (-74.75, D + 0.03, 272.5), (-74.42, D + 0.05, 272.2)], 0.024)
        rope([(-64, D + 0.22, 275.18), (-64.3, D + 0.19, 275.34), (-64.9, D - 0.5, 275.55), (-65.6, -12.6, 275.9)], 0.022)
        hand_crane(-75.0, D, 274.1, 2.45 + pi)
        # lamp
        px, pz = -72.35, 271.4
        bk.lathe("Lamp post", iron, (px, D, pz), (px, D + 3.1, pz), [(0, 0.11), (0.1, 0.075), (0.12, 0.052), (0.97, 0.042), (1, 0.06)], 10)
        hbar((px, D + 2.98, pz), (px, D + 2.98, pz + 0.62), 0.025, iron, 8, "Lamp arm")
        hbar((px, D + 2.55, pz), (px, D + 2.97, pz + 0.42), 0.014, iron, 6, "Arm brace")
        lantern(px, D + 2.56, pz + 0.6, 7.5, 9.0, hang=0.43)
        solid((px, D + 0.9, pz), (0.16, 1.8, 0.16))
        # lifebuoy post
        block("Buoy post", whitew, (-62.5, D + 0.72, 275.22), (0.11, 1.44, 0.11), 0.012)
        block("Buoy hood", redp, (-62.5, D + 1.47, 275.15), (0.56, 0.05, 0.28), 0.012)
        block("Buoy board", redp, (-62.5, D + 1.08, 275.175), (0.6, 0.74, 0.03), 0.008)
        lifebuoy(-62.5, D + 1.08, 275.08, (0, 0, 1))
        solid((-62.5, D + 0.75, 275.18), (0.62, 1.5, 0.22))
        for x, y, z, a in ((-73.5, 0, 271.55, 0.05), (-74.35, 0, 271.58, -0.04), (-73.9, 0.4, 271.55, 0.12),
                           (-66.6, 0, 272.98, 1.62), (-67.3, 0, 273.02, 1.5)):
            lobster_pot(x, D + y, z, a)
        solid((-73.92, D + 0.38, 271.58), (1.7, 0.76, 0.6))
        solid((-66.95, D + 0.2, 273.05), (1.35, 0.4, 0.75))
        for x, y, z, a, spec in ((-72.7, 0, 276.45, 0.03, bluep), (-72.72, 0.22, 276.44, -0.06, bluep), (-72.75, 0.44, 276.45, 0.1, greyp),
                                 (-73.55, 0, 276.4, -0.18, greyp), (-55.2, 0, 274.9, 0.5, bluep)):
            fishbox(x, D + y, z, a, spec)
        solid((-73.1, D + 0.33, 276.42), (1.65, 0.66, 0.5))
        solid((-55.2, D + 0.13, 274.9), (0.75, 0.26, 0.5))
        shrouded_body(-74.0, D, 275.45, -0.12)
        solid((-73.95, D + 0.14, 275.45), (2.2, 0.28, 0.75))


# ================================================================ lettering atlas  art/headsigns.jpg
ATLAS = 1024
TILES = dict(station=(0, 0, 1024, 512), danger=(0, 512, 384, 704), fog=(384, 512, 768, 704), tide=(768, 512, 1024, 832),
             boat=(0, 704, 384, 800), wreck=(384, 704, 768, 800), **{f"grave{i}": (i * 170, 832, i * 170 + 170, 1024) for i in range(6)})


def paint_atlas():
    from PIL import Image, ImageDraw, ImageFilter, ImageFont

    noise = np.random.default_rng(1871)

    def font(size, name="DejaVuSerifCondensed-Bold"):
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/" + name + ".ttf", size)

    sheet = Image.new("RGB", (ATLAS, ATLAS), (60, 58, 52))

    def tile(key, bg, ink, lines, border=None, streaks=14, wear=1.0, sans=False):
        x0, y0, x1, y1 = TILES[key]
        w, h = x1 - x0, y1 - y0
        im = Image.new("RGB", (w, h), bg)
        d = ImageDraw.Draw(im)
        if border:
            d.rectangle((8, 8, w - 9, h - 9), outline=border, width=max(4, h // 60))
            d.rectangle((20, 20, w - 21, h - 21), outline=border, width=2)
        for text, cy, size, stretch in lines:
            f = font(int(size * h), "DejaVuSansCondensed-Bold" if sans else "DejaVuSerifCondensed-Bold")
            a, b, c2, e = f.getbbox(text)
            m = Image.new("L", (c2 - a + 4, e - b + 4))
            ImageDraw.Draw(m).text((2 - a, 2 - b), text, 255, font=f)
            tw = min(int(m.width * stretch), int(w * 0.88))
            m = m.resize((tw, m.height))
            im.paste(Image.new("RGB", m.size, ink), ((w - tw) // 2, int(cy * h - m.height / 2)), m)
        arr = np.asarray(im, float)
        base = np.asarray(Image.new("RGB", (w, h), bg), float)

        def blobs(cell):
            small = noise.random((max(2, h // cell), max(2, w // cell)))
            return np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float) / 255

        grime = 1.0 - 0.28 * wear * np.clip(blobs(40) - 0.35, 0, 1) - 0.16 * wear * blobs(5)
        arr = arr * grime[..., None]
        # Flaked paint shows the grey board beneath.
        flake = np.clip((blobs(14) * 0.6 + blobs(4) * 0.4 - (1 - 0.3 * wear)) * 14, 0, 1)[..., None]
        arr = arr * (1 - flake) + np.array([108, 100, 88]) * flake
        rim = np.clip(1 - np.minimum.reduce([np.arange(h)[:, None] * np.ones(w), (h - 1 - np.arange(h))[:, None] * np.ones(w),
                                             np.ones((h, 1)) * np.arange(w), np.ones((h, 1)) * (w - 1 - np.arange(w))]) / 26, 0, 1)
        arr = arr * (1 - 0.35 * rim * blobs(9))[..., None]
        for _ in range(streaks):
            sx, sy = noise.integers(10, w - 10), noise.integers(0, h // 2)
            length, width = noise.integers(h // 6, h // 2), noise.integers(2, 7)
            for k in range(int(width)):
                if sx + k < w:
                    end = min(h, sy + length)
                    fade = np.linspace(0.6, 0.0, end - sy)[:, None] * (1 - abs(k - width / 2) / width)
                    arr[sy:end, sx + k] = arr[sy:end, sx + k] * (1 - fade) + np.array([120, 58, 22]) * fade
        sheet.paste(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), (x0, y0))

    white, black = (206, 203, 188), (24, 26, 28)
    tile("station", white, black, [("MORROW HEAD LIGHT", 0.19, 0.17, 1.0), ("Est. 1871", 0.36, 0.11, 1.0),
                                   ("BOARD OF HARBOUR LIGHTS  \u00b7  NOTICE", 0.53, 0.068, 1.0),
                                   ("NO ADMITTANCE TO THE TOWER", 0.69, 0.11, 1.0),
                                   ("Persons found upon these premises without", 0.81, 0.052, 1.0),
                                   ("the Keeper's leave will be prosecuted.", 0.885, 0.052, 1.0)], black, 16, 0.72)
    tile("danger", (168, 34, 24), (222, 216, 200), [("DANGER", 0.33, 0.34, 1.0), ("CLIFF EDGE", 0.72, 0.24, 1.0)], (222, 216, 200), 7, 0.9, True)
    tile("fog", (212, 164, 30), black, [("FOG SIGNAL", 0.27, 0.24, 1.0), ("MAY SOUND", 0.54, 0.2, 1.0), ("WITHOUT WARNING", 0.79, 0.17, 1.0)], black, 8, 0.9, True)
    rows = [("TIDES  \u00b7  MORROW COVE", 0.09, 0.062, 1.0), ("DAY      HIGH       LOW", 0.2, 0.052, 1.0)]
    for i, (day, hi, lo) in enumerate([("MON", "04.12", "10.31"), ("TUE", "05.01", "11.18"), ("WED", "05.47", "12.02"),
                                       ("THU", "06.30", "00.21"), ("FRI", "07.14", "01.04"), ("SAT", "07.58", "01.47"), ("SUN", "-- . --", "-- . --")]):
        rows.append((f"{day}     {hi}     {lo}", 0.31 + i * 0.094, 0.05, 1.0))
    tile("tide", white, black, rows, black, 5, 0.7)
    tile("boat", (28, 46, 66), (214, 208, 182), [("GRACE ELLEN", 0.5, 0.5, 1.1)], (190, 170, 110), 3, 0.8)
    tile("wreck", (30, 30, 34), (206, 204, 196), [("KITTIWAKE  MH 14", 0.5, 0.46, 1.0)], None, 12, 1.0, True)
    graves = [("ELIAS", "PENHALE", "Keeper", "1826-1889"), ("MARY ANN", "PENHALE", "his wife", "1831-1884"),
              ("THOMAS", "VOSPER", "lost off the", "Point  1902"), ("SARAH", "KEMP", "aged 7 yrs", "1911"),
              ("UNKNOWN", "SAILOR", "cast ashore", "Dec. 1917"), ("J. H.", "TREWIN", "thirty years", "a Keeper")]
    for i, (a, b, c3, d3) in enumerate(graves):
        tile(f"grave{i}", (124, 124, 116), (42, 42, 40), [("\u2720", 0.13, 0.13, 1.0), (a, 0.33, 0.13, 1.0), (b, 0.49, 0.13, 1.0),
                                                     (c3, 0.68, 0.09, 1.0), (d3, 0.81, 0.09, 1.0)], None, 1, 0.8)
    sheet.save("art/headsigns.jpg", quality=92)


def sign(key, x, y, z, w, h):
    """A printed face on a board, looking along local +z."""
    x0, y0, x1, y1 = TILES[key]
    bk.decal(((x0 + 3) / ATLAS, (y0 + 3) / ATLAS, (x1 - 3) / ATLAS, (y1 - 3) / ATLAS), x, y, z, w, h, "headsigns", name="Lettering")


# ================================================================ 5. grounds
def yard(name, slot):
    section(name, origin=(500 + slot * 9, 0, 0))


def gate_pier():
    yard("GatePier", 0)
    block("Footing", stone2, (0, 0.09, 0), (0.92, 0.22, 0.92), 0.02)
    block("Plinth", dstone, (0, 0.33, 0), (0.82, 0.26, 0.82), 0.035)
    y = 0.46
    for i, h in enumerate([0.34, 0.29, 0.33, 0.28, 0.32, 0.3]):
        cut = 0.07 if i % 2 else -0.06
        for a, b in ((-0.33, cut), (cut, 0.33)):
            sp = (stone1, dstone, stone3, stone1)[rng.randrange(4)]
            if i % 2:
                block("Ashlar", sp, ((a + b) / 2, y + h / 2, 0), (b - a - 0.012, h - 0.012, 0.66), 0.018)
            else:
                block("Ashlar", sp, (0, y + h / 2, (a + b) / 2), (0.66, h - 0.012, b - a - 0.012), 0.018)
        block("Mortar", stone2, (0, y + h / 2, 0), (0.635, h, 0.635))
        y += h
    block("Neck", stone2, (0, y + 0.04, 0), (0.72, 0.08, 0.72), 0.02)
    block("Cap", dstone, (0, y + 0.15, 0), (0.88, 0.15, 0.88), 0.045)
    t = y + 0.225
    mesh("Cap stone", stone1, [(-0.36, t, -0.36), (0.36, t, -0.36), (0.36, t, 0.36), (-0.36, t, 0.36), (0, t + 0.22, 0)],
         [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)], 0.015)
    lump((0, t + 0.3, 0), 0.13, dstone, (1, 1, 1), 10, 6, 0.01, "Ball finial")
    solid((0, 1.35, 0), (0.82, 2.7, 0.82))


def gate_leaf(name, slot, s):
    """Wrought iron, hinged at the origin and reaching s metres along x."""
    yard(name, slot)
    W = 1.72

    def top(u):
        return 1.62 + 0.42 * (u / W) ** 1.6

    def bar(a, b, w=0.028, d=0.028, label="Bar"):
        plank((s * a[0], a[1], a[2]), (s * b[0], b[1], b[2]), w, d, iron, 0, up=(0, 0, 1), label=label)

    for u, w in ((0.035, 0.065), (W - 0.03, 0.05)):
        block("Stile", iron, (s * u, (top(u) + 0.16) / 2, 0), (w, top(u) - 0.08, w), 0.008)
        bk.lathe("Stile knop", iron, (s * u, top(u) + 0.03, 0), (s * u, top(u) + 0.19, 0), [(0, 0.022), (0.3, 0.042), (0.65, 0.028), (1, 0.004)], 8)
    for y in (0.16, 0.5, 1.28):
        bar((0.03, y, 0), (W - 0.03, y, 0), 0.052, 0.022, "Rail")
    pts = [(s * (0.03 + (W - 0.06) * i / 12), top(0.03 + (W - 0.06) * i / 12) - 0.12, 0) for i in range(13)]
    sweep("Top rail", iron, pts, 0.022, 6)
    n = 13
    for i in range(1, n):
        u = 0.035 + (W - 0.065) * i / n
        h = top(u) + 0.05
        roundbar((s * u, 0.16, 0), (s * u, h, 0), 0.0125, iron, n=6, label="Upright")
        bk.lathe("Spear", iron, (s * u, h - 0.01, 0), (s * u, h + 0.135, 0), [(0, 0.012), (0.16, 0.027), (0.3, 0.015), (0.5, 0.032), (1, 0.001)], 5, caps=(False, False))
        roundbar((s * u, top(u) - 0.14, 0), (s * u, top(u) - 0.1, 0), 0.022, rustd, n=6, label="Collar")
    for i in range(n):
        u = 0.035 + (W - 0.065) * (i + 0.5) / n
        roundbar((s * u, 0.16, 0), (s * u, 0.43, 0), 0.008, iron, n=4, label="Dog bar")
        roundbar((s * u, 0.43, 0), (s * u, 0.49, 0), 0.02, iron, 0.001, 4, "Dog point")
    # Scrollwork: an overthrow of paired curls in the middle band.
    def scroll(cu, cy, r, turn, start):
        pts = []
        for i in range(13):
            t = i / 12
            a = start + turn * t * 7.0
            k = r * (1 - 0.74 * t)
            pts.append((s * (cu + k * cos(a)), cy + k * sin(a), 0.016))
        sweep("Scroll", iron, pts, 0.009, 4)

    for i in range(4):
        u = 0.235 + i * 0.418
        scroll(u - 0.1, 0.76, 0.105, 1, -0.2)
        scroll(u + 0.1, 0.76, 0.105, -1, pi + 0.2)
        scroll(u - 0.1, 1.03, 0.105, -1, 0.2)
        scroll(u + 0.1, 1.03, 0.105, 1, pi - 0.2)
    bar((0.04, 0.89, 0), (W - 0.04, 0.89, 0), 0.02, 0.012, "Scroll rail")
    for y in (0.32, 1.45):
        roundbar((0, y - 0.07, 0), (0, y + 0.07, 0), 0.032, iron, n=10, label="Hinge eye")
        roundbar((0, y - 0.13, 0), (0, y - 0.07, 0), 0.019, rust, n=8, label="Pintle")
        bar((0, y, 0), (0.09, y, 0), 0.04, 0.02, "Hinge strap")
        bar((-0.12, y - 0.11, 0), (0, y - 0.11, 0), 0.03, 0.03, "Pintle arm")
    block("Latch box", rustd, (s * (W - 0.09), 1.06, 0), (0.12, 0.09, 0.05), 0.008)
    torus("Latch ring", rust, (s * (W - 0.13), 0.99, 0.045), Z, 0.05, 0.008, 12, 4)
    for i in range(11):
        bolt((s * (0.12 + i * 0.148), 1.28, 0.012), (0, 0, 1), 0.009)
    solid((s * W / 2, 1.0, 0), (W, 2.0, 0.09))


def post_sign(name, slot, key, w, h, height, post_gap=None, hood=False):
    yard(name, slot)
    gap = post_gap if post_gap is not None else w / 2 + 0.07
    posts = (-gap, gap) if gap else (0,)
    top = height + h / 2
    for x in posts:
        z = 0 if gap else -0.055
        block("Sign post", oldw, (x, (top + 0.1) / 2 - 0.05, z), (0.11, top + 0.2, 0.11), 0.014)
        mesh("Post cap", darkw, [(x - 0.07, top + 0.095, z - 0.07), (x + 0.07, top + 0.095, z - 0.07), (x + 0.07, top + 0.095, z + 0.07),
                                 (x - 0.07, top + 0.095, z + 0.07), (x, top + 0.19, z)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)])
        for k in range(3):
            lump((x + rng.uniform(-0.1, 0.1), 0.03, z + rng.uniform(-0.1, 0.1)), rng.uniform(0.06, 0.1), rock, n=6, rings=3)
    for i in range(3):
        block("Sign board", greyp, (0, height - h / 2 + h * (i + 0.5) / 3, -0.005), (w, h / 3 - 0.004, 0.032), 0.005)
    sign(key, 0, height, 0.0135, w - 0.02, h - 0.02)
    for sy in (-1, 1):
        block("Board frame", darkw, (0, height + sy * (h / 2 + 0.014), 0.006), (w + 0.07, 0.038, 0.062), 0.007)
    for sx in (-1, 1):
        block("Board frame", darkw, (sx * (w / 2 + 0.016), height, 0.006), (0.034, h, 0.056), 0.007)
        for sy in (-1, 1):
            bolt((sx * (w / 2 - 0.05), height + sy * (h / 2 - 0.05), 0.014), (0, 0, 1), 0.01)
    for x in (-w / 3, w / 3):
        block("Back batten", oldw, (x, height, -0.034), (0.08, h - 0.04, 0.028), 0.004)
    if hood:
        block("Head beam", oldw, (0, top + 0.085, 0), (w + 0.26, 0.11, 0.09), 0.012)
        for sz in (-1, 1):
            block("Hood", darkw, (0, top + 0.17 - 0.006, sz * 0.066), (w + 0.44, 0.03, 0.15), 0.006, rot=Matrix.Rotation(sz * 0.32, 3, "X"))
        block("Hood ridge", rustd, (0, top + 0.21, 0), (w + 0.45, 0.02, 0.05), 0.004)
    solid((0, (top + 0.2) / 2, 0), (w + 0.2, top + 0.2, 0.16))


def face_stone(x0, x1, y0, y1, z, out, inner, spec, wob0=0.0, wob1=0.0):
    """One walling stone seen from one side: a face and four edges, no hidden back."""
    j = 0.032
    w, h = x1 - x0, y1 - y0

    def r(a, b):
        return rng.uniform(a, b)

    back = [(x0, y0 + wob0, inner), (x1, y0 + wob1, inner), (x1, y1 + wob1, inner), (x0, y1 + wob0, inner)]
    front = [(x0 + r(0.0, 0.07) * min(1, w * 3), y0 + wob0 + r(0.0, 0.05), z + out * r(-j, j)),
             (x1 - r(0.0, 0.07) * min(1, w * 3), y0 + wob1 + r(0.0, 0.05), z + out * r(-j, j)),
             (x1 - r(0.0, 0.06), y1 + wob1 - r(0.0, 0.055), z + out * r(-j, j)),
             (x0 + r(0.0, 0.06), y1 + wob0 - r(0.0, 0.055), z + out * r(-j, j))]
    verts = back + front
    faces = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    if out < 0:
        faces = [f[::-1] for f in faces]
    mesh("Walling", spec, verts, faces, closed=False)


COURSES = [(0.0, 0.29), (0.29, 0.51), (0.51, 0.70), (0.70, 0.85), (0.85, 0.97)]
DRY = [grey("slab", k, (1.0, 1.0, 0.98)) for k in (0.96, 1.02, 0.89, 0.92, 1.04, 0.98)]


def half_at(y):
    return 0.27 - 0.07 * y


def course(x0, x1, k, out, phase=0.0, mean=0.36, keep=None):
    y0, y1 = COURSES[k]
    n = max(1, round((x1 - x0) / mean))
    w = [rng.uniform(0.5, 1.55) for _ in range(n)]
    scale = (x1 - x0) / sum(w)
    x = x0 + phase

    def wob(q, line):
        # Repeats every three metres so that copies still meet.
        return 0.0 if line in (0, 5) else 0.028 * sin(2 * pi * q / 3.0 * (1 + line % 3) + line * 2.1 + out)

    for i in range(n):
        a, x = x, x + w[i] * scale
        if keep and not keep((a + x) / 2, k):
            continue
        z = out * half_at((y0 + y1) / 2)
        lift = (wob(a, k) + wob(x, k)) / 2 - (wob(a, k + 1) + wob(x, k + 1)) / 2
        face_stone(a + 0.003, x - 0.003, y0 + 0.002, y1 + rng.uniform(-0.012, 0.012) - lift * 0, z, out, out * 0.08,
                   DRY[rng.randrange(len(DRY))], wob(a, k), wob(x, k))


def cope(x, w, y=0.955, lean=0.0, z=0.0):
    h = rng.uniform(0.13, 0.25)
    stone((x, y + h / 2 - 0.02, z), (w * rng.uniform(0.85, 1.1), h, rng.uniform(0.4, 0.5)), DRY[rng.randrange(len(DRY))], 0.04,
          rot=Matrix.Rotation(lean + rng.uniform(-0.17, 0.17), 3, "Z"))


def wall_run():
    yard("WallRun", 6)
    for k in range(len(COURSES)):
        for out in (-1, 1):
            course(-1.5, 1.5, k, out, 0.02 + 0.1 * (k % 2))
    # Hearting seen through the joints. It ends on the join planes exactly.
    block("Hearting", ("shale", (0.75, 0.78, 0.78)), (0, 0.47, 0), (3.0, 0.94, 0.36))
    for i in range(17):
        cope(-1.5 + 3.0 * (i + 0.5) / 17 + 0.015, 0.16, lean=0.16)
    solid((0, 0.6, 0), (3.0, 1.2, 0.52))


def wall_end():
    yard("WallEnd", 7)
    for k, (y0, y1) in enumerate(COURSES):
        h = half_at((y0 + y1) / 2) + 0.025
        cuts = [(-0.35, 0.35)] if k % 2 == 0 else [(-0.35, -0.02), (0.0, 0.35)]
        for a, b in cuts:
            stone(((a + b) / 2, (y0 + y1) / 2, 0), (b - a - 0.008, y1 - y0 - 0.008, h * 2), DRY[rng.randrange(len(DRY))], 0.016, 0.018)
    for x in (-0.235, 0.0, 0.235):
        cope(x, 0.22, lean=0.04)
    solid((0, 0.6, 0), (0.7, 1.2, 0.56))


def wall_gap():
    yard("WallGap", 8)
    heights = lambda x: 5 if abs(x) > 1.22 else 4 if abs(x) > 1.0 else 3 if abs(x) > 0.82 else 2 if abs(x) > 0.66 else 1 if abs(x) > 0.5 else 0
    for k in range(len(COURSES)):
        for out in (-1, 1):
            course(-1.5, 1.5, k, out, 0.02 + 0.07 * (k % 2), 0.3, keep=lambda x, c_: c_ < heights(x))
    for s in (-1, 1):
        for a, b, top in ((1.22, 1.5, 0.96), (0.9, 1.22, 0.68), (0.62, 0.9, 0.47)):
            block("Hearting", ("shale", (0.6, 0.62, 0.62)), (s * (a + b) / 2, top / 2 - 0.02, 0), (b - a, top, 0.3))
        for x in (1.29, 1.45):
            cope(s * x, 0.16, lean=0.16)
    for i in range(46):
        x = rng.gauss(0, 0.38)
        z = rng.gauss(0.08, 0.34)
        r = rng.uniform(0.07, 0.17)
        heap = max(0.0, 0.2 - abs(x) * 0.18 - abs(z) * 0.25)
        lump((x, r * 0.4 + heap, z), r, DRY[rng.randrange(len(DRY))], (1.25, 0.6, 1.0), 5, 3, 0.3, "Fallen stone")
    for s in (-1, 1):
        solid((s * 1.14, 0.6, 0), (0.72, 1.2, 0.52))
    solid((0, 0.08, 0.05), (1.5, 0.16, 0.5))
    for side in (-1, 1):
        ramp((0, 0.16, 0.05 + side * 0.25), (0, -0.01, 0.05 + side * 0.75), 1.5)


railr = ("steel", (0.52, 0.36, 0.27))


def stanchion(x, lean=(0.0, 0.0)):
    top = V(x + lean[0], 1.07, lean[1])
    roundbar((x, -0.12, 0), top, 0.024, railr, 0.02, 6, "Stanchion")
    bk.lathe("Ball", railr, top - Y * 0.012, top + Y * 0.062, [(0, 0.018), (0.35, 0.037), (0.7, 0.031), (1, 0.003)], 6)
    block("Stanchion foot", stone2, (x, 0.02, 0), (0.17, 0.09, 0.17))
    return top


def mid_eye(top, base_x):
    return V(base_x, 0, 0).lerp(top, 0.52)


def cliff_rails():
    yard("CliffRail", 9)
    for x in (-1.5, 0.0):
        stanchion(x)
    for a, b in ((-1.5, 0.0), (0.0, 1.5)):
        chain(sag((a, 1.03, 0), (b, 1.03, 0), 0.085, 6), railr, 0.235, 0.07, 0.012)
        sweep("Lower chain", ("steel", (0.34, 0.24, 0.18)), sag((a, 0.56, 0), (b, 0.56, 0), 0.07, 4), 0.013, 3, (False, False))
    solid((0, 0.55, 0), (3.0, 1.1, 0.1))
    yard("CliffRailPost", 10)
    stanchion(0.0)
    solid((0, 0.55, 0), (0.1, 1.1, 0.1))
    yard("CliffRailBroken", 11)
    stanchion(-1.5)
    top = stanchion(0.0, (0.34, 0.27))
    chain(sag((-1.5, 1.03, 0), top, 0.12, 6), railr, 0.2, 0.065, 0.012)
    chain([top, (top.x + 0.12, 0.6, top.z + 0.07), (top.x + 0.2, 0.06, top.z + 0.12), (top.x + 0.55, 0.02, top.z + 0.2)], railr, 0.2, 0.065, 0.012)
    sweep("Lower chain", railr, [(-1.5, 0.56, 0), (-1.1, 0.14, 0.03), (-0.75, 0.02, 0.09), (-0.3, 0.015, 0.02)], 0.011, 3)
    solid((-0.75, 0.55, 0), (1.55, 1.1, 0.12))
    solid((0.17, 0.5, 0.13), (0.3, 1.0, 0.3))


def bench():
    yard("Bench", 12)
    for s in (-1, 1):
        x = s * 0.82
        for path, r in (([(x, 0, 0.24), (x, 0.2, 0.2), (x, 0.42, 0.24), (x, 0.62, 0.27), (x, 0.66, 0.16), (x, 0.66, -0.18)], 0.028),
                        ([(x, 0, -0.33), (x, 0.22, -0.23), (x, 0.43, -0.22), (x, 0.66, -0.27), (x, 0.92, -0.34)], 0.03),
                        ([(x, 0.4, 0.23), (x, 0.37, 0.0), (x, 0.4, -0.22)], 0.026),
                        ([(x, 0.66, 0.26), (x, 0.55, 0.14), (x, 0.57, 0.04), (x, 0.64, 0.07), (x, 0.61, 0.12)], 0.014)):
            sweep("Cast end", iron, path, r, 7)
        for z in (0.24, -0.33):
            block("Foot plate", rustd, (x, 0.012, z), (0.12, 0.024, 0.12), 0.006)
            bolt((x + 0.035, 0.024, z + 0.035), (0, 1, 0), 0.01)
    for i, z in enumerate((0.2, 0.09, -0.02, -0.13)):
        block("Seat slat", (deck2, deckw)[i % 2], (0, 0.445 - 0.004 * (i == 0), z), (1.82, 0.034, 0.095), 0.01)
        for s in (-1, 1):
            bolt((s * 0.82, 0.462, z), (0, 1, 0), 0.01)
    for i, (y, z) in enumerate(((0.56, -0.235), (0.69, -0.267), (0.82, -0.3))):
        if i == 1:
            block("Broken slat", deck2, (-0.33, y, z), (1.14, 0.095, 0.03), 0.008, rot=Matrix.Rotation(-0.24, 3, "X") @ Matrix.Rotation(-0.035, 3, "Z"))
            block("Splinter", freshw, (0.265, y - 0.03, z), (0.09, 0.03, 0.02))
        else:
            block("Back slat", (deck2, deckw)[i % 2], (0, y, z), (1.82, 0.095, 0.03), 0.008, rot=Matrix.Rotation(-0.24, 3, "X"))
    solid((0, 0.24, -0.04), (1.8, 0.48, 0.6))
    solid((0, 0.7, -0.29), (1.8, 0.5, 0.14))


def weather_mast():
    yard("WeatherMast", 13)
    H = 12.0

    def legp(i, y):
        r = 0.34 - 0.2 * y / H
        a = tau * i / 3 + pi / 2
        return V(r * cos(a), y, r * sin(a))

    block("Mast footing", stone2, (0, 0.06, 0), (1.0, 0.18, 1.0), 0.025)
    bays = 14
    for i in range(3):
        roundbar(legp(i, 0.1), legp(i, H), 0.028, galv, 0.022, 6, "Leg")
        bolt(legp(i, 0.15) + V(0, 0, 0.05), (0, 0, 1), 0.02)
        block("Leg shoe", rustd, legp(i, 0.19), (0.11, 0.09, 0.11), 0.008)
    for k in range(bays):
        y0, y1 = 0.3 + k * (H - 0.4) / bays, 0.3 + (k + 1) * (H - 0.4) / bays
        for i in range(3):
            j = (i + 1) % 3
            roundbar(legp(i, y1), legp(j, y1), 0.009, galv, n=4, label="Girt")
            a, b = (i, j) if k % 2 else (j, i)
            roundbar(legp(a, y0), legp(b, y1), 0.008, galv if k % 3 else rust, n=4, label="Lacing")
    # ladder up the north face
    for s in (-1, 1):
        roundbar((s * 0.13, 0.2, -0.37), (s * 0.085, 10.6, -0.2), 0.014, iron, n=5, label="Ladder rail")
    for i in range(36):
        y = 0.4 + i * 0.28
        t = (y - 0.2) / 10.4
        roundbar((-0.13 + 0.045 * t, y, -0.37 + 0.17 * t), (0.13 - 0.045 * t, y, -0.37 + 0.17 * t), 0.009, rust, n=4, label="Rung")
    # head: platform, anemometer, vane, aerial
    block("Head plate", rustd, (0, H, 0), (0.42, 0.035, 0.42), 0.006)
    roundbar((-0.75, H + 0.35, 0), (0.75, H + 0.35, 0), 0.018, galv, n=6, label="Crossarm")
    roundbar((0, H, 0), (0, H + 0.35, 0), 0.03, galv, n=6, label="Stub")
    roundbar((-0.72, H + 0.35, 0), (-0.72, H + 0.62, 0), 0.016, galv, n=6, label="Spindle")
    for i in range(3):
        a = tau * i / 3 + 0.4
        tip = V(-0.72 + 0.2 * cos(a), H + 0.6, 0.2 * sin(a))
        roundbar((-0.72, H + 0.6, 0), tip, 0.007, galv, n=4, label="Cup arm")
        t = V(-sin(a), 0, cos(a))
        bk.lathe("Cup", blacke, tip - t * 0.045, tip + t * 0.03, [(0, 0.006), (0.25, 0.04), (1, 0.062)], 8, caps=(True, False))
    roundbar((0.72, H + 0.35, 0), (0.72, H + 0.66, 0), 0.016, galv, n=6, label="Spindle")
    roundbar((0.42, H + 0.66, 0), (1.02, H + 0.66, 0), 0.011, iron, n=5, label="Vane boom")
    mesh("Vane tail", redp, [(x, y, z) for z in (-0.006, 0.006) for x, y in [(0.92, H + 0.66), (1.18, H + 0.5), (1.18, H + 0.82)]],
         [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)])
    roundbar((0.42, H + 0.66, 0), (0.33, H + 0.66, 0), 0.028, iron, 0.006, 6, "Vane nose")
    roundbar((0, H + 0.35, 0), (0, H + 2.1, 0), 0.01, iron, 0.004, 5, "Whip aerial")
    for y in (H + 1.0, H + 1.45):
        roundbar((-0.22, y, 0), (0.22, y, 0), 0.006, iron, n=4, label="Aerial element")
    # storm cones on their yard
    roundbar((-1.15, 8.6, 0.2), (1.15, 8.6, 0.2), 0.022, oldw, n=6, label="Yard")
    for x, y0, y1 in ((-1.05, 7.35, 7.85), (-1.05, 6.75, 7.25)):
        roundbar((x, y0, 0.2), (x, y1, 0.2), 0.27, blacke, 0.012, 12, "Storm cone")
    roundbar((-1.05, 8.6, 0.2), (-1.05, 7.82, 0.2), 0.006, ropec, n=4, label="Halyard")
    foot = legp(1, 1.15)
    rope([(-1.05, 6.75, 0.2), (-0.6, 3.6, 0.0), tuple(foot + V(-0.035, 0, 0))], 0.007, ropec, 3)
    block("Cleat", iron, foot + V(-0.03, -0.03, 0), (0.05, 0.16, 0.05), 0.008)
    for i in range(3):
        a = tau * i / 3 + pi / 2
        for h, r in ((7.0, 3.2), (11.2, 4.6)):
            foot = V(r * cos(a), 0.12, r * sin(a))
            start = legp(i, h)
            roundbar(start, foot, 0.007, iron, n=3, label="Guy")
            d = (start - foot).normalized()
            roundbar(foot + d * 0.25, foot + d * 0.5, 0.022, rust, n=6, label="Bottle screw")
        for r in (3.2, 4.6):
            foot = V(r * cos(a), 0.0, r * sin(a))
            block("Anchor block", stone2, foot + Y * 0.04, (0.3, 0.16, 0.3), 0.02)
            torus("Anchor eye", rust, foot + Y * 0.15, X, 0.05, 0.012, 8, 4)
    solid((0, 2.0, -0.05), (0.66, 4.0, 0.66))


def flag_staff():
    yard("FlagStaff", 14)
    block("Staff footing", stone2, (0, 0.07, 0), (0.7, 0.2, 0.7), 0.03)
    for x in (-0.14, 0.14):
        block("Tabernacle", oldw, (x, 0.65, 0), (0.09, 1.2, 0.2), 0.012)
        for y in (0.4, 0.95):
            bolt((x * 1.34, y, 0), (1 if x > 0 else -1, 0, 0), 0.026)
    bk.lathe("Staff", whitew, (0, 0.2, 0), (0, 9.2, 0), [(0, 0.095), (0.3, 0.09), (0.65, 0.068), (1, 0.04)], 10)
    bk.lathe("Truck", redp, (0, 9.2, 0), (0, 9.33, 0), [(0, 0.045), (0.4, 0.085), (0.7, 0.06), (1, 0.01)], 10)
    roundbar((-1.0, 7.0, 0.08), (1.0, 7.0, 0.08), 0.032, whitew, n=8, label="Yard")
    for s in (-1, 1):
        rope([(s * 0.98, 7.0, 0.08), (0, 8.4, 0.03)], 0.006, ropec, 3)
    rope([(0, 9.18, 0.06), (0.03, 5.0, 0.19), (0.02, 1.25, 0.12)], 0.007, ropec, 3, "Halyard")
    rope([(0, 9.18, -0.05), (0.12, 5.4, 0.05), (0.02, 1.25, 0.12)], 0.007, ropec, 3, "Halyard")
    block("Cleat", iron, (0, 1.23, 0.115), (0.04, 0.17, 0.035), 0.008)
    # what is left of the ensign
    n, m = 8, 5
    verts = []
    for i in range(n + 1):
        u = i / n
        for j in range(m + 1):
            v = j / m
            ragged = 1.0 - (0.35 * rng.random() if i == n else 0)
            verts.append((0.04 + u * 1.05 * ragged, 9.0 - v * 0.62 - u * u * 0.34 + 0.03 * sin(u * 9 + v * 3), 0.06 + 0.13 * sin(u * 8.0) * u))
    for flip in (False, True):
        faces = []
        for i in range(n):
            for j in range(m):
                if (i, j) in ((6, 2), (7, 4), (5, 3), (7, 0)):
                    continue
                a = i * (m + 1) + j
                f = (a, a + 1, a + m + 2, a + m + 1)
                faces.append(f[::-1] if flip else f)
        mesh("Ensign", ("cloth", (0.45, 0.07, 0.05)), verts, faces, closed=False, shade=True)
    solid((0, 0.9, 0), (0.42, 1.8, 0.34))


def headstone(x, z, kind, tile_i, lean, turn=0.0):
    with frame(x, 0, z, turn):
        rot = Matrix.Rotation(lean, 3, "X") @ Matrix.Rotation(rng.uniform(-0.05, 0.05), 3, "Z")

        def P(px, py, pz):
            return rot @ V(px, py, pz)

        def slab_(outline, th, spec):
            n = len(outline)
            v = [P(px, py, pz) for pz in (-th / 2, th / 2) for px, py in outline]
            faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
            mesh("Headstone", spec, v, faces, 0.012)

        spec = (stone1, stone3, stone2)[tile_i % 3]
        w, h = rng.uniform(0.52, 0.6), rng.uniform(0.82, 0.98)
        th = 0.11
        if kind == 0:  # round head
            out = [(-w / 2, -0.15), (w / 2, -0.15), (w / 2, h - w / 2)] + [(w / 2 * cos(pi * i / 8), h - w / 2 + w / 2 * sin(pi * i / 8)) for i in range(1, 8)] + [(-w / 2, h - w / 2)]
        elif kind == 1:  # gabled
            out = [(-w / 2, -0.15), (w / 2, -0.15), (w / 2, h - 0.17), (0, h + 0.06), (-w / 2, h - 0.17)]
        else:  # shouldered
            out = [(-w / 2, -0.15), (w / 2, -0.15), (w / 2, h - 0.2), (w / 2 - 0.08, h - 0.14), (w / 4, h + 0.02), (0, h + 0.05), (-w / 4, h + 0.02), (-w / 2 + 0.08, h - 0.14), (-w / 2, h - 0.2)]
        slab_(out, th, spec)
        x0, y0, x1, y1 = TILES[f"grave{tile_i}"]
        iw, ih = 0.38, 0.43
        pts = [P(px, py, th / 2 + 0.003) for px, py in ((-iw / 2, h - 0.6), (iw / 2, h - 0.6), (iw / 2, h - 0.6 + ih), (-iw / 2, h - 0.6 + ih))]
        uv = [(x0 / ATLAS, 1 - y1 / ATLAS), (x1 / ATLAS, 1 - y1 / ATLAS), (x1 / ATLAS, 1 - y0 / ATLAS), (x0 / ATLAS, 1 - y0 / ATLAS)]
        ob = part("Inscription", ("headsigns", (1.0, 1.0, 1.0)), [tuple(p) for p in pts], [(0, 1, 2, 3)], uv=uv)
        ob["cast"] = False
        for k in range(4):
            lump((rng.uniform(-0.3, 0.3), 0.0, rng.uniform(-0.1, 0.2)), rng.uniform(0.03, 0.06), ("cloth", (0.12, 0.17, 0.06)), (1, 0.7, 1), 5, 3, 0.4, "Turf tuft")
        solid((0, h / 2, 0), (w, h, 0.18))


def mound(x, z, w, L, h, spec=soilc):
    n, m = 8, 12
    verts, faces = [], []
    for j in range(m + 1):
        v = j / m * 2 - 1
        for i in range(n + 1):
            u = i / n * 2 - 1
            k = max(0.0, 1 - u * u) ** 0.7 * max(0.0, 1 - v ** 4) ** 0.6
            edge = i in (0, n) or j in (0, m)
            verts.append((x + u * w / 2 + rng.uniform(-0.03, 0.03), -0.02 if edge else h * k + rng.uniform(-0.025, 0.035), z + v * L / 2 + rng.uniform(-0.03, 0.03)))
            if i and j:
                a = (j - 1) * (n + 1) + i - 1
                faces.append((a, a + n + 1, a + n + 2, a + 1))
    mesh("Mound", spec, verts, faces, closed=False, shade=True)
    for k in range(18):
        lump((x + rng.uniform(-w, w) * 0.55, 0.02, z + rng.uniform(-L, L) * 0.55), rng.uniform(0.03, 0.07), spec, (1, 0.7, 1), 5, 3, 0.35, "Clod")


def shovel(tip, handle_top):
    tip, top = Vector(tip), Vector(handle_top)
    d = (top - tip).normalized()
    side = d.cross(Z).normalized()
    if side.length < 0.1:
        side = X.copy()
    nrm = side.cross(d).normalized()
    pts = []
    for t, w in ((0.0, 0.07), (0.08, 0.11), (0.27, 0.115), (0.29, 0.03)):
        for s in (-1, 1):
            for k in (-0.006, 0.006):
                pts.append(tip + d * t + side * (w * s) + nrm * (k + (0.022 if abs(s) else 0) * (1 - t * 3)))
    faces = []
    for i in range(3):
        a = i * 4
        faces += [(a, a + 2, a + 6, a + 4), (a + 1, a + 5, a + 7, a + 3), (a, a + 4, a + 5, a + 1), (a + 2, a + 3, a + 7, a + 6)]
    faces += [(0, 1, 3, 2), (12, 14, 15, 13)]
    mesh("Shovel blade", rustd, pts, faces)
    roundbar(tip + d * 0.26, tip + d * 0.42, 0.027, rust, 0.021, 8, "Socket")
    roundbar(tip + d * 0.4, top, 0.019, deckw, n=8, label="Shaft")
    for s in (-1, 1):
        roundbar(top - d * 0.02, top + d * 0.1 + side * (0.065 * s), 0.013, deckw, n=6, label="Grip fork")
    roundbar(top + d * 0.1 - side * 0.07, top + d * 0.1 + side * 0.07, 0.018, oldw, n=8, label="Grip")


def graves():
    yard("Graves", 15)
    # railing: 6 x 5 m, gate gap to the north (-z)
    corners = [(-3.0, -2.5), (3.0, -2.5), (3.0, 2.5), (-3.0, 2.5)]
    runs = [((-3.0, -2.5), (-0.55, -2.5)), ((0.55, -2.5), (3.0, -2.5)), (corners[1], corners[2]), (corners[2], corners[3]), (corners[3], corners[0])]
    for a, b in runs:
        a, b = V(a[0], 0, a[1]), V(b[0], 0, b[1])
        d = b - a
        for y in (0.17, 0.82):
            plank(a + Y * y, b + Y * y, 0.014, 0.038, iron, 0, label="Grave rail")
        n = round(d.length / 0.21)
        for i in range(1, n):
            p = a + d * (i / n)
            lean = V(rng.uniform(-0.015, 0.015), 0, rng.uniform(-0.015, 0.015))
            roundbar(p + Y * 0.05, p + Y * 0.98 + lean, 0.0095, iron, n=4, label="Paling")
            roundbar(p + Y * 0.975 + lean, p + Y * 1.08 + lean, 0.024, rustd, 0.001, 4, "Point")
        solid_a, solid_b = (a.x, a.z), (b.x, b.z)
        wallbox(solid_a, solid_b, 0, 1.1, 0.08)
    for x, z in corners + [(-0.55, -2.5), (0.55, -2.5)]:
        block("Corner post", iron, (x, 0.55, z), (0.07, 1.15, 0.07), 0.01)
        lump((x, 1.19, z), 0.055, rustd, (1, 1.2, 1), 8, 5, 0.02, "Post knop")
        block("Kerb stone", stone2, (x, 0.04, z), (0.22, 0.13, 0.22), 0.02)
    for a, b in runs:
        mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        L = hypot(b[0] - a[0], b[1] - a[1])
        for i in range(max(1, round(L / 0.9))):
            t = (i + 0.5) / max(1, round(L / 0.9))
            stone((a[0] + (b[0] - a[0]) * t, 0.02, a[1] + (b[1] - a[1]) * t), (L / max(1, round(L / 0.9)) - 0.02, 0.11, 0.17), stone2, 0.015,
                  rot=Matrix.Rotation(atan2(-(b[1] - a[1]), b[0] - a[0]), 3, "Y"))
    # the little gate stands open
    with frame(-0.52, 0, -2.5, 1.9):
        for y in (0.2, 0.8):
            block("Wicket rail", iron, (0.5, y, 0), (0.98, 0.038, 0.014))
        for i in range(7):
            x = 0.04 + i * 0.155
            roundbar((x, 0.1, 0), (x, 0.98, 0), 0.009, iron, n=4, label="Paling")
            roundbar((x, 0.975, 0), (x, 1.07, 0), 0.023, rustd, 0.001, 4, "Point")
        plank((0.04, 0.22, 0), (0.95, 0.8, 0), 0.03, 0.01, iron, 0, up=(0, 0, 1))
    for i, (x, z, kind, lean) in enumerate([(-2.2, 1.7, 0, -0.06), (-1.15, 1.75, 2, 0.11), (-0.05, 1.65, 1, -0.15), (1.1, 1.78, 0, 0.05), (2.15, 1.68, 2, 0.19), (2.2, -0.45, 1, -0.08)]):
        headstone(x, z, kind, i, lean, pi)
    for x in (-2.2, -1.15, 1.1):
        mound(x, 0.72, 0.62, 1.5, 0.1, ("soil", (0.45, 0.5, 0.32)))
    mound(-1.3, -0.95, 0.85, 1.95, 0.34, ("soil", (0.4, 0.36, 0.33)))
    mound(-0.25, -1.1, 0.7, 1.1, 0.27, ("soil", (0.4, 0.36, 0.33)))
    shovel((-0.28, 0.14, -1.05), (-0.12, 1.16, -0.93))
    solid((-1.3, 0.12, -0.95), (0.8, 0.24, 1.7))


def privy():
    yard("Privy", 16)
    W, D, H = 1.3, 1.5, 2.2
    for x in (-W / 2, W / 2):
        block("Stone footing", stone2, (x, 0.08, 0), (0.17, 0.18, D + 0.14), 0.02)
    block("Stone footing", stone2, (0, 0.08, -D / 2), (W, 0.18, 0.17), 0.02)
    planks([(-W / 2, -D / 2), (W / 2, -D / 2), (W / 2, D / 2), (-W / 2, D / 2)], 0.14, 0.05, 0.17, (deck2, oldw), 0)

    def boards(a, b, h0, h1):
        a, b = Vector(a), Vector(b)
        d = b - a
        n = max(1, round(d.length / 0.17))
        for i in range(n):
            p = a + d * ((i + 0.5) / n)
            h = h0 + (h1 - h0) * (i + 0.5) / n + rng.uniform(-0.01, 0.01)
            out = d.cross(Y).normalized()
            plank((p.x, 0.12, p.z), (p.x, h, p.z), d.length / n - 0.007, 0.024, (tar, darkw, darkw)[i % 3], 0.004, up=tuple(out), label="Privy board")

    boards((-W / 2, 0, -D / 2), (W / 2, 0, -D / 2), 1.98, 1.98)
    boards((-W / 2, 0, D / 2), (-W / 2, 0, -D / 2), H + 0.12, 1.98)
    boards((W / 2, 0, -D / 2), (W / 2, 0, D / 2), 1.98, H + 0.12)
    for x in (-W / 2 + 0.07, W / 2 - 0.07):
        block("Front post", oldw, (x, 1.18, D / 2 - 0.02), (0.14, 2.12, 0.08), 0.01)
    block("Lintel", oldw, (0, 2.19, D / 2 - 0.02), (W, 0.16, 0.09), 0.01)
    with frame(-W / 2 + 0.15, 0, D / 2 + 0.02, -1.15):
        for i in range(6):
            x = 0.08 + i * 0.165
            block("Door board", greenp, (x, 1.12, 0), (0.158, 1.96 - 0.012 * (i % 2), 0.028), 0.004)
        for y in (0.4, 1.8):
            block("Ledge", oldw, (0.5, y, -0.028), (0.95, 0.1, 0.026), 0.005)
            block("Strap hinge", rust, (0.24, y, 0.019), (0.5, 0.05, 0.01))
            for x in (0.08, 0.27, 0.42):
                bolt((x, y, 0.024), (0, 0, 1), 0.01)
        plank((0.1, 0.45, -0.028), (0.9, 1.75, -0.028), 0.09, 0.025, oldw, 0.005, up=(0, 0, 1))
        torus("Vent", blacke, (0.5, 1.95, 0.016), Z, 0.055, 0.012, 10, 3)
        torus("Latch ring", rust, (0.9, 1.05, 0.04), Z, 0.04, 0.007, 10, 3)
    for i in range(5):
        x = -W / 2 - 0.05 + (i + 0.5) * (W + 0.1) / 5
        block("Roof board", tarred, (x, 2.24 + 0.0, 0), ((W + 0.1) / 5 - 0.006, 0.04, D + 0.32), 0.006,
              rot=Matrix.Rotation(-0.13, 3, "X"))
    # tarred felt battens and the seat
    for x in (-0.45, 0.0, 0.45):
        block("Batten", darkw, (x, 2.27, 0), (0.05, 0.03, D + 0.34), 0.004, rot=Matrix.Rotation(-0.13, 3, "X"))
    block("Seat front", darkw, (0, 0.33, -0.2), (W - 0.05, 0.42, 0.04), 0.005)
    for z, d_ in ((-0.25, 0.14), (-0.67, 0.14)):
        block("Seat board", deck2, (0, 0.555, z), (W - 0.05, 0.04, d_), 0.008)
    for x in (-0.4, 0.4):
        block("Seat board", deck2, (x, 0.555, -0.46), (0.45, 0.04, 0.29), 0.008)
    torus("Seat rim", oak_, (0, 0.585, -0.46), Y, 0.16, 0.028, 16, 5, 0.6)
    block("Pit", dark, (0, 0.5, -0.46), (0.36, 0.02, 0.29))
    for x, z, w_, d_ in ((0, -D / 2, W, 0.08), (-W / 2, 0, 0.08, D), (W / 2, 0, 0.08, D)):
        solid((x, 1.1, z), (w_, 2.2, d_))
    solid((0, 0.34, -0.45), (W, 0.55, 0.6))
    solid((0, 0.06, 0), (W, 0.14, D))
    ramp((0, 0.13, D / 2), (0, -0.01, D / 2 + 0.45), W - 0.2)
    block("Door stone", stone2, (0, 0.02, D / 2 + 0.2), (0.9, 0.09, 0.36), 0.02)


oak_ = ("oak", (0.8, 0.78, 0.75))


def coal_bunker():
    yard("CoalBunker", 17)
    W, D = 1.8, 1.15

    def courses(ax, az, bx, bz, h):
        n = int(h / 0.19)
        L = hypot(bx - ax, bz - az)
        with frame((ax + bx) / 2, 0, (az + bz) / 2, atan2(-(bz - az), bx - ax)):
            for k in range(n):
                x = -L / 2
                while x < L / 2 - 0.02:
                    w_ = min(L / 2 - x, rng.uniform(0.28, 0.45) if (x > -L / 2 or k % 2 == 0) else 0.2)
                    if L / 2 - x - w_ < 0.12:
                        w_ = L / 2 - x
                    stone((x + w_ / 2, 0.095 + k * 0.19, 0), (w_ - 0.01, 0.18, 0.17), DRY[rng.randrange(len(DRY))], 0.012)
                    x += w_

    courses(-W / 2, -D / 2, W / 2, -D / 2, 1.14)
    courses(-W / 2, -D / 2 + 0.085, -W / 2, D / 2, 0.96)
    courses(W / 2, -D / 2 + 0.085, W / 2, D / 2, 0.96)
    for x in (-W / 2 + 0.1, W / 2 - 0.1):
        block("Board slot", rust, (x, 0.45, D / 2 - 0.03), (0.05, 0.9, 0.08), 0.006)
    for k in range(3):
        block("Stop board", (darkw, oldw)[k % 2], (0, 0.09 + k * 0.165, D / 2 - 0.03), (W - 0.2, 0.155, 0.035), 0.007)
    # lid: one half shut, one thrown back against the wall
    with frame(-0.46, 1.06, 0):
        rot = Matrix.Rotation(0.17, 3, "X")
        for i in range(5):
            block("Lid board", darkw, (-0.36 + i * 0.182, 0.035, 0), (0.175, 0.034, D + 0.12), 0.006, rot=rot)
        for z in (-0.35, 0.35):
            block("Lid strap", rust, (0, 0.065 - z * 0.17, z), (0.9, 0.012, 0.055), 0, rot=rot)
    for i in range(5):
        z = -0.4 + i * 0.182
        plank((1.3, 0.02, z), (1.0, 0.99, z), 0.175, 0.034, darkw, 0.006, up=(1, 0.3, 0))
    for t in (0.22, 0.8):
        block("Lid strap", rust, (1.325 - 0.3 * t, 0.02 + 0.97 * t, -0.036), (0.012, 0.055, 0.9), 0, rot=Matrix.Rotation(0.3, 3, "Z"))
    for i in range(48):
        x = rng.uniform(-0.75, 0.75)
        z = rng.uniform(-0.42, 0.4)
        hmax = 0.62 - (z + 0.42) * 0.5 - 0.1 * abs(x)
        lump((x, rng.uniform(max(0.04, hmax - 0.08), hmax), z), rng.uniform(0.075, 0.125), coal, (1, 0.75, 1), 5, 3, 0.4, "Coal")
    block("Coal bed", coal, (0, 0.16, -0.03), (1.6, 0.32, 0.9))
    for i in range(9):
        lump((rng.uniform(-0.7, 0.9), 0.03, D / 2 + rng.uniform(0.05, 0.4)), rng.uniform(0.03, 0.06), coal, (1, 0.7, 1), 5, 3, 0.4, "Coal")
    shovel((0.98, 0.04, 0.72), (0.93, 0.98, 0.3))
    solid((0, 0.55, 0), (W + 0.17, 1.1, D + 0.05))


def washing_line():
    yard("WashingLine", 18)
    for x in (-2.3, 2.3):
        block("Line post", oldw, (x, 1.05, 0), (0.1, 2.2, 0.1), 0.014)
        block("Cross arm", oldw, (x, 2.1, 0), (0.08, 0.08, 0.72), 0.01)
        for s in (-1, 1):
            plank((x, 1.72, 0), (x, 2.07, s * 0.28), 0.05, 0.05, darkw, 0.006, up=(1, 0, 0))
        for k in range(4):
            lump((x + rng.uniform(-0.09, 0.09), 0.02, rng.uniform(-0.09, 0.09)), 0.075, rock, n=6, rings=3)
        solid((x, 1.1, 0), (0.14, 2.2, 0.14))
    for z in (-0.3, 0.3):
        rope(sag((-2.3, 2.15, z), (2.3, 2.15, z), 0.13, 12), 0.007, ropec, 3, "Line")

    def line_y(x, z):
        t = (x + 2.3) / 4.6
        return 2.15 - 0.52 * t * (1 - t)

    for x0, x1, drop, z, blown in ((-1.95, -0.55, 1.25, -0.3, 0.32), (-0.25, 1.05, 1.45, 0.3, 0.2), (0.9, 1.95, 0.85, -0.3, 0.45)):
        n, m = 9, 7
        verts = []
        for i in range(n + 1):
            u = i / n
            x = x0 + (x1 - x0) * u
            for j in range(m + 1):
                v = j / m
                wave = sin(u * 9.0 + x0 * 3) * 0.09 * v + sin(u * 17 + v * 4) * 0.025 * v
                d_ = drop * (1 - 0.06 * sin(u * 5 + x0)) * v
                verts.append((x + 0.05 * sin(v * 4 + u * 3) * v, line_y(x, z) - d_ * cos(blown * v) + 0.01 - 0.035 * sin(pi * u * 2) ** 2 * (j == 0),
                              z + wave + d_ * sin(blown * v)))
        for flip in (False, True):
            faces = []
            for i in range(n):
                for j in range(m):
                    a = i * (m + 1) + j
                    f = (a, a + 1, a + m + 2, a + m + 1)
                    faces.append(f[::-1] if flip else f)
            mesh("Sheet", sheetc, verts, faces, closed=False, shade=True)
        for i in (0, n // 2, n):
            x = x0 + (x1 - x0) * i / n
            block("Peg", deckw, (x, line_y(x, z), z), (0.018, 0.085, 0.034), 0.004)


def path_post():
    yard("PathPost", 19)

    def ring_(y, w, d_):
        return [(-w / 2, y, -d_ / 2), (w / 2, y, -d_ / 2), (w / 2, y, d_ / 2), (-w / 2, y, d_ / 2)]

    def band(label, spec, rings, lid):
        pts = [p for r in rings for p in ring_(*r)]
        faces = [(k * 4 + i, k * 4 + (i + 1) % 4, k * 4 + 4 + (i + 1) % 4, k * 4 + 4 + i) for k in range(len(rings) - 1) for i in range(4)]
        if lid:
            t = (len(rings) - 1) * 4
            faces.append((t, t + 1, t + 2, t + 3))
        ob = mesh(label, spec, pts, faces, closed=False)
        _face_out(ob, V(0, 0.15, 0))

    band("Way stone foot", grey("ivory", 0.48, (1.0, 0.96, 0.87)), [(-0.1, 0.202, 0.172), (0.11, 0.194, 0.163)], False)
    band("Way stone", grey("ivory", 0.93, (1.0, 0.98, 0.93)), [(0.11, 0.194, 0.163), (0.34, 0.18, 0.15), (0.43, 0.14, 0.12), (0.47, 0.06, 0.05)], True)
    for k in range(3):
        lump((rng.uniform(-0.14, 0.14), 0.0, rng.uniform(-0.12, 0.12)), 0.05, rock, n=5, rings=3)
    solid((0, 0.22, 0), (0.2, 0.46, 0.17))


def barrow():
    yard("Barrow", 20)
    torus("Iron tyre", rust, (0, 0.21, 0.62), X, 0.19, 0.022, 18, 5)
    for i in range(6):
        a = tau * i / 6
        roundbar((0, 0.21, 0.62), (0, 0.21 + 0.185 * sin(a), 0.62 + 0.185 * cos(a)), 0.014, oldw, n=6, label="Spoke")
    roundbar((-0.07, 0.21, 0.62), (0.07, 0.21, 0.62), 0.045, darkw, n=10, label="Nave")
    roundbar((-0.17, 0.21, 0.62), (0.17, 0.21, 0.62), 0.012, iron, n=6, label="Axle")
    for s in (-1, 1):
        plank((s * 0.13, 0.22, 0.66), (s * 0.31, 0.45, -0.72), 0.055, 0.07, oldw, 0.01, label="Shaft")
        roundbar((s * 0.3, 0.443, -0.65), (s * 0.325, 0.462, -0.8), 0.024, darkw, n=8, label="Hand grip")
        plank((s * 0.27, 0.0, -0.42), (s * 0.25, 0.4, -0.34), 0.05, 0.05, oldw, 0.008, label="Leg")
        for k in range(2):
            y = 0.47 + k * 0.125
            plank((s * (0.27 + k * 0.035), y, -0.45), (s * (0.21 + k * 0.035), y, 0.44), 0.022, 0.115, (deck2, redp)[0], 0.005, label="Side board")
        for z in (-0.3, 0.3):
            plank((s * 0.25, 0.36, z), (s * 0.34, 0.66, z), 0.035, 0.035, darkw, 0.004, label="Stave")
    for i in range(4):
        block("Floor board", deckw, (-0.18 + i * 0.12, 0.405, -0.02), (0.114, 0.024, 0.9), 0.004)
    for z, w_, tilt in ((-0.45, 0.56, -0.2), (0.45, 0.44, 0.35)):
        for k in range(2):
            block("End board", deck2, (0, 0.47 + k * 0.122, z + tilt * (k * 0.11)), (w_ + k * 0.05, 0.115, 0.022), 0.005,
                  rot=Matrix.Rotation(tilt, 3, "X"))
    for i in range(16):
        lump((rng.uniform(-0.17, 0.17), 0.45 + rng.uniform(0, 0.06), rng.uniform(-0.3, 0.3)), rng.uniform(0.06, 0.09), rock if i % 3 else soilc, (1, 0.7, 1), 6, 4, 0.18)
    solid((0, 0.36, -0.02), (0.66, 0.72, 1.35))


def crate(x, y, z, a, s=0.62, open_top=False):
    with frame(x, y, z, a):
        h = s * 0.78
        for side in range(4):
            with frame(0, 0, 0, side * pi / 2):
                for k in range(3):
                    block("Crate slat", (deck2, deckw, oldw)[(k + side) % 3], (0, h * (k + 0.5) / 3, s / 2 - 0.012), (s - 0.02, h / 3 - 0.018, 0.022), 0.005 if k == 2 else 0)
                block("Crate batten", oldw, (s / 2 - 0.045, h / 2, s / 2 + 0.004), (0.07, h, 0.022))
                block("Crate batten", oldw, (-s / 2 + 0.045, h / 2, s / 2 + 0.004), (0.07, h, 0.022))
        for k in range(4):
            if not (open_top and k in (1, 2)):
                block("Crate lid", (deck2, deckw)[k % 2], (-s / 2 + s * (k + 0.5) / 4, h + 0.006, 0), (s / 4 - 0.01, 0.022, s - 0.01), 0.005)
        block("Crate base", darkw, (0, 0.02, 0), (s - 0.05, 0.02, s - 0.05))
        if open_top:
            for i in range(12):
                lump((rng.uniform(-0.2, 0.2), h * 0.55, rng.uniform(-0.2, 0.2)), 0.07, ("straw", (1.1, 0.9, 0.55)) if False else canvas, (1, 0.5, 1), 5, 3, 0.4, "Packing")


def crates():
    yard("Crates", 21)
    crate(-0.34, 0, 0, 0.06, 0.66)
    crate(0.36, 0, 0.05, -0.1, 0.6)
    crate(-0.2, 0.54, 0.0, 0.32, 0.55, True)
    block("Loose lid", deck2, (0.82, 0.29, 0.14), (0.02, 0.56, 0.52), 0.005, rot=Matrix.Rotation(0.3, 3, "Z"))
    solid((0.0, 0.27, 0.02), (1.36, 0.54, 0.7))
    solid((-0.2, 0.76, 0.0), (0.56, 0.45, 0.56))


def oil_drum():
    yard("OilDrum", 22)
    n = 20
    profile = [(0.0, 0.285), (0.025, 0.3), (0.05, 0.288), (0.29, 0.288), (0.31, 0.304), (0.33, 0.288), (0.57, 0.288), (0.59, 0.304),
               (0.61, 0.288), (0.83, 0.288), (0.86, 0.3), (0.88, 0.29), (0.865, 0.27)]
    verts, faces = [], []
    for i, (y, r) in enumerate(profile):
        for j in range(n):
            a = tau * j / n
            dent = 1 - 0.09 * max(0, cos(a - 1.0)) ** 6 * max(0, 1 - abs(y - 0.45) * 3.5)
            verts.append((r * dent * cos(a), y, r * dent * sin(a)))
        if i:
            for j in range(n):
                p, q = (i - 1) * n + j, (i - 1) * n + (j + 1) % n
                faces.append((p, p + n, q + n, q))
    body = mesh("Drum", ("steel", (0.55, 0.42, 0.33)), verts, faces, closed=False, shade=True)
    roundbar((0, 0.83, 0), (0, 0.855, 0), 0.278, rustd, n=20, label="Head")
    for x, z, r in ((0.13, 0.08, 0.045), (-0.15, -0.05, 0.025)):
        roundbar((x, 0.852, z), (x, 0.874, z), r, iron, n=8, label="Bung")
    solid((0, 0.44, 0), (0.56, 0.88, 0.56))


def gull_nest():
    yard("GullNest", 23)
    for i in range(70):
        a = rng.uniform(0, tau)
        r = rng.uniform(0.13, 0.23)
        a2 = a + rng.uniform(0.5, 1.1)
        r2 = r + rng.uniform(-0.05, 0.05)
        y = rng.uniform(0.008, 0.09) * (r / 0.2)
        spec = [("straw", (0.9, 0.75, 0.5)), ("straw", (0.55, 0.45, 0.3)), darkw, weed][rng.randrange(4)]
        roundbar((r * cos(a), y, r * sin(a)), (r2 * cos(a2), y + rng.uniform(-0.02, 0.03), r2 * sin(a2)), rng.uniform(0.004, 0.009), spec, 0.002, 3, "Twig")
    lump((0, 0.0, 0), 0.17, ("straw", (0.5, 0.42, 0.26)), (1, 0.18, 1), 10, 4, 0.2, "Lining")
    for x, z, a in ((-0.04, 0.0, 0.3), (0.045, 0.03, 1.8), (0.02, -0.055, 2.9)):
        d = V(cos(a), 0, sin(a)) * 0.034
        bk.lathe("Egg", ("ivory", (0.75, 0.72, 0.52)), V(x, 0.056, z) - d, V(x, 0.056, z) + d, [(0, 0.004), (0.18, 0.019), (0.45, 0.025), (0.75, 0.019), (1, 0.003)], 8)


def coil_kit():
    yard("Coil", 24)
    coil(0, 0, 0, 0.36, 4, 0.028)


def buoy():
    yard("Buoy", 25)
    M = Matrix.Translation((0, 0.78, 0)) @ Matrix.Rotation(1.12, 4, "Z")
    red = ("steel", (0.44, 0.17, 0.12))

    def turned(label, spec, profile, sides=18):
        verts, faces = [], []
        for i, (y, r) in enumerate(profile):
            for j in range(sides):
                a = tau * j / sides
                verts.append(M @ V(r * cos(a), y, r * sin(a)))
            if i:
                for j in range(sides):
                    p, q = (i - 1) * sides + j, (i - 1) * sides + (j + 1) % sides
                    faces.append((p, p + sides, q + sides, q))
        faces += [tuple(range(sides)), tuple(range(len(verts) - 1, len(verts) - sides - 1, -1))]
        smooth(mesh(label, spec, verts, faces), 0.6)

    turned("Buoy hull", ("steel", (0.23, 0.19, 0.15)), [(-0.82, 0.25), (-0.66, 0.62), (-0.36, 0.86), (-0.04, 0.93)])
    turned("Buoy top", red, [(-0.04, 0.93), (0.3, 0.86), (0.62, 0.58), (0.74, 0.34), (0.78, 0.3)])
    turned("Rubbing band", rustd, [(-0.09, 0.945), (-0.07, 0.975), (0.01, 0.975), (0.03, 0.945)])
    for i in range(4):
        a = tau * (i + 0.5) / 4
        lo, hi = M @ V(0.29 * cos(a), 0.72, 0.29 * sin(a)), M @ V(0.14 * cos(a), 1.55, 0.14 * sin(a))
        sweep("Cage leg", red, [lo, hi], 0.028, 6)
    for y, r in ((1.12, 0.22), (1.55, 0.15)):
        torus("Cage hoop", red, M @ V(0, y, 0), M.to_3x3() @ Y, r, 0.022, 14, 5)
    turned("Topmark", red, [(1.57, 0.04), (1.62, 0.2), (1.92, 0.012)], 12)
    for i in range(18):
        a = tau * i / 18
        p = M @ V(0.93 * cos(a), -0.02, 0.93 * sin(a))
        bolt(p + (M.to_3x3() @ V(cos(a), 0, sin(a))) * 0.045, M.to_3x3() @ V(cos(a), 0, sin(a)), 0.022)
    # Rust breaking through the paint, weed and barnacle below the old waterline.
    def skin(y):
        prof = [(-0.82, 0.25), (-0.66, 0.62), (-0.36, 0.86), (-0.04, 0.93), (0.3, 0.86), (0.62, 0.58), (0.74, 0.34)]
        return float(np.interp(y, [p[0] for p in prof], [p[1] for p in prof]))

    def patch(label, spec, a0, y0, da, dy, lift=0.012):
        pts = [M @ V(0, y0, 0)]
        rim = []
        for i in range(8):
            t = tau * i / 8
            k = rng.uniform(0.55, 1.2)
            a, y = a0 + da * k * cos(t), min(0.72, max(-0.8, y0 + dy * k * sin(t)))
            r = skin(y) + lift
            rim.append(M @ V(r * cos(a), y, r * sin(a)))
        r = skin(y0) + lift * 1.6
        pts = [M @ V(r * cos(a0), y0, r * sin(a0))] + rim
        ob = mesh(label, spec, pts, [(0, 1 + i, 1 + (i + 1) % 8) for i in range(8)], closed=False)
        _face_out(ob, M @ V(0, y0, 0))

    for i in range(16):
        patch("Rust patch", ("steel", (0.36, 0.23, 0.15)), rng.uniform(0, tau), rng.uniform(0.0, 0.6), rng.uniform(0.1, 0.25), rng.uniform(0.05, 0.14))
    for i in range(14):
        patch("Weed skin", ("cloth", (0.055, 0.075, 0.028)), tau * i / 14 + rng.uniform(-0.2, 0.2), rng.uniform(-0.45, -0.12), rng.uniform(0.2, 0.34), rng.uniform(0.1, 0.24), 0.016)
    for i in range(46):
        a, y = rng.uniform(0, tau), rng.uniform(-0.55, -0.06)
        out = V(cos(a), 0, sin(a))
        p = out * skin(y) + Y * y
        roundbar(M @ (p - out * 0.008), M @ (p + out * 0.03), rng.uniform(0.022, 0.042), barn, 0.006, 4, "Barnacle")
    for i in range(20):
        a, y = tau * i / 20 + rng.uniform(-0.1, 0.1), rng.uniform(-0.2, -0.05)
        p = M @ V(skin(y) * cos(a) * 1.02, y, skin(y) * sin(a) * 1.02)
        q = V(p.x + rng.uniform(-0.05, 0.05), max(0.02, p.y - rng.uniform(0.15, 0.4)), p.z + rng.uniform(-0.05, 0.05))
        t = (M.to_3x3() @ V(-sin(a), 0, cos(a))) * rng.uniform(0.03, 0.06)
        for flip in (False, True):
            f = [(0, 1, 2)]
            mesh("Weed", weed, [p - t, p + t, q], [f[0][::-1] if flip else f[0]], closed=False)
    torus("Mooring eye", rust, M @ V(0, -0.9, 0), M.to_3x3() @ Z, 0.11, 0.032, 12, 6)
    e = M @ V(0, -0.99, 0)
    chain([e, (e.x + 0.12, 0.08, e.z + 0.1), (e.x + 0.6, 0.04, e.z + 0.45), (e.x + 1.1, 0.04, e.z + 0.3), (e.x + 1.4, 0.04, e.z + 0.75)], rust, 0.2, 0.11, 0.022)
    solid((0.05, 0.7, 0), (1.8, 1.4, 1.75))


def driftwood():
    yard("Driftwood", 26)
    silver = ("barnwood", (1.25, 1.22, 1.15))

    def log(path, radii, sides=9):
        pts = bk.spline(path, 0.22)
        along = np.linspace(0, 1, len(path))
        rr = [float(np.interp(i / (len(pts) - 1), along, radii)) * (1 + rng.uniform(-0.12, 0.12)) for i in range(len(pts))]
        sweep("Drift log", silver, pts, rr, max(5, sides - 2))

    log([(-1.5, 0.12, 0.2), (-0.9, 0.17, 0.05), (-0.2, 0.15, 0.1), (0.5, 0.18, -0.05), (1.2, 0.14, 0.02), (1.45, 0.16, 0.12)], [0.11, 0.17, 0.155, 0.135, 0.12, 0.05])
    log([(-0.8, 0.2, 0.05), (-1.05, 0.42, -0.2), (-1.1, 0.55, -0.45), (-1.35, 0.62, -0.55)], [0.085, 0.06, 0.035, 0.006], 7)
    log([(0.45, 0.2, -0.05), (0.75, 0.35, 0.2), (0.82, 0.52, 0.24)], [0.07, 0.04, 0.008], 6)
    for x, y, z in ((1.45, 0.16, 0.12), (-1.5, 0.12, 0.2)):
        for i in range(7):
            a = tau * i / 7
            roundbar((x, y + 0.05 * sin(a), z + 0.05 * cos(a)), (x + (0.12 if x > 0 else -0.12) * rng.uniform(0.4, 1.4), y + 0.09 * sin(a), z + 0.09 * cos(a)), 0.028, silver, 0.002, 4, "Splintered end")
    log([(-0.2, 0.05, 0.85), (0.2, 0.08, 0.7), (0.55, 0.05, 0.92), (0.9, 0.06, 0.8), (1.25, 0.04, 1.0)], [0.035, 0.065, 0.05, 0.04, 0.008], 7)
    log([(0.2, 0.08, 0.7), (0.3, 0.13, 0.45), (0.5, 0.2, 0.36)], [0.035, 0.022, 0.004], 5)
    for k in range(3):
        block("Wreck plank", (deck2, greyp, oldw)[k], (-1.0 + k * 0.22, 0.03 + k * 0.035, 0.85 - k * 0.12), (1.3 - k * 0.2, 0.038, 0.16), 0.008,
              rot=Matrix.Rotation(0.3 + k * 0.45, 3, "Y"))
    solid((0, 0.16, 0.07), (2.9, 0.32, 0.36))


def telegraph_pole():
    yard("TelegraphPole", 27)
    wood = ("barnwood", (0.7, 0.62, 0.55))
    bk.lathe("Pole", wood, (0, -0.1, 0), (0, 9.341, 0), [(0, 0.182), (0.02, 0.178), (0.5, 0.146), (1, 0.114)], 10)
    block("Cross arm", wood, (0, 8.593, 0), (0.185, 0.183, 3.713), 0.014)
    for s in (-1, 1):
        plank((0.105 * 1, 7.34, 0), (0.105, 8.54, s * 1.425), 0.053, 0.014, rust, 0, up=(1, 0, 0), label="Strut")
        bolt((0.115, 8.59, s * 0.05), (1, 0, 0), 0.016)
    for d in (-1.562, -0.393, 1.562):
        roundbar((0, 8.68, d), (0, 8.74, d), 0.02, rust, n=6, label="Pin")
        bk.lathe("Insulator", ("ivory", (0.55, 0.75, 0.68)), (0, 8.657, d), (0, 9.032, d),
                 [(0, 0.081), (0.544, 0.065), (0.55, 0.075), (0.712, 0.111), (0.8, 0.055), (0.88, 0.075), (1, 0.05)], 8)
    for i in range(10):
        y = 2.6 + i * 0.42
        s = 1 if i % 2 else -1
        sweep("Step iron", rust, [(s * 0.13, y, 0), (s * 0.3, y, 0), (s * 0.3, y + 0.05, 0)], 0.012, 5)
    block("Number plate", rustd, (0.168, 1.7, 0), (0.012, 0.16, 0.1), 0.004)
    solid((0, 4.675, 0), (0.302, 9.35, 0.302))


def grounds():
    gate_pier()
    gate_leaf("GateLeafL", 1, 1)
    gate_leaf("GateLeafR", 2, -1)
    post_sign("StationSign", 3, "station", 1.9, 0.95, 1.55, hood=True)
    post_sign("DangerSign", 4, "danger", 0.68, 0.34, 1.02, 0)
    post_sign("FogSign", 5, "fog", 0.68, 0.34, 1.2, 0)
    post_sign("TideBoard", 28, "tide", 0.56, 0.7, 1.35)
    wall_run()
    wall_end()
    wall_gap()
    cliff_rails()
    bench()
    weather_mast()
    flag_staff()
    graves()
    privy()
    coal_bunker()
    washing_line()
    path_post()
    barrow()
    crates()
    oil_drum()
    gull_nest()
    coil_kit()
    buoy()
    driftwood()
    telegraph_pole()


# ================================================================ 3. boat shed
SHED_FLOOR = 0.34  # above the anchor: clear of the highest shingle under the building
varnish = ("oak", (0.95, 0.9, 0.82))
hull_cream = ("enamel", (0.74, 0.72, 0.62))
hull_red = ("enamel", (0.30, 0.09, 0.06))
hull_blue = ("enamel", (0.10, 0.19, 0.30))
zincr = ("steel", (0.50, 0.55, 0.60))
jacket = ("enamel", (0.78, 0.30, 0.05))
corkc = ("cloth", (0.70, 0.55, 0.30))


def quad_strip(label, spec, rows, flip=False, shade=False):
    """An open sheet through rows of points (all the same length)."""
    n = len(rows[0])
    verts = [p for r in rows for p in r]
    faces = []
    for i in range(len(rows) - 1):
        for j in range(n - 1):
            a = i * n + j
            f = (a, a + 1, a + n + 1, a + n)
            faces.append(f[::-1] if flip else f)
    return mesh(label, spec, verts, faces, closed=False, shade=shade)


def weatherboards(a, b, y0, top, holes=(), out=(0, 0, 1), board=0.175):
    """Tarred lapped boards from a to b (x, z). `top(t)` gives the eaves along the run."""
    ax, az = a
    bx, bz = b
    L = hypot(bx - ax, bz - az)
    d = V((bx - ax) / L, 0, (bz - az) / L)
    o = Vector(out)
    y = y0
    row = 0
    high = max(top(i / 16) for i in range(17))
    while y < high - 0.01:
        cuts = [0.0]
        u = 1.9 + (row % 3) * 0.55
        while u < L - 0.6:
            cuts.append(u)
            u += 2.7
        cuts.append(L)
        for u0, u1 in zip(cuts, cuts[1:]):
            spans = [(u0, u1)]
            for h0, h1, y_lo, y_hi in holes:
                if y + board > y_lo and y < y_hi:
                    spans = [q for s0, s1 in spans for q in ((s0, min(s1, h0)), (max(s0, h1), s1)) if q[1] - q[0] > 0.03]
            for s0, s1 in spans:
                # under a sloping eave, keep only the part that is still wall
                steps = 24
                ok = [s0 + (s1 - s0) * i / steps for i in range(steps + 1) if top((s0 + (s1 - s0) * i / steps) / L) > y + 0.02]
                if len(ok) < 2:
                    continue
                t0, t1 = ok[0], ok[-1]
                p = V(ax, 0, az) + d * t0
                q = V(ax, 0, az) + d * t1
                h = min(board + 0.022, high - y)
                lo0, lo1 = V(p.x, y, p.z) + o * 0.03, V(q.x, y, q.z) + o * 0.03
                hi0 = V(p.x, min(y + h, top(t0 / L)), p.z) + o * 0.006
                hi1 = V(q.x, min(y + h, top(t1 / L)), q.z) + o * 0.006
                spec = (tar, tar, tarred)[rng.randrange(3)]
                j = rng.uniform(-0.004, 0.004)
                back = [v - o * 0.022 for v in (lo0, lo1, hi1, hi0)]
                mesh("Weatherboard", spec, [lo0 + Y * j, lo1 + Y * j, hi1, hi0] + back,
                     [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (0, 3, 7, 4), (1, 5, 6, 2)])
        y += board
        row += 1


def small_window(x, y, z, a, w=0.8, h=0.62):
    with frame(x, y, z, a):
        block("Pane", glass, (0, 0, 0), (w, h, 0.006))
        for sx in (-1, 1):
            block("Window jamb", greyp, (sx * (w / 2 + 0.02), 0, 0), (0.055, h + 0.11, 0.17), 0.006)
        block("Window head", greyp, (0, h / 2 + 0.03, 0), (w + 0.12, 0.06, 0.18), 0.006)
        block("Window sill", greyp, (0, -h / 2 - 0.035, 0.02), (w + 0.18, 0.06, 0.22), 0.008)
        block("Mullion", greyp, (0, 0, 0), (0.028, h, 0.04))
        block("Transom", greyp, (0, 0, 0), (w, 0.028, 0.04))


def paint_tin(x, y, z, r=0.075, h=0.17, spec=galv, drip=None):
    roundbar((x, y, z), (x, y + h, z), r, spec, n=10, label="Tin")
    torus("Tin rim", iron, (x, y + h, z), Y, r - 0.004, 0.006, 8, 3)
    if drip:
        roundbar((x, y + h - 0.001, z), (x, y + h + 0.006, z), r * 0.86, drip, n=10, label="Lid")
        for k in range(3):
            a = rng.uniform(0, tau)
            block("Drip", drip, (x + (r + 0.001) * cos(a), y + h - 0.04, z + (r + 0.001) * sin(a)), (0.016, rng.uniform(0.04, 0.09), 0.004),
                  rot=Matrix.Rotation(-a + pi / 2, 3, "Y"))
    sweep("Bail", iron, [(x - r, y + h * 0.82, z), (x - r * 0.7, y + h + 0.035, z + 0.03), (x, y + h + 0.05, z + 0.05), (x + r * 0.7, y + h + 0.035, z + 0.03), (x + r, y + h * 0.82, z)], 0.0035, 3)


def netting(origin, across, down, nu, nv, belly=(0, 0, 0), floats=True, spec=netc):
    """A hanging net: knotted lines both ways, sagging between a head rope and itself."""
    o, a, d, b = Vector(origin), Vector(across), Vector(down), Vector(belly)

    def at(u, v):
        ripple = sin(u * 11 + v * 4) * 0.035 * v
        return o + a * u + d * (v * (0.82 + 0.18 * sin(u * 7.0 + 1) ** 2)) + b * (sin(pi * v) * (0.6 + 0.4 * sin(u * 9))) + a.cross(d).normalized() * ripple

    for i in range(nu + 1):
        sweep("Net line", spec, [at(i / nu + 0.012 * sin(j * 2.1 + i), j / 7) for j in range(6)], 0.0042, 3, (False, False))
    for j in range(1, nv + 1):
        sweep("Net line", spec, [at(i / 10, j / nv + 0.01 * sin(i * 2.3 + j)) for i in range(8)], 0.0042, 3, (False, False))
    rope([at(i / 10, 0) for i in range(11)], 0.014, ropec, 4, "Head rope")
    if floats:
        for i in range(7):
            p = at((i + 0.5) / 7, 0)
            u = a.normalized()
            bk.lathe("Cork float", corkc, p - u * 0.06, p + u * 0.06, [(0, 0.012), (0.25, 0.036), (0.75, 0.036), (1, 0.012)], 8)


def buoy_float(x, y, z, r=0.17, spec=orange, line=None):
    bk.lathe("Float", spec, (x, y - r, z), (x, y + r, z),
             [(0, 0.02), (0.12, r * 0.65), (0.34, r * 0.96), (0.58, r), (0.82, r * 0.72), (0.95, r * 0.28), (1, 0.035)], 10)
    torus("Float eye", ropec, (x, y + r + 0.022, z), X, 0.025, 0.007, 8, 4)
    if line is not None:
        rope([(x, y + r + 0.04, z), (x, line, z)], 0.007, ropec, 3)


def life_jacket(x, y, z, a=0.0):
    with frame(x, y, z, a):
        for sx in (-0.105, 0.105):
            for k, (yy, h) in enumerate(((0.0, 0.19), (-0.2, 0.19))):
                bk.rounded("Jacket pad", jacket, (sx, yy, 0.055), (0.17, h - 0.01, 0.085), 0.035, 2)
            bk.rounded("Jacket collar", jacket, (sx * 0.95, 0.15, 0.04), (0.14, 0.13, 0.07), 0.03, 2,
                       rot=Matrix.Rotation(-sx * 1.6, 3, "Z"))
        bk.rounded("Jacket back", jacket, (0, -0.08, 0.01), (0.36, 0.42, 0.035), 0.014, 1)
        for yy in (-0.05, -0.24):
            block("Jacket strap", blacke, (0, yy, 0.102), (0.4, 0.035, 0.008))
            block("Buckle", zincr, (0.02, yy, 0.11), (0.055, 0.045, 0.01), 0.004)
        hbar((0, 0.27, -0.01), (0, 0.27, 0.11), 0.014, oldw, 8, "Peg")
        rope([(-0.09, 0.18, 0.05), (0, 0.28, 0.08), (0.09, 0.18, 0.05)], 0.008, blacke, 4)


def outboard(x, y, z, a=0.0):
    with frame(x, y, z, a):
        # trestle stand
        for sx in (-0.24, 0.24):
            plank((sx * 1.25, 0, -0.24), (sx, 0.82, 0.0), 0.07, 0.05, oldw, 0.008)
            plank((sx * 1.25, 0, 0.24), (sx, 0.82, 0.0), 0.07, 0.05, oldw, 0.008)
            plank((sx * 1.15, 0.3, -0.155), (sx * 1.15, 0.3, 0.155), 0.05, 0.035, darkw, 0.005)
        block("Stand rail", oldw, (0, 0.82, 0), (0.62, 0.12, 0.06), 0.012)
        for sx in (-0.07, 0.07):
            block("Clamp", iron, (sx, 0.85, 0.075), (0.04, 0.15, 0.09), 0.008)
            hbar((sx, 0.81, 0.11), (sx, 0.81, 0.17), 0.008, galv, 6)
            hbar((sx - 0.035, 0.81, 0.17), (sx + 0.035, 0.81, 0.17), 0.007, galv, 5)
        block("Swivel", blacke, (0, 0.85, 0.15), (0.11, 0.18, 0.11), 0.02)
        bk.rounded("Cowling", ("enamel", (0.20, 0.30, 0.26)), (0, 1.14, 0.2), (0.27, 0.27, 0.42), 0.085, 3)
        block("Cowl seam", zincr, (0, 1.015, 0.2), (0.278, 0.022, 0.428), 0.004)
        block("Name flash", creamp, (0.137, 1.15, 0.2), (0.004, 0.05, 0.22))
        block("Power head", blacke, (0, 0.96, 0.21), (0.16, 0.09, 0.24), 0.02)
        roundbar((0, 0.32, 0.19), (0, 0.95, 0.19), 0.042, galv, 0.052, 10, "Drive leg")
        block("Cavitation plate", zincr, (0, 0.35, 0.21), (0.17, 0.014, 0.26), 0.004)
        bk.lathe("Gear case", galv, (0, 0.22, 0.33), (0, 0.22, 0.07), [(0, 0.012), (0.2, 0.055), (0.7, 0.062), (1, 0.035)], 10)
        block("Skeg", galv, (0, 0.13, 0.2), (0.014, 0.13, 0.11), 0.004)
        roundbar((0, 0.22, 0.33), (0, 0.22, 0.39), 0.03, rustd, n=8, label="Prop hub")
        for i in range(3):
            a0 = tau * i / 3
            pts = []
            for r, da in ((0.028, -0.3), (0.12, -0.5), (0.15, 0.0), (0.11, 0.45), (0.028, 0.3)):
                pts.append((r * cos(a0 + da), 0.22 + r * sin(a0 + da), 0.36 + da * 0.055))
            for flip in (False, True):
                f = (0, 1, 2, 3, 4)
                mesh("Blade", rustd, [(p[0], p[1], p[2] + (0.006 if flip else 0)) for p in pts], [f[::-1] if flip else f], closed=False)
        sweep("Tiller", blacke, [(0, 1.02, 0.02), (0.05, 1.03, -0.22), (0.07, 1.05, -0.36)], 0.022, 8)
        hbar((0.07, 1.05, -0.36), (0.085, 1.058, -0.47), 0.028, rubber, 8, "Twist grip")


def dinghy():
    """A clinker-built pulling boat, 3.7 m, built the way one is: keel, stem, transom, lapped
    strakes, steamed ribs, gunwale, thwarts on risers. Local: bow toward -x, keel line at y=0."""
    L = 3.7

    def half_beam(u):
        return float(np.interp(u, [0, 0.12, 0.25, 0.4, 0.55, 0.7, 0.82, 0.91, 0.97, 1.0],
                               [0.50, 0.61, 0.70, 0.745, 0.72, 0.60, 0.43, 0.25, 0.10, 0.018]))

    def keel(u):
        return 0.10 * max(0, 0.22 - u) / 0.22 + (max(0, u - 0.72) / 0.28) ** 2.2 * 0.30

    def sheer(u):
        return 0.57 + 0.22 * max(0, u - 0.45) ** 2 / 0.3 + 0.07 * max(0, 0.45 - u) / 0.45

    def hull(u, t, out=0.0):
        """A point on the hull: u aft to fore, t keel to gunwale, port side (+z); mirror for starboard."""
        def raw(tt):
            z = half_beam(u) * (0.86 * max(0.0, sin(tt * pi / 2)) ** 0.82 + 0.14 * tt)
            y = keel(u) + (sheer(u) - keel(u)) * (0.74 * (1 - cos(tt * pi / 2)) + 0.26 * tt ** 2.2)
            return z, y

        z, y = raw(t)
        z0, y0 = raw(max(0, t - 0.02))
        z1, y1 = raw(min(1, t + 0.02))
        dz, dy = z1 - z0, y1 - y0
        n = hypot(dz, dy) or 1
        return V(L / 2 - u * L, y - dz / n * out, z + dy / n * out)

    def mirror(p, s):
        return V(p.x, p.y, p.z * s)

    US = [0, 0.05, 0.11, 0.18, 0.25, 0.32, 0.40, 0.48, 0.56, 0.63, 0.70, 0.76, 0.82, 0.87, 0.91, 0.945, 0.975, 1.0]
    N = 7
    for s in (-1, 1):
        for i in range(N):
            t0, t1 = max(0.0, i / N - 0.03), (i + 1) / N
            tm = (t0 + t1) / 2
            paint_ = hull_red if i < 3 else hull_blue if i == N - 1 else hull_cream
            outer = [[mirror(hull(u, t, o), s) for t, o in ((t0, 0.020), (tm, 0.013), (t1, 0.006))] for u in US]
            inner = [[mirror(hull(u, t, o - 0.015), s) for t, o in ((t0, 0.020), (tm, 0.013), (t1, 0.006))] for u in US]
            quad_strip("Strake", paint_, outer, flip=s < 0, shade=True)
            quad_strip("Lining", varnish, inner, flip=s > 0, shade=True)
            quad_strip("Lap edge", paint_, [[a[0], b[0]] for a, b in zip(outer, inner)], flip=s > 0)
            if i == N - 1:
                quad_strip("Top edge", paint_, [[a[2], b[2]] for a, b in zip(outer, inner)], flip=s < 0)
            for u in US[1:-1:2]:
                p = mirror(hull(u, t0 + 0.035, 0.022), s)
                part("Rivet", ("steel", (0.55, 0.36, 0.24)), [tuple(p + V(dx, dy, 0)) for dx, dy in ((-0.007, 0), (0, -0.007), (0.007, 0), (0, 0.007))],
                     [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)])
        sweep("Gunwale", varnish, [mirror(hull(u, 1.0, 0.0), s) + V(0, 0.012, 0) for u in US], 0.028, 6, squash=1.2)
        sweep("Rubbing strake", darkw, [mirror(hull(u, 0.95, 0.032), s) for u in US], 0.019, 5)
        sweep("Seat riser", varnish, [mirror(hull(u, 0.66, -0.026), s) for u in US[2:-3]], 0.017, 4)
    for u in (0.08, 0.16, 0.24, 0.32, 0.41, 0.50, 0.59, 0.68, 0.76, 0.84, 0.91):
        half = [hull(u, t, -0.028) for t in (0.04, 0.16, 0.30, 0.45, 0.6, 0.75, 0.88, 0.98)]
        sweep("Rib", ("oak", (0.72, 0.68, 0.62)), [mirror(p, -1) for p in half[::-1]] + half, 0.014, 4)
    # keel, hog, stem and sternpost
    sweep("Keel", darkw, [(L / 2 - u * L, keel(u) - 0.035, 0) for u in US[:-1]], 0.032, 6, squash=0.7)
    stem = [(L / 2 - 0.93 * L, keel(0.93) - 0.04, 0), (-L / 2 + 0.07, keel(0.975), 0), (-L / 2 - 0.005, keel(1) + 0.16, 0),
            (-L / 2 - 0.02, sheer(1) + 0.03, 0), (-L / 2 - 0.015, sheer(1) + 0.09, 0)]
    sweep("Stem", varnish, stem, 0.033, 6, squash=0.8)
    # transom, shaped to the last section
    ts = [i / 8 for i in range(9)]
    outline = [hull(0, t, 0.004) for t in ts]
    loop = [mirror(p, -1) for p in outline[:0:-1]] + outline
    n = len(loop)
    verts = [p + V(dx, 0, 0) for dx in (0.012, -0.028) for p in loop]
    faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    mesh("Transom", varnish, verts, faces)
    with frame(L / 2 + 0.016, 0.42, 0, pi / 2):
        sign("boat", 0, 0, 0, 0.6, 0.15)
    torus("Sculling notch", iron, (L / 2, sheer(0) + 0.012, 0.0), X, 0.05, 0.012, 10, 4)
    # thwarts with their knees
    for u, w in ((0.17, 0.3), (0.45, 0.22), (0.70, 0.2)):
        p = hull(u, 0.69, -0.03)
        block("Thwart", varnish, (p.x, p.y + 0.01, 0), (w, 0.032, p.z * 2), 0.008)
        for s in (-1, 1):
            q = hull(u, 0.95, -0.03)
            mesh("Knee", varnish, [(p.x + dx, y, z * s) for dx in (-0.022, 0.022) for y, z in ((p.y + 0.02, p.z - 0.21), (p.y + 0.02, p.z - 0.005), (q.y, q.z - 0.008), (q.y - 0.03, q.z - 0.05))],
                 [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])
            bolt((p.x, p.y + 0.026, (p.z - 0.06) * s), (0, 1, 0), 0.008)
    tip = hull(0.93, 1.0, -0.01)
    mesh("Breasthook", varnish, [(x, sheer(0.93) + dy, z) for dy in (-0.02, 0.012) for x, z in ((tip.x + 0.16, -0.2), (tip.x + 0.16, 0.2), (-L / 2 + 0.02, 0))],
         [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
    hbar((-L / 2 + 0.15, sheer(0.97), 0), (-L / 2 + 0.15, sheer(0.97) + 0.07, 0), 0.016, iron, 8, "Painter post")
    for s in (-1, 1):
        for k in range(-2, 3):
            z = k * 0.085
            if s > 0:
                block("Bottom board", varnish, (-0.02 + abs(k) * 0.01, 0.085 + abs(k) * 0.022, z), (2.1 - abs(k) * 0.16, 0.016, 0.072), 0.004)
    for k in (-1, 0, 1):
        block("Board cleat", darkw, (0.55 * k, 0.073, 0), (0.05, 0.018, 0.42))
    # rowlocks on their blocks
    for u in (0.36, 0.60):
        for s in (-1, 1):
            p = mirror(hull(u, 1.0, -0.005), s) + V(0, 0.04, 0)
            block("Rowlock block", varnish, p, (0.16, 0.035, 0.055), 0.01)
            sweep("Rowlock", ("steel", (0.55, 0.42, 0.25)), [p + V(dx, dy, 0) for dx, dy in ((-0.045, 0.11), (-0.047, 0.055), (-0.03, 0.035), (0, 0.028), (0.03, 0.035), (0.047, 0.055), (0.045, 0.11))], 0.008, 6)
    # a pair of oars shipped across the thwarts
    for s, shift in ((-1, 0.0), (1, 0.12)):
        y = hull(0.45, 0.69).y + 0.05
        a, b = V(1.35 - shift, y + 0.01, 0.2 * s), V(-0.85 - shift, y, 0.34 * s)
        bk.lathe("Oar loom", deckw, a, b, [(0, 0.016), (0.02, 0.021), (0.14, 0.02), (0.16, 0.027), (0.6, 0.027), (1, 0.019)], 8)
        d = (b - a).normalized()
        w = d.cross(Y).normalized()
        outline = [(0.0, 0.02), (0.14, 0.055), (0.42, 0.068), (0.52, 0.05)]
        ring_ = [b + d * t + w * h for t, h in outline] + [b + d * t - w * h for t, h in outline[::-1]]
        n = len(ring_)
        mesh("Oar blade", deckw, [p + Y * dy for dy in (-0.008, 0.008) for p in ring_],
             [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))])
        roundbar(b + d * 0.5, b + d * 0.53, 0.02, redp, n=8, label="Blade tip")
    bk.lathe("Bailer", galv, (0.95, 0.11, -0.12), (0.95, 0.24, -0.12), [(0, 0.075), (1, 0.095)], 10, caps=(True, False))
    with frame(-1.3, hull(0.86, 0.3).y - 0.02, 0):
        coil(0, 0, 0, 0.17, 3, 0.012)


def cradle_and_dinghy(x, y):
    """The boat on its launching cradle; y is the rail head."""
    with frame(x, y, 0):
        for cx in (-0.75, 0.75):
            for z in (-0.55, 0.55):
                torus("Cradle wheel", rustd, (cx, 0.075, z), Z, 0.055, 0.025, 12, 6)
                roundbar((cx, 0.075, z - 0.035), (cx, 0.075, z + 0.035), 0.033, iron, n=8, label="Hub")
            hbar((cx, 0.075, -0.6), (cx, 0.075, 0.6), 0.018, iron, 8, "Axle")
            block("Cradle bearer", oldw, (cx, 0.155, 0), (0.15, 0.1, 1.34), 0.016)
            # Cut to the curve of the hull above it.
            k = 0.82 if cx < 0 else 1.0
            outline = [(0.22, 0.2), (0.64, 0.2), (0.64, 0.505), (0.54, 0.48), (0.36, 0.375), (0.22, 0.335)]
            for s in (-1, 1):
                verts = [(cx + dx, yy, zz * k * s) for dx in (-0.055, 0.055) for zz, yy in outline]
                faces = [(i, (i + 1) % 6, (i + 1) % 6 + 6, i + 6) for i in range(6)] + [tuple(range(6)), tuple(range(11, 5, -1))]
                mesh("Chock", darkw, verts, faces, 0.01)
            block("Keel chock", darkw, (cx, 0.24, 0), (0.13, 0.085, 0.14), 0.012)
        for z in (-0.42, 0.42):
            plank((-0.95, 0.2, z), (0.95, 0.2, z), 0.08, 0.07, oldw, 0.012)
        with frame(0, 0.34, 0):
            dinghy()


def winch(x, y, z):
    with frame(x, y, z):
        block("Winch bed", darkw, (0, 0.07, 0), (0.75, 0.14, 0.8), 0.02)
        for s in (-1, 1):
            mesh("Winch cheek", rustd, [(xx, yy, s * 0.27 + dz) for dz in (-0.022, 0.022) for xx, yy in ((-0.3, 0.14), (0.3, 0.14), (0.12, 0.72), (-0.12, 0.72))],
                 [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], 0.008)
            for bx in (-0.22, 0.22):
                bolt((bx, 0.14, s * 0.33), (0, 1, 0), 0.018)
        roundbar((0, 0.5, -0.25), (0, 0.5, 0.25), 0.11, rustd, n=14, label="Drum")
        roundbar((0, 0.5, -0.19), (0, 0.5, 0.19), 0.135, rope_dark, n=14, label="Wound wire")
        for zz in (-0.23, 0.23):
            torus("Drum flange", rustd, (0, 0.5, zz), Z, 0.14, 0.028, 16, 4)
        for r, zz, yy, xx in ((0.21, 0.335, 0.5, 0.0), (0.08, 0.335, 0.66, 0.23)):
            torus("Gear rim", iron, (xx, yy, zz), Z, r, 0.022, 20, 4)
            teeth = int(r * 90)
            for i in range(teeth):
                a = tau * i / teeth
                block("Tooth", iron, (xx + (r + 0.028) * cos(a), yy + (r + 0.028) * sin(a), zz), (0.028, 0.018, 0.035), rot=Matrix.Rotation(a, 3, "Z"))
            for i in range(3):
                a = tau * i / 3
                hbar((xx, yy, zz), (xx + r * cos(a), yy + r * sin(a), zz), 0.014, iron, 5, "Spoke")
        hbar((0, 0.5, -0.32), (0, 0.5, 0.36), 0.026, iron, 8, "Shaft")
        hbar((0.23, 0.66, 0.25), (0.23, 0.66, -0.37), 0.018, iron, 8, "Pinion shaft")
        hbar((0.23, 0.66, -0.37), (0.23, 0.9, -0.4), 0.022, rust, 6, "Crank")
        hbar((0.23, 0.9, -0.4), (0.23, 0.9, -0.57), 0.026, oldw, 8, "Grip")
        block("Pawl", rust, (-0.21, 0.68, 0.335), (0.14, 0.03, 0.025), 0.004, rot=Matrix.Rotation(0.6, 3, "Z"))


def boat_shed():
    zc = 287.0
    base = round(float(c.beach(-36.5, zc)), 3)
    section("BoatShed", origin=(-36.5, base, zc))
    F = SHED_FLOOR
    E, R = F + 2.55, F + 3.75  # eaves and ridge
    # -- footings and floor --
    for a, b in (((-4, -3), (4, -3)), ((-4, 3), (4, 3)), ((4, -3), (4, 3)), ((-4, -3), (-4, -1.65)), ((-4, 1.65), (-4, 3))):
        L = hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, round(L / 0.62))
        for i in range(n):
            t = (i + 0.5) / n
            px, pz = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            along_x = abs(b[0] - a[0]) > abs(b[1] - a[1])
            g = land_below(-36.5 + px, -8.0, zc + pz) - base - 0.12
            h = F - 0.02 - g
            rows = 2 if h > 0.42 else 1
            for k in range(rows):
                stone((px, g + h / rows * (k + 0.5), pz),
                      ((L / n - 0.02) if along_x else 0.34, h / rows - 0.012, 0.34 if along_x else (L / n - 0.02)), DRY[rng.randrange(len(DRY))], 0.026)
    block("Floor", grey("barnwood", 0.68), (0, F - 0.045, 0), (8.0, 0.09, 6.0), 0, 0.5)
    solid((0, F - 0.15, 0), (8.0, 0.3, 6.0))
    block("Sill beam", darkw, (-3.96, F - 0.05, 0), (0.12, 0.12, 3.3), 0.012)
    # -- walls: lining, posts and rails inside, lapped boards outside --
    door_h = 2.3

    def gable_top(t):
        z = -3 + 6 * t
        return R - (R - E) * abs(z) / 3

    for s in (-1, 1):
        wz = 3.0 * s
        # window opening centred on x = hx
        hx = 1.0 if s > 0 else -2.2
        for x0, x1, y0, y1 in ((-4, hx - 0.42, F, E), (hx + 0.42, 4, F, E), (hx - 0.42, hx + 0.42, F, F + 1.19), (hx - 0.42, hx + 0.42, F + 1.85, E)):
            block("Lining", grey("barnwood", 0.6), ((x0 + x1) / 2, (y0 + y1) / 2, wz - s * 0.014), (x1 - x0, y1 - y0, 0.02), 0, 0.5)
        weatherboards((-4.03, wz + s * 0.02), (4.03, wz + s * 0.02), F - 0.06, lambda t: E, [(hx - 0.45 + 4.03, hx + 0.45 + 4.03, F + 1.17, F + 1.87)], (0, 0, s))
        small_window(hx, F + 1.52, wz + s * 0.01, 0 if s > 0 else pi, 0.8, 0.62)
        for x in (-3.93, -2.62, -1.31, 0.02, 1.62, 2.8, 3.93):
            if abs(x - hx) > 0.48:
                block("Stud", oldw, (x, (F + E) / 2, wz - s * 0.08), (0.09, E - F, 0.1), 0.01)
        for y in (F + 1.06, E - 0.07):
            block("Wall rail", oldw, (0, y, wz - s * 0.075), (7.9, 0.09, 0.085), 0.01)
        solid((0, (F + E) / 2, wz), (8.1, E - F + 0.1, 0.18))
    # east gable
    for z0, z1 in ((-3, -1.5), (-1.5, 0), (0, 1.5), (1.5, 3)):
        h0, h1 = R - (R - E) * abs(z0) / 3, R - (R - E) * abs(z1) / 3
        mesh("Lining", grey("barnwood", 0.6), [(3.986, F, z0), (3.986, F, z1), (3.986, h1, z1), (3.986, h0, z0)], [(0, 1, 2, 3)], closed=False)
    weatherboards((4.02, -3.04), (4.02, 3.04), F - 0.06, gable_top, (), (1, 0, 0))
    solid((4.0, (F + E) / 2, 0), (0.18, E - F + 0.1, 6.1))
    for z in (-2.93, -1.0, 1.0, 2.93):
        block("Stud", oldw, (3.91, (F + E) / 2, z), (0.1, E - F, 0.09), 0.01)
    block("Wall rail", oldw, (3.915, F + 1.06, 0), (0.085, 0.09, 5.9), 0.01)
    # west front: side bays, lintel, gable
    for s in (-1, 1):
        for z0, z1 in ((1.65, 3.0),):
            a, b = sorted((s * z0, s * z1))
            block("Lining", grey("barnwood", 0.6), (-3.986, (F + E) / 2, (a + b) / 2), (0.02, E - F, b - a), 0, 0.5)
            weatherboards((-4.02, a), (-4.02, b), F - 0.06, lambda t: E, (), (-1, 0, 0))
            solid((-4.0, (F + E) / 2, (a + b) / 2), (0.18, E - F + 0.1, b - a))
        block("Door post", darkw, (-4.0, F + door_h / 2, s * 1.66), (0.17, door_h + 0.05, 0.14), 0.014)
    block("Door lintel", darkw, (-4.0, F + door_h + 0.1, 0), (0.19, 0.2, 3.55), 0.016)
    solid((-4.0, F + door_h + 0.3, 0), (0.2, 0.55, 3.4))
    for z0, z1 in ((-3, -1.5), (-1.5, 0), (0, 1.5), (1.5, 3)):
        h0, h1 = R - (R - E) * abs(z0) / 3, R - (R - E) * abs(z1) / 3
        low = F + door_h + 0.2
        mesh("Lining", grey("barnwood", 0.6), [(-3.986, low, z0), (-3.986, low, z1), (-3.986, h1, z1), (-3.986, h0, z0)], [(3, 2, 1, 0)], closed=False)
    weatherboards((-4.02, -3.04), (-4.02, 3.04), F + door_h + 0.2, gable_top, (), (-1, 0, 0))
    for x, s in ((-4.07, -1), (4.07, 1)):
        for zz in (-1, 1):
            plank((x, E - 0.02 + 0.07, zz * 3.22), (x, R + 0.1, 0), 0.035, 0.19, darkw, 0.01, up=(0, 1, 0), label="Barge board")
    for x in (-4.04, 4.04):
        for z in (-3.04, 3.04):
            block("Corner board", darkw, (x, (F + E) / 2 - 0.03, z), (0.12, E - F + 0.06, 0.12), 0.012)
    # -- the big doors, standing open --
    for s in (-1, 1):
        with frame(-4.1, F - 0.02, s * 1.6, s * (-pi + (0.12 if s > 0 else 0.3))):
            # local +x runs out from the hinge along the open leaf
            for i in range(9):
                x = 0.09 + i * 0.176
                block("Door board", (tar, tarred, tar)[i % 3], (x, 1.17, 0), (0.17, 2.27 - rng.uniform(0, 0.03), 0.032), 0.005)
            for face in (-0.03,):
                for y in (0.3, 1.2, 2.08):
                    block("Ledge", darkw, (0.8, y, face * s * -1), (1.52, 0.13, 0.03), 0.007)
                plank((0.12, 0.4, 0.03 * s), (1.48, 1.12, 0.03 * s), 0.1, 0.03, darkw, 0.006, up=(0, 0, 1))
                plank((0.12, 1.32, 0.03 * s), (1.48, 1.98, 0.03 * s), 0.1, 0.03, darkw, 0.006, up=(0, 0, 1))
            for y in (0.3, 2.08):
                block("Strap hinge", rust, (0.45, y, -0.022 * s), (0.86, 0.055, 0.01), 0.003)
                roundbar((0.0, y - 0.07, 0), (0.0, y + 0.07, 0), 0.02, rustd, n=8, label="Hinge knuckle")
                for x in (0.1, 0.34, 0.6, 0.83):
                    bolt((x, y, -0.026 * s), (0, 0, -s), 0.011)
            torus("Door ring", rust, (1.45, 1.1, -0.032 * s), Z, 0.06, 0.01, 12, 4)
            solid((0.8, 1.17, 0), (1.6, 2.3, 0.07))
    # -- roof: trusses, purlins, corrugated sheet --
    for x in (-3.9, -1.3, 1.3, 3.9):
        block("Tie beam", darkw, (x, E + 0.02, 0), (0.11, 0.14, 6.05), 0.012)
        for s in (-1, 1):
            plank((x, E + 0.06, s * 3.02), (x, R - 0.09, 0), 0.09, 0.12, darkw, 0.01, label="Rafter")
        block("King post", darkw, (x, (E + R) / 2, 0), (0.09, R - E - 0.1, 0.09), 0.01)
    for s in (-1, 1):
        for t in (0.04, 0.5, 0.94):
            z = s * 3.1 * (1 - t)
            block("Purlin", oldw, (0, E + (R - E) * t - 0.0 + 0.03, z), (8.2, 0.07, 0.1), 0, 0)
    block("Ridge board", darkw, (0, R - 0.02, 0), (8.2, 0.16, 0.05), 0.008)
    wave = 0.21
    cols = int(8.4 / wave) * 4
    for s in (-1, 1):
        for under in (False, True):
            rows = []
            for k, t in enumerate((0.0, 0.5, 1.0)):
                z = s * 3.3 * (1 - t)
                y = E - 0.04 + (R - E + 0.21) * t - 0.0
                y = E + 0.1 + (R - E) * (1.0 - abs(z) / 3.0)
                row = []
                for i in range(cols + 1):
                    ripple = 0.02 * sin(2 * pi * i / 4)
                    droop = 0.05 * max(0, sin(i * 0.09)) if k == 0 and i % 37 < 7 else 0
                    row.append(V(-4.2 + 8.4 * i / cols, y + ripple - droop - (0.006 if under else 0), z))
                rows.append(row)
            quad_strip("Corrugated sheet", zincr, rows, flip=(s < 0) != under, shade=True)
    hbar((-4.22, R + 0.135, 0), (4.22, R + 0.135, 0), 0.07, rustd, 8, "Ridge cap")
    for s in (-1, 1):
        for x in (-4.1, 0.0, 4.1):
            pass
        sweep("Gutter", rustd, [(-4.25, E + 0.01, s * 3.3), (4.25, E - 0.03, s * 3.3)], 0.048, 6)
    # -- lamp --
    lantern(-1.3, F + 1.98, 0.0 + 0.9, 7.0, 8.0, hang=E - F - 1.98 - 0.02)
    # -- slipway: iron rails on sleepers out of the door and down the shingle --
    rail_top = F + 0.075

    def rail_y(wx):
        if wx >= -40.55:
            return rail_top
        g = land_below(wx, -8.0, zc) - base + 0.12
        if wx >= -42.9:
            t = (-40.55 - wx) / 2.35
            return rail_top * (1 - t) + g * t
        return g

    xs = [-34.3, -36.5, -38.5, -40.55] + [-42.9 - 1.5 * i for i in range(11)]
    for z in (-0.55, 0.55):
        for a, b in zip(xs, xs[1:]):
            p, q = V(a + 36.5, rail_y(a) - 0.02, z), V(b + 36.5, rail_y(b) - 0.02, z)
            plank(p, q, 0.05, 0.035, rustd if a > -50 else weedw, 0, label="Rail head")
            plank(p - Y * 0.032, q - Y * 0.032, 0.022, 0.04, rustd, 0, label="Rail web")
            plank(p - Y * 0.06, q - Y * 0.06, 0.085, 0.018, rustd, 0, label="Rail foot")
        hbar((xs[0] + 36.5 + 0.02, rail_top, z - 0.06), (xs[0] + 36.5 + 0.02, rail_top, z + 0.06), 0.045, rustd, 8, "Rail stop")
    wx = -43.4
    i = 0
    while wx > -57.6:
        y = rail_y(wx) - 0.13
        block("Sleeper", wetw if wx > -51 else weedw, (wx + 36.5, y, 0), (0.19, 0.11, 1.7), 0.014,
              rot=Matrix.Rotation(rng.uniform(-0.04, 0.04), 3, "Y"))
        if i % 2 == 0:
            roundbar((wx + 36.5 - 0.4, y + 0.085, -0.32), (wx + 36.5 - 0.4, y + 0.085, 0.32), 0.055, rust, n=10, label="Roller")
            for z in (-0.36, 0.36):
                block("Roller bracket", rustd, (wx + 36.1, y + 0.07, z), (0.11, 0.09, 0.04), 0.008)
        wx -= 0.82
        i += 1
    # apron planking up to the doors
    g = land_below(-42.75, -8.0, zc) - base - 0.01
    top, bot = V(-4.05, F - 0.005, 0), V(-6.25, g, 0)
    d = bot - top
    ang = atan2(-d.y, -d.x)
    for k in range(11):
        p = top + d * ((k + 0.5) / 11)
        for z0, z1 in ((-1.68, -0.63), (-0.47, 0.47), (0.63, 1.68)):
            block("Apron board", (oldw, deck2)[(k + int(z0 > -1)) % 2], (p.x, p.y - 0.03, (z0 + z1) / 2), (0.198, 0.05, z1 - z0), 0,
                  rot=Matrix.Rotation(ang, 3, "Z"))
    ramp(top, bot, 3.4)
    # -- winch and the wire down to the cradle --
    winch(2.85, F, 0)
    cradle_and_dinghy(-0.55, rail_top)
    rope([(2.83, F + 0.62, 0.0), (2.2, F + 0.45, 0.0), (1.55, rail_top + 0.54, 0.0)], 0.011, iron, 4, "Wire")
    solid((-0.55, F + 0.62, 0), (3.85, 1.25, 1.5))
    solid((2.85, F + 0.4, 0), (0.75, 0.8, 0.85))
    # -- workbench, north wall --
    for k in range(3):
        block("Bench top", (oldw, deck2, oldw)[k], (0.7, F + 0.9, -2.82 + k * 0.205), (2.9, 0.065, 0.198), 0.01)
    for x in (-0.65, 0.7, 2.05):
        for z in (-2.86, -2.36):
            block("Bench leg", darkw, (x, F + 0.435, z), (0.09, 0.87, 0.09), 0.01)
    block("Bench shelf", darkw, (0.7, F + 0.25, -2.61), (2.82, 0.04, 0.52), 0.007)
    solid((0.7, F + 0.47, -2.62), (2.9, 0.94, 0.62))
    top_y = F + 0.933
    # vice
    for dz in (0.0, 0.075):
        block("Vice jaw", iron, (1.8, top_y + 0.1, -2.34 + dz), (0.19, 0.1, 0.045), 0.012)
        block("Vice body", rustd, (1.8, top_y + 0.03, -2.34 + dz), (0.09, 0.07, 0.05), 0.01)
    hbar((1.8, top_y + 0.05, -2.35), (1.8, top_y + 0.05, -2.17), 0.017, iron, 8, "Vice screw")
    hbar((1.69, top_y + 0.05, -2.18), (1.91, top_y + 0.05, -2.18), 0.009, galv, 6, "Vice bar")
    for x, spec, drip in ((-0.55, galv, redp), (-0.36, creamp, hull_blue), (-0.47, rustd, None)):
        paint_tin(x, top_y, -2.68 if x != -0.47 else -2.45, 0.08, 0.18, spec, drip)
    for x, spec, drip in ((-0.4, galv, creamp), (0.0, rustd, None), (0.25, galv, hull_red), (1.4, galv, None), (1.7, rustd, blacke)):
        paint_tin(x, F + 0.27, -2.65, 0.11, 0.24, spec, drip)
    # tools on the bench and the wall above it
    plank((0.1, top_y + 0.015, -2.55), (0.55, top_y + 0.015, -2.42), 0.035, 0.028, deckw, 0.008, label="Mallet haft")
    block("Mallet head", deck2, (0.57, top_y + 0.05, -2.41), (0.11, 0.1, 0.17), 0.018, rot=Matrix.Rotation(-0.3, 3, "Y"))
    block("Saw blade", zincr, (0.6, F + 1.55, -2.9), (0.55, 0.14, 0.006), 0.002, rot=Matrix.Rotation(-0.08, 3, "Z"))
    torus("Saw handle", deck2, (0.29, F + 1.57, -2.89), Z, 0.065, 0.022, 10, 5)
    for k, x in enumerate((1.05, 1.2, 1.35, 1.5)):
        hbar((x, F + 1.35, -2.89), (x, F + 1.35 + 0.2 + k * 0.03, -2.89), 0.008, galv, 5, "Spanner")
        torus("Spanner jaw", galv, (x, F + 1.58 + k * 0.03, -2.89), Z, 0.022, 0.008, 8, 3)
    block("Tool rail", darkw, (0.85, F + 1.62, -2.92), (1.6, 0.06, 0.03), 0.006)
    block("Tool box", hull_blue, (1.15, top_y + 0.09, -2.72), (0.46, 0.17, 0.2), 0.02)
    hbar((0.98, top_y + 0.22, -2.72), (1.32, top_y + 0.22, -2.72), 0.011, iron, 6, "Box handle")
    # -- outboard on its stand, north-east corner --
    outboard(3.1, F, -2.2, -0.5)
    solid((3.1, F + 0.6, -2.2), (0.7, 1.2, 0.55))
    # -- shelves on the south wall --
    for y in (F + 0.45, F + 1.05, F + 1.68):
        block("Shelf", oldw, (2.75, y, 2.74), (1.9, 0.035, 0.34), 0.006)
    for x in (1.84, 2.75, 3.66):
        block("Shelf upright", darkw, (x, F + 0.9, 2.62), (0.05, 1.8, 0.07), 0.007)
    for x, y, spec, drip in ((2.0, 0.47, rustd, None), (2.22, 0.47, galv, hull_cream), (3.4, 0.47, galv, None), (2.05, 1.07, creamp, redp), (2.9, 1.07, rustd, None),
                             (3.1, 1.07, galv, orange), (2.5, 1.7, rustd, None)):
        paint_tin(x, F + y, 2.74, 0.07, 0.16, spec, drip)
    with frame(2.72, F + 0.47, 2.74):
        coil(0, 0, 0, 0.17, 2, 0.012)
    for x in (2.45, 3.45):
        buoy_float(x, F + 1.2, 2.72, 0.12, orange if x < 3 else creamp)
    for x in (3.0, 3.45):
        bk.rounded("Fuel can", redp, (x, F + 1.86, 2.74), (0.3, 0.33, 0.15), 0.04, 2)
        hbar((x - 0.07, F + 2.05, 2.74), (x + 0.07, F + 2.05, 2.74), 0.016, redp, 6, "Can handle")
    solid((2.75, F + 0.9, 2.74), (1.95, 1.8, 0.38))
    # -- life jackets and floats by the door --
    for x in (-3.4, -2.85):
        life_jacket(x, F + 1.55, 2.82, pi)
    block("Peg rail", oldw, (-3.1, F + 1.82, 2.9), (1.2, 0.08, 0.04), 0.008)
    for x, y, r, spec in ((-0.8, 2.0, 0.17, orange), (-0.45, 1.82, 0.14, creamp), (-0.12, 2.05, 0.16, redp)):
        buoy_float(x, F + y, 2.72, r, spec, F + 2.5)
    # -- net hung on the south wall, and another drying outside on the north side --
    netting((-2.45, F + 1.95, 2.82), (2.0, -0.04, 0), (0, -1.55, -0.08), 14, 11, (0, 0, -0.14))
    hbar((-2.55, F + 1.96, 2.84), (-0.35, F + 1.9, 2.84), 0.022, oldw, 6, "Net pole")
    g0 = land_below(-39.0, -8.0, zc - 3.9) - base
    g1 = land_below(-35.0, -8.0, zc - 3.9) - base
    for x, gy in ((-2.6, g0), (1.6, g1)):
        plank((x, gy - 0.2, -3.9), (x, F + 1.75, -3.9), 0.09, 0.09, oldw, 0.012, up=(0, 0, 1), label="Drying post")
        solid((x, F + 0.6, -3.9), (0.12, 2.3, 0.12))
    hbar((-2.75, F + 1.7, -3.9), (1.75, F + 1.7, -3.9), 0.032, oldw, 8, "Drying pole")
    netting((-2.45, F + 1.7, -3.93), (3.7, 0, 0), (0, -1.5, -0.25), 20, 9, (0, 0, -0.2))
    # -- odds and ends on the floor --
    lobster_pot(-3.0, F, -2.45, 0.3)
    lobster_pot(-2.2, F, -2.55, -0.1)
    fishbox(-1.4, F, -2.6, 0.08, greyp)
    solid((-2.3, F + 0.2, -2.52), (2.4, 0.42, 0.65))
    for x, z in ((3.55, 1.5), (3.6, 1.9)):
        paint_tin(x, F, z, 0.13, 0.3, rustd, None)



# ================================================================ 6. fittings in the sea cave
@contextmanager
def tilted(pos, yaw=0.0, roll=0.0, pitch=0.0):
    """Like frame(), but leaning. Never put collision markers inside."""
    last = bk.basis
    bk.basis = bk.basis @ Matrix.Translation(pos) @ Matrix.Rotation(yaw, 4, "Y") @ Matrix.Rotation(roll, 4, "X") @ Matrix.Rotation(pitch, 4, "Z")
    yield
    bk.basis = last


def ledge_rail():
    """Stanchions and chain on the water side of the walk under the cliff."""
    path = [V(x, 0, z) for x, z in c.LEDGE]
    def walk_at(q):
        _, run_ = c.along(c.LEDGE, q.x, q.z)
        return c.WALK - 0.42 * (1 - float(c.step(0, 4.5, run_)))

    dense = []
    for i, (a, b) in enumerate(zip(path, path[1:])):
        d = (b - a).normalized()
        nrm = V(-d.z, 0, d.x)
        n = max(1, round((b - a).length / 0.4))
        for k in range(n):
            t = k / n
            dense.append((a.lerp(b, t), nrm))
    d = (path[-1] - path[-2]).normalized()
    dense.append((path[-1], V(-d.z, 0, d.x)))
    # soften the corners of the offset line
    norms = [sum((dense[max(0, min(len(dense) - 1, i + k))][1] for k in range(-3, 4)), Vector()).normalized() for i in range(len(dense))]
    line = []
    for (p, _), n in zip(dense, norms):
        chosen = None
        for off in (1.0, 0.88, 0.76, 0.64, 0.52):
            q = p + n * off
            w = walk_at(q)
            y = land_below(q.x, -10.0, q.z)
            if w - 0.35 < y < w + 0.25:
                chosen = V(q.x, w, q.z)
                break
        if chosen is None:
            q = p + n * 0.9
            chosen = V(q.x, walk_at(q), q.z)
        line.append(chosen)
    posts, run = [line[1]], 0.0
    for a, b in zip(line[1:], line[2:]):
        run += (b - a).length
        if run >= 2.5:
            posts.append(b)
            run = 0.0
    if (posts[-1] - line[-1]).length > 0.8:
        posts.append(line[-1])
    for i, p in enumerate(posts):
        base = p
        roundbar(base - Y * 0.2, p + Y * 0.98, 0.022, rustd, 0.019, 6, "Stanchion")
        bk.lathe("Ball", rustd, tuple(p + Y * 0.97), tuple(p + Y * 1.04), [(0, 0.018), (0.4, 0.034), (1, 0.003)], 6)
        block("Lead plug", iron, (p.x, base.y + 0.012, p.z), (0.085, 0.03, 0.085), 0.006)
    for i, (a, b) in enumerate(zip(posts, posts[1:])):
        u, v = a + Y * 0.94, b + Y * 0.94
        if i == 9:
            # one span has parted and hangs
            chain([u, u.lerp(v, 0.16) - Y * 0.55, u.lerp(v, 0.3) - Y * 0.93, u.lerp(v, 0.55) - Y * 0.93], railr, 0.27, 0.07, 0.012)
        else:
            chain(sag(u, v, 0.09, 5), railr, 0.31, 0.075, 0.012)
        wallbox((a.x, a.z), (b.x, b.z), min(a.y, b.y) - 0.1, max(a.y, b.y) + 1.05, 0.08)


def iron_door(x, z):
    """A riveted door in a dressed stone frame, set into the rock and facing +x."""
    y0 = -11.22
    half, head = 0.5, 2.1
    for side in (-1, 1):
        y = y0
        for i, h in enumerate((0.44, 0.38, 0.42, 0.37, 0.4)):
            deep = 0.95 if i % 2 else 0.8
            w = 0.36 if i % 2 else 0.3
            stone((x + 0.08 - deep / 2, y + h / 2, z + side * (half + w / 2)), (deep, h - 0.012, w), (stone2, stone1)[i % 2], 0.016, 0.018)
            y += h
        block("Jamb bead", stone2, (x + 0.09, y0 + 1.0, z + side * (half + 0.035)), (0.04, 2.0, 0.07), 0.014)
    # flat arch of seven wedge stones
    for i in range(7):
        u = (i - 3) * 0.2
        lo0, lo1 = u - 0.097, u + 0.097
        hi0, hi1 = lo0 * 1.22, lo1 * 1.22
        rise = 0.45 if i == 3 else 0.38
        pts = [(x + dx, y0 + head + dy, z + dz) for dx in (-0.75, 0.1 + 0.02 * (i == 3)) for dy, dz in ((0, lo0), (0, lo1), (rise, hi1), (rise, hi0))]
        mesh("Voussoir", (stone1, stone3)[i % 2], pts, bk.sides, 0.016)
    block("Lintel course", stone2, (x - 0.36, y0 + head + 0.55, z), (0.82, 0.18, 1.72), 0.03)
    block("Threshold", stone2, (x - 0.02, y0 + 0.01, z), (0.55, 0.07, 1.04), 0.015)
    # the door itself
    xd = x - 0.09
    block("Door leaf", ("steel", (0.27, 0.22, 0.20)), (xd, y0 + 1.07, z), (0.06, 2.07, 0.99), 0.008)
    for y in (0.14, 0.74, 1.42, 2.0):
        block("Band", rustd, (xd + 0.037, y0 + y, z), (0.016, 0.11, 0.97), 0.004)
        for k in range(8):
            bolt((xd + 0.045, y0 + y, z - 0.42 + k * 0.12), (1, 0, 0), 0.016)
    for dz in (-0.47, 0.0, 0.47):
        block("Stile", rustd, (xd + 0.034, y0 + 1.07, z + dz), (0.01, 2.0, 0.05), 0.003)
    for y in (0.34, 1.78):
        block("Strap hinge", iron, (xd + 0.052, y0 + y, z - 0.15), (0.018, 0.075, 0.68), 0.004)
        roundbar((xd + 0.06, y0 + y - 0.09, z - 0.5), (xd + 0.06, y0 + y + 0.09, z - 0.5), 0.032, rustd, n=10, label="Knuckle")
    block("Lock case", iron, (xd + 0.055, y0 + 1.07, z + 0.34), (0.04, 0.2, 0.15), 0.01)
    block("Keyhole", dark, (xd + 0.076, y0 + 1.045, z + 0.34), (0.004, 0.05, 0.018))
    torus("Pull ring", rust, (xd + 0.072, y0 + 1.22, z + 0.29), X, 0.075, 0.013, 16, 6)
    hbar((xd + 0.04, y0 + 1.3, z + 0.29), (xd + 0.085, y0 + 1.3, z + 0.29), 0.018, iron, 8)
    block("Peephole frame", iron, (xd + 0.045, y0 + 1.66, z), (0.02, 0.2, 0.26), 0.006)
    block("Peephole", dark, (xd + 0.056, y0 + 1.66, z), (0.004, 0.14, 0.2))
    for k in range(3):
        hbar((xd + 0.066, y0 + 1.59, z - 0.06 + k * 0.06), (xd + 0.066, y0 + 1.73, z - 0.06 + k * 0.06), 0.008, rustd, 6, "Grille bar")
    # rough rock packed round the frame so it grows out of the wall
    for dz, dy, r in ((-1.15, 0.3, 0.5), (-1.1, 1.2, 0.42), (-0.95, 2.15, 0.46), (-0.35, 2.85, 0.45), (0.45, 2.85, 0.5),
                      (1.0, 2.2, 0.44), (1.15, 1.25, 0.42), (1.2, 0.35, 0.5)):
        lump((x - 0.55, y0 + dy, z + dz), r, rock, (1.0, 1.05, 0.95), 9, 6, 0.22, "Frame rock", 0.65)
    solid((x - 0.45, y0 + 1.35, z), (0.95, 2.7, 1.75))


def sunk_boat(pos, yaw, roll, pitch):
    """A small skiff down by the stern, gunwales just awash."""
    L = 2.5
    US = [0, 0.12, 0.27, 0.45, 0.62, 0.76, 0.88, 0.96, 1.0]

    def hull(u, t, s, out=0.0):
        hb = float(np.interp(u, [0, 0.25, 0.5, 0.75, 0.9, 1.0], [0.42, 0.57, 0.58, 0.42, 0.2, 0.02])) + out
        k = 0.28 * max(0, u - 0.7) ** 2 / 0.09
        top = 0.46 + 0.2 * max(0, u - 0.55) ** 2
        return V(u * L - L / 2, k + (top - k) * (1 - cos(t * pi / 2)) ** 1.0, s * hb * (0.85 * sin(t * pi / 2) ** 0.8 + 0.15 * t))

    with tilted(pos, yaw, roll, pitch):
        for s in (-1, 1):
            for i in range(4):
                spec = greyp if i == 3 else (tarred, darkw)[i % 2]
                rows = [[hull(u, t, s, 0.016 if t < (i + 1) / 4 - 0.01 else 0.004) for t in (max(0, i / 4 - 0.03), (i + 0.5) / 4, (i + 1) / 4)] for u in US]
                quad_strip("Skiff strake", spec, rows, flip=s < 0, shade=True)
                quad_strip("Skiff lining", darkw, [[p - V(0, 0, 0.014 * s) for p in r] for r in rows], flip=s > 0, shade=True)
            sweep("Skiff gunwale", oldw, [hull(u, 1.0, s) for u in US], 0.028, 6)
        ts = [i / 4 for i in range(5)]
        loop = [hull(0, t, -1) for t in ts[:0:-1]] + [hull(0, t, 1) for t in ts]
        mesh("Skiff transom", oldw, loop, [tuple(range(len(loop)))], closed=False)
        mesh("Skiff transom", oldw, [p + V(0.02, 0, 0) for p in loop], [tuple(range(len(loop) - 1, -1, -1))], closed=False)
        for u in (0.22, 0.52, 0.76):
            p = hull(u, 0.72, 1, -0.02)
            block("Skiff thwart", deck2, (p.x, p.y, 0), (0.18, 0.028, p.z * 2), 0.007)
        for u in (0.15, 0.35, 0.55, 0.75):
            sweep("Skiff rib", darkw, [hull(u, t, -1, -0.02) for t in (0.95, 0.6, 0.25)] + [hull(u, t, 1, -0.02) for t in (0, 0.25, 0.6, 0.95)], 0.012, 4)
        sweep("Skiff stem", oldw, [hull(0.93, 0, 1), hull(1.0, 0, 1) + V(0.03, 0.12, 0), hull(1.0, 1, 1) * 1 + V(0.02, 0.07, 0)], 0.028, 6)


def shelter(x, y, z):
    """Where somebody waited: a blanket, candle ends, a mug and a satchel."""
    n, m = 10, 8
    rows = []
    for i in range(n + 1):
        u = i / n
        row = []
        for j in range(m + 1):
            v = j / m
            fold = 0.07 * max(0, sin(u * 9 + v * 4)) * max(0, sin(v * 7 + 1)) + 0.11 * np.exp(-((u - 0.12) ** 2) * 60) * (0.6 + 0.4 * sin(v * 9))
            edge = 0 if i in (0, n) or j in (0, m) else 1
            row.append(V(x - 0.55 + u * 1.15 + 0.06 * sin(v * 5), y + 0.012 + fold * edge, z - 0.42 + v * 0.82 + 0.05 * sin(u * 6)))
        rows.append(row)
    quad_strip("Blanket", wool, rows, flip=False, shade=True)
    for dx, dz, h in ((0.72, -0.25, 0.14), (0.8, -0.13, 0.06), (0.68, -0.08, 0.1), (0.86, -0.3, 0.035)):
        bk.lathe("Candle", wax, (x + dx, y, z + dz), (x + dx, y + h, z + dz), [(0, 0.028), (0.85, 0.022), (1, 0.019)], 8)
        roundbar((x + dx, y + h, z + dz), (x + dx + 0.006, y + h + 0.022, z + dz), 0.0025, blacke, n=4, label="Wick")
        bk.lathe("Wax pool", wax, (x + dx, y, z + dz), (x + dx, y + 0.008, z + dz), [(0, 0.06), (1, 0.035)], 9)
    bk.lathe("Mug", creamp, (x + 0.66, y, z + 0.18), (x + 0.66, y + 0.095, z + 0.18), [(0, 0.04), (0.05, 0.045), (1, 0.047)], 12, caps=(True, False))
    torus("Mug handle", creamp, (x + 0.715, y + 0.05, z + 0.18), Z, 0.026, 0.007, 10, 4)
    bk.rounded("Satchel", ("hide", (0.9, 0.85, 0.8)), (x + 0.45, y + 0.11, z + 0.42), (0.36, 0.22, 0.14), 0.04, 2)
    block("Satchel flap", ("hide", (0.7, 0.65, 0.62)), (x + 0.45, y + 0.185, z + 0.345), (0.36, 0.09, 0.02), 0.006)
    for dx in (-0.09, 0.09):
        block("Buckle", zincr, (x + 0.45 + dx, y + 0.15, z + 0.33), (0.03, 0.04, 0.012), 0.003)
    paint_tin(x + 0.95, y, z + 0.05, 0.05, 0.11, rustd)


def cave_fittings():
    section("CaveFittings", origin=(9, -11.25, 307.5))
    with frame(-9, 11.25, -307.5):
        top = -11.215
        x0, x1, z0, z1 = 7.45, 10.95, 305.55, 308.05
        for i in range(6):
            a = x0 + (x1 - x0) * i / 6
            b = x0 + (x1 - x0) * (i + 1) / 6
            cut = [z0, z0 + 0.62 + 0.14 * (i % 2), z0 + 1.45 + 0.2 * ((i + 1) % 3) / 2, z1]
            for p, q in zip(cut, cut[1:]):
                poly = [(a + 0.008, p + 0.008), (b - 0.008, p + 0.008), (b - 0.008, q - 0.008), (a + 0.008, q - 0.008)]
                poly = [(px + rng.uniform(-0.02, 0.02), pz + rng.uniform(-0.02, 0.02)) for px, pz in poly]
                prism("Flag", DRY[rng.randrange(len(DRY))], poly, -11.62, top + rng.uniform(-0.006, 0.004), 0.018)
        solid(((x0 + x1) / 2, top - 0.22, (z0 + z1) / 2), (x1 - x0, 0.4, z1 - z0))
        ramp((x1, top - 0.02, 306.8), (x1 + 0.55, top - 0.14, 306.8), z1 - z0)
        iron_door(7.52, 307.45)
        # lamp on its bracket beside the door
        with frame(7.6, -9.12, 308.13, pi / 2):
            lantern(0, 0, 0.45, 6.5, 8.0)
            block("Bracket plate", rustd, (0, 0.39, 0.0), (0.1, 0.2, 0.025), 0.006)
            sweep("Bracket scroll", iron, [(0, 0.2, 0.02), (0, 0.28, 0.14), (0, 0.37, 0.3), (0, 0.39, 0.42)], 0.012, 6)
        # mooring rings on the lip
        for px, pz, a in ((8.6, 307.86, 0.3), (10.05, 307.82, -0.5), (10.72, 307.2, 1.3)):
            block("Ring plate", rustd, (px, top + 0.012, pz), (0.16, 0.024, 0.16), 0.006)
            for dx, dz in ((-0.055, -0.055), (0.055, 0.055)):
                bolt((px + dx, top + 0.024, pz + dz), (0, 1, 0), 0.012)
            torus("Staple", iron, (px, top + 0.04, pz), (cos(a), 0, sin(a)), 0.035, 0.014, 10, 6)
            torus("Mooring ring", rust, (px + 0.09 * cos(a), top + 0.045, pz + 0.09 * sin(a)), (0.25, 1, 0.1), 0.095, 0.018, 20, 7)
        # ladder down into the water off the lip
        lz = 308.3
        while lz < 313 and land_below(10.0, -10.0, lz) > -11.7:
            lz += 0.1
        lz += 0.12
        for x in (9.72, 10.28):
            sweep("Ladder stile", rustd, [(x, -10.95, lz - 0.55), (x, -10.42, lz - 0.4), (x, -10.35, lz - 0.15), (x, -10.5, lz + 0.02),
                                         (x, -11.3, lz + 0.05), (x, -13.3, lz + 0.14)], 0.024, 7)
            hbar((x, -11.45, lz + 0.05), (x, -11.45, lz - 0.45), 0.016, rustd, 6, "Stand-off")
        for i in range(7):
            y = -11.15 - i * 0.29
            hbar((9.72, y, lz + 0.05 + i * 0.012), (10.28, y, lz + 0.05 + i * 0.012), 0.015, weedw if i > 3 else rust, 7, "Rung")
        ledge_rail()
        # the skiff, sunk at her mooring
        sunk_boat((12.0, -12.78, max(lz + 0.9, 310.6)), -0.5, 0.2, -0.13)
        bow = V(12.0, -12.78, max(lz + 0.9, 310.6)) + V(cos(-0.5), 0, -sin(-0.5)) * 1.22 + Y * 0.5
        ring_at = V(10.82, -11.17, 307.24)
        rope([tuple(ring_at), (11.0, -11.18, 307.5), (11.45, -11.7, 308.6), ((bow.x + 11.45) / 2, -12.5, (bow.z + 308.6) / 2), tuple(bow)], 0.018, ropec, 5)
        shelter(9.65, top, 306.12)


# ================================================================ 4. the wreck
def wreck():
    section("Wreck", origin=(-66, -12.5, 301))
    ST = [-7.0, -6.2, -5.0, -3.6, -2.2, -0.9, 0.4, 1.6, 2.8, 3.9, 4.9, 5.8, 6.5, 7.0]

    def hb(s):
        return float(np.interp(s, [-7, -6, -3, 1, 3.5, 5.5, 6.6, 7], [1.55, 1.95, 2.2, 2.12, 1.65, 0.85, 0.3, 0.04]))

    def dk(s):
        return 0.8 + 0.7 * max(0, (s - 2) / 5) ** 2 + 0.22 * max(0, (-s - 4) / 3)

    def kl(s):
        return -1.3 + 1.2 * max(0, (s - 4) / 3) ** 2 + 0.6 * max(0, (-s - 5) / 2)

    def sec(s, t, side, out=0.0):
        w, d, k = hb(s), dk(s), kl(s)
        pts = [(0.04, k), (0.52 * w, k + 0.1), (0.86 * w, k + 0.42), (0.98 * w, k + 0.92), (1.02 * w, d - 0.45), (w, d), (1.015 * w, d + 0.62)]
        i = min(5, int(t))
        f = t - i
        z = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f
        y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f
        return V(s, y, side * (z + out))

    red = ("steel", (0.40, 0.19, 0.13))
    black = ("steel", (0.13, 0.13, 0.14))
    navy = ("steel", (0.19, 0.26, 0.36))
    inner = ("steel", (0.30, 0.24, 0.19))
    bands = [red, red, red, black, navy, navy]
    with frame(66, 12.5, -301), tilted((-66, -11.9, 301), 0.22, 0.47, 0.055):
        hole = {(1, -1): (4, 7), (2, -1): (4, 8), (3, -1): (5, 7)}  # (band, side): station range
        for side in (-1, 1):
            for b in range(6):
                for i in range(len(ST) - 1):
                    lo, hi = hole.get((b, side), (99, 99))
                    if lo <= i < hi:
                        continue
                    a, c_ = ST[i], ST[i + 1]
                    quad = [sec(a, b, side), sec(c_, b, side), sec(c_, b + 1, side), sec(a, b + 1, side)]
                    mesh("Plating", bands[b], quad, [(0, 1, 2, 3) if side > 0 else (3, 2, 1, 0)], closed=False)
                    if b == 5:
                        quad = [sec(a, 5, side, -0.07), sec(c_, 5, side, -0.07), sec(c_, 6, side, -0.07), sec(a, 6, side, -0.07)]
                        mesh("Bulwark inside", inner, quad, [(3, 2, 1, 0) if side > 0 else (0, 1, 2, 3)], closed=False)
            sweep("Bulwark cap", rustd, [sec(s, 6, side, -0.035) for s in ST], 0.075, 6, squash=0.7)
            sweep("Rubbing strake", black, [sec(s, 5, side, 0.04) for s in ST], 0.07, 5)
            sweep("Guard strake", rustd, [sec(s, 4, side, 0.02) for s in ST], 0.035, 4)
            for s in (-5.6, -4.3, -2.9, -1.5, 0.0, 1.0, 2.2, 3.4):
                plank(sec(s, 5, side, -0.11), sec(s, 6, side, -0.11), 0.09, 0.08, rustd, 0, up=(1, 0, 0), label="Bulwark stay")
        sweep("Stem bar", black, [sec(7, t, 1, -0.04) * 1 for t in (0, 1, 2, 3, 4, 5, 6)], 0.08, 6)
        # transom
        loop = [sec(-7, t, -1) for t in range(6, 0, -1)] + [sec(-7, t, 1) for t in range(0, 7)]
        mesh("Stern plate", navy, loop, [tuple(range(len(loop) - 1, -1, -1))], closed=False)
        # deck
        for a, b in zip(ST, ST[1:]):
            mesh("Deck", ("barnwood", (0.55, 0.53, 0.49)), [sec(a, 5, -1, -0.04), sec(b, 5, -1, -0.04), sec(b, 5, 1, -0.04), sec(a, 5, 1, -0.04)], [(3, 2, 1, 0)], closed=False)
        # the hole: torn plate, bent frames, black behind
        for u in (-1.7, -0.9, 0.0, 0.9, 1.6):
            sweep("Frame", rustd, [sec(u, t, -1, -0.09) for t in (1.0, 1.7, 2.4, 3.1, 3.9)], 0.055, 5)
        for a, b in zip(ST[3:9], ST[4:10]):
            mesh("Hold dark", dark, [sec(a, 0.6, -1, -0.55), sec(b, 0.6, -1, -0.55), sec(b, 4.4, -1, -0.5), sec(a, 4.4, -1, -0.5)], [(3, 2, 1, 0)], closed=False)
        edge = []
        for i in range(4, 9):
            edge.append((ST[i], 4 if i in (5, 6) else 3 if i < 8 else 3, -1))
            edge.append((ST[i], 1, 1))
        for s_, t, dirn in edge:
            for k in range(3):
                a, b = s_ + k * 0.38 - 0.2, s_ + k * 0.38 + 0.18
                tip = sec((a + b) / 2 + rng.uniform(-0.15, 0.15), t + dirn * rng.uniform(0.2, 0.65), -1, rng.uniform(-0.12, 0.3))
                for flip in (False, True):
                    mesh("Torn plate", red if t < 3 else black, [sec(a, t, -1), sec(b, t, -1), tip], [(2, 1, 0) if flip else (0, 1, 2)], closed=False)
        # rust blooms and weed on the exposed side
        for i in range(34):
            s_, t = rng.uniform(-6.5, 5.5), rng.uniform(1.0, 5.6)
            if -2.3 < s_ < 2.3 and t < 4.3:
                continue
            da, dt = rng.uniform(0.2, 0.7), rng.uniform(0.25, 0.7)
            pts = [sec(s_, t, -1, 0.02)]
            for k in range(7):
                a = tau * k / 7
                j = rng.uniform(0.5, 1.15)
                pts.append(sec(max(-6.9, min(6.4, s_ + da * j * cos(a))), max(0.3, min(5.95, t + dt * j * sin(a))), -1, 0.014))
            ob = mesh("Rust bloom", ("steel", (0.62, 0.40, 0.25)) if t > 1.6 else weedw, pts, [(0, 1 + (k + 1) % 7, 1 + k) for k in range(7)], closed=False)
        # name on each bow
        x0, y0, x1, y1 = TILES["wreck"]
        for side in (-1, 1):
            cols = [2.6, 2.8, 3.35, 3.9, 4.4, 4.9, 5.15]
            verts, uv = [], []
            for row, t in enumerate((4.12, 4.86)):
                for k, s_ in enumerate(cols):
                    verts.append(tuple(sec(s_, t, side, 0.05)))
                    f = (s_ - cols[0]) / (cols[-1] - cols[0])
                    f = f if side > 0 else 1 - f
                    uv.append(((x0 + (x1 - x0) * f) / ATLAS, 1 - (y1 if row == 0 else y0) / ATLAS))
            faces = [(k, k + 1, k + 8, k + 7) for k in range(6)]
            if side < 0:
                faces = [f[::-1] for f in faces]
            ob = part("Name", ("headsigns", (1.0, 1.0, 1.0)), verts, faces, uv=uv)
            ob["cast"] = False
        # -- wheelhouse aft --
        H = 2.25
        with frame(-3.6, 0.82, 0):
            white = ("enamel", (0.60, 0.60, 0.55))
            for sx, sz, w, axis in ((1.25, 0, 2.2, "x"), (-1.25, 0, 2.2, "x"), (0, 1.1, 2.5, "z"), (0, -1.1, 2.5, "z")):
                with frame(sx, 0, sz, pi / 2 if axis == "x" else 0):
                    block("House wall", white, (0, 0.55, 0), (w, 1.1, 0.07), 0.012)
                    block("House head", white, (0, H - 0.14, 0), (w, 0.28, 0.07), 0.012)
                    n = 3
                    for i in range(n + 1):
                        block("Window post", white, (-w / 2 + 0.05 + i * (w - 0.1) / n, 1.54, 0), (0.1, 0.9, 0.08), 0.01)
                    for i in range(n):
                        cx = -w / 2 + (i + 0.5) * w / n
                        ww = w / n - 0.1
                        block("Window frame", rustd, (cx, 1.11, 0), (ww, 0.045, 0.1))
                        block("Window frame", rustd, (cx, 1.97, 0), (ww, 0.045, 0.1))
                        # shards left in the frames
                        for s_ in (-1, 1):
                            mesh("Shard", glass, [(cx + s_ * ww / 2, 1.13, 0), (cx + s_ * ww * rng.uniform(0.05, 0.4), 1.13, 0),
                                                  (cx + s_ * ww / 2, 1.13 + rng.uniform(0.2, 0.7), 0)], [(0, 1, 2)], closed=False)
                    block("Rust weep", ("steel", (0.55, 0.36, 0.24)), (rng.uniform(-0.6, 0.6), 0.75, 0.037), (0.09, 0.7, 0.004))
                    block("Rust weep", ("steel", (0.55, 0.36, 0.24)), (rng.uniform(-0.8, 0.8), 0.45, -0.037), (0.06, 0.85, 0.004))
            block("House dark", dark, (0, 0.6, 0), (2.3, 1.0, 2.0))
            block("Console", darkw, (0.85, 1.0, 0), (0.45, 0.3, 1.7), 0.02)
            torus("Ship wheel", deck2, (0.5, 1.25, 0), X, 0.3, 0.03, 16, 5)
            for k in range(6):
                a = tau * k / 6
                hbar((0.5, 1.25, 0), (0.5, 1.25 + 0.38 * sin(a), 0.38 * cos(a)), 0.016, deck2, 5, "Spoke")
            block("House roof", white, (0.08, H + 0.06, 0), (2.9, 0.12, 2.55), 0.04)
            block("Door hole", dark, (-1.295, 0.95, 0.45), (0.01, 1.7, 0.7))
            block("Door", white, (-1.75, 0.95, 0.86), (0.75, 1.7, 0.05), 0.01, rot=Matrix.Rotation(0.5, 3, "Y"))
            lifebuoy(0.6, 0.72, -1.17, (0, 0, 1))
            bk.lathe("Funnel", ("steel", (0.45, 0.14, 0.08)), (-1.75, 0.0, -0.45), (-1.95, 2.9, -0.45), [(0, 0.34), (0.85, 0.3), (1, 0.31)], 12, caps=(True, False))
            bk.lathe("Funnel top", black, (-1.93, 2.62, -0.45), (-1.96, 2.95, -0.45), [(0, 0.325), (1, 0.325)], 12, caps=(False, False))
            hbar((-0.6, H + 0.1, 0.6), (-0.8, H + 1.6, 0.6), 0.025, rustd, 6, "Aerial mast")
            hbar((-0.77, H + 1.25, 0.2), (-0.77, H + 1.25, 1.0), 0.016, rustd, 5, "Spreader")
        # -- mast, derrick and rigging --
        foot = V(1.9, 0.82, 0)
        head = V(1.75, 6.4, 0)
        bk.lathe("Mast", ("steel", (0.55, 0.45, 0.32)), foot, head, [(0, 0.16), (0.5, 0.13), (1, 0.08)], 10)
        boom_end = V(5.0, 3.3, -1.5)
        sweep("Derrick boom", ("steel", (0.50, 0.40, 0.28)), [(2.02, 1.7, -0.05), tuple(boom_end)], 0.085, 8)
        hbar((1.78, 5.4, -0.9), (1.78, 5.4, 0.9), 0.035, rustd, 6, "Crosstree")
        for p, q in ((head, V(6.9, 2.1, 0)), (head, V(-3.3, 3.1, 0)), (head, sec(0.6, 6, 1, -0.05)), (head, sec(0.6, 6, -1, -0.05)), (head, boom_end)):
            hbar(tuple(p), tuple(q), 0.013, iron, 4, "Rigging")
        hbar((-3.3, 3.1, 0), (-7.0, 1.7, 0), 0.01, iron, 3, "Rigging")
        rope([tuple(boom_end), (5.05, 2.2, -1.75), (5.1, 1.2, -2.0)], 0.02, rope_dark, 4)
        torus("Block", rustd, (5.1, 1.05, -2.0), X, 0.11, 0.05, 10, 5)
        block("Trawl winch bed", rustd, (0.6, 0.98, 0), (0.7, 0.32, 1.7), 0.03)
        roundbar((0.6, 1.33, -0.75), (0.6, 1.33, 0.75), 0.2, rustd, n=12, label="Drum")
        roundbar((0.6, 1.33, -0.45), (0.6, 1.33, 0.45), 0.25, rope_dark, n=12, label="Warp")
        for z in (-0.78, -0.48, 0.48, 0.78):
            torus("Flange", iron, (0.6, 1.33, z), Z, 0.3, 0.035, 14, 4)
        block("Hatch", darkw, (3.4, 0.99 + 0.08, 0.1), (1.3, 0.3, 1.2), 0.03)
        for s_ in (-5.9,):
            for side in (-1, 1):
                p = sec(s_, 5, side, -0.2)
                sweep("Gallows", rustd, [(p.x, p.y, p.z), (p.x, p.y + 1.7, p.z * 0.95), (p.x + 0.45, p.y + 2.0, p.z * 0.9), (p.x + 0.9, p.y + 1.7, p.z * 0.95), (p.x + 0.9, p.y, p.z)], 0.085, 6)
        bollard(5.6, dk(5.6), 0)
        # anchor at the bow
        hbar(sec(6.0, 5.6, -1, 0.12), sec(6.0, 4.0, -1, 0.16), 0.05, rustd, 8, "Anchor shank")
        c0 = sec(6.0, 4.0, -1, 0.16)
        sweep("Anchor arms", rustd, [c0 + V(-0.45, 0.28, -0.02), c0 + V(-0.3, 0.02, -0.03), c0 + V(0, -0.08, -0.04), c0 + V(0.3, 0.02, -0.03), c0 + V(0.45, 0.28, -0.02)], [0.02, 0.06, 0.07, 0.06, 0.02], 7)
        for x, t in ((-4.8, 4.6), (-1.0, 5.3), (1.7, 4.7)):
            tyre(tuple(sec(x, t, -1, 0.14)), (0, 0, 1))
        # -- nets spilling over the rail --
        for s0, s1, depth, nu in ((-2.6, 0.2, 5.2, 12), (1.0, 2.6, 3.6, 8)):
            def at(u, v):
                s_ = s0 + (s1 - s0) * u + 0.25 * sin(v * 5 + u * 3) * v
                t = 6.2 - depth * v * (0.75 + 0.25 * sin(u * 5.5 + 1) ** 2)
                return sec(s_, min(6, t), -1, 0.12 + 0.06 * sin(u * 13 + v * 7) * v + max(0, t - 6) * 0.3)

            for i in range(nu + 1):
                sweep("Net line", netc, [at(i / nu, j / 8) for j in range(9)], 0.011, 3, (False, False))
            for j in range(1, 10):
                sweep("Net line", netc, [at(i / 8, j / 9 + 0.02 * sin(i * 2 + j)) for i in range(9)], 0.011, 3, (False, False))
            rope([at(i / 8, 0) for i in range(9)], 0.05, netb, 5, "Bunched net")
            for i in range(5):
                lump(tuple(at((i + 0.5) / 5, 0.93)), 0.13, orange if i % 2 else blacke, (1, 1, 1), 7, 4, 0.05, "Trawl float")
    with frame(66, 12.5, -301):
        # the rocks that hold her
        for x, z, r, y in ((-60.0, 300.0, 1.6, -13.0), (-59.2, 302.4, 1.2, -12.9), (-63.0, 304.0, 1.5, -13.1), (-67.5, 303.9, 1.3, -13.2), (-70.5, 299.0, 1.4, -13.2),
                           (-72.4, 301.4, 0.9, -12.8), (-61.4, 298.0, 0.9, -12.9), (-65.0, 297.8, 0.7, -12.95), (-57.8, 299.8, 0.8, -12.7)):
            lump((x, y, z), r, ("shale", (0.66, 0.70, 0.68)), (1.15, 0.85, 1.0), 11, 7, 0.24, "Reef rock", 0.75)
        with frame(-66, -11.6, 301, 0.22):
            solid((-0.3, 0.0, 0.2), (13.6, 1.9, 4.2))
            solid((-3.6, 1.8, 0.9), (2.9, 2.4, 2.8))
            solid((6.0, 0.2, 0.0), (1.8, 2.0, 1.8))


# ---------------------------------------------------------------- run
paint_atlas()
cliff_stairs()
jetty()
grounds()
boat_shed()
cave_fittings()
wreck()

bk.save("Cove.blend", 60.0, (-45, -280, -6))
