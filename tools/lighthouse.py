"""Blender source builder for Morrow Head light station: tower, keeper's cottage, engine
house and oil store. Run from the project root:  bl.py - tools/lighthouse.py

Game axes: Y up, +Z towards the open sea (south), -Z towards the gate (north).
Angles round the tower are measured from +Z towards +X, so a point is
(r sin t, y, r cos t): t = 0 is the sea side, t = pi the door.

TOWER, for the later climbable pass (metres above the ground at the tower centre)
  Outer radius        R(y) = 3.3 + 2.1 * ((24.6 - y) / 23.6) ** 1.7   (5.4 at y=1, 3.3 under the gallery)
  Inner wall radius   Ri(y) = 4.30 - 1.60 * y / 26                    (wall 1.05 at the door, 0.6 at the top)
  Spiral stair        0.95 wide against the inner wall, centre line radius rc(y) = Ri(y) - 0.475
                      (3.82 at the bottom, 2.25 at the top), rise 0.20, going 0.27 on the centre line.
                      Rises CLOCKWISE seen from above (t decreases), from t = pi - 0.45 at y = 0.45.
                      Angle climbed by height y: phi(y) = 22.36 * ln(3.82 / rc(y)) rad (11.8 rad to the deck).
  Windows             STAIR_WINDOWS below: stair level y_s, sill y_s + 0.95, 0.56 x 1.00 opening,
                      at t = pi - 0.45 - phi(y_s) (snapped to a facet).
                      Sill height / angle (rad):
                      3.15/1.96, 6.35/0.73, 9.55/5.67, 12.75/4.32,
                      15.95/2.86, 19.15/1.29, 22.15/6.0.
  Door                Porch on -Z, clear opening 1.20 wide x 2.15 high, threshold y = 0.45.
  Gallery deck floor  y = 26.0.  Lantern floor y = 27.6.  Lens axis centre y = 29.4.
"""

import sys
from math import atan, atan2, ceil, cos, floor, log, pi, sin, sqrt
from pathlib import Path
from random import Random

from mathutils import Matrix, Vector

sys.path.insert(0, str(Path.cwd() / "tools"))
import blendkit as k
from blendkit import beam, block, frame, lathe, object_at, part, roundbar, rounded, section, smooth, solid, spline, sweep, save

r = Random(1871)
u = r.uniform
tau = pi * 2


def q(v, s=0.05):
    return round(round(v / s) * s, 3)


def mix(a, b, w):
    return tuple(x * (1 - w) + y * w for x, y in zip(a, b))


def tinted(key, t, step=0.03):
    """Quantise brightness and colour balance apart, so rounding never shifts the hue."""
    lum = max(1e-4, sum(t) / 3)
    bright = q(lum, step * min(1.0, max(0.25, lum)))
    return (key, tuple(round(bright * q(v / lum, 0.012), 3) for v in t))


def jit(base, k):
    """One brightness for all three channels."""
    return tuple(v * k for v in base)


def noise(x, y, seed=0):
    """Smooth value noise in -1..1."""
    ix, iy = floor(x), floor(y)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    h = lambda i, j: Random((i * 7349 + j * 1009 + seed * 31) & 0xFFFFFF).uniform(-1, 1)
    a = h(ix, iy) * (1 - fx) + h(ix + 1, iy) * fx
    b = h(ix, iy + 1) * (1 - fx) + h(ix + 1, iy + 1) * fx
    return a * (1 - fy) + b * fy


def stain(base, col, w):
    """Darken and colour a finish by weight w."""
    return mix(base, tuple(b * c for b, c in zip(base, col)), max(0.0, min(1.0, w)))


MOSSY = (0.56, 0.66, 0.43)


# Palette.
WW = (1.76, 1.7, 1.47)           # old whitewash, over the grimed enamel grain
STONE = (0.99, 0.93, 0.92)
BUFF = (1.16, 1.09, 1.08)        # dressed stone where the wash has gone
whitewash = ("enamel", WW)
dressed = ("ivory", STONE)
dressed2 = ("ivory", BUFF)
ironwork = ("steel", (0.25, 0.27, 0.3))
ironred = ("steel", (0.75, 0.42, 0.3))
rusty = ("steel", (0.85, 0.6, 0.45))
brass = ("steel", (1.5, 1.12, 0.55))
paintw = ("enamel", (1.0, 0.96, 0.84))
black = ("enamel", (0.06, 0.07, 0.07))
dark = ("enamel", (0.02, 0.022, 0.024))
pane = ("pane", (1.0, 1.0, 1.0))
glow = ("glow", (1.0, 0.68, 0.30))


# ---------------------------------------------------------------- mesh helpers

def newell(pts):
    n = Vector((0, 0, 0))
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        n.x += (a[1] - b[1]) * (a[2] + b[2])
        n.y += (a[2] - b[2]) * (a[0] + b[0])
        n.z += (a[0] - b[0]) * (a[1] + b[1])
    return n


def mesh(label, specs, verts, faces, fmat=None, uvs=None, sm=None, lm=0.0, cast=True, at=(0, 0, 0), rot=None):
    """Arbitrary mesh in game axes, wound anticlockwise seen from outside."""
    import bpy

    if isinstance(specs, tuple) and isinstance(specs[0], str):
        specs = [specs]
    me = bpy.data.meshes.new(label)
    me.from_pydata([(x, -z, y) for x, y, z in verts], [], faces)
    for s in specs:
        me.materials.append(k.finish(s))
    me.update()
    layer = me.uv_layers.new(name="Grain")
    du, dv = r.random(), r.random()
    for i, poly in enumerate(me.polygons):
        m = fmat[i] if fmat else 0
        poly.material_index = m
        rep = k.repeats.get(specs[m][0], 1)
        f = faces[i]
        if uvs:
            coords = uvs[i]
        else:
            n = newell([verts[j] for j in f])
            a, b, c = abs(n.x), abs(n.y), abs(n.z)
            ax, ay = (0, 2) if b > max(a, c) else ((2, 1) if a > c else (0, 1))
            coords = [(du + verts[j][ax] / rep, dv + verts[j][ay] / rep) for j in f]
        for li, uvc in zip(poly.loop_indices, coords):
            layer.data[li].uv = uvc
    ob = object_at(label, at, me, rot)
    ob["density"] = lm
    if not cast:
        ob["cast"] = False
    if sm is not None:
        smooth(ob, sm)
    return ob


def box(spec, x, y, z, w, h, d, bevel=0.0, name="Part", lm=0.0, hit=False, rot=None, cast=True):
    ob = block(name, spec, (x, y, z), (w, h, d), bevel, lm, hit, rot)
    if not cast:
        ob["cast"] = False
    return ob


def prism(spec, pts, z0, z1, name="Prism", bevel=0.0, sm=None):
    """Extrude a polygon in XY from z0 to z1."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    if area < 0:
        pts = pts[::-1]
    z0, z1 = min(z0, z1), max(z0, z1)
    n = len(pts)
    verts = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    ob = mesh(name, spec, verts, faces, sm=sm)
    if bevel:
        m = ob.modifiers.new("Worn edges", "BEVEL")
        m.width, m.segments, m.limit_method, m.angle_limit = bevel, 1, "ANGLE", 0.65
    return ob


def revolve(profile, n=32, spec=ironwork, name="Turned", fn=None, sm=0.7, t0=0.0, t1=tau, cast=True, at=(0, 0, 0), rot=None):
    """Surface about +Y. profile is (radius, y) pairs traced up the outside and in over the top.
    fn(i, j) may give each face its own finish."""
    full = abs(t1 - t0 - tau) < 1e-6
    cols = n if full else n + 1
    verts = []
    for rad, y in profile:
        for i in range(cols):
            t = t0 + (t1 - t0) * i / n
            verts.append((rad * sin(t), y, rad * cos(t)))
    specs, fmat, faces, uvs = [], [], [], []
    length = 0.0
    index = {}
    for j in range(len(profile) - 1):
        (ra, ya), (rb, yb) = profile[j], profile[j + 1]
        step = sqrt((rb - ra) ** 2 + (yb - ya) ** 2)
        rm = max(ra, rb)
        for i in range(n):
            a, b = i, (i + 1) % cols
            faces.append((j * cols + a, j * cols + b, (j + 1) * cols + b, (j + 1) * cols + a))
            s = fn(i, j) if fn else spec
            if s not in index:
                index[s] = len(specs)
                specs.append(s)
            fmat.append(index[s])
            rep = k.repeats.get(s[0], 1)
            u0, u1 = (t1 - t0) * i / n * rm / rep, (t1 - t0) * (i + 1) / n * rm / rep
            uvs.append([(u0, length / rep), (u1, length / rep), (u1, (length + step) / rep), (u0, (length + step) / rep)])
        length += step
    return mesh(name, specs, verts, faces, fmat, uvs, sm=sm, cast=cast, at=at, rot=rot)


def circle(radius, y, n=64, t0=0.0, t1=tau):
    return [(radius * sin(t0 + (t1 - t0) * i / n), y, radius * cos(t0 + (t1 - t0) * i / n)) for i in range(n + 1)]


def bolt(p, r_=0.018, axis=(0, 0, 1), spec=ironwork):
    """A rivet head: a squat four-sided pyramid."""
    a = Vector(p)
    n = Vector(axis).normalized()
    e = n.orthogonal().normalized()
    f = n.cross(e)
    pts = [a + e * r_, a + f * r_, a - e * r_, a - f * r_, a + n * r_ * 0.7]
    mesh("Rivet", spec, pts, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], cast=False)


# ---------------------------------------------------------------- tower

N = 56
H_SHAFT = 24.3


def R(y):
    return 3.3 + 2.1 * (max(0.0, 24.6 - y) / 23.6) ** 1.7


def Ri(y):
    return 4.30 - 1.60 * y / 26


def phi(y):
    return 22.36 * log(3.82 / (Ri(y) - 0.475))


def snap(t):
    return (floor((t % tau) / (tau / N)) + 0.5) * tau / N


STAIR_WINDOWS = [2.2, 5.4, 8.6, 11.8, 15.0, 18.2, 21.2]
WINDOWS = [(snap(pi - 0.45 - phi(y)), y + 0.95, y + 1.95) for y in STAIR_WINDOWS]
WIN_W = 0.56

# Shell rows: each course starts in a shallow joint.
ROWS = []
COURSE = 0.58
NC = int((H_SHAFT - 1.0) / COURSE)
CH = (H_SHAFT - 1.0) / NC
for c in range(NC):
    y0 = 1.0 + c * CH
    ROWS += [(y0, R(y0) - 0.014), (y0 + 0.045, R(y0 + 0.045))]
ROWS.append((H_SHAFT, R(H_SHAFT) - 0.01))


def rad_at(y):
    for (ya, ra), (yb, rb) in zip(ROWS, ROWS[1:]):
        if y <= yb:
            return ra + (rb - ra) * max(0, min(1, (y - ya) / (yb - ya)))
    return ROWS[-1][1]


def S(t, y, off=0.0, radius=None):
    """A point on the faceted shell, optionally lifted off it."""
    rad = (rad_at(y) if radius is None else radius)
    s = (t % tau) / (tau / N)
    i = int(floor(s))
    f = s - i
    a, b = i * tau / N, (i + 1) * tau / N
    x = (sin(a) * (1 - f) + sin(b) * f) * rad
    z = (cos(a) * (1 - f) + cos(b) * f) * rad
    if off:
        x += sin(t) * off
        z += cos(t) * off
    return (x, y, z)


def angdiff(a, b):
    return (a - b + pi) % tau - pi


# Weather: runs of rust and algae, as (angle, width in metres, top, length, colour, strength).
RUST = (0.84, 0.6, 0.42)
ALGAE = (0.56, 0.66, 0.43)
GRIME = (0.6, 0.6, 0.55)
STREAKS = []
for i in range(30):
    STREAKS.append((u(0, tau), u(0.4, 1.1), H_SHAFT, u(3.0, 11.0), RUST if i % 3 == 0 else GRIME, u(0.4, 0.85)))
for t, y0, y1 in WINDOWS:
    STREAKS.append((t, 0.7, y0, u(1.6, 3.2), RUST, 0.55))
for i in range(14):
    STREAKS.append((u(0, tau), u(0.5, 1.6), u(2.0, 6.5), u(2.0, 6.0), ALGAE, u(0.25, 0.5)))
BLOTCH = [(u(0, tau), u(1, 24), u(0.8, 3.2), u(-0.2, 0.1)) for _ in range(90)]


def algae(t, y):
    """0..1: how green the foot of the tower is; taller and thicker on the porch (north) side."""
    north = max(0.0, -cos(t))
    top = 2.0 + 1.6 * north + 0.45 * sin(3 * t + 1) + 0.3 * sin(7 * t + 2)
    w = (top - y) / top + 0.2 * noise(t * 17, y * 3.1, 4) + 0.1 * noise(t * 41, y * 7.0, 9)
    return max(0.0, min(1.0, w)) ** 1.15 * (0.75 + 0.25 * north)


def shell_tint(t, y):
    course = int((y - 1.0) / CH)
    seg = floor((t + (course % 2) * pi / 20) / (tau / 20))
    h = Random(course * 131 + (seg % 20) * 17 + 5)
    base = jit(WW, 1 + h.uniform(-0.05, 0.04))
    # One broad red band, flaking back to the old wash.
    if 12.6 < y < 16.3:
        worn = 0.1 + 0.1 * h.random() + 0.08 * noise(t * 9, y * 1.7, 2)
        if y < 13.15 or y > 15.75:
            worn += 0.1
        base = mix(jit((1.04, 0.34, 0.25), 1 + h.uniform(-0.05, 0.05)), WW, worn)
    for bt, by, br, bv in BLOTCH:
        d = sqrt((angdiff(t, bt) * R(y)) ** 2 + (y - by) ** 2)
        if d < br:
            base = jit(base, 1 + bv * 0.6 * (1 - d / br))
    for st, w, top, length, col, s in STREAKS:
        d = abs(angdiff(t, st)) * R(y)
        if d < w and top - length < y < top:
            weight = s * (1 - d / w) * (1 - (top - y) / length)
            base = stain(base, col, weight * 0.7)
    for wt, y0, _ in WINDOWS:
        d = abs(angdiff(t, wt)) * R(y)
        if d < 0.45 and y0 - 1.7 < y < y0:
            base = stain(base, (0.66, 0.7, 0.56), 0.6 * (1 - d / 0.45) * (1 - (y0 - y) / 1.7))
    # Damp and dirt at the foot, green over the grime.
    base = jit(base, 1 - 0.2 * max(0.0, 1 - y / 4.5))
    base = stain(base, MOSSY, algae(t, y) * 0.9)
    return tinted("enamel", base, 0.035)


def holes():
    out = []
    for t, y0, y1 in WINDOWS:
        half = WIN_W / 2 / R((y0 + y1) / 2)
        out.append((t - half, t + half, y0, y1))
    return out


def shell():
    specs, index, verts, faces, fmat, uvs = [], {}, [], [], [], []
    cut = holes()
    vmap = {}

    def vert(t, y):
        key = (round((t % tau) * 1e5), round(y * 1e5))
        if key not in vmap:
            vmap[key] = len(verts)
            verts.append(S(t, y))
        return vmap[key]

    for j, ((ya, _), (yb, _)) in enumerate(zip(ROWS, ROWS[1:])):
        for i in range(N):
            ta, tb = i * tau / N, (i + 1) * tau / N
            tm, ym = (ta + tb) / 2, (ya + yb) / 2
            spec = shell_tint(tm, ym)
            rects = [(ta, tb, ya, yb)]
            for h0, h1, v0, v1 in cut:
                new = []
                for a, b, c, d in rects:
                    shift = round((h0 - a) / tau) * tau
                    p0, p1 = h0 - shift, h1 - shift
                    if p1 <= a or p0 >= b or v1 <= c or v0 >= d:
                        new.append((a, b, c, d))
                        continue
                    if a < p0:
                        new.append((a, p0, c, d))
                    if p1 < b:
                        new.append((p1, b, c, d))
                    a2, b2 = max(a, p0), min(b, p1)
                    if c < v0:
                        new.append((a2, b2, c, v0))
                    if v1 < d:
                        new.append((a2, b2, v1, d))
                rects = new
            if spec not in index:
                index[spec] = len(specs)
                specs.append(spec)
            for a, b, c, d in rects:
                if b - a < 1e-5 or d - c < 1e-5:
                    continue
                # Finer faces low down, so the green fades instead of stepping.
                nt, ny = (2, 2 if d - c > 0.2 else 1) if c < 4.2 else (1, 1)
                for ix in range(nt):
                    for iy in range(ny):
                        p0, p1 = a + (b - a) * ix / nt, a + (b - a) * (ix + 1) / nt
                        h0, h1 = c + (d - c) * iy / ny, c + (d - c) * (iy + 1) / ny
                        fine = shell_tint((p0 + p1) / 2, (h0 + h1) / 2) if nt > 1 else spec
                        if fine not in index:
                            index[fine] = len(specs)
                            specs.append(fine)
                        faces.append((vert(p0, h0), vert(p1, h0), vert(p1, h1), vert(p0, h1)))
                        fmat.append(index[fine])
                        uvs.append([(p0 * 4.4, h0), (p1 * 4.4, h0), (p1 * 4.4, h1), (p0 * 4.4, h1)])
    mesh("Shaft", specs, verts, faces, fmat, uvs, sm=0.5)


def joints_and_runs():
    """Perpends between the blocks, then thin runs below the ironwork and sills."""
    cut = holes()
    for c in range(NC):
        ya = 1.0 + c * CH + 0.045
        yb = 1.0 + (c + 1) * CH
        for s in range(20):
            t = s * tau / 20 - (c % 2) * pi / 20
            if any(abs(angdiff(t, (a + b) / 2)) < (b - a) / 2 + 0.03 and yb > v0 - 0.15 and ya < v1 + 0.2 for a, b, v0, v1 in cut):
                continue
            if c < 6 and abs(angdiff(t, pi)) < 0.29:
                continue
            tint = shell_tint(t, (ya + yb) / 2)[1]
            spec = tinted("enamel", tuple(v * 0.86 for v in tint), 0.09)
            half = 0.007 / R(ya)
            pts = [S(t - half, ya, 0.004), S(t + half, ya, 0.004), S(t + half, yb, 0.004), S(t - half, yb, 0.004)]
            mesh("Perpend", spec, pts, [(0, 1, 2, 3)], cast=False)

    def run(t, top, length, width, col, strength):
        ys = [top]
        while ys[-1] > max(1.0, top - length) + 1e-4:
            y = ys[-1]
            below = [yy for yy, _ in ROWS if yy < y - 1e-4]
            ys.append(max(y - 0.5, top - length, below[-1] if below else 1.0))
        drift = u(-0.003, 0.003)
        for wide, part_, lift in ((3.0, 0.45, 0.005), (1.1, 1.0, 0.008)):
            for n_, (a, b) in enumerate(zip(ys, ys[1:])):
                fa, fb = (top - a) / length, (top - b) / length
                wa, wb = wide * width * (1 - fa * 0.8) / R(a), wide * width * (1 - fb * 0.8) / R(b)
                base = shell_tint(t, (a + b) / 2)[1]
                spec = tinted("enamel", stain(base, col, strength * part_ * (1 - fa * 0.9)), 0.035)
                ta, tb = t + drift * n_, t + drift * (n_ + 1)
                pts = [S(tb - wb / 2, b, lift), S(tb + wb / 2, b, lift), S(ta + wa / 2, a, lift), S(ta - wa / 2, a, lift)]
                mesh("Rust run", spec, pts, [(0, 1, 2, 3)], cast=False)

    for t, y0, y1 in WINDOWS:
        for dx in (-0.22, 0.2):
            run(t + dx / R(y0), y0 - 0.09, u(0.9, 1.9), u(0.04, 0.08), (0.86, 0.55, 0.32), 0.7)
        run(t + u(-0.08, 0.08) / R(y0), y0 - 0.11, u(1.0, 1.6), 0.17, (0.6, 0.67, 0.5), 0.45)
    for i in range(34):
        run(i * tau / 34 + u(-0.05, 0.05), H_SHAFT - 0.02, u(0.8, 5.0), u(0.035, 0.09), (0.84, 0.54, 0.34), u(0.35, 0.8))


def window(t, y0, y1):
    ym = (y0 + y1) / 2
    half = WIN_W / 2 / R(ym)
    a, b = t - half, t + half
    step = tau / N

    def breaks(lo, hi, grid):
        return [lo] + [g for g in grid if lo + 1e-4 < g < hi - 1e-4] + [hi]

    ts = breaks(a, b, [i * step for i in range(floor(a / step), floor(b / step) + 2)])
    ys = breaks(y0, y1, [yy for yy, _ in ROWS])
    loop = [S(x, y0) for x in ts[:-1]] + [S(b, y) for y in ys[:-1]] + [S(x, y1) for x in ts[::-1][:-1]] + [S(a, y) for y in ys[::-1][:-1]]
    zin = R(ym) * cos(pi / N) - 0.36
    hw = WIN_W / 2
    with frame(0, 0, 0, t):
        local = []
        for x, y, z in loop:
            lx, lz = x * cos(t) - z * sin(t), x * sin(t) + z * cos(t)
            local.append((lx, y, lz))
        n = len(local)
        verts = local + [(max(-hw, min(hw, p[0])), p[1], zin) for p in local]
        faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
        mesh("Reveal", ("enamel", jit(WW, 0.82)), verts, faces)
        mesh("Dark within", dark, [(-hw, y0, zin - 0.02), (hw, y0, zin - 0.02), (hw, y1, zin - 0.02), (-hw, y1, zin - 0.02)], [(0, 1, 2, 3)])
        wood = ("barnwood", (1.25, 1.22, 1.18))
        for s in (-1, 1):
            box(wood, s * (hw - 0.025), ym, zin + 0.025, 0.05, y1 - y0, 0.06, 0, "Window frame")
        for y in (y0 + 0.028, y1 - 0.025):
            box(wood, 0, y, zin + 0.025, WIN_W - 0.1, 0.05, 0.06, 0, "Window frame")
        box(wood, 0, ym, zin + 0.02, 0.024, y1 - y0 - 0.1, 0.028, 0, "Glazing bar")
        for y in (y0 + 0.34, y0 + 0.66):
            box(wood, 0, y, zin + 0.02, WIN_W - 0.1, 0.022, 0.028, 0, "Glazing bar")
        mesh("Window glass", pane, [(-hw + 0.05, y0 + 0.05, zin + 0.012), (hw - 0.05, y0 + 0.05, zin + 0.012),
                                    (hw - 0.05, y1 - 0.05, zin + 0.012), (-hw + 0.05, y1 - 0.05, zin + 0.012)],
             [(0, 1, 2, 3)], uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]], cast=False)
        # Stone sill, jamb stones and a segmental head standing proud of the wash.
        zf = rad_at(ym)
        zs = rad_at(y0 - 0.05)
        prism_sill = [(zs - 0.24, y0 - 0.1), (zs + 0.11, y0 - 0.1), (zs + 0.11, y0 - 0.045), (zs - 0.02, y0 + 0.012), (zs - 0.24, y0 + 0.012)]
        with frame(0, 0, 0, -pi / 2):
            # Local x of this frame runs outward from the wall.
            prism(dressed, prism_sill, -0.4, 0.4, "Sill", 0.008)
        for s in (-1, 1):
            for j, (yy, h_, w_) in enumerate([(y0 + 0.17, 0.32, 0.18), (y0 + 0.5, 0.32, 0.12), (y0 + 0.83, 0.32, 0.18)]):
                box(dressed2, s * (hw + w_ / 2), yy, rad_at(yy) - 0.035, w_, h_ - 0.012, 0.11, 0, "Jamb stone")
        zh = rad_at(y1 + 0.1)
        for j in range(5):
            x0, x1 = -0.41 + j * 0.164, -0.41 + (j + 1) * 0.164 - 0.008
            arch = lambda x: 0.08 * (1 - (x / 0.41) ** 2)
            prism(dressed2 if j != 2 else dressed, [(x0, y1 + arch(x0) * 0.6), (x1, y1 + arch(x1) * 0.6), (x1 * 1.08, y1 + 0.17 + arch(x1)), (x0 * 1.08, y1 + 0.17 + arch(x0))],
                  zh - 0.1, zh + (0.035 if j != 2 else 0.05), "Voussoir")


def plinth():
    def stone(i, j):
        h = Random((i // 3 + (j % 2) * 7) * 31 + j)
        t = (i + 0.5) / N * tau
        y = (-0.2, 0.2, 0.35, 0.36, 0.5, 0.68, 0.72, 0.76, 0.79, 0.81, 0.86, 0.92, 0.97, 1.0)[j]
        base = jit(STONE, h.uniform(0.93, 1.07) * (0.82 + 0.15 * min(1.0, max(0.0, y))))
        return tinted("ivory", stain(base, MOSSY, algae(t, y * 0.6) * 0.85), 0.035)

    revolve([(5.79, -0.35), (5.79, 0.05), (5.78, 0.34), (5.75, 0.355), (5.78, 0.37), (5.78, 0.66), (5.74, 0.7),
             (5.72, 0.74), (5.66, 0.78), (5.56, 0.79), (5.53, 0.83), (5.57, 0.9), (5.56, 0.95), (5.49, 0.99),
             (R(1.0) - 0.03, 1.0)], N, name="Plinth", fn=stone, sm=0.9)
    for i in range(21):
        t = i * tau / 21 + 0.07
        if abs(angdiff(t, pi)) < 0.3:
            continue
        with frame(0, 0, 0, t):
            box(("ivory", (0.55, 0.55, 0.52)), 0, 0.2, 5.778, 0.014, 0.3, 0.024, 0, "Plinth joint", cast=False)
            box(("ivory", (0.55, 0.55, 0.52)), 0.55, 0.52, 5.77, 0.014, 0.28, 0.024, 0, "Plinth joint", cast=False)


def digit(ch, x, y, z):
    shapes = {
        "1": [[(-0.03, 0.06), (0.012, 0.09), (0.012, -0.09)], [(-0.035, -0.09), (0.055, -0.09)]],
        "8": [[(0.0, 0.005), (-0.042, 0.028), (-0.042, 0.068), (-0.018, 0.09), (0.018, 0.09), (0.042, 0.068), (0.042, 0.028), (0.0, 0.005),
               (-0.05, -0.025), (-0.05, -0.064), (-0.022, -0.09), (0.022, -0.09), (0.05, -0.064), (0.05, -0.025), (0.0, 0.005)]],
        "7": [[(-0.048, 0.062), (-0.048, 0.09), (0.052, 0.09), (-0.012, -0.09)]],
    }
    for line in shapes[ch]:
        sweep("Carved numeral", ("ivory", (0.28, 0.27, 0.25)), [(x + px, y + py, z) for px, py in line], 0.011, 6, squash=0.45, up=(0, 0, 1))


def porch():
    front = 6.9
    with frame(0, 0, 0, pi):
        def stones(x, w, y0, n, h, z0, z1, name):
            for j in range(n):
                t = jit(BUFF, u(0.9, 1.08))
                if j < 2:
                    t = stain(t, MOSSY, 0.5 - j * 0.22)
                box(tinted("ivory", t), x, y0 + j * h + h / 2, (z0 + z1) / 2, w, h - 0.014, z1 - z0, 0.018, name)

        for s in (-1, 1):
            # Quoined jambs in alternate long and short blocks.
            for j in range(7):
                h = 0.4
                y0 = 0.0 + j * h
                long = j % 2 == 0
                t = jit(BUFF, u(0.92, 1.07))
                if j < 2:
                    t = stain(t, MOSSY, 0.5 - j * 0.22)
                w_out = 1.34
                box(tinted("ivory", t), s * (0.6 + (w_out - 0.6) / 2), y0 + h / 2, front - 0.2, w_out - 0.6, h - 0.012, 0.4, 0.016, "Porch quoin")
                box(dressed2, s * (1.27 if long else 1.27), y0 + h / 2, front - 0.4 - 0.7, 0.13 if long else 0.11, h - 0.014, 1.4, 0.012, "Porch cheek")
            box(("ivory", (0.55, 0.55, 0.52)), s * 0.97, 1.4, front - 0.24, 0.72, 2.8, 0.38, 0, "Porch core")
            # Rebated door stop.
            box(dressed, s * 0.64, 1.53, front - 0.2, 0.085, 2.16, 0.42, 0.014, "Door reveal")
        # Lintel, hood and gable with its coping.
        box(dressed, 0, 2.77, front - 0.2, 1.5, 0.3, 0.44, 0.02, "Lintel")
        box(dressed2, 0, 2.77, front + 0.035, 0.19, 0.33, 0.04, 0.012, "Keystone")
        box(dressed, 0, 3.0, front - 0.62, 2.86, 0.14, 1.5, 0.025, "Porch cornice")
        box(dressed, 0, 3.09, front - 0.62, 2.74, 0.05, 1.42, 0.012, "Porch cornice")
        prism(("enamel", WW), [(-1.3, 3.1), (1.3, 3.1), (0, 4.0)], front - 1.6, front - 0.02, "Porch gable")
        for s in (-1, 1):
            a = atan(0.9 / 1.3)
            for j in range(4):
                f = (j + 0.5) / 4
                box(("ivory", STONE) if j % 2 else dressed, s * (1.42 - f * 1.44), 3.13 + f * 0.99 + 0.02, front - 0.66, 0.445, 0.11, 1.55, 0.02, "Coping",
                    rot=Matrix.Rotation(-s * a, 3, "Z"))
            box(dressed, s * 1.38, 3.17, front - 0.02, 0.24, 0.2, 0.22, 0.025, "Kneeler")
        lathe("Apex finial", dressed, (0, 4.08, front - 0.1), (0, 4.45, front - 0.1), [(0, 0.1), (0.2, 0.06), (0.45, 0.05), (0.62, 0.1), (0.8, 0.09), (1, 0.01)], 10)
        # Date stone.
        box(dressed, 0, 3.42, front - 0.02, 0.74, 0.36, 0.05, 0.016, "Date stone")
        for s in (-1, 1):
            box(dressed2, 0, 3.42 + s * 0.2, front, 0.82, 0.05, 0.06, 0.01, "Date moulding")
        for i, ch in enumerate("1871"):
            digit(ch, -0.21 + i * 0.14, 3.42, front + 0.008)
        # Heavy plank door, shut.
        zd = front - 0.34
        box(dark, 0, 1.53, zd - 0.08, 1.24, 2.2, 0.04, 0, "Door dark")
        for i in range(6):
            t = jit((0.66, 0.72, 0.62), u(0.85, 1.1))
            box(tinted("barnwood", t), -0.5 + i * 0.2, 1.53, zd, 0.193, 2.15, 0.07, 0.008, "Door plank")
        for y in (0.86, 1.7, 2.3):
            sweep("Strap hinge", ironwork, [(-0.595, y, zd + 0.042), (0.2, y, zd + 0.042), (0.36, y, zd + 0.042)], [0.04, 0.026, 0.008], 6, squash=0.22, up=(0, 0, 1))
            roundbar((-0.595, y - 0.08, zd + 0.045), (-0.595, y + 0.08, zd + 0.045), 0.022, ironwork, n=8)
            for i in range(6):
                bolt((-0.51 + i * 0.165, y, zd + 0.05), 0.014)
        for y in (0.56, 1.28, 2.05, 2.52):
            for i in range(6):
                bolt((-0.5 + i * 0.2, y, zd + 0.035), 0.016, spec=rusty)
        box(ironwork, 0.4, 1.38, zd + 0.042, 0.11, 0.2, 0.014, 0.004, "Lock plate")
        k_ = [(0.4 + 0.062 * sin(tau * i / 16), 1.34 - 0.062 * cos(tau * i / 16), zd + 0.075) for i in range(17)]
        sweep("Ring handle", ironwork, k_, 0.011, 6, caps=(False, False), up=(0, 0, 1))
        roundbar((0.4, 1.405, zd + 0.045), (0.4, 1.405, zd + 0.085), 0.02, ironwork, n=8)
        box(dark, 0.4, 1.26, zd + 0.052, 0.012, 0.035, 0.004, 0, "Keyhole")
        # Landing and three worn steps.
        for j, (top, z0, z1, w) in enumerate([(0.45, front - 0.55, front + 0.36, 2.5), (0.30, front + 0.34, front + 0.68, 2.55), (0.15, front + 0.66, front + 1.0, 2.6)]):
            for i in range(3):
                t = jit(STONE, u(0.88, 1.06))
                box(tinted("ivory", t), (i - 1) * w / 3, top - 0.075, (z0 + z1) / 2, w / 3 - 0.012, 0.15, z1 - z0, 0.022, "Step")
            box(dressed, 0, top - 0.3, (z0 + z1) / 2 - 0.04, w - 0.08, 0.32, z1 - z0 - 0.04, 0, "Step core")
        solid((0, 0.225, front - 0.1), (2.6, 0.45, 0.92))
        run, rise = 1.07, 0.50
        a = atan(rise / run)
        zc, yc = front + 0.36 + run / 2, 0.45 - rise / 2
        # Pitched ramp. In this frame the steps rise towards -Z, so the pitch is positive.
        solid((0, yc - 0.06 * cos(a), zc - 0.06 * sin(a)), (2.6, 0.12, sqrt(run * run + rise * rise)), a)
        for s in (-1, 1):
            solid((s * 0.97, 1.55, front - 0.5), (0.74, 3.1, 1.0))
        solid((0, 1.55, front - 0.55), (1.2, 3.1, 0.3))
        solid((0, 3.4, front - 0.6), (2.8, 0.7, 1.4))


def tower_solids():
    for i in range(20):
        t = i * tau / 20
        with frame(0, 0, 0, t):
            solid((0, 2.5, 5.08), (1.72, 5.0, 0.6))
            solid((0, 0.36, 5.5), (1.82, 0.78, 0.56))


def strap():
    """Copper lightning tape, clipped down the north-west face."""
    t = snap(4.05)
    ys = [1.0] + [y for y, _ in ROWS if 1.0 < y < H_SHAFT]
    pts = [S(t, y, 0.016) for y in ys[::2]] + [S(t, H_SHAFT, 0.016)]
    pts = [S(t, -0.2, 0.0, 5.84), S(t, 0.75, 0.0, 5.76), S(t, 0.98, 0.0, 5.53)] + pts
    copper = ("steel", (0.45, 0.72, 0.58))
    sweep("Lightning tape", copper, pts, 0.022, 4, squash=0.3, up=(sin(t), 0, cos(t)))
    for y in range(2, 25, 2):
        with frame(0, 0, 0, t):
            box(ironwork, 0, y, rad_at(y) + 0.02, 0.09, 0.035, 0.022, 0, "Tape clip")
    return t


def tower():
    section("Tower")
    plinth()
    shell()
    joints_and_runs()
    for w in WINDOWS:
        window(*w)
    porch()
    strap()
    tower_solids()


def gallery():
    section("Gallery")

    def stone(i, j):
        h = Random(i // 2 * 13 + j * 101)
        return tinted("ivory", jit(BUFF, h.uniform(0.82, 1.04)), 0.07)

    revolve([(R(H_SHAFT) - 0.03, 24.28), (3.44, 24.32), (3.47, 24.4), (3.41, 24.46), (3.36, 24.5), (3.36, 25.3), (3.45, 25.36),
             (3.5, 25.45), (3.62, 25.5), (3.64, 25.56)], 48, name="Cornice", fn=stone, sm=0.8)
    # Scrolled stone corbels carrying the deck.
    profile = [(3.3, 24.62), (3.5, 24.66), (3.6, 24.82), (3.62, 25.0), (3.75, 25.16), (4.0, 25.28), (4.18, 25.36), (4.2, 25.55), (3.3, 25.55)]
    for i in range(30):
        with frame(0, 0, 0, i * tau / 30):
            with frame(0, 0, 0, -pi / 2):
                t = jit(BUFF, u(0.85, 1.05))
                prism(tinted("ivory", t), profile, -0.13, 0.13, "Corbel")
    # Deck of big stone flags with a drip moulding.
    def deck(i, j):
        h = Random(i // 4 * 7 + (j > 3))
        return tinted("ivory", jit(STONE, h.uniform(0.82, 1.02)), 0.06)

    revolve([(3.3, 25.55), (4.22, 25.55), (4.28, 25.62), (4.36, 25.66), (4.38, 25.74), (4.34, 25.82), (4.38, 25.86), (4.38, 25.98), (4.35, 26.0), (2.3, 26.0)],
            48, name="Gallery deck", fn=deck, sm=0.6)
    for i in range(16):
        with frame(0, 0, 0, i * tau / 16 + 0.1):
            box(dark, 0, 26.001, 3.35, 0.012, 0.004, 1.95, 0, "Flag joint", cast=False)
    # Wrought iron railing.
    RR, NP = 4.2, 30
    for i in range(NP):
        t = (i + 0.5) * tau / NP
        with frame(0, 0, 0, t):
            lathe("Stanchion", ironwork, (0, 26.0, RR), (0, 27.16, RR), [(0, 0.06), (0.05, 0.05), (0.08, 0.024), (0.95, 0.018), (1, 0.026)], 6)
            roundbar((0, 27.16, RR), (0, 27.23, RR), 0.038, ironwork, r2=0.008, n=6)
            sweep("Back stay", ironwork, [(0, 25.84, 4.37), (0, 25.95, 4.47), (0, 26.55, RR + 0.02)], 0.013, 4, up=(1, 0, 0))
    for y, rad in [(26.16, 0.012), (26.66, 0.012), (27.11, 0.028)]:
        sweep("Rail", ironwork, circle(RR, y, 48), rad, 4 if y < 27 else 7, caps=(False, False))
    for i in range(NP):
        for j in range(1, 6):
            t = (i + 0.5 + j / 6) * tau / NP
            with frame(0, 0, 0, t):
                box(ironwork, 0, 26.63, RR - 0.002, 0.016, 0.94, 0.016, 0, "Baluster")


def lantern():
    section("Lantern")
    MR, GR = 2.36, 2.26
    white = lambda i, j: tinted("enamel", jit((0.98, 0.94, 0.82), Random(i // 4 * 3 + j).uniform(0.86, 1.04)), 0.05)
    revolve([(MR + 0.08, 26.0), (MR + 0.08, 26.1), (MR, 26.14), (MR, 27.42), (MR + 0.05, 27.45), (MR + 0.13, 27.52), (MR + 0.13, 27.58), (MR + 0.02, 27.62), (GR - 0.08, 27.62)],
            48, name="Murette", fn=white, sm=0.6)
    # Inside faces, so nothing is hollow when seen through the glass.
    revolve([(GR - 0.09, 27.62), (GR - 0.09, 26.0)], 32, ("enamel", (0.5, 0.56, 0.52)), "Murette lining")
    # Lantern floor, with the well for the turntable.
    revolve([(GR - 0.08, 27.6), (0.02, 27.6)], 32, ("steel", (0.3, 0.31, 0.32)), "Lantern floor")
    for i in range(16):
        t = i * tau / 16
        with frame(0, 0, 0, t):
            box(("enamel", (0.84, 0.8, 0.7)), 0, 26.78, MR + 0.012, 0.085, 1.3, 0.03, 0.006, "Murette rib")
            for j in range(7):
                for s in (-1, 1):
                    bolt((s * 0.026, 26.24 + j * 0.18, MR + 0.026), 0.013, spec=ironwork if (i + j) % 3 else rusty)
            if i % 2 == 0 and i != 8:
                for y in (26.45,):
                    roundbar((0.45, y, MR - 0.02), (0.45, y, MR + 0.05), 0.09, ironwork, n=10, label="Vent")
                    roundbar((0.45, y, MR + 0.05), (0.45, y, MR + 0.062), 0.105, ironwork, n=10, label="Vent cap")
        # Rust weeping from the ribs.
        with frame(0, 0, 0, t + 0.035):
            h = u(0.3, 1.0)
            mesh("Rust weep", ("enamel", (0.7, 0.42, 0.24)), [(-0.008, 27.4 - h, MR + 0.008), (0.012, 27.4 - h, MR + 0.008), (0.03, 27.4, MR + 0.008), (-0.03, 27.4, MR + 0.008)], [(0, 1, 2, 3)], cast=False)
    # Iron door in the murette, facing north.
    with frame(0, 0, 0, pi):
        box(("enamel", (0.2, 0.24, 0.24)), 0, 26.7, MR + 0.02, 0.84, 1.36, 0.06, 0.01, "Hatch frame")
        box(("enamel", (0.42, 0.5, 0.48)), 0, 26.69, MR + 0.062, 0.7, 1.22, 0.035, 0.012, "Hatch door")
        for y in (26.25, 27.12):
            box(ironwork, -0.22, y, MR + 0.087, 0.3, 0.05, 0.016, 0.004, "Hinge strap")
            roundbar((-0.37, y - 0.06, MR + 0.085), (-0.37, y + 0.06, MR + 0.085), 0.022, ironwork, n=8)
        sweep("Hatch handle", brass, [(0.2, 26.62, MR + 0.08), (0.2, 26.62, MR + 0.13), (0.2, 26.8, MR + 0.13), (0.2, 26.8, MR + 0.08)], 0.012, 6, up=(1, 0, 0))
        for x in (-0.3, 0.3):
            for y in (26.14, 26.45, 26.75, 27.0, 27.24):
                bolt((x, y, MR + 0.078), 0.013)
    # Glazing: sixteen bays with diagonal astragals in two tiers.
    frame_c = ("enamel", (0.2, 0.24, 0.25))
    y0, y1 = 27.62, 30.9
    n = 16
    for i in range(n):
        a, b = i * tau / n, (i + 1) * tau / n
        pa, pb = Vector((GR * sin(a), 0, GR * cos(a))), Vector((GR * sin(b), 0, GR * cos(b)))
        with frame(0, 0, 0, a):
            box(frame_c, 0, (y0 + y1) / 2, GR + 0.01, 0.055, y1 - y0, 0.09, 0, "Mullion")
        def P(f, y, lift=0.0):
            p = pa.lerp(pb, f)
            return Vector((p.x, y, p.z)) * 1.0 + Vector((sin((a + b) / 2), 0, cos((a + b) / 2))) * lift
        mesh("Lantern glazing", pane, [P(0, y0), P(1, y0), P(1, y1), P(0, y1)], [(0, 1, 2, 3)], uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]], cast=False)
        mid = (y0 + y1) / 2
        for lo, hi in ((y0 + 0.04, mid), (mid, y1 - 0.04)):
            for f0, f1 in ((0, 1), (1, 0)):
                beam(P(f0, lo), P(f1, hi), 0.026, 0.03, frame_c, "Astragal", 0)
            box(frame_c, *P(0.5, (lo + hi) / 2, 0.004), 0.06, 0.06, 0.04, 0, "Astragal boss", rot=Matrix.Rotation((a + b) / 2, 3, "Y"))
        beam(P(0, mid), P(1, mid), 0.035, 0.04, frame_c, "Glazing ring", 0)
        # Handrail for the man who cleans the panes.
    sweep("Cleaning rail", ironwork, circle(GR + 0.2, 29.3, 48), 0.014, 4, caps=(False, False))
    for i in range(n):
        with frame(0, 0, 0, i * tau / n):
            roundbar((0, 29.3, GR + 0.03), (0, 29.3, GR + 0.2), 0.011, ironwork, n=5)
    revolve([(GR + 0.06, y0 - 0.02), (GR + 0.09, y0 + 0.04), (GR + 0.02, y0 + 0.09), (GR - 0.06, y0 + 0.09)], 48, frame_c, "Glazing sill")
    revolve([(GR - 0.08, 30.86), (GR + 0.04, 30.86), (GR + 0.07, 30.95), (GR + 0.05, 31.08), (GR + 0.16, 31.14), (GR + 0.2, 31.22), (GR + 0.17, 31.27), (GR + 0.08, 31.29)],
            48, ("enamel", (0.92, 0.88, 0.76)), "Head ring")

    def copper(i, j):
        h = Random((i // 2) * 71 + j * 3)
        g = h.random()
        t = (0.62, 0.17, 0.11)
        if g > 0.82 or (j < 2 and g > 0.5):
            t = mix(t, (0.28, 0.5, 0.4), h.uniform(0.35, 0.9))
        elif g < 0.16:
            t = mix(t, (0.4, 0.22, 0.14), 0.8)
        return tinted("enamel", jit(t, h.uniform(0.85, 1.1)), 0.05)

    dome = [(GR + 0.12, 31.28), (2.28, 31.36), (2.2, 31.62), (2.02, 31.96), (1.74, 32.3), (1.4, 32.6), (1.02, 32.85), (0.66, 33.01), (0.46, 33.08)]
    revolve(dome, 48, name="Dome", fn=copper, sm=0.8)
    revolve([(0.02, 32.9), (1.4, 32.5), (2.02, 31.9), (2.2, 31.2), (2.2, 30.86), (GR - 0.08, 30.86)], 32, ("enamel", (0.6, 0.66, 0.62)), "Dome lining")
    for i in range(n):
        t = i * tau / n
        sweep("Dome rib", ("enamel", (0.5, 0.15, 0.1)), [(rr * sin(t), yy + 0.02, rr * cos(t)) for rr, yy in dome], 0.028, 3, up=(sin(t), 0, cos(t)))
        with frame(0, 0, 0, t + pi / n):
            if i % 2 == 0:
                lathe("Roof ventilator", ironwork, (0, 31.72, 2.13), (0, 31.98, 2.2), [(0, 0.05), (0.5, 0.05), (0.55, 0.1), (0.85, 0.09), (1, 0.02)], 8)
    revolve([(0.46, 33.05), (0.46, 33.14), (0.38, 33.18), (0.38, 33.42), (0.52, 33.46), (0.5, 33.52), (0.2, 33.6), (0.14, 33.66)], 24, ("enamel", (0.45, 0.14, 0.1)), "Vent drum")
    for i in range(12):
        with frame(0, 0, 0, i * tau / 12):
            box(dark, 0, 33.3, 0.381, 0.09, 0.19, 0.006, 0, "Vent slot")
    lathe("Ball vent", ("enamel", (0.55, 0.16, 0.11)), (0, 33.63, 0), (0, 34.13, 0),
          [(0, 0.1), (0.1, 0.19), (0.28, 0.26), (0.5, 0.28), (0.72, 0.26), (0.9, 0.18), (1, 0.05)], 20, up=(1, 0, 0))
    roundbar((0, 34.1, 0), (0, 35.0, 0), 0.028, ironwork, r2=0.02, n=8, label="Finial rod")
    roundbar((0, 35.0, 0), (0, 35.3, 0), 0.018, brass, r2=0.002, n=6, label="Lightning point")
    # Wind vane with cardinal arms. North is -Z.
    for a, letter in [(0, "S"), (pi / 2, "E"), (pi, "N"), (3 * pi / 2, "W")]:
        with frame(0, 34.35, 0, a):
            roundbar((0, 0, 0), (0, 0, 0.46), 0.012, ironwork, n=5)
            lines = {
                "N": [[(-0.05, -0.065), (-0.05, 0.065), (0.05, -0.065), (0.05, 0.065)]],
                "E": [[(0.05, 0.065), (-0.045, 0.065), (-0.045, -0.065), (0.05, -0.065)], [(-0.045, 0), (0.03, 0)]],
                "S": [[(0.05, 0.048), (0.02, 0.066), (-0.03, 0.066), (-0.048, 0.035), (-0.02, 0.008), (0.03, -0.008), (0.05, -0.036), (0.03, -0.065), (-0.02, -0.065), (-0.05, -0.046)]],
                "W": [[(-0.066, 0.065), (-0.035, -0.065), (0, 0.035), (0.035, -0.065), (0.066, 0.065)]],
            }[letter]
            for ln in lines:
                sweep("Compass letter", ironwork, [(x, y, 0.52) for x, y in ln], 0.011, 5, up=(0, 0, 1))
    with frame(0, 34.72, 0, 2.3):
        roundbar((0, 0, -0.55), (0, 0, 0.55), 0.014, ironwork, n=6, label="Vane arm")
        with frame(0, 0, 0, pi / 2):
            prism(ironwork, [(-0.72, 0), (-0.5, 0.09), (-0.5, -0.09)], -0.006, 0.006, "Vane point")
            prism(ironwork, [(0.3, 0), (0.45, 0.17), (0.72, 0.17), (0.6, 0), (0.72, -0.17), (0.45, -0.17)], -0.006, 0.006, "Vane tail")
    # Lightning tape continued over the gallery and up the dome.
    t = snap(4.05)
    pts = [(rr * sin(t), yy, rr * cos(t)) for rr, yy in [(3.32, 24.3), (3.52, 24.44), (3.4, 25.3), (3.66, 25.54), (4.3, 25.56), (4.42, 25.74), (4.42, 26.02), (2.42, 26.04),
                                                          (2.4, 27.5), (2.52, 27.56), (2.38, 27.7), (2.37, 30.9), (2.5, 31.22), (2.3, 31.45), (2.0, 32.02), (1.4, 32.64), (0.66, 33.06), (0.5, 33.5), (0.3, 33.9), (0.04, 34.5)]]
    sweep("Lightning tape", ("steel", (0.45, 0.72, 0.58)), pts, 0.02, 4, squash=0.35, up=(sin(t), 0, cos(t)))


LENS_Y = 29.4


def lens():
    """Kit origin on the turning axis at the centre of the lens."""
    section("Lens", origin=(0, LENS_Y, 0))
    # Built about the origin; section() places it.
    iron_ = ("enamel", (0.16, 0.24, 0.2))
    brass = ("enamel", (1.15, 0.78, 0.3))
    glassy = pane
    edge = ("ivory", (1.35, 1.9, 1.75))
    # Turntable pedestal: base, fluted column, gear ring and rollers.
    revolve([(0.62, -1.77), (0.62, -1.68), (0.5, -1.64), (0.3, -1.58), (0.24, -1.45), (0.22, -1.18), (0.3, -1.12), (0.42, -1.06), (0.44, -1.0), (0.02, -1.0)], 24, iron_, "Pedestal")
    for i in range(8):
        with frame(0, 0, 0, i * tau / 8):
            box(iron_, 0, -1.33, 0.235, 0.05, 0.36, 0.05, 0.008, "Pedestal rib")
            bolt((0, -1.68, 0.56), 0.03, (0, 1, 0), brass)
    revolve([(0.62, -1.02), (0.7, -1.0), (0.7, -0.94), (0.62, -0.92), (0.02, -0.92)], 32, brass, "Turntable")
    for i in range(36):
        with frame(0, 0, 0, i * tau / 36):
            box(brass, 0, -0.97, 0.715, 0.03, 0.05, 0.04, 0, "Gear tooth")
    for i in range(6):
        with frame(0, 0, 0, i * tau / 6 + 0.2):
            roundbar((0, -0.89, 0.5), (0, -0.89, 0.62), 0.045, ("steel", (0.9, 0.9, 0.95)), n=10, label="Roller")
            roundbar((0, -0.94, 0.56), (0, -0.78, 0.56), 0.022, brass, n=8, label="Lens foot")
    revolve([(0.72, -0.8), (0.76, -0.77), (0.72, -0.73), (0.64, -0.77), (0.72, -0.8)], 40, brass, "Base ring")

    def prism_ring(radius, y, h, n=24):
        # Saw-tooth glass ring: two clear faces and a bright ground edge.
        revolve([(radius - 0.05, y - h / 2), (radius + 0.028, y - h * 0.08)], n, glassy, "Prism", sm=0.3, cast=False)
        revolve([(radius + 0.028, y - h * 0.08), (radius + 0.03, y + h * 0.08)], n, edge, "Prism edge", sm=0.3, cast=False)
        revolve([(radius + 0.03, y + h * 0.08), (radius - 0.05, y + h / 2)], n, glassy, "Prism", sm=0.3, cast=False)

    # Catadioptric crown above and skirt below.
    for j in range(8):
        f = j / 8
        prism_ring(0.9 * cos(f * 1.18) - 0.02 * f, 0.56 + 0.5 * sin(f * 1.18) / sin(1.18), 0.07)
    for j in range(4):
        prism_ring(0.86 - j * 0.085, -0.5 - j * 0.07, 0.066)
    for y, rad in [(0.49, 0.93), (-0.45, 0.93)]:
        revolve([(rad - 0.05, y - 0.025), (rad, y - 0.025), (rad + 0.01, y), (rad, y + 0.025), (rad - 0.05, y + 0.025), (rad - 0.05, y - 0.025)], 32, brass, "Drum ring")
    revolve([(0.34, 1.07), (0.36, 1.1), (0.3, 1.13), (0.14, 1.16), (0.08, 1.24), (0.02, 1.27)], 24, brass, "Crown cap")
    # Meridian braces.
    for i in range(8):
        t = i * tau / 8 + tau / 16
        pts = [((0.95 * cos(f * 1.18) - 0.02 * f) * sin(t), 0.53 + 0.54 * sin(f * 1.18) / sin(1.18), (0.95 * cos(f * 1.18) - 0.02 * f) * cos(t)) for f in (0, 0.25, 0.5, 0.75, 1.0)]
        sweep("Crown brace", brass, pts, 0.014, 6, up=(sin(t), 0, cos(t)))
        sweep("Skirt brace", brass, [(0.91 * sin(t), -0.47, 0.91 * cos(t)), (0.74 * sin(t), -0.66, 0.74 * cos(t)), (0.66 * sin(t), -0.77, 0.66 * cos(t))], 0.014, 6, up=(sin(t), 0, cos(t)))
    # Two bull's-eye panels, facing +Z and -Z.
    D = 0.9
    for yaw in (0, pi):
        with frame(0, 0.02, 0, yaw):
            tip = Matrix.Rotation(pi / 2, 3, "X")  # turn the revolve axis from +Y to +Z
            revolve([(0.17, D), (0.13, D + 0.035), (0.07, D + 0.057), (0.004, D + 0.066)], 24, glassy, "Bull's eye", rot=tip, cast=False, sm=0.9)
            revolve([(0.17, D - 0.01), (0.185, D + 0.008), (0.17, D + 0.014)], 24, edge, "Bull's eye edge", rot=tip, cast=False)
            for j in range(5):
                rr = 0.21 + j * 0.052
                revolve([(rr + 0.026, D - 0.02), (rr - 0.006, D + 0.03)], 24, glassy, "Dioptric ring", rot=tip, cast=False, sm=0.3)
                revolve([(rr - 0.006, D + 0.03), (rr - 0.018, D + 0.026)], 24, edge, "Ring edge", rot=tip, cast=False, sm=0.3)
                revolve([(rr - 0.018, D + 0.026), (rr - 0.024, D - 0.02)], 24, glassy, "Dioptric ring", rot=tip, cast=False, sm=0.3)
            revolve([(0.47, D - 0.03), (0.51, D - 0.02), (0.51, D + 0.03), (0.47, D + 0.04), (0.465, D - 0.03)], 24, brass, "Panel frame", rot=tip)
            for i in range(4):
                a = i * tau / 4 + tau / 8
                beam((0.49 * cos(a), 0.49 * sin(a), D), (0.66 * cos(a), max(-0.47, min(0.47, 0.66 * sin(a))), 0.64), 0.028, 0.02, brass, "Panel stay", 0.003)
    # Side drum: plain refracting belts between the two panels.
    for yaw in (pi / 2, -pi / 2):
        for j in range(8):
            y = -0.38 + j * 0.11
            revolve([(0.86, y - 0.045), (0.91, y - 0.008)], 10, glassy, "Belt", t0=yaw - 0.92, t1=yaw + 0.92, sm=0.3, cast=False)
            revolve([(0.91, y - 0.008), (0.912, y + 0.008)], 10, edge, "Belt edge", t0=yaw - 0.92, t1=yaw + 0.92, sm=0.3, cast=False)
            revolve([(0.912, y + 0.008), (0.86, y + 0.045)], 10, glassy, "Belt", t0=yaw - 0.92, t1=yaw + 0.92, sm=0.3, cast=False)
        for dt in (-0.93, -0.31, 0.31, 0.93):
            t = yaw + dt
            sweep("Belt upright", brass, [(0.925 * sin(t), -0.46, 0.925 * cos(t)), (0.925 * sin(t), 0.49, 0.925 * cos(t))], 0.018, 6, up=(sin(t), 0, cos(t)))
    # The lamp stand inside, dark without its burner.
    lathe("Burner stem", brass, (0, -0.92, 0), (0, -0.1, 0), [(0, 0.09), (0.1, 0.05), (0.7, 0.035), (0.74, 0.08), (0.8, 0.075), (0.82, 0.03), (1, 0.03)], 12)
    for y in (-0.08, -0.04):
        sweep("Burner ring", brass, circle(0.09 + y * 0.4 + 0.03, y, 16), 0.008, 5, caps=(False, False))


# ---------------------------------------------------------------- shared joinery

def wallbox(x0, x1, y0, y1, z0, z1, specs, name="Wall", lm=0.0, hit=True, skip=None):
    """A block with its own finish on each face: specs = (-x, +x, -y, +y, -z, +z)."""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces = [(0, 4, 7, 3), (1, 2, 6, 5), (0, 1, 5, 4), (3, 7, 6, 2), (0, 3, 2, 1), (4, 5, 6, 7)]
    if skip is not None:
        faces = [f for i, f in enumerate(faces) if i != skip]
        specs = [s_ for i, s_ in enumerate(specs) if i != skip]
    used = list(dict.fromkeys(specs))
    mesh(name, used, v, faces, [used.index(s) for s in specs], lm=lm)
    if hit:
        solid(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0))


def wall_weather(a, y, openings):
    """Old wash on an outside wall: blotches, damp foot, green under the sills, dirt at the eaves."""
    base = jit(WW, 1 + 0.06 * noise(a * 0.9, y * 1.1, 3) + 0.03 * noise(a * 3.1, y * 3.3, 8))
    foot = max(0.0, min(1.0, (1.25 + 0.45 * noise(a * 1.7, 0.5, 5) + 0.2 * noise(a * 6, y * 5, 6) - y) / 1.25))
    base = stain(jit(base, 1 - 0.22 * foot), MOSSY, foot ** 1.3 * 0.9)
    for o0, o1, v0, v1 in openings:
        if v0 > 0.3 and v0 - 0.9 < y < v0:
            d = min(abs(a - o0 - 0.04), abs(a - o1 + 0.04))
            w = max(0.0, 1 - d / 0.2) + (0.35 if o0 < a < o1 else 0.0)
            base = stain(base, (0.62, 0.66, 0.5), w * 0.75 * (1 - (v0 - y) / 0.9))
    if y > EAVE - 0.35:
        base = stain(base, (0.72, 0.7, 0.64), (y - EAVE + 0.35) / 0.35 * 0.7)
    return base


def skin(axis, plane, sign, a0, a1, y0, y1, openings):
    """The outer face of a wall, cut fine enough to carry the weathering."""
    cols = max(1, ceil((a1 - a0) / 0.3))
    ys = [y0] + [v for v in (0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.45, 1.75, 2.1, 2.5, 2.85, 3.05, 3.2) if y0 + 0.04 < v < y1 - 0.04] + [y1]
    specs, index, verts, faces, fmat = [], {}, [], [], []
    for i in range(cols):
        s0, s1 = a0 + (a1 - a0) * i / cols, a0 + (a1 - a0) * (i + 1) / cols
        for b0, b1 in zip(ys, ys[1:]):
            spec = tinted("enamel", wall_weather((s0 + s1) / 2, (b0 + b1) / 2, openings), 0.035)
            if spec not in index:
                index[spec] = len(specs)
                specs.append(spec)
            n = len(verts)
            corners = [(s0, b0), (s1, b0), (s1, b1), (s0, b1)]
            pts = [(a, y, plane) if axis == "x" else (plane, y, a) for a, y in corners]
            if newell(pts)[2 if axis == "x" else 0] * sign < 0:
                pts = pts[::-1]
            verts += pts
            faces.append((n, n + 1, n + 2, n + 3))
            fmat.append(index[spec])
    mesh("Wall skin", specs, verts, faces, fmat)


def wall(axis, c0, c1, a0, a1, height, openings, lo, hi, reveal, cuts=(), lm=0.4, base=0.0, outside=None):
    """A wall running along `axis`, filling c0..c1 across it. openings = (from, to, sill, head).
    lo/hi give the finish of the two faces as a function of the position along the wall."""
    marks = sorted({a0, a1, *cuts, *[o[0] for o in openings], *[o[1] for o in openings]})
    marks = [m for m in marks if a0 <= m <= a1]
    for s0, s1 in zip(marks, marks[1:]):
        if s1 - s0 < 1e-4:
            continue
        m = (s0 + s1) / 2
        spans, at = [], base
        for o0, o1, y0, y1 in sorted(openings, key=lambda o: o[2]):
            if o0 < m < o1:
                spans.append((at, y0))
                at = y1
        spans.append((at, height))
        for y0, y1 in spans:
            if y1 - y0 < 1e-4:
                continue
            fl, fh = lo(m), hi(m)
            skip = None
            if outside:
                skip = {("x", "lo"): 4, ("x", "hi"): 5, ("z", "lo"): 0, ("z", "hi"): 1}[axis, outside]
                skin(axis, c0 if outside == "lo" else c1, -1 if outside == "lo" else 1, s0, s1, y0, y1, openings)
            if axis == "x":
                wallbox(s0, s1, y0, y1, c0, c1, (reveal, reveal, reveal, reveal, fl, fh), lm=lm, skip=skip)
            else:
                wallbox(c0, c1, y0, y1, s0, s1, (fl, fh, reveal, reveal, reveal, reveal), lm=lm, skip=skip)


def sash(x, z_out, z_in, y0, w, h, planks=0, curtain=False):
    """A sash window in an opening centred on x. z_out and z_in are the wall faces."""
    s = 1 if z_out > z_in else -1
    d = abs(z_out - z_in)
    paint = ("enamel", (1.12, 1.07, 0.9))
    with frame(x, y0, z_out, 0 if s > 0 else pi):
        # Local +Z points outside; the wall spans -d..0.
        zf = -0.17
        for side in (-1, 1):
            box(paint, side * (w / 2 - 0.03), h / 2, zf, 0.06, h, 0.11, 0.008, "Sash box")
        box(paint, 0, h - 0.03, zf, w - 0.12, 0.06, 0.11, 0.008, "Sash head")
        box(paint, 0, 0.035, zf + 0.01, w - 0.12, 0.07, 0.13, 0.008, "Sash sill")
        for i, (ya, yb, zz) in enumerate([(0.07, h / 2 + 0.025, zf - 0.02), (h / 2 - 0.025, h - 0.06, zf + 0.02)]):
            for side in (-1, 1):
                box(paint, side * (w / 2 - 0.083), (ya + yb) / 2, zz, 0.045, yb - ya, 0.036, 0, "Sash stile")
            for yy in (ya + 0.025, yb - 0.02):
                box(paint, 0, yy, zz, w - 0.21, 0.045, 0.036, 0, "Sash rail")
            box(paint, 0, (ya + yb) / 2, zz, 0.018, yb - ya - 0.08, 0.026, 0, "Glazing bar")
            box(paint, 0, (ya + yb) / 2, zz, w - 0.21, 0.018, 0.024, 0, "Glazing bar")
            hw = w / 2 - 0.1
            mesh("Glass", pane, [(-hw, ya + 0.04, zz - 0.005), (hw, ya + 0.04, zz - 0.005), (hw, yb - 0.04, zz - 0.005), (-hw, yb - 0.04, zz - 0.005)],
                 [(0, 1, 2, 3)], uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]], cast=False)
        box(brass, 0, h / 2 + 0.035, zf - 0.035, 0.07, 0.018, 0.025, 0.004, "Sash catch")
        # Outer stone sill and lintel, inner window board.
        prism_pts = [(-0.1, -0.1), (0.1, -0.1), (0.1, -0.04), (-0.02, 0.005), (-0.1, 0.005)]
        with frame(0, 0, 0, -pi / 2):
            prism(dressed, prism_pts, -w / 2 - 0.1, w / 2 + 0.1, "Sill", 0.008)
        box(dressed, 0, h + 0.11, -0.02, w + 0.3, 0.22, 0.1, 0.015, "Lintel")
        box(("oak", (1.1, 1.05, 1.0)), 0, -0.011, -d / 2 - 0.16, w + 0.12, 0.032, d - 0.24 + 0.1, 0.008, "Window board")
        solid((0, h / 2, zf), (w, h, 0.08))
        for j in range(planks):
            yy = 0.14 + j * (h - 0.24) / max(1, planks - 1)
            tilt = u(-0.09, 0.09)
            t = jit((1.15, 1.05, 0.9), u(0.85, 1.15))
            box(tinted("barnwood", t), u(-0.04, 0.04), yy, -d - 0.02 - (j % 2) * 0.012, w + u(0.18, 0.34), u(0.13, 0.18), 0.028, 0.004, "Barricade plank",
                rot=Matrix.Rotation(tilt, 3, "Z"))
            for side in (-1, 1):
                for k_ in (-0.035, 0.04):
                    bolt((side * (w / 2 + 0.07), yy + side * sin(tilt) * (w / 2) + k_, -d - 0.036 - (j % 2) * 0.012), 0.009, (0, 0, -1), rusty)
        if curtain:
            roundbar((-w / 2 - 0.15, h + 0.08, -d - 0.07), (w / 2 + 0.15, h + 0.08, -d - 0.07), 0.011, brass, n=8, label="Curtain rod")
            drape(("cloth", (0.75, 0.3, 0.25)), -w / 2 - 0.13, -w / 2 + 0.12, h + 0.08, 0.02, -d - 0.075)


def drape(spec, x0, x1, top, bottom, z, folds=4):
    """Hanging cloth in soft folds, visible from both sides."""
    nx, ny = folds * 6, 8
    verts, faces = [], []
    for j in range(ny + 1):
        f = j / ny
        y = top + (bottom - top) * f
        pinch = 1 - 0.22 * sin(pi * min(1, f * 1.3))
        for i in range(nx + 1):
            g = i / nx
            xx = (x0 + x1) / 2 + (g - 0.5) * (x1 - x0) * pinch
            verts.append((xx, y, z + 0.035 * sin(g * folds * tau) * (0.4 + f)))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + nx + 1, a + nx + 2, a + 1))
    mesh("Curtain", spec, verts, faces, sm=1.2)
    mesh("Curtain back", spec, [(x, y, zz - 0.004) for x, y, zz in verts], [f[::-1] for f in faces], sm=1.2)


def doorframe(axis, c0, c1, a0, a1, head=2.15, spec=("enamel", (0.75, 0.72, 0.6))):
    """Lining and architraves round an internal or external doorway."""
    mid = (a0 + a1) / 2
    with frame(*((mid, 0, (c0 + c1) / 2) if axis == "x" else ((c0 + c1) / 2, 0, mid)), 0 if axis == "x" else pi / 2):
        d, hw = c1 - c0, (a1 - a0) / 2
        for s in (-1, 1):
            box(spec, s * (hw - 0.022), head / 2, 0, 0.044, head, d + 0.01, 0.004, "Door lining")
            for f in (-1, 1):
                box(spec, s * (hw + 0.03), head / 2 + 0.02, f * (d / 2 + 0.01), 0.085, head + 0.04, 0.024, 0, "Architrave")
            box(spec, s * (hw - 0.052), head / 2, 0.0, 0.014, head - 0.05, 0.035, 0, "Door stop")
        box(spec, 0, head - 0.022, 0, 2 * hw - 0.088, 0.044, d + 0.01, 0.004, "Door head")
        for f in (-1, 1):
            box(spec, 0, head + 0.045, f * (d / 2 + 0.01), 2 * hw + 0.145, 0.09, 0.026, 0, "Architrave")
        box(("oak", (0.9, 0.85, 0.8)), 0, 0.006, 0, 2 * hw - 0.09, 0.012, d + 0.02, 0.004, "Threshold")


def leaf(hinge, yaw, spec=("enamel", (0.35, 0.55, 0.5)), w=1.02, h=2.08):
    """A ledged and braced door hung at `hinge`, running along local +X."""
    with frame(*hinge, yaw):
        n = 6
        for i in range(n):
            t = jit(spec[1], u(0.9, 1.08))
            box(tinted(spec[0], t), (i + 0.5) * w / n, h / 2 + 0.012, 0, w / n - 0.006, h, 0.038, 0.005, "Door board")
        for y in (0.22, 1.02, 1.86):
            box(spec, w / 2, y, 0.03, w - 0.04, 0.13, 0.024, 0.006, "Ledge")
            box(ironwork, 0.2, y, -0.024, 0.42, 0.04, 0.008, 0, "Hinge strap")
            roundbar((-0.006, y - 0.06, -0.02), (-0.006, y + 0.06, -0.02), 0.015, ironwork, n=8)
            for i in range(4):
                bolt((0.05 + i * 0.1, y, -0.029), 0.008, (0, 0, -1))
        for ya, yb in ((0.29, 0.95), (1.09, 1.79)):
            beam((0.08, ya, 0.029), (w - 0.08, yb, 0.029), 0.1, 0.02, spec, "Brace", 0.004)
        for f in (-1, 1):
            roundbar((w - 0.09, 1.05, f * 0.018), (w - 0.09, 1.05, f * 0.075), 0.011, brass, n=8, label="Spindle")
            lathe("Door knob", brass, (w - 0.09, 1.05, f * 0.06), (w - 0.09, 1.05, f * 0.105), [(0, 0.012), (0.35, 0.03), (0.75, 0.03), (1, 0.008)], 7)
        solid((w / 2, h / 2, 0), (w, h, 0.06))


def lampmark(p, power, reach, tint, glow_=0.6, down=0.2):
    import bpy

    light = bpy.data.lights.new("Lamp", "POINT")
    light.energy = 65 * power
    light.color = tint
    ob = object_at("Lamp", p, light)
    ob["lamp"] = (power, reach, *tint, glow_, down)


def rubble(axis, face, sign, a0, a1, y0, y1, holes_, per_m2=2.4):
    """Whitewashed stones standing proud of the render."""
    count = int((a1 - a0) * (y1 - y0) * per_m2)
    placed = []
    for _ in range(count * 3):
        if len(placed) >= count:
            break
        a, y = u(a0 + 0.2, a1 - 0.2), u(y0 + 0.1, y1 - 0.12)
        w, h = u(0.11, 0.24), u(0.06, 0.115)
        if any(o0 - w - 0.22 < a < o1 + w + 0.22 and v0 - h - 0.15 < y < v1 + h + 0.3 for o0, o1, v0, v1 in holes_):
            continue
        if any(abs(a - pa) < w + pw and abs(y - py) < h + ph for pa, py, pw, ph in placed):
            continue
        placed.append((a, y, w, h))
        n = 6
        sq = lambda c_: (abs(c_) ** 0.55) * (1 if c_ >= 0 else -1)
        pts = [(sq(cos(tau * (i + 0.5) / n)) * w * u(0.8, 1.05), sq(sin(tau * (i + 0.5) / n)) * h * u(0.8, 1.05)) for i in range(n)]
        depth = u(0.008, 0.022)
        ring = [(px, py) for px, py in pts] + [(px * 0.78, py * 0.74) for px, py in pts]
        verts = []
        for i, (px, py) in enumerate(ring):
            off = -0.004 if i < n else depth
            if axis == "x":
                verts.append((a + px * sign, y + py, face + sign * off))
            else:
                verts.append((face + sign * off, y + py, a - px * sign))
        faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [tuple(range(n, 2 * n))]
        t = jit(wall_weather(a, y, holes_), u(0.95, 1.05))
        mesh("Rubble stone", tinted("enamel", t, 0.035), verts, faces, sm=0.9)


# ---------------------------------------------------------------- keeper's cottage

EAVE, CEIL = 3.4, 2.55
PITCH = 40 * pi / 180
RIDGE = EAVE + 3.75 * sin(PITCH) / cos(PITCH)

cream = ("ivory", (1.55, 1.45, 1.2))
ochre = ("ivory", (1.4, 1.12, 0.78))
bluewash = ("ivory", (1.02, 1.2, 1.32))
sage = ("ivory", (1.05, 1.28, 1.08))
limew = ("ivory", (1.5, 1.55, 1.55))
dado = ("enamel", (0.45, 0.68, 0.56))
woodw = ("enamel", (0.75, 0.72, 0.6))


def room_front(x):
    return ochre if x < -1.67 else (cream if x > 0.27 else sage)


def room_back(x):
    return bluewash if x < -2.52 else (limew if x > 1.67 else sage)


def floorboards(x0, x1, z0, z1):
    n = max(1, round((z1 - z0) / 0.16))
    bw = (z1 - z0) / n
    for i in range(n):
        cuts = [x0, x0 + (x1 - x0) * u(0.25, 0.75), x1]
        for a, b in zip(cuts, cuts[1:]):
            t = jit((1.05, 1.0, 0.92), u(0.78, 1.12))
            box(tinted("barnwood", t), (a + b) / 2, -0.02, z0 + (i + 0.5) * bw, b - a - 0.004, 0.04, bw - 0.005, 0, "Floorboard", 0.3)


def flags(x0, x1, z0, z1, size=0.55):
    nz = max(1, round((z1 - z0) / size))
    dz = (z1 - z0) / nz
    for j in range(nz):
        x = x0
        while x < x1 - 0.02:
            w = u(0.42, 0.8)
            if x1 - x - w < 0.25:
                w = x1 - x
            t = jit((1.05, 1.02, 0.98), u(0.8, 1.18))
            box(tinted("slab", t), x + w / 2, -0.02 - u(0, 0.004), z0 + (j + 0.5) * dz, w - 0.012, 0.04, dz - 0.012, 0, "Flagstone", 0.35)
            x += w


def skirting(x0, x1, z0, z1, gaps, spec=woodw):
    """gaps: (side, from, to) with side one of n s w e (n = -Z)."""
    for side, fixed, a0, a1 in [("n", z0, x0, x1), ("s", z1, x0, x1), ("w", x0, z0, z1), ("e", x1, z0, z1)]:
        marks = [a0]
        for g in sorted(g for g in gaps if g[0] == side):
            marks += [g[1] - 0.075, g[2] + 0.075]
        marks.append(a1)
        inward = 1 if side in "nw" else -1
        for s0, s1 in zip(marks[::2], marks[1::2]):
            if s1 - s0 < 0.03:
                continue
            m, ln = (s0 + s1) / 2, s1 - s0
            if side in "ns":
                box(spec, m, 0.07, fixed + inward * 0.01, ln, 0.14, 0.02, 0, "Skirting")
            else:
                box(spec, fixed + inward * 0.01, 0.07, m, 0.02, 0.14, ln, 0, "Skirting")


def boarding(side, fixed, a0, a1, top=1.05):
    """Painted tongue-and-groove dado with its rail."""
    inward = 1 if side in "nw" else -1
    a = a0
    while a < a1 - 0.02:
        w = min(0.11, a1 - a)
        c = fixed + inward * 0.009
        if side in "ns":
            box(dado, a + w / 2, 0.14 + (top - 0.14) / 2, c, w - 0.005, top - 0.14, 0.018, 0, "Dado board")
        else:
            box(dado, c, 0.14 + (top - 0.14) / 2, a + w / 2, 0.018, top - 0.14, w - 0.005, 0, "Dado board")
        a += w
    c = fixed + inward * 0.018
    if side in "ns":
        box(woodw, (a0 + a1) / 2, top + 0.02, c, a1 - a0, 0.05, 0.036, 0.008, "Dado rail")
    else:
        box(woodw, c, top + 0.02, (a0 + a1) / 2, 0.036, 0.05, a1 - a0, 0.008, "Dado rail")


FRONT_OPEN = [(-4.4, -3.4, 0.9, 2.1), (-1.36, -0.22, 0.0, 2.15), (2.1, 3.1, 0.9, 2.1), (4.1, 5.1, 0.9, 2.1)]
BACK_OPEN = [(-4.8, -3.8, 0.9, 2.1), (-0.9, 0.1, 0.9, 2.1), (2.1, 3.0, 1.0, 2.0), (3.6, 4.74, 0.0, 2.15)]


def cottage():
    section("Cottage")
    out = lambda a: whitewash
    wall("x", -3.75, -3.25, -6.5, 6.5, EAVE, FRONT_OPEN, out, room_front, cream, cuts=(-6.0, -1.675, 0.275, 6.0), outside="lo")
    wall("x", 3.25, 3.75, -6.5, 6.5, EAVE, BACK_OPEN, room_back, out, limew, cuts=(-6.0, -2.525, 1.675, 6.0), outside="hi")
    wall("z", -6.5, -6.0, -3.25, 3.25, EAVE, [], out, lambda z: ochre if z < 0.42 else bluewash, limew, cuts=(0.425,), outside="lo")
    wall("z", 6.0, 6.5, -3.25, 3.25, EAVE, [], lambda z: cream if z < 0.42 else limew, out, limew, cuts=(0.425,), outside="hi")
    # Partitions.
    wall("z", -1.75, -1.6, -3.25, 0.35, CEIL, [(-1.5, -0.36, 0, 2.15)], lambda z: ochre, lambda z: sage, woodw)
    wall("z", 0.2, 0.35, -3.25, 0.35, CEIL, [(-2.1, -0.96, 0, 2.15)], lambda z: sage, lambda z: cream, woodw)
    wall("x", 0.35, 0.5, -6.0, 6.0, CEIL, [(-4.2, -3.06, 0, 2.15), (-1.3, -0.16, 0, 2.15), (2.3, 3.44, 0, 2.15)], room_front, room_back, woodw,
         cuts=(-2.6, -2.45, -1.75, -1.6, 0.2, 0.35, 1.6, 1.75))
    wall("z", -2.6, -2.45, 0.5, 3.25, CEIL, [], lambda z: bluewash, lambda z: sage, woodw)
    wall("z", 1.6, 1.75, 0.5, 3.25, CEIL, [], lambda z: sage, lambda z: limew, woodw)
    doorframe("z", -1.75, -1.6, -1.5, -0.36)
    doorframe("z", 0.2, 0.35, -2.1, -0.96)
    for a0, a1 in [(-4.2, -3.06), (-1.3, -0.16), (2.3, 3.44)]:
        doorframe("x", 0.35, 0.5, a0, a1)
    doorframe("x", -3.75, -3.25, -1.36, -0.22)
    doorframe("x", 3.25, 3.75, 3.6, 4.74)
    # Ground: a dark bed under the boards and flags, and one solid floor.
    box(("slab", (0.25, 0.23, 0.2)), 0, -0.19, 0, 12.96, 0.29, 7.46, 0, "Floor bed")
    solid((0, -0.15, 0), (13.0, 0.3, 7.5))
    floorboards(-6.0, -1.75, -3.25, 0.35)
    floorboards(-6.0, -2.6, 0.5, 3.25)
    floorboards(-2.45, 1.6, 0.5, 3.25)
    flags(-1.6, 0.2, -3.25, 0.35)
    flags(0.35, 6.0, -3.25, 0.35)
    flags(1.75, 6.0, 0.5, 3.25)
    for a0, a1, z0, z1 in [(-1.3, -0.16, 0.35, 0.5), (-4.2, -3.06, 0.35, 0.5), (2.3, 3.44, 0.35, 0.5), (-1.36, -0.22, -3.75, -3.25), (3.6, 4.74, 3.25, 3.75)]:
        box(("slab", (1.05, 1.02, 0.98)), (a0 + a1) / 2, -0.02, (z0 + z1) / 2, a1 - a0, 0.04, z1 - z0, 0, "Sill flag", 0.3)
    skirting(-6.0, -1.75, -3.25, 0.35, [("e", -1.5, -0.36), ("s", -4.2, -3.06)])
    skirting(-6.0, -2.6, 0.5, 3.25, [("n", -4.2, -3.06)])
    skirting(-2.45, 1.6, 0.5, 3.25, [("n", -1.3, -0.16)])
    skirting(-1.6, 0.2, -3.25, 0.35, [("n", -1.36, -0.22), ("w", -1.5, -0.36), ("e", -2.1, -0.96), ("s", -1.3, -0.16)])
    skirting(0.35, 6.0, -3.25, 0.35, [("w", -2.1, -0.96), ("s", 2.3, 3.44)])
    skirting(1.75, 6.0, 0.5, 3.25, [("n", 2.3, 3.44), ("s", 3.6, 4.74)])
    boarding("w", -1.6, -3.25, -1.6)
    boarding("e", 0.2, -0.87, 0.35)
    boarding("e", 0.2, -3.25, -2.19)
    # Ceiling boards over everything, with joists showing in the hall and kitchen.
    for x0, x1, z0, z1 in [(-6.0, -1.75, -3.25, 0.35), (-1.6, 0.2, -3.25, 0.35), (0.35, 6.0, -3.25, 0.35), (-6.0, -2.6, 0.5, 3.25), (-2.45, 1.6, 0.5, 3.25), (1.75, 6.0, 0.5, 3.25)]:
        box(("ivory", (1.25, 1.22, 1.12)), (x0 + x1) / 2, CEIL + 0.04, (z0 + z1) / 2, x1 - x0, 0.08, z1 - z0, 0, "Ceiling", 0.35)
    joist = ("barnwood", (0.8, 0.7, 0.6))
    x = -1.3
    while x < 5.8:
        if not 0.1 < x < 0.45:
            box(joist, x, CEIL - 0.045, -1.45, 0.09, 0.09, 3.6, 0.012, "Joist")
        x += 0.62
    # Windows.
    for (a, b, y0, y1), planks, curtain in zip([FRONT_OPEN[0], FRONT_OPEN[2], FRONT_OPEN[3]], (5, 0, 3), (True, False, False)):
        sash((a + b) / 2, -3.75, -3.25, y0, b - a, y1 - y0, planks, curtain)
    for (a, b, y0, y1), planks, curtain in zip(BACK_OPEN[:3], (4, 0, 0), (False, True, False)):
        sash((a + b) / 2, 3.75, 3.25, y0, b - a, y1 - y0, planks, curtain)
    # Doors standing open; the sitting room and scullery ones are gone.
    leaf((-1.33, 0, -3.21), -pi / 2, ("enamel", (0.2, 0.42, 0.4)))
    leaf((0.41, 0, -2.16), pi / 2, ("enamel", (0.75, 0.72, 0.6)))
    leaf((-1.34, 0, 0.555), pi, ("enamel", (0.75, 0.72, 0.6)))
    leaf((-4.24, 0, 0.555), pi, ("enamel", (0.75, 0.72, 0.6)))
    leaf((4.76, 0, 3.19), 0.02, ("enamel", (0.2, 0.42, 0.4)))
    # Hinges left on the empty sitting room frame.
    for y in (0.3, 1.8):
        box(rusty, -1.61, y, -1.452, 0.02, 0.09, 0.006, 0, "Broken hinge")
    # Outside: plinth, quoins, stonework.
    for (x0, x1, z0, z1) in [(-6.53, -1.4, -3.78, -3.75), (-0.18, 6.53, -3.78, -3.75), (-6.53, 3.56, 3.75, 3.78), (4.78, 6.53, 3.75, 3.78), (-6.53, -6.5, -3.75, 3.75), (6.5, 6.53, -3.75, 3.75)]:
        box(("ivory", (0.6, 0.6, 0.56)), (x0 + x1) / 2, 0.05, (z0 + z1) / 2, x1 - x0, 0.6, z1 - z0, 0.008, "Tarred plinth")
    for sx in (-1, 1):
        for sz in (-1, 1):
            for j in range(11):
                long = j % 2 == 0
                lx, lz = (0.58, 0.32) if long else (0.32, 0.58)
                t = stain(jit(BUFF, u(0.93, 1.07)), MOSSY, 0.7 - j * 0.23 + u(-0.08, 0.08))
                box(tinted("ivory", t, 0.035), sx * (6.535 - lx / 2), 0.355 + j * 0.29 + 0.0, sz * (3.785 - lz / 2), lx, 0.275, lz, 0.016, "Quoin")
    rubble("x", -3.75, -1, -6.0, 6.0, 0.35, EAVE - 0.1, FRONT_OPEN + [(-1.9, 0.3, 0, 3.2)])
    rubble("x", 3.75, 1, -6.0, 6.0, 0.35, EAVE - 0.1, BACK_OPEN)
    rubble("z", -6.5, -1, -3.3, 3.3, 0.35, EAVE, [])
    rubble("z", 6.5, 1, -3.3, 3.3, 0.35, EAVE, [])
    # Gables, each with a little attic window.
    for s in (-1, 1):
        with frame(0, 0, 0, s * pi / 2):
            prism(whitewash, [(-3.75, EAVE), (3.75, EAVE), (0, RIDGE)], 6.0, 6.5, "Gable")
            paint = ("enamel", (1.08, 1.03, 0.87))
            for x in (-1.15, 1.15) if s > 0 else (-1.15,):
                box(dark, x, 4.35, 6.504, 0.56, 0.72, 0.008, 0, "Attic glass")
                for dx, dy, w_, h_ in [(-0.31, 0, 0.07, 0.8), (0.31, 0, 0.07, 0.8), (0, 0.39, 0.55, 0.07), (0, -0.39, 0.55, 0.07), (0, 0, 0.025, 0.72), (0, 0, 0.55, 0.025)]:
                    box(paint, x + dx, 4.35 + dy, 6.525, w_, h_, 0.045, 0, "Attic frame")
                box(dressed, x, 3.9, 6.54, 0.86, 0.08, 0.14, 0.012, "Attic sill")
                box(dressed, x, 4.85, 6.52, 0.86, 0.14, 0.07, 0.012, "Attic lintel")
                mesh("Attic pane", pane, [(x - 0.28, 3.98, 6.515), (x + 0.28, 3.98, 6.515), (x + 0.28, 4.72, 6.515), (x - 0.28, 4.72, 6.515)], [(0, 1, 2, 3)], uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]], cast=False)
    # Porch: two posts, a bench of stone and a little slated hood.
    post = ("enamel", (1.08, 1.03, 0.87))
    for s in (-1, 1):
        x = -0.79 + s * 0.82
        box(dressed, x, 0.1, -4.62, 0.24, 0.2, 0.24, 0.025, "Post stone")
        box(post, x, 1.33, -4.62, 0.11, 2.28, 0.11, 0.012, "Porch post", hit=True)
        beam((x, 2.0, -4.6), (x, 2.42, -4.18), 0.07, 0.07, post, "Porch brace")
        beam((x, 2.0, -4.6), (x - s * 0.4, 2.42, -4.6), 0.07, 0.07, post, "Porch brace")
        box(post, x, 2.52, -4.2, 0.1, 0.12, 0.9, 0.01, "Porch plate")
    box(post, -0.79, 2.52, -4.62, 1.75, 0.12, 0.1, 0.01, "Porch beam")
    box(dressed, -0.79, -0.04, -4.2, 2.0, 0.1, 0.92, 0.025, "Porch step")
    solid((-0.79, -0.05, -4.2), (2.0, 0.1, 0.92))
    with frame(-0.79, 0, 0):
        prism(("barnwood", (1.0, 0.95, 0.85)), [(-0.87, 2.58), (0.87, 2.58), (0, 3.08)], -4.68, -4.63, "Porch gable boards")
        for s in (-1, 1):
            a = atan(0.56 / 0.97)
            for j in range(5):
                f = (j + 0.5) / 5
                for i in range(4):
                    t = jit(SLATE, u(0.85, 1.12))
                    box(tinted("slab", t), s * (1.0 - f * 1.0), 2.57 + f * 0.58 + 0.045, -3.86 - i * 0.24 - (j % 2) * 0.02, 0.25, 0.022, 0.232, 0, "Porch slate",
                        rot=Matrix.Rotation(-s * (a - 0.05), 3, "Z"))
            beam((s * 0.98, 2.55, -4.73), (0, 3.14, -4.73), 0.035, 0.11, post, "Barge board")
        roundbar((0, 3.155, -4.75), (0, 3.155, -3.75), 0.045, ("steel", (0.4, 0.42, 0.45)), n=8, label="Lead ridge")


SLATE = (0.64, 0.8, 0.84)


def slates(x0, x1, ze, ye, zr, yr, seed, moss=True, gauge=0.27):
    """Courses of slates on the slope from the eave line (ze, ye) to the ridge (zr, yr)."""
    rr = Random(seed)
    length = sqrt((zr - ze) ** 2 + (yr - ye) ** 2)
    up = Vector((0, (yr - ye) / length, (zr - ze) / length))
    nrm = Vector((0, abs(zr - ze) / length, (yr - ye) / length * (1 if ze > zr else -1)))
    n = int(length / gauge)
    gauge = length / n
    specs = [tinted("slab", jit(SLATE, f)) for f in (0.82, 0.92, 1.0, 1.08, 1.18)]
    verts, faces, fmat = [], [], []
    start = Vector((0, ye, ze))
    flip = ze < zr
    for j in range(n):
        x = x0 - (j % 2) * 0.16
        while x < x1 - 0.02:
            w = rr.uniform(0.27, 0.38)
            a, b = max(x, x0), min(x + w, x1)
            x += w
            if b - a < 0.04 or rr.random() < 0.008:
                continue
            slip = rr.uniform(0.08, 0.2) if rr.random() < 0.012 else 0.0
            skew = rr.uniform(-0.05, 0.05) if slip else rr.uniform(-0.006, 0.006)
            s0 = start + up * (j * gauge - slip - 0.02)
            s1 = start + up * min(length, (j + 1) * gauge + 0.03 - slip)
            lift0 = nrm * (0.04 + (0.012 if slip else rr.uniform(0, 0.006)))
            lift1 = nrm * 0.022
            th = nrm * 0.014
            pts = [s0 + lift0 + Vector((a + 0.004, 0, 0)) + up * skew, s0 + lift0 + Vector((b - 0.004, 0, 0)) - up * skew,
                   s1 + lift1 + Vector((b - 0.004, 0, 0)), s1 + lift1 + Vector((a + 0.004, 0, 0))]
            pts += [p - th for p in pts]
            base = len(verts)
            verts += [tuple(p) for p in pts]
            fs = [(0, 1, 2, 3), (4, 5, 1, 0), (5, 6, 2, 1), (7, 4, 0, 3)]
            if flip:
                pass
            else:
                fs = [f[::-1] for f in fs]
            m = rr.randrange(5)
            for f in fs:
                faces.append(tuple(base + i for i in f))
                fmat.append(m)
    # Make sure the top of each slate faces out whichever way the slope runs.
    first = [verts[i] for i in faces[0]]
    if newell(first).dot(nrm) < 0:
        faces = [f[::-1] for f in faces]
    mesh("Slates", specs, verts, faces, fmat)
    under = [(x0, ye, ze), (x1, ye, ze), (x1, yr, zr), (x0, yr, zr)]
    quad = [(0, 1, 2, 3)]
    if newell(under).dot(nrm) < 0:
        quad = [(3, 2, 1, 0)]
    mesh("Roof deck", ("barnwood", (0.35, 0.3, 0.26)), under, quad)
    mesh("Roof soffit", ("barnwood", (0.6, 0.55, 0.48)), [tuple(Vector(p) - nrm * 0.07) for p in under], [quad[0][::-1]])
    if moss:
        for _ in range(int((x1 - x0) * 4.5)):
            cx, f = rr.uniform(x0 + 0.1, x1 - 0.1), rr.random() ** 2.2
            c = start + up * (f * length) + nrm * 0.056
            rad = rr.uniform(0.03, 0.13)
            m_ = 7
            pts = [tuple(c + Vector((cx, 0, 0)) + Vector((cos(tau * i / m_), 0, 0)) * rad * rr.uniform(0.5, 1.2) + up * sin(tau * i / m_) * rad * 0.55 * rr.uniform(0.5, 1.3)) for i in range(m_)]
            pts.append(tuple(c + Vector((cx, 0, 0)) + nrm * rad * 0.22))
            fs = [(i, (i + 1) % m_, m_) for i in range(m_)]
            if newell([pts[i] for i in fs[0]]).dot(nrm) < 0:
                fs = [t_[::-1] for t_ in fs]
            mesh("Moss", tinted("soil", jit((0.78, 1.02, 1.12), rr.uniform(0.75, 1.15)), 0.1), pts, fs, sm=1.4)


def chimney(x):
    stone = lambda: tinted("enamel", jit(WW, u(0.88, 1.04)))
    for j in range(13):
        y = RIDGE - 1.25 + j * 0.19
        for dz, w_ in ((-0.34 + (j % 2) * 0.1, 0.52 + (j % 2) * 0.2), (0.26 + (j % 2) * 0.1, 0.68 - (j % 2) * 0.2)):
            box(stone(), x, y + 0.09, dz, 0.66, 0.182, w_ - 0.008, 0.012, "Chimney stone")
    top = RIDGE - 1.25 + 13 * 0.19
    box(dressed, x, top + 0.06, 0, 0.82, 0.12, 1.36, 0.025, "Chimney cap")
    box(dressed, x, top + 0.15, 0, 0.7, 0.07, 1.22, 0.02, "Flaunching")
    for dz, tall in ((-0.3, 0.55), (0.3, 0.44)):
        pot = ("brick", (1.35, 0.75, 0.55))
        revolve([(0.17, 0), (0.16, 0.05), (0.135, 0.09), (0.11, tall - 0.08), (0.14, tall - 0.05), (0.14, tall), (0.1, tall), (0.095, tall - 0.2)], 14, pot, "Chimney pot", at=(x, top + 0.17, dz))
        revolve([(0.095, 0), (0.005, 0)], 10, dark, "Soot", at=(x, top + 0.17 + tall - 0.2, dz))
    solid((x, RIDGE, 0), (0.66, 2.8, 1.2))


def gutter(z, y, x0, x1, s):
    prof = [(0.075 * cos(pi + pi * i / 6), 0.075 * sin(pi + pi * i / 6)) for i in range(7)]
    spec = ("steel", (0.28, 0.3, 0.33))
    for flip, r_ in ((False, 1.0), (True, 0.86)):
        verts = [(x, y + py * r_, z + pz * r_) for x in (x0, x1) for pz, py in prof]
        faces = [(i, i + 7, i + 8, i + 1) for i in range(6)]
        if newell([verts[j] for j in faces[2]])[1] > 0:
            faces = [f[::-1] for f in faces]
        if flip:
            faces = [f[::-1] for f in faces]
        mesh("Gutter", spec, verts, faces, sm=1.2)
    for i, ny in ((0, 1), (6, 1)):
        a_, b_ = prof[i]
        lip = [(x0, y + b_, z + a_), (x1, y + b_, z + a_), (x1, y + b_ * 0.86, z + a_ * 0.86), (x0, y + b_ * 0.86, z + a_ * 0.86)]
        mesh("Gutter lip", spec, lip, [(0, 1, 2, 3) if newell(lip)[1] > 0 else (3, 2, 1, 0)])
    for x in (x0, x1):
        verts = [(x, y + py, z + pz) for pz, py in prof]
        mesh("Stop end", spec, verts, [tuple(range(7))])
        mesh("Stop end", spec, verts, [tuple(range(6, -1, -1))])
    x = x0 + 0.3
    while x < x1:
        box(spec, x, y - 0.078, z, 0.03, 0.012, 0.17, 0, "Gutter bracket")
        x += 0.9
    for x, lean in ((x0 + 0.45, -1), (x1 - 0.45, 1)):
        zw = s * 3.83
        path = [(x, y - 0.06, z), (x, y - 0.22, z), (x, y - 0.55, zw), (x, 0.25, zw), (x, 0.08, zw + s * 0.14)]
        sweep("Downpipe", spec, path, 0.045, 8)
        for yy in (0.6, 1.6, 2.5):
            box(ironwork, x, yy, zw - s * 0.03, 0.13, 0.04, 0.05, 0.006, "Pipe ear")


def cottage_roof():
    section("CottageRoof")
    ze = 4.02
    ye = EAVE - (ze - 3.75) * sin(PITCH) / cos(PITCH) + 0.05
    for s, seed in ((-1, 11), (1, 29)):
        slates(-6.72, 6.72, s * ze, ye, 0, RIDGE + 0.05, seed)
        gutter(s * (ze + 0.05), ye - 0.02, -6.7, 6.7, s)
        box(("enamel", (0.8, 0.77, 0.65)), 0, ye - 0.06, s * (ze - 0.04), 13.3, 0.14, 0.03, 0, "Fascia")
        for x in (-6.72, 6.72):
            beam((x, ye - 0.05, s * ze), (x, RIDGE, 0.0), 0.045, 0.17, ("enamel", (0.9, 0.86, 0.73)), "Barge board")
    x = -6.72
    while x < 6.7:
        w = min(0.45, 6.72 - x)
        if abs(x + w / 2) < 5.85:
            roundbar((x + 0.008, RIDGE + 0.055, 0), (x + w - 0.008, RIDGE + 0.055, 0), 0.1 + u(0, 0.006), ("brick", (0.8, 0.55, 0.45)), n=10, label="Ridge tile")
        x += w
    chimney(-6.25)
    chimney(6.25)
    # Two small dormers light the loft from the landward side.
    tan = sin(PITCH) / cos(PITCH)
    zf = -3.05
    y0 = EAVE + (3.75 + zf) * tan
    for x in (-3.9, 3.6):
        with frame(x, 0, 0):
            top = y0 + 0.82
            back = -3.75 + (top - EAVE) / tan
            for s in (-1, 1):
                pts = [(s * 0.58, y0 - 0.05, zf), (s * 0.58, top, zf), (s * 0.58, top, back + 0.05)]
                mesh("Dormer cheek", ("slab", SLATE), pts, [(0, 1, 2) if newell(pts)[0] * s > 0 else (2, 1, 0)])
            paint = ("enamel", (1.08, 1.03, 0.87))
            box(dark, 0, y0 + 0.4, zf + 0.04, 1.1, 0.8, 0.04, 0, "Dormer dark")
            for dx, dy, w_, h_ in [(-0.53, 0.4, 0.12, 0.84), (0.53, 0.4, 0.12, 0.84), (0, 0.79, 0.96, 0.09), (0, 0.05, 0.96, 0.1), (0, 0.42, 0.035, 0.66), (0, 0.42, 0.96, 0.035)]:
                box(paint, dx, y0 + dy, zf - 0.01, w_, h_, 0.07, 0.008, "Dormer frame")
            mesh("Dormer glass", pane, [(0.47, y0 + 0.1, zf - 0.005), (-0.47, y0 + 0.1, zf - 0.005), (-0.47, y0 + 0.75, zf - 0.005), (0.47, y0 + 0.75, zf - 0.005)], [(0, 1, 2, 3)],
                 uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]], cast=False)
            box(dressed, 0, y0 - 0.02, zf - 0.05, 1.3, 0.06, 0.14, 0.012, "Dormer sill")
            prism(paint, [(-0.6, top), (0.6, top), (0, top + 0.45)], zf - 0.04, zf + 0.02, "Dormer gable")
            ridge = top + 0.47
            zr = -3.75 + (ridge - EAVE) / tan
            for s in (-1, 1):
                a = atan(0.47 / 0.7)
                n_ = int((zr - zf + 0.2) / 0.26)
                for j in range(4):
                    f = (j + 0.5) / 4
                    yy = top - 0.03 + f * 0.49
                    zb = -3.75 + (yy - EAVE) / tan + 0.1
                    z = zf - 0.14
                    while z < zb:
                        d = min(0.3, zb - z)
                        t = jit(SLATE, u(0.85, 1.12))
                        box(tinted("slab", t), s * (0.72 - f * 0.72), yy + 0.04, z + d / 2 + (j % 2) * 0.03, 0.22, 0.022, d - 0.008, 0, "Dormer slate",
                            rot=Matrix.Rotation(-s * (a - 0.05), 3, "Z"))
                        z += d
                beam((s * 0.73, top - 0.07, zf - 0.16), (0, ridge + 0.02, zf - 0.16), 0.035, 0.09, paint, "Dormer barge")
            roundbar((0, ridge + 0.04, zf - 0.18), (0, ridge + 0.04, zr), 0.05, ("steel", (0.4, 0.42, 0.45)), n=8, label="Lead ridge")


# ---------------------------------------------------------------- furnishings

tinmetal = ("steel", (1.05, 1.12, 1.2))
castiron = ("steel", (0.14, 0.15, 0.17))
brasswork = ("enamel", (0.95, 0.66, 0.25))
crockery = ("enamel", (1.75, 1.72, 1.6))
bluerim = ("enamel", (0.1, 0.22, 0.55))
linen = ("cloth", (1.05, 1.02, 0.92))
ticking = ("cloth", (0.8, 0.85, 0.95))
wool = ("cloth", (0.55, 0.2, 0.17))
oilskin = ("hide", (1.35, 0.95, 0.12))
leather = ("hide", (0.55, 0.42, 0.3))
paperw = ("ivory", (1.7, 1.62, 1.35))
ink = ("enamel", (0.05, 0.07, 0.12))
wax = ("enamel", (1.55, 1.42, 1.05))
darkoak = ("oak", (0.75, 0.68, 0.62))
pine = ("oak", (1.5, 1.3, 1.0))


def turned(spec, profile, at, sides=14, name="Turned", sm=0.7):
    return revolve([(r_, y) for r_, y in profile], sides, spec, name, sm=sm, at=at)


def mug(x, y, z, turn=0.0, spec=crockery, fallen=False):
    rot = Matrix.Rotation(pi / 2, 3, "Z") if fallen else None
    at = (x, y + (0.042 if fallen else 0), z)
    revolve([(0.0, 0.004), (0.037, 0.0), (0.042, 0.006), (0.042, 0.092), (0.038, 0.094), (0.035, 0.09), (0.035, 0.012), (0.0, 0.012)], 10, spec, "Enamel mug", at=at, rot=rot)
    revolve([(0.0425, 0.085), (0.0435, 0.09), (0.041, 0.096), (0.036, 0.093)], 10, bluerim, "Mug rim", at=at, rot=rot)
    if not fallen:
        with frame(x, y, z, turn):
            sweep("Mug handle", spec, [(0.038, 0.078, 0), (0.068, 0.072, 0), (0.07, 0.04, 0), (0.038, 0.022, 0)], 0.007, 4, up=(0, 0, 1))


def tin(x, y, z, r_=0.037, h=0.11, col=(1.1, 0.22, 0.14), open_=False, lying=None):
    paper_ = ("enamel", col)
    if lying is not None:
        with frame(x, y + r_, z, lying):
            roundbar((-h / 2, 0, 0), (h / 2, 0, 0), r_, tinmetal, n=9, label="Tin")
            roundbar((-h * 0.36, 0, 0), (h * 0.36, 0, 0), r_ + 0.0012, paper_, n=9, label="Tin label")
        return
    revolve([(0.0, 0), (r_, 0), (r_, h), (r_ - 0.005, h), (r_ - 0.006, h - (0.05 if open_ else 0.004)), (0.0, h - (0.05 if open_ else 0.004))], 9, tinmetal, "Tin", at=(x, y, z))
    revolve([(r_ + 0.0012, 0.018), (r_ + 0.0012, h - 0.018)], 9, paper_, "Tin label", at=(x, y, z))
    if open_:
        with frame(x, y + h, z, u(0, tau)):
            box(tinmetal, r_ * 0.6, 0.028, 0, 0.004, 0.066, 0.055, 0, "Peeled lid", rot=Matrix.Rotation(-0.5, 3, "Z"))


def plate(x, y, z, r_=0.12, tilt=0.0, yaw=0.0):
    """A plate. tilt = pi/2 stands it on edge facing +Z."""
    rot = Matrix.Rotation(yaw, 3, "Y") @ Matrix.Rotation(tilt, 3, "X")
    revolve([(0.0, 0.004), (r_ * 0.6, 0.0), (r_ * 0.68, 0.006), (r_, 0.022), (r_ - 0.006, 0.027), (r_ * 0.66, 0.012), (0.0, 0.01)], 14, crockery, "Plate", at=(x, y, z), rot=rot)
    revolve([(r_ * 0.86, 0.0205), (r_ * 0.78, 0.0168)], 14, bluerim, "Plate band", at=(x, y, z), rot=rot)


def bottle(x, y, z, h=0.28, col=(0.12, 0.32, 0.18)):
    turned(("enamel", col), [(0.0, 0), (0.036, 0.004), (0.038, h * 0.55), (0.03, h * 0.68), (0.013, h * 0.78), (0.012, h * 0.95), (0.016, h * 0.97), (0.012, h), (0.0, h)], (x, y, z), 10, "Bottle")


def candle(x, y, z, h=0.1, lit=False, holder=True):
    if holder:
        turned(brasswork, [(0.0, 0.006), (0.055, 0.0), (0.066, 0.012), (0.06, 0.016), (0.02, 0.01), (0.017, 0.035), (0.022, 0.04), (0.019, 0.042), (0.0, 0.04)], (x, y, z), 9, "Candle holder")
        sweep("Holder loop", brasswork, [(x + 0.055, y + 0.012, z), (x + 0.09, y + 0.03, z), (x + 0.06, y + 0.045, z), (x + 0.045, y + 0.014, z)], 0.005, 5, up=(0, 0, 1))
        y += 0.04
    turned(wax, [(0.0, 0), (0.019, 0), (0.018, h * 0.85), (0.02, h * 0.93), (0.016, h), (0.009, h - 0.006), (0.0, h - 0.008)], (x, y, z), 10, "Candle")
    for i in range(4):
        a = u(0, tau)
        d = u(0.015, h * 0.6)
        sweep("Wax run", wax, [(x + 0.0185 * sin(a), y + h, z + 0.0185 * cos(a)), (x + 0.02 * sin(a), y + h - d, z + 0.02 * cos(a))], [0.0035, 0.0055], 5)
    roundbar((x, y + h - 0.008, z), (x + 0.003, y + h + 0.01, z), 0.0018, dark, n=4, label="Wick")
    if lit:
        f = turned(glow, [(0.0, 0), (0.008, 0.008), (0.009, 0.018), (0.005, 0.032), (0.0, 0.048)], (x + 0.002, y + h + 0.006, z), 8, "Flame", 1.4)
        f["cast"] = False


def hurricane(x, y, z):
    paint_ = ("enamel", (0.65, 0.12, 0.09))
    turned(paint_, [(0.0, 0), (0.078, 0), (0.082, 0.012), (0.068, 0.02), (0.075, 0.045), (0.072, 0.065), (0.04, 0.078), (0.03, 0.095), (0.042, 0.1), (0.042, 0.112), (0.0, 0.112)], (x, y, z), 18, "Lamp font")
    g = turned(glow, [(0.0, 0.135), (0.008, 0.14), (0.013, 0.158), (0.008, 0.18), (0.0, 0.2)], (x, y, z), 8, "Lamp flame", 1.4)
    g["cast"] = False
    o = turned(pane, [(0.035, 0.113), (0.056, 0.14), (0.062, 0.17), (0.05, 0.215), (0.032, 0.25)], (x, y, z), 16, "Globe", 1.2)
    o["cast"] = False
    turned(paint_, [(0.036, 0.248), (0.05, 0.255), (0.046, 0.268), (0.028, 0.272), (0.028, 0.29), (0.052, 0.3), (0.046, 0.308), (0.012, 0.318), (0.0, 0.318)], (x, y, z), 16, "Lamp chimney")
    for s in (-1, 1):
        sweep("Lamp tube", paint_, [(x + s * 0.06, y + 0.05, z), (x + s * 0.098, y + 0.09, z), (x + s * 0.098, y + 0.24, z), (x + s * 0.07, y + 0.285, z), (x + s * 0.035, y + 0.29, z)], 0.0085, 8, up=(0, 0, 1))
    for yy, rr in ((0.155, 0.068), (0.205, 0.062)):
        sweep("Globe guard", tinmetal, circle_at(x, y + yy, z, rr, 18), 0.0025, 4, caps=(False, False))
    sweep("Bail", tinmetal, [(x + 0.098, y + 0.22, z), (x + 0.11, y + 0.33, z + 0.01), (x + 0.05, y + 0.4, z + 0.015), (x - 0.05, y + 0.4, z + 0.015), (x - 0.11, y + 0.33, z + 0.01), (x - 0.098, y + 0.22, z)], 0.003, 5, up=(0, 0, 1))
    box(tinmetal, x + 0.082, y + 0.108, z, 0.028, 0.006, 0.006, 0, "Wick knob")


def circle_at(x, y, z, radius, n):
    return [(x + radius * sin(tau * i / n), y, z + radius * cos(tau * i / n)) for i in range(n + 1)]


def chair_frame(spec=darkoak):
    """A spindle-back kitchen chair built standing, seat at 0.45."""
    for sx in (-1, 1):
        lathe("Front leg", spec, (sx * 0.19, 0.44, 0.17), (sx * 0.215, 0.0, 0.2), [(0, 0.02), (0.15, 0.024), (0.2, 0.017), (0.5, 0.022), (0.9, 0.016), (1, 0.012)], 8)
        sweep("Back leg", spec, [(sx * 0.215, 0.0, -0.23), (sx * 0.19, 0.45, -0.18), (sx * 0.19, 0.7, -0.2), (sx * 0.2, 0.93, -0.255)], [0.015, 0.023, 0.019, 0.016], 8)
        roundbar((sx * 0.205, 0.17, 0.187), (sx * 0.205, 0.17, -0.21), 0.011, spec, n=6, label="Stretcher")
    roundbar((-0.205, 0.19, 0.0), (0.205, 0.19, 0.0), 0.011, spec, n=6, label="Stretcher")
    prism_pts = [(-0.22, 0.215), (0.22, 0.215), (0.205, -0.2), (-0.205, -0.2)]
    with frame(0, 0.45, 0, 0):
        mesh("Seat", spec, [(x, 0.022, z) for x, z in prism_pts] + [(x, -0.022, z) for x, z in prism_pts],
             [(0, 1, 2, 3), (7, 6, 5, 4), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)])
    for i in range(4):
        x = -0.11 + i * 0.073
        lathe("Back spindle", spec, (x, 0.47, -0.185), (x, 0.86, -0.238), [(0, 0.008), (0.45, 0.012), (1, 0.007)], 6)
    sweep("Crest rail", spec, [(-0.215, 0.875, -0.242), (-0.1, 0.89, -0.262), (0.1, 0.89, -0.262), (0.215, 0.875, -0.242)], 0.035, 8, squash=0.35, up=(0, 1, 0))


def fallen_chair(x, z, yaw):
    """Tipped over backwards: legs in the air."""
    import bpy

    with frame(x, 0, z, yaw):
        start = set(group_objects())
        chair_frame()
        tip = Matrix.Rotation(-pi / 2, 4, "X")
        # Rotate the finished chair about its own floor line so the back lies on the boards.
        new = [o for o in group_objects() if o not in start]
        world = k.to_blender @ k.basis @ tip @ k.basis.inverted() @ k.to_blender.inverted()
        lift = Matrix.Translation((0, 0, 0.275))
        for o in new:
            o.matrix_world = lift @ world @ o.matrix_world
        solid((0, 0.2, -0.42), (0.46, 0.4, 0.95))


def group_objects():
    return list(k.group.objects)


def cloth_sheet(spec, x0, x1, z0, z1, y, rumple, drop=0.05, nx=18, nz=12, name="Blanket", seed=3):
    rr = Random(seed)
    waves = [(rr.uniform(4, 14), rr.uniform(4, 14), rr.uniform(0, 6), rr.uniform(0.3, 1.0)) for _ in range(4)]
    verts, faces = [], []
    for j in range(nz + 1):
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx + rr.uniform(-0.012, 0.012)
            z = z0 + (z1 - z0) * j / nz + rr.uniform(-0.012, 0.012)
            h = sum(a * sin(x * fx + z * fz * 0.6 + p) * sin(z * fz - x * 1.7 + p) for fx, fz, p, a in waves) / 2.2
            yy = y + max(-0.2, h) * rumple
            if i in (0, nx) or j in (0, nz):
                yy -= drop
            verts.append((x, yy, z))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + nx + 1, a + nx + 2, a + 1))
    mesh(name, spec, verts, faces, sm=1.3)


def mattress(x, z, yaw):
    with frame(x, 0, z, yaw):
        rounded("Mattress", ticking, (0, 0.09, 0), (1.85, 0.17, 0.82), 0.06, 3)
        for i in range(13):
            for zz in (-0.412, 0.412):
                box(("cloth", (0.25, 0.3, 0.5)), -0.78 + i * 0.13, 0.09, zz, 0.014, 0.1, 0.003, 0, "Ticking stripe")
        for i in range(4):
            for j in (-1, 1):
                bolt((-0.6 + i * 0.4, 0.176, j * 0.18), 0.02, (0, 1, 0), ("cloth", (0.3, 0.33, 0.45)))
        cloth_sheet(wool, -0.25, 0.98, -0.52, 0.47, 0.2, 0.055, 0.15, seed=9)
        cloth_sheet(linen, -0.36, -0.14, -0.5, 0.45, 0.215, 0.05, 0.05, 6, 12, "Turned sheet", 4)
        rounded("Pillow", linen, (-0.66, 0.225, 0.02), (0.38, 0.12, 0.58), 0.058, 3, rot=Matrix.Rotation(0.07, 3, "Z"))
        solid((0, 0.09, 0), (1.85, 0.18, 0.82))


def cupboard_door(x, y, z, w, h, spec, hinge_left=True):
    box(spec, x, y, z, w, h, 0.022, 0.004, "Cupboard door")
    for dy, ww, hh in [(h / 2 - 0.035, w, 0.07), (-h / 2 + 0.035, w, 0.07)]:
        box(spec, x, y + dy, z + 0.014, ww, hh, 0.012, 0.004, "Door rail")
    for s in (-1, 1):
        box(spec, x + s * (w / 2 - 0.03), y, z + 0.014, 0.06, h - 0.14, 0.012, 0.004, "Door stile")
    lathe("Knob", brasswork, (x + (w / 2 - 0.05) * (1 if hinge_left else -1), y, z + 0.018), (x + (w / 2 - 0.05) * (1 if hinge_left else -1), y, z + 0.048), [(0, 0.007), (0.6, 0.017), (1, 0.005)], 8)


def dresser():
    """Built facing +Z, back at z = 0."""
    green = ("enamel", (0.5, 0.72, 0.6))
    w = 1.6
    box(green, 0, 0.05, 0.24, w - 0.08, 0.1, 0.4, 0.006, "Plinth")
    box(green, 0, 0.5, 0.235, w, 0.8, 0.43, 0.008, "Carcass")
    box(pine, 0, 0.92, 0.25, w + 0.07, 0.038, 0.52, 0.008, "Worktop")
    for i in (-1, 0, 1):
        cupboard_door(i * 0.51, 0.4, 0.455, 0.47, 0.5, green, i < 1)
        box(green, i * 0.51, 0.78, 0.46, 0.47, 0.17, 0.02, 0.005, "Drawer front")
        for s in (-1, 1):
            lathe("Knob", brasswork, (i * 0.51 + s * 0.13, 0.78, 0.47), (i * 0.51 + s * 0.13, 0.78, 0.498), [(0, 0.007), (0.6, 0.016), (1, 0.005)], 8)
    for s in (-1, 1):
        prism_pts = [(0.0, 0.93), (0.3, 0.93), (0.3, 1.05), (0.19, 1.2), (0.19, 2.05), (0.0, 2.05)]
        with frame(s * (w / 2 - 0.016), 0, 0, -pi / 2):
            prism(green, prism_pts, -0.016, 0.016, "Dresser side")
    for i in range(10):
        box(green, -w / 2 + 0.08 + i * 0.16, 1.49, 0.012, 0.154, 1.12, 0.014, 0.003, "Backboard")
    box(green, 0, 2.07, 0.13, w + 0.09, 0.07, 0.27, 0.012, "Cornice")
    for y in (1.3, 1.7):
        box(green, 0, y, 0.11, w - 0.05, 0.024, 0.19, 0.004, "Shelf")
        roundbar((-w / 2 + 0.03, y + 0.06, 0.19), (w / 2 - 0.03, y + 0.06, 0.19), 0.008, green, n=6, label="Plate rail")
    for i, x in enumerate((-0.6, -0.34, -0.08, 0.18)):
        plate(x, 1.44, 0.06, 0.122, pi / 2 - 0.16)
    plate(0.45, 1.313, 0.11, 0.1)
    plate(0.45, 1.34, 0.11, 0.1)
    for x in (-0.55, -0.22, 0.45):
        plate(x, 1.82, 0.055, 0.1, pi / 2 - 0.2)
    for x in (-0.5, -0.3, -0.1, 0.1, 0.3):
        roundbar((x, 1.69, 0.17), (x, 1.66, 0.19), 0.004, brasswork, n=5, label="Cup hook")
        if x != 0.1:
            mug(x, 1.565, 0.19, pi / 2)
    turned(crockery, [(0.0, 0), (0.055, 0.004), (0.085, 0.07), (0.07, 0.15), (0.045, 0.18), (0.058, 0.22), (0.05, 0.22), (0.04, 0.185), (0.0, 0.18)], (0.64, 0.94, 0.2), 16, "Jug")
    sweep("Jug handle", crockery, [(0.71, 1.13, 0.2), (0.75, 1.11, 0.2), (0.755, 1.04, 0.2), (0.72, 0.99, 0.2)], 0.011, 6, up=(0, 0, 1))
    for i, (x, z) in enumerate([(-0.62, 0.2), (-0.53, 0.3), (-0.45, 0.17), (-0.58, 0.39)]):
        tin(x, 0.939, z, col=[(1.1, 0.22, 0.14), (0.2, 0.45, 0.25), (0.15, 0.25, 0.65), (1.3, 0.9, 0.2)][i])
    tin(-0.55, 1.049, 0.23, col=(0.2, 0.45, 0.25))
    tin(0.0, 0.939, 0.34, open_=True)
    tin(0.19, 0.939, 0.38, lying=0.4)
    for x in (-0.15, -0.06, 0.04):
        tin(x, 1.313, 0.11, 0.04, 0.13, (u(0.3, 1.3), u(0.3, 0.8), 0.25))
    solid((0, 0.47, 0.25), (w + 0.07, 0.94, 0.52))
    solid((0, 1.5, 0.11), (w, 1.2, 0.22))


def cooking_range():
    """Built facing +Z, back at z = 0, 1.35 wide."""
    black_ = castiron
    box(("slab", (0.9, 0.85, 0.8)), 0, 0.035, 0.42, 1.65, 0.07, 0.86, 0.015, "Hearth stone")
    box(black_, 0, 0.47, 0.33, 1.3, 0.72, 0.56, 0.012, "Range body")
    box(black_, 0, 0.1, 0.33, 1.24, 0.06, 0.52, 0.01, "Range base")
    box(black_, 0, 0.855, 0.34, 1.38, 0.05, 0.66, 0.01, "Hob plate")
    for x, r_ in ((-0.4, 0.14), (0.02, 0.12), (0.42, 0.13)):
        for rr_ in (r_, r_ * 0.55):
            sweep("Hotplate ring", ("steel", (0.3, 0.3, 0.32)), circle_at(x, 0.884, 0.34, rr_, 16), 0.007, 4, caps=(False, False))
        box(black_, x, 0.887, 0.34, 0.07, 0.012, 0.014, 0.003, "Lifter slot")
    for x in (-0.42, 0.42):
        box(black_, x, 0.47, 0.622, 0.42, 0.5, 0.022, 0.014, "Oven door")
        box(("steel", (0.24, 0.24, 0.26)), x, 0.47, 0.636, 0.32, 0.38, 0.008, 0.01, "Door panel")
        for y in (0.32, 0.62):
            box(("steel", (0.5, 0.5, 0.52)), x - 0.19 * (1 if x < 0 else -1), y, 0.64, 0.1, 0.032, 0.012, 0.004, "Oven hinge")
        roundbar((x + (0.1 if x < 0 else -0.1), 0.47, 0.645), (x + (0.1 if x < 0 else -0.1), 0.47, 0.69), 0.011, brasswork, n=8, label="Latch post")
        roundbar((x + (0.06 if x < 0 else -0.06), 0.47, 0.69), (x + (0.16 if x < 0 else -0.16), 0.45, 0.69), 0.014, brasswork, n=8, label="Latch")
    box(black_, 0, 0.6, 0.622, 0.34, 0.24, 0.02, 0.008, "Fire door")
    for i in range(5):
        box(dark, -0.1 + i * 0.05, 0.6, 0.634, 0.022, 0.13, 0.004, 0, "Fire bars")
    box(black_, 0, 0.3, 0.622, 0.34, 0.2, 0.02, 0.008, "Ash door")
    lathe("Damper knob", brasswork, (0, 0.3, 0.63), (0, 0.3, 0.665), [(0, 0.008), (0.6, 0.022), (1, 0.008)], 10)
    roundbar((-0.68, 0.79, 0.73), (0.68, 0.79, 0.73), 0.013, brasswork, n=10, label="Towel rail")
    for x in (-0.66, 0, 0.66):
        roundbar((x, 0.79, 0.73), (x, 0.84, 0.66), 0.01, brasswork, n=8, label="Rail bracket")
    drape(linen, 0.3, 0.55, 0.805, 0.42, 0.75, 2)
    lathe("Stove pipe", black_, (0.42, 0.88, 0.14), (0.42, 1.85, 0.14), [(0, 0.085), (0.03, 0.07), (0.97, 0.07), (1, 0.085)], 14)
    # Kettle and a stockpot left on the hob.
    turned(("steel", (0.5, 0.42, 0.35)), [(0.0, 0), (0.1, 0), (0.125, 0.03), (0.12, 0.11), (0.085, 0.15), (0.05, 0.16), (0.05, 0.17), (0.0, 0.18)], (-0.4, 0.89, 0.34), 18, "Kettle")
    sweep("Spout", ("steel", (0.5, 0.42, 0.35)), [(-0.3, 0.93, 0.34), (-0.22, 0.99, 0.34), (-0.19, 1.06, 0.34)], [0.028, 0.018, 0.012], 8, up=(0, 0, 1))
    sweep("Kettle handle", castiron, [(-0.47, 1.04, 0.34), (-0.47, 1.14, 0.34), (-0.33, 1.14, 0.34), (-0.33, 1.04, 0.34)], 0.011, 8, up=(0, 0, 1))
    turned(("enamel", (0.1, 0.16, 0.3)), [(0.0, 0), (0.13, 0), (0.135, 0.17), (0.145, 0.175), (0.13, 0.18), (0.125, 0.17), (0.12, 0.03), (0.0, 0.03)], (0.02, 0.89, 0.34), 18, "Stockpot")
    solid((0, 0.45, 0.36), (1.4, 0.9, 0.72))


def chimney_breast(opening_w, opening_h, mantel_y, spec, depth=0.4):
    """Facing +Z, back on the wall at z = 0, 2.1 wide."""
    w = 2.1
    for s in (-1, 1):
        pw = (w - opening_w) / 2
        box(spec, s * (w - pw) / 2, CEIL / 2, depth / 2, pw, CEIL, depth, 0.012, "Chimney breast", 0.35, True)
    box(spec, 0, (CEIL + opening_h) / 2, depth / 2, opening_w, CEIL - opening_h, depth, 0, "Chimney breast", 0.35)
    box(dark, 0, opening_h / 2, 0.006, opening_w, opening_h, 0.012, 0, "Soot back")
    box(darkoak, 0, opening_h + 0.08, depth + 0.012, opening_w + 0.3, 0.16, 0.05, 0.012, "Bressumer")
    box(darkoak, 0, mantel_y, depth + 0.08, w - 0.2, 0.05, 0.2, 0.012, "Mantel shelf")
    for s in (-1, 1):
        prism_pts = [(0.0, mantel_y - 0.19), (0.15, mantel_y - 0.025), (0.0, mantel_y - 0.025)]
        with frame(s * 0.75, 0, depth, -pi / 2):
            prism(darkoak, prism_pts, -0.025, 0.025, "Mantel bracket")


def grate():
    for i in range(7):
        x = -0.27 + i * 0.09
        sweep("Grate bar", castiron, [(x, 0.28, 0.38), (x, 0.13, 0.4), (x, 0.11, 0.1)], 0.011, 6, up=(1, 0, 0))
    for y in (0.29, 0.21):
        roundbar((-0.3, y, 0.385), (0.3, y, 0.385), 0.012, castiron, n=6, label="Grate rail")
    for s in (-1, 1):
        lathe("Fire dog", castiron, (s * 0.31, 0.0, 0.39), (s * 0.31, 0.42, 0.39), [(0, 0.04), (0.2, 0.018), (0.8, 0.014), (0.86, 0.032), (0.93, 0.02), (1, 0.004)], 10)
    for i in range(34):
        x, z = u(-0.26, 0.26), u(0.12, 0.36)
        a = u(0, tau)
        t = tinted("enamel", (0.45, 0.43, 0.4) if i % 3 else (0.05, 0.045, 0.04), 0.01)
        box(t, x, 0.02 + u(0, 0.02) + (0.11 if i % 4 == 0 else 0), z, u(0.03, 0.09), u(0.012, 0.035), u(0.03, 0.06), 0, "Ash and cinders", rot=Matrix.Rotation(a, 3, "Y"))
    roundbar((-0.2, 0.15, 0.2), (0.18, 0.17, 0.3), 0.035, ("barnwood", (0.12, 0.09, 0.08)), n=7, label="Burnt log")
    for x in (-0.42, -0.5):
        roundbar((x, 0.02, 0.56), (x - 0.02, 0.62, 0.41), 0.007, castiron, n=6, label="Fire iron")
        sweep("Iron loop", brasswork, circle_at(x - 0.02, 0.645, 0.41, 0.022, 10), 0.005, 4, caps=(False, False))


def sink():
    """Belfast sink on brick piers, facing +Z, back at z = 0."""
    for s in (-1, 1):
        for j in range(8):
            box(tinted("brick", (1.0, 0.95, 0.9)), s * 0.36, 0.045 + j * 0.082, 0.25, 0.13, 0.078, 0.44, 0.006, "Pier brick")
    white_ = crockery
    for x, z, w, d in [(0, 0.035, 0.92, 0.06), (0, 0.47, 0.92, 0.06), (-0.43, 0.25, 0.06, 0.38), (0.43, 0.25, 0.06, 0.38)]:
        rounded("Belfast sink", white_, (x, 0.785, z), (w, 0.25, d), 0.025, 1)
    box(("enamel", (1.3, 1.28, 1.15)), 0, 0.68, 0.25, 0.82, 0.04, 0.4, 0, "Sink floor")
    roundbar((0.1, 0.7, 0.25), (0.1, 0.705, 0.25), 0.03, tinmetal, n=10, label="Waste")
    lathe("Waste pipe", ("steel", (0.55, 0.6, 0.55)), (0.1, 0.66, 0.25), (0.1, 0.05, 0.25), [(0, 0.025), (1, 0.025)], 10)
    sweep("Tap", brasswork, [(-0.08, 1.06, 0.0), (-0.08, 1.06, 0.13), (-0.08, 1.0, 0.15)], 0.016, 8, up=(1, 0, 0))
    roundbar((-0.08, 1.06, 0.07), (-0.08, 1.11, 0.07), 0.009, brasswork, n=8, label="Tap spindle")
    box(brasswork, -0.08, 1.115, 0.07, 0.08, 0.012, 0.014, 0.004, "Tap handle")
    for i in range(9):
        box(pine, 0.49 + i * 0.052, 0.905 + i * 0.002, 0.25, 0.042, 0.022, 0.48, 0.005, "Draining slat")
    for x in (0.5, 0.9):
        beam((x, 0.0, 0.44), (x, 0.9, 0.44), 0.045, 0.045, pine, "Drainer leg")
    plate(0.62, 0.92, 0.25, 0.11)
    plate(0.625, 0.944, 0.245, 0.11)
    mug(0.82, 0.928, 0.2, 0, fallen=True)
    plate(-0.12, 0.71, 0.24, 0.11, 0.08)
    mug(-0.27, 0.7, 0.2, 2.1)
    solid((0.23, 0.46, 0.25), (1.42, 0.92, 0.5))


def wall_clock(r_=0.19):
    """Facing +Z, back at z = 0."""
    roundbar((0, 0, 0), (0, 0, 0.07), r_, darkoak, n=28, label="Clock case")
    sweep("Bezel", brasswork, [(r_ * 0.86 * sin(tau * i / 28), r_ * 0.86 * cos(tau * i / 28), 0.072) for i in range(29)][::2] + [(0, r_ * 0.86, 0.072)], r_ * 0.07, 5, caps=(False, False), up=(0, 0, 1))
    roundbar((0, 0, 0.069), (0, 0, 0.072), r_ * 0.83, paperw, n=28, label="Clock face")
    for i in range(12):
        a = i * tau / 12
        box(ink, sin(a) * r_ * 0.68, cos(a) * r_ * 0.68, 0.0735, 0.008, r_ * (0.16 if i % 3 == 0 else 0.09), 0.002, 0, "Numeral", rot=Matrix.Rotation(-a, 3, "Z"))
    for a, ln, w in ((-1.0, 0.42, 0.012), (2.55, 0.66, 0.008)):
        box(ink, sin(a) * r_ * ln / 2, cos(a) * r_ * ln / 2, 0.077, w, r_ * ln, 0.003, 0, "Clock hand", rot=Matrix.Rotation(-a, 3, "Z"))
    roundbar((0, 0, 0.073), (0, 0, 0.082), 0.012, brasswork, n=8, label="Arbor")


def sheet(x, y, w, h, z=0.0, kind="table", yaw=0.0):
    """A printed sheet on a wall, facing +Z: tide tables and charts, drawn in ink strips."""
    box(paperw, x, y, z + 0.003, w, h, 0.004, 0, "Paper")
    zi = z + 0.0062
    line = lambda x0, y0, x1, y1, t=0.0035, col=ink: mesh("Ink", col, [(x0, y0 - t / 2, zi), (x1, y1 - t / 2, zi), (x1, y1 + t / 2, zi), (x0, y0 + t / 2, zi)], [(0, 1, 2, 3)], cast=False)
    if kind == "table":
        line(x - w * 0.3, y + h * 0.4, x + w * 0.3, y + h * 0.4, 0.022)
        for j in range(9):
            yy = y + h * 0.27 - j * h * 0.078
            line(x - w * 0.42, yy, x + w * 0.42, yy, 0.0018)
            for c in range(5):
                xx = x - w * 0.38 + c * w * 0.17
                line(xx, yy - h * 0.034, xx + u(w * 0.06, w * 0.11), yy - h * 0.034, 0.009)
        for c in range(6):
            xx = x - w * 0.42 + c * w * 0.168
            line(xx, y - h * 0.44, xx + 0.0025, y + h * 0.3, 0.001)
    else:
        sea = ("enamel", (0.45, 0.65, 0.75))
        rr = Random(int(w * 991 + x * 77))
        for i in range(10):
            line(x - w / 2 + 0.02 + i * (w - 0.04) / 9, y - h / 2 + 0.02, x - w / 2 + 0.0215 + i * (w - 0.04) / 9, y + h / 2 - 0.02, 0.0012, sea)
        for j in range(7):
            yy = y - h / 2 + 0.02 + j * (h - 0.04) / 6
            line(x - w / 2 + 0.02, yy, x + w / 2 - 0.02, yy, 0.0012, sea)
        for c, amp in enumerate((0.0, 0.05, 0.1, 0.17)):
            py = None
            for i in range(25):
                xx = x - w / 2 + 0.03 + i * (w - 0.06) / 24
                yy = y + h * 0.2 - amp * h * 1.6 + h * 0.1 * sin(i * 0.55 + c) + rr.uniform(-0.008, 0.008)
                yy = max(y - h * 0.46, min(y + h * 0.46, yy))
                if py:
                    line(px, py, xx, yy, 0.006 if c == 0 else 0.002, ink if c == 0 else sea)
                px, py = xx, yy
        for _ in range(60):
            xx, yy = x + rr.uniform(-0.44, 0.44) * w, y + rr.uniform(-0.45, 0.15) * h
            line(xx, yy, xx + rr.uniform(0.008, 0.018), yy, 0.006)
        sweep("Compass rose", ("enamel", (0.6, 0.15, 0.1)), [(x + w * 0.28 + 0.07 * sin(tau * i / 20), y - h * 0.22 + 0.07 * cos(tau * i / 20), zi) for i in range(21)], 0.0015, 3, caps=(False, False), up=(0, 0, 1))
    for sx in (-1, 1):
        for sy in (-1, 1):
            bolt((x + sx * (w / 2 - 0.015), y + sy * (h / 2 - 0.015), z + 0.005), 0.008, (0, 0, 1), brasswork)


def coat(x, y, z, spec=oilskin, seed=1):
    """An oilskin hung by its collar on a hook, facing +Z."""
    rr = Random(seed)
    rows = [(0.0, 0.045, 0.03), (-0.07, 0.17, 0.07), (-0.16, 0.235, 0.085), (-0.4, 0.2, 0.08), (-0.7, 0.22, 0.085), (-1.0, 0.255, 0.075), (-1.08, 0.25, 0.07)]
    n = 18
    verts, faces = [], []
    for j, (dy, hw, hd) in enumerate(rows):
        for i in range(n):
            a = tau * i / n
            fold = 1 + 0.18 * sin(a * 5 + seed) * min(1, -dy * 1.6)
            verts.append((x + hw * sin(a) * fold + rr.uniform(-0.008, 0.008), y + dy + rr.uniform(-0.01, 0.01), z + 0.09 + hd * cos(a) * fold))
    for j in range(len(rows) - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            faces.append((a, a + n, b + n, b))
    faces.append(tuple(range(n)))
    mesh("Oilskin", spec, verts, faces, sm=1.1)
    mesh("Coat lining", ("hide", (0.25, 0.2, 0.08)), [verts[(len(rows) - 1) * n + i] for i in range(n)], [tuple(range(n - 1, -1, -1))])
    for s in (-1, 1):
        sweep("Sleeve", spec, [(x + s * 0.19, y - 0.14, z + 0.09), (x + s * 0.27, y - 0.45, z + 0.1), (x + s * 0.265, y - 0.76, z + 0.13)], [0.065, 0.055, 0.045], 10)
    sweep("Collar", spec, [(x - 0.09, y - 0.05, z + 0.14), (x, y - 0.11, z + 0.175), (x + 0.09, y - 0.05, z + 0.14)], 0.028, 6, squash=0.4, up=(0, 0, 1))
    sweep("Storm flap", spec, [(x + 0.02, y - 0.12, z + 0.175), (x + 0.02, y - 1.05, z + 0.168)], 0.022, 6, squash=0.3, up=(0, 0, 1))
    for i in range(4):
        bolt((x + 0.02, y - 0.25 - i * 0.2, z + 0.184), 0.016, (0, 0, 1), dark and castiron)


def hook(x, y, z):
    sweep("Coat hook", brasswork, [(x, y - 0.03, z), (x, y - 0.02, z + 0.06), (x, y + 0.035, z + 0.085)], 0.008, 6, up=(1, 0, 0))


def boot(x, z, yaw, fallen=False):
    rubber_ = ("enamel", (0.05, 0.06, 0.055))
    with frame(x, 0, z, yaw):
        if fallen:
            sweep("Boot leg", rubber_, [(-0.3, 0.07, 0), (-0.06, 0.06, 0), (0.0, 0.055, 0.02)], [0.07, 0.058, 0.055], 12)
            sweep("Boot foot", rubber_, [(0.0, 0.055, 0.02), (0.02, 0.06, 0.12), (0.02, 0.055, 0.19)], [0.055, 0.056, 0.04], 10, up=(1, 0, 0))
        else:
            sweep("Boot leg", rubber_, [(0, 0.08, 0), (0, 0.18, -0.005), (0, 0.38, -0.012)], [0.054, 0.052, 0.068], 12)
            sweep("Boot foot", rubber_, [(0, 0.06, -0.035), (0, 0.055, 0.08), (0, 0.047, 0.165)], [0.055, 0.056, 0.042], 12, up=(1, 0, 0))
            sweep("Boot top", rubber_, circle_at(0, 0.38, -0.012, 0.068, 14), 0.008, 5, caps=(False, False))
            box(rubber_, 0, 0.012, 0.055, 0.12, 0.024, 0.27, 0.008, "Boot sole")


def desk():
    """Facing -Z (the sitter looks towards +Z), back edge at z = 0."""
    box(darkoak, 0, 0.742, -0.33, 1.9, 0.04, 0.66, 0.008, "Desk top")
    box(("hide", (0.2, 0.42, 0.25)), 0.05, 0.764, -0.36, 1.0, 0.005, 0.44, 0.002, "Desk leather")
    for x in (-0.66,):
        box(darkoak, x, 0.38, -0.33, 0.46, 0.68, 0.58, 0.008, "Pedestal")
        for j in range(3):
            box(darkoak, x, 0.17 + j * 0.21, -0.63, 0.41, 0.18, 0.018, 0.006, "Drawer front")
            box(brasswork, x, 0.19 + j * 0.21, -0.645, 0.1, 0.018, 0.018, 0.005, "Drawer pull")
    for z in (-0.6, -0.06):
        lathe("Desk leg", darkoak, (0.89, 0.72, z), (0.89, 0.0, z), [(0, 0.035), (0.12, 0.035), (0.15, 0.024), (0.9, 0.018), (0.95, 0.028), (1, 0.02)], 10)
    box(darkoak, 0.23, 0.68, -0.05, 1.3, 0.09, 0.022, 0.004, "Modesty rail")
    solid((0, 0.38, -0.33), (1.9, 0.76, 0.66))


def radio():
    """Marine set facing +Z, standing on y = 0."""
    case = ("enamel", (0.22, 0.3, 0.3))
    face_ = ("steel", (0.18, 0.2, 0.22))
    rounded("Radio case", case, (0, 0.19, 0), (0.62, 0.36, 0.3), 0.02, 2)
    box(face_, 0, 0.19, 0.152, 0.57, 0.31, 0.008, 0.003, "Front panel")
    for x in (-0.27, 0.27):
        for y in (0.055, 0.325):
            bolt((x, y, 0.156), 0.008, (0, 0, 1), tinmetal)
    # Frequency dial in a bezel, with its scale and pointer.
    box(brasswork, -0.09, 0.255, 0.16, 0.3, 0.11, 0.01, 0.006, "Dial bezel")
    box(paperw, -0.09, 0.255, 0.167, 0.27, 0.085, 0.004, 0, "Dial scale")
    for i in range(21):
        box(ink, -0.215 + i * 0.0125, 0.268 - (0.004 if i % 5 else 0), 0.17, 0.002, 0.018 + (0.01 if i % 5 == 0 else 0), 0.002, 0, "Scale mark")
    box(("enamel", (1.0, 0.1, 0.05)), -0.135, 0.255, 0.171, 0.003, 0.075, 0.002, 0, "Pointer")
    for x, y, r_ in [(-0.19, 0.12, 0.035), (-0.08, 0.12, 0.024), (0.0, 0.12, 0.024), (0.12, 0.26, 0.045), (0.22, 0.26, 0.026)]:
        lathe("Radio knob", dark, (x, y, 0.155), (x, y, 0.19), [(0, r_ * 1.15), (0.2, r_), (0.85, r_ * 0.9), (1, r_ * 0.5)], 14)
        box(paperw, x, y + r_ * 0.55, 0.191, 0.004, r_ * 0.55, 0.003, 0, "Knob line")
        box(tinmetal, x, y - r_ - 0.018, 0.158, r_ * 2.2, 0.012, 0.002, 0, "Name plate")
    for i in range(7):
        box(dark, 0.17, 0.07 + i * 0.018, 0.158, 0.16, 0.007, 0.004, 0, "Speaker slot")
    for i, x in enumerate((0.05, 0.085)):
        roundbar((x, 0.19, 0.155), (x, 0.19, 0.168), 0.011, tinmetal, n=10, label="Switch boss")
        roundbar((x, 0.19, 0.168), (x + 0.004, 0.19 + (0.026 if i else -0.026), 0.19), 0.005, tinmetal, n=6, label="Toggle")
    for x in (-0.24, 0.24):
        sweep("Carry handle", tinmetal, [(x, 0.37, -0.07), (x, 0.41, -0.05), (x, 0.41, 0.05), (x, 0.37, 0.07)], 0.009, 6, up=(1, 0, 0))
    sweep("Aerial lead", dark, [(0.2, 0.37, -0.1), (0.24, 0.55, -0.14), (0.3, 0.9, -0.15), (0.3, 1.7, -0.15)], 0.006, 5)
    # Microphone on its stand, and the headphones thrown down.
    turned(castiron, [(0.0, 0), (0.06, 0), (0.055, 0.015), (0.015, 0.025), (0.01, 0.12), (0.0, 0.12)], (0.42, 0, 0.16), 14, "Microphone stand")
    lathe("Microphone", tinmetal, (0.42, 0.14, 0.14), (0.42, 0.165, 0.2), [(0, 0.012), (0.3, 0.036), (0.8, 0.034), (1, 0.02)], 14)
    sweep("Mic lead", dark, [(0.42, 0.01, 0.12), (0.37, 0.006, 0.05), (0.31, 0.02, -0.02), (0.3, 0.08, -0.08)], 0.005, 5)
    band = [(-0.45 + 0.09 * cos(pi * i / 10), 0.035, 0.2 + 0.085 * sin(pi * i / 10)) for i in range(11)]
    sweep("Headband", leather, band, 0.012, 6, squash=0.45)
    for x in (-0.54, -0.36):
        turned(dark, [(0.0, 0), (0.04, 0), (0.048, 0.015), (0.04, 0.035), (0.022, 0.042), (0.0, 0.042)], (x, 0, 0.19), 14, "Earpiece")
        turned(leather, [(0.044, 0.0), (0.05, 0.006), (0.044, 0.013), (0.03, 0.01)], (x, -0.002, 0.19), 14, "Ear cushion")


def book(x, y, z, w, h, d, col, lean=0.0):
    cover = ("hide", col)
    rot = Matrix.Rotation(lean, 3, "Z")
    box(cover, x, y + h / 2, z, w, h, d, 0.004, "Book", rot=rot)
    box(paperw, x, y + h / 2 + 0.002, z + 0.004, w - 0.008, h + 0.001, d - 0.008, 0, "Pages", rot=rot)
    box(brasswork, x, y + h * 0.75, z + d / 2 + 0.0045, w * 0.8, 0.012, 0.001, 0, "Spine title", rot=rot)


def logbook():
    box(("hide", (0.35, 0.1, 0.08)), 0, 0.005, 0, 0.46, 0.01, 0.31, 0.003, "Log book cover")
    for s in (-1, 1):
        verts, faces = [], []
        for i in range(8):
            f = i / 7
            x = s * (0.004 + f * 0.215)
            y = 0.012 + 0.022 * sin(pi * min(1, f * 1.25)) ** 0.7 * (1 - f * 0.3)
            verts += [(x, y, -0.145), (x, y, 0.145)]
        for i in range(7):
            a = 2 * i
            f_ = (a, a + 1, a + 3, a + 2)
            faces.append(f_ if s > 0 else f_[::-1])
        mesh("Log page", paperw, verts, faces, sm=1.2)
        for j in range(11):
            z = -0.11 + j * 0.022
            x0 = s * 0.03
            x1 = s * u(0.09, 0.19)
            y = 0.036
            pts = [(min(x0, x1), y, z), (min(x0, x1), y, z + 0.004), (max(x0, x1), y - 0.004, z + 0.004), (max(x0, x1), y - 0.004, z)]
            mesh("Log entry", ink, pts, [(0, 1, 2, 3)], cast=False)
    roundbar((0.1, 0.045, -0.12), (0.2, 0.04, 0.06), 0.0055, ("enamel", (1.1, 0.7, 0.15)), n=6, label="Pencil")


def desk_lamp():
    """The radio room's failing lamp."""
    green = ("enamel", (0.14, 0.34, 0.24))
    turned(castiron, [(0.0, 0), (0.085, 0), (0.082, 0.02), (0.03, 0.035), (0.0, 0.035)], (0, 0, 0), 18, "Lamp foot")
    sweep("Lamp neck", brasswork, [(0, 0.03, 0), (0, 0.22, 0.0), (-0.02, 0.34, -0.03), (-0.07, 0.38, -0.08), (-0.1, 0.36, -0.12)], 0.009, 8, up=(1, 0, 0))
    lathe("Lamp shade", green, (-0.095, 0.375, -0.11), (-0.14, 0.3, -0.17), [(0, 0.022), (0.25, 0.045), (0.7, 0.068), (1, 0.082)], 18)
    g = lathe("Bulb", glow, (-0.12, 0.34, -0.14), (-0.147, 0.296, -0.176), [(0, 0.015), (0.5, 0.028), (1, 0.006)], 10)
    g["cast"] = False
    sweep("Flex", dark, [(0.06, 0.01, 0.04), (0.16, 0.005, 0.1), (0.2, -0.02, 0.17)], 0.004, 5)


def shelf_unit(w, ys, depth=0.2):
    """Wall shelves on brackets, facing +Z."""
    for y in ys:
        box(pine, 0, y, depth / 2 + 0.005, w, 0.026, depth, 0.005, "Shelf")
        for s in (-1, 1):
            pts = [(0.0, y - 0.16), (depth - 0.03, y - 0.015), (0.0, y - 0.015)]
            with frame(s * (w / 2 - 0.1), 0, 0, -pi / 2):
                prism(castiron, pts, -0.008, 0.008, "Bracket")


def jar(x, y, z, r_=0.055, h=0.15, fill=(0.8, 0.3, 0.1)):
    turned(("enamel", fill), [(0.0, 0.003), (r_ * 0.93, 0.003), (r_ * 0.93, h * 0.62), (0.0, h * 0.62)], (x, y, z), 9, "Preserve")
    o = turned(pane, [(0.0, 0), (r_, 0), (r_, h * 0.82), (r_ * 0.78, h * 0.93), (r_ * 0.78, h)], (x, y, z), 9, "Jar")
    o["cast"] = False
    turned(tinmetal, [(r_ * 0.82, h - 0.006), (r_ * 0.82, h + 0.018), (0.0, h + 0.022)], (x, y, z), 9, "Jar lid")


def bucket(x, y, z, spec=tinmetal):
    turned(spec, [(0.0, 0.012), (0.11, 0.0), (0.114, 0.012), (0.145, 0.27), (0.152, 0.278), (0.144, 0.284), (0.137, 0.27), (0.108, 0.022), (0.0, 0.022)], (x, y, z), 12, "Bucket")
    sweep("Bucket bail", castiron, [(x - 0.147, y + 0.26, z), (x - 0.1, y + 0.32, z + 0.09), (x, y + 0.33, z + 0.13), (x + 0.1, y + 0.32, z + 0.09), (x + 0.147, y + 0.26, z)], 0.005, 5)


def cottage_rooms():
    section("CottageRooms")
    brick_ = ("brick", (1.05, 1.0, 0.95))
    # ---- kitchen: range on the gable wall.
    with frame(6.0, 0, -1.45, -pi / 2):
        chimney_breast(1.55, 1.75, 1.93, ("ivory", (1.5, 1.4, 1.18)))
        with frame(0, 0, 0.0):
            cooking_range()
        for x, col in ((-0.7, (1.1, 0.22, 0.14)), (-0.58, (0.2, 0.45, 0.25)), (0.62, (0.15, 0.25, 0.65))):
            tin(x, 1.955, 0.46, col=col)
        candle(0.3, 1.955, 0.49, 0.025)
        mug(-0.2, 1.955, 0.49, 1.0)
    with frame(4.62, 0, 0.35, pi):
        dresser()
    with frame(4.38, 0, -3.25, 0):
        sink()
    with frame(3.55, 1.85, -3.25, 0):
        wall_clock()
    # On the table (their table stands at x 2.6, z -1.45, top 0.714).
    hurricane(2.66, 0.714, -1.53)
    lampmark((2.66, 0.9, -1.53), 5.0, 6.5, (1.0, 0.55, 0.22), 0.7, 0.25)
    plate(2.42, 0.714, -1.34, 0.115)
    mug(2.77, 0.714, -1.25, 0.6)
    mug(2.44, 0.714, -1.66, 2.6, fallen=True)
    tin(2.84, 0.714, -1.46, col=(0.2, 0.45, 0.25), open_=True)
    roundbar((2.36, 0.729, -1.34), (2.5, 0.729, -1.3), 0.006, tinmetal, n=6, label="Spoon")
    turned(tinmetal, [(0.0, 0), (0.014, 0.003), (0.022, 0.012), (0.016, 0.009), (0.0, 0.006)], (2.51, 0.722, -1.297), 10, "Spoon bowl")
    fallen_chair(3.92, -2.15, 2.0)
    for x, z in ((1.0, 0.18), (1.11, 0.2), (1.05, 0.08)):
        tin(x, 0, z, 0.05, 0.14, (u(0.2, 1.1), 0.35, 0.2))
    tin(1.25, 0, -0.1, 0.05, 0.14, (0.15, 0.25, 0.65), lying=1.1)
    plate(3.9, 0.001, -0.7, 0.11)
    bucket(5.65, 0, -2.85, ("steel", (0.55, 0.45, 0.38)))
    # ---- hall.
    with frame(0.2, 0, -0.28, -pi / 2):
        box(darkoak, 0, 1.74, 0.014, 1.05, 0.11, 0.028, 0.008, "Hook board")
        for x in (-0.38, 0.0, 0.38):
            hook(x, 1.75, 0.028)
        coat(-0.3, 1.77, 0.02, oilskin, 2)
        coat(0.28, 1.77, 0.03, ("hide", (0.2, 0.22, 0.16)), 5)
        turned(oilskin, [(0.0, 0.0), (0.095, -0.005), (0.155, -0.025), (0.16, -0.015), (0.1, 0.01), (0.09, 0.06), (0.06, 0.1), (0.0, 0.11)], (0.02, 1.8, 0.1), 18, "Sou'wester")
    boot(-0.02, -0.55, -1.7)
    boot(0.0, -0.37, -1.45)
    boot(-0.12, 0.05, 2.2, True)
    with frame(0.2, 0, -2.72, -pi / 2):
        sheet(0, 1.55, 0.44, 0.6, 0.0, "table")
    with frame(-1.6, 0, 0.0, pi / 2):
        sheet(0, 1.6, 0.34, 0.26, 0.0, "chart")
    # ---- sitting room.
    with frame(-6.0, 0, -1.45, pi / 2):
        chimney_breast(0.95, 1.05, 1.3, brick_)
        box(("slab", (0.9, 0.85, 0.8)), 0, 0.015, 0.62, 1.55, 0.03, 0.52, 0.008, "Hearth")
        with frame(0, 0.0, 0.06):
            grate()
        with frame(0, 1.325, 0.45, 0):
            with frame(-0.02, 0.19, -0.04):
                wall_clock(0.15)
            box(darkoak, -0.02, 0.025, 0, 0.36, 0.05, 0.11, 0.01, "Clock foot")
            candle(-0.6, 0, 0.03, 0.035)
            candle(0.52, 0, 0.0, 0.06)
            candle(0.7, 0, 0.04, 0.02, holder=False)
            box(darkoak, 0.3, 0.11, -0.03, 0.17, 0.22, 0.018, 0.006, "Photo frame", rot=Matrix.Rotation(-0.12, 3, "X"))
            box(paperw, 0.3, 0.11, -0.018, 0.13, 0.18, 0.004, 0, "Photograph", rot=Matrix.Rotation(-0.12, 3, "X"))
    mattress(-4.45, -0.78, 0.06)
    with frame(-3.12, 0, -0.95, -0.3):
        for i in range(5):
            box(pine, -0.16 + i * 0.08, 0.3, 0, 0.074, 0.02, 0.34, 0.004, "Crate slat")
            for s in (-1, 1):
                if i < 4:
                    box(pine, s * 0.2, 0.035 + i * 0.07, 0, 0.018, 0.055, 0.34, 0.004, "Crate side")
        for s in (-1, 1):
            box(pine, 0, 0.15, s * 0.16, 0.4, 0.29, 0.016, 0.004, "Crate end")
        solid((0, 0.16, 0), (0.42, 0.32, 0.36))
        candle(-0.08, 0.31, 0.03, 0.055, True)
        tin(0.09, 0.31, -0.07, open_=True)
        mug(0.08, 0.31, 0.09, 0.3)
    lampmark((-3.2, 0.5, -0.94), 1.6, 3.8, (1.0, 0.5, 0.18), 0.6, 0.1)
    for i in range(7):
        x, z = u(-3.4, -2.6), u(-1.9, -1.3)
        tin(x, 0, z, 0.037, 0.11, (u(0.2, 1.2), u(0.2, 0.6), 0.2), lying=u(0, tau)) if i % 2 else tin(x, 0, z, open_=True)
    for i in range(3):
        box(paperw, u(-3.6, -2.4), 0.004 + i * 0.002, u(-2.6, -1.6), 0.4, 0.002, 0.3, 0, "Newspaper", rot=Matrix.Rotation(u(0, 3), 3, "Y"))
    bottle(-5.2, 0.0, -2.72)
    bottle(-5.07, 0.0, -2.78, 0.3, (0.3, 0.16, 0.06))
    with frame(-2.45, 0, -3.25, 0):
        sheet(0, 1.6, 0.4, 0.32, 0.0, "chart")
    # A table top nailed across the bottom of the boarded window.
    with frame(-3.9, 0, -3.2, 0):
        for i in range(5):
            box(darkoak, -0.62 + i * 0.31, 0.48, 0.0, 0.3, 0.92, 0.03, 0.006, "Table top plank", rot=Matrix.Rotation(u(-0.02, 0.02), 3, "Z"))
        for y in (0.2, 0.75):
            box(pine, 0, y, 0.028, 1.6, 0.09, 0.026, 0.005, "Nailed rail")
            for i in range(5):
                bolt((-0.62 + i * 0.31, y, 0.042), 0.011, (0, 0, 1), rusty)
        solid((0, 0.48, 0.01), (1.6, 0.95, 0.08))
    # ---- bedroom (their spindle bed lies along the back, head on the gable wall).
    for dx in (-0.2, 0.2):
        for dz in (-0.19, 0.19):
            lathe("Stand leg", darkoak, (-5.72 + dx, 0.6, 0.86 + dz), (-5.72 + dx * 1.1, 0.0, 0.86 + dz * 1.1), [(0, 0.022), (1, 0.014)], 8)
    box(darkoak, -5.72, 0.61, 0.86, 0.5, 0.03, 0.46, 0.008, "Night stand")
    box(darkoak, -5.72, 0.53, 0.86, 0.42, 0.11, 0.4, 0.006, "Night drawer")
    lathe("Knob", brasswork, (-5.5, 0.53, 0.86), (-5.47, 0.53, 0.86), [(0, 0.008), (0.6, 0.016), (1, 0.005)], 8)
    solid((-5.72, 0.31, 0.86), (0.5, 0.62, 0.46))
    with frame(-2.6, 0, 2.25, -pi / 2):
        box(darkoak, 0, 0.5, 0.25, 0.98, 0.84, 0.46, 0.01, "Chest of drawers")
        box(darkoak, 0, 0.94, 0.26, 1.04, 0.035, 0.52, 0.008, "Chest top")
        for s in (-1, 1):
            box(darkoak, s * 0.43, 0.04, 0.25, 0.09, 0.08, 0.44, 0.01, "Chest foot")
        for j, out_ in enumerate((0.0, 0.24, 0.0)):
            y = 0.25 + j * 0.26
            box(darkoak, 0, y, 0.49 + out_, 0.9, 0.23, 0.025, 0.006, "Drawer front")
            for s in (-1, 1):
                lathe("Knob", brasswork, (s * 0.24, y, 0.5 + out_), (s * 0.24, y, 0.535 + out_), [(0, 0.009), (0.6, 0.02), (1, 0.006)], 10)
                if out_:
                    box(pine, s * 0.43, y - 0.02, 0.5 + out_ / 2 - 0.02, 0.018, 0.16, out_ + 0.02, 0, "Drawer side")
            if out_:
                box(pine, 0, y - 0.095, 0.5 + out_ / 2 - 0.02, 0.86, 0.012, out_ + 0.02, 0, "Drawer bottom")
                cloth_sheet(linen, -0.35, 0.3, 0.46, 0.73, y + 0.08, 0.06, 0.09, 10, 6, "Spilled linen", 8)
        candle(-0.3, 0.958, 0.3, 0.03)
        solid((0, 0.48, 0.28), (1.04, 0.96, 0.56))
    # Wash stand.
    with frame(-3.2, 0, 3.25, pi):
        for sx in (-1, 1):
            for z in (0.06, 0.42):
                lathe("Stand leg", pine, (sx * 0.29, 0.72, z), (sx * 0.29, 0.0, z), [(0, 0.022), (0.5, 0.026), (1, 0.015)], 8)
        box(pine, 0, 0.74, 0.24, 0.68, 0.035, 0.46, 0.008, "Wash stand")
        box(pine, 0, 0.86, 0.02, 0.68, 0.18, 0.022, 0.006, "Splash back")
        box(pine, 0, 0.25, 0.24, 0.6, 0.022, 0.4, 0.005, "Stand shelf")
        turned(crockery, [(0.0, 0.01), (0.07, 0.0), (0.1, 0.02), (0.18, 0.1), (0.19, 0.11), (0.17, 0.108), (0.09, 0.028), (0.0, 0.024)], (-0.1, 0.758, 0.24), 20, "Basin")
        turned(crockery, [(0.0, 0), (0.055, 0.004), (0.085, 0.07), (0.07, 0.16), (0.045, 0.2), (0.062, 0.25), (0.052, 0.25), (0.04, 0.205), (0.0, 0.2)], (0.22, 0.758, 0.22), 16, "Ewer")
        solid((0, 0.4, 0.24), (0.68, 0.8, 0.46))
    # A case half packed and left.
    with frame(-2.95, 0, 1.15, pi / 2 + 0.15):
        box(leather, 0, 0.075, 0, 0.62, 0.15, 0.4, 0.02, "Suitcase")
        box(leather, 0, 0.27, -0.235, 0.62, 0.39, 0.05, 0.015, "Case lid", rot=Matrix.Rotation(-0.22, 3, "X"))
        cloth_sheet(wool, -0.28, 0.14, -0.18, 0.16, 0.175, 0.045, 0.02, 8, 6, "Folded jumper", 2)
        cloth_sheet(linen, 0.02, 0.4, -0.12, 0.24, 0.18, 0.05, 0.06, 8, 6, "Shirt", 6)
        for x in (-0.2, 0.2):
            box(brasswork, x, 0.12, 0.203, 0.05, 0.05, 0.006, 0.002, "Case catch")
        solid((0, 0.09, 0), (0.64, 0.18, 0.42))
    with frame(-6.0, 0, 2.2, pi / 2):
        sheet(0, 1.6, 0.5, 0.38, 0.0, "chart")
    # ---- radio room.
    with frame(-0.5, 0, 3.23, 0):
        desk()
        with frame(-0.55, 0.767, -0.22, pi):
            radio()
        with frame(0.05, 0.767, -0.42, 0.05):
            logbook()
        with frame(0.66, 0.767, -0.24, 0):
            desk_lamp()
        mug(0.44, 0.767, -0.5, 1.2)
        candle(0.85, 0.767, -0.48, 0.02)
        for i in range(3):
            roundbar((0.55 + i * 0.05, 0.79 + (i == 2) * 0.042, -0.1 - (i == 2) * 0.0), (0.92, 0.79 + (i == 2) * 0.042, -0.12), 0.022, paperw, n=10, label="Rolled chart")
        # Morse key.
        box(darkoak, -0.12, 0.776, -0.52, 0.09, 0.018, 0.17, 0.004, "Key base")
        sweep("Key lever", brasswork, [(-0.12, 0.81, -0.58), (-0.12, 0.812, -0.45)], 0.006, 6)
        turned(dark, [(0.0, 0), (0.018, 0.002), (0.022, 0.01), (0.008, 0.02), (0.0, 0.02)], (-0.12, 0.806, -0.58), 10, "Key knob")
        for z in (-0.53, -0.46):
            roundbar((-0.12, 0.785, z), (-0.12, 0.81, z), 0.008, brasswork, n=8, label="Key post")
    lampmark((0.02, 1.07, 2.83), 2.4, 4.6, (1.0, 0.68, 0.36), 0.5, 0.45)
    with frame(-2.45, 0, 1.9, pi / 2):
        sheet(0, 1.55, 1.15, 0.82, 0.0, "chart")
        sheet(0.82, 1.6, 0.34, 0.48, 0.004, "table")
    with frame(1.6, 0, 1.9, -pi / 2):
        shelf_unit(1.2, (1.35, 1.75))
        x = -0.55
        while x < 0.2:
            w = u(0.03, 0.065)
            book(x + w / 2, 1.365, 0.11, w, u(0.2, 0.29), 0.15, (u(0.2, 0.9), u(0.12, 0.4), u(0.08, 0.3)))
            x += w + 0.004
        book(x + 0.07, 1.365, 0.11, 0.045, 0.25, 0.15, (0.2, 0.3, 0.5), 0.28)
        tin(0.45, 1.365, 0.1, 0.06, 0.16, (0.15, 0.25, 0.65))
        with frame(-0.3, 1.94, 0.03):
            wall_clock(0.16)
        turned(brasswork, [(0.0, 0), (0.07, 0), (0.07, 0.015), (0.02, 0.03), (0.015, 0.1), (0.05, 0.12), (0.05, 0.16), (0.0, 0.18)], (0.3, 1.764, 0.1), 14, "Signal lamp")
    # ---- scullery.
    with frame(5.5, 0, 1.02, 0):
        # Brick-set copper for the wash, with its wooden lid.
        turned(("brick", (1.1, 0.9, 0.8)), [(0.47, 0), (0.47, 0.74), (0.485, 0.76), (0.485, 0.81), (0.3, 0.81)], (0, 0, 0), 20, "Copper setting", 0.5)
        turned(("steel", (1.3, 0.6, 0.35)), [(0.31, 0.81), (0.3, 0.83), (0.28, 0.83), (0.27, 0.6), (0.0, 0.55)], (0, 0, 0), 24, "Copper")
        for i in range(5):
            x = -0.24 + i * 0.12
            box(pine, x, 0.85, -0.05, 0.112, 0.03, 2 * sqrt(0.31 ** 2 - x ** 2), 0.005, "Copper lid")
        box(pine, 0, 0.885, -0.05, 0.3, 0.035, 0.05, 0.008, "Lid handle")
        box(castiron, -0.466, 0.22, 0, 0.022, 0.24, 0.3, 0.008, "Stoke door")
        solid((0, 0.43, 0), (0.92, 0.86, 0.92))
    with frame(5.72, 0, 2.3, -pi / 2):
        # Mangle.
        for s in (-1, 1):
            sweep("Mangle leg", castiron, [(s * 0.34, 0.0, -0.18), (s * 0.34, 0.45, -0.03), (s * 0.34, 1.15, 0.0)], 0.022, 8, up=(1, 0, 0))
            sweep("Mangle foot", castiron, [(s * 0.34, 0.0, 0.18), (s * 0.34, 0.45, 0.03), (s * 0.34, 0.6, 0.0)], 0.022, 8, up=(1, 0, 0))
        for y in (0.78, 0.91):
            roundbar((-0.33, y, 0), (0.33, y, 0), 0.062, pine, n=18, label="Mangle roller")
        box(castiron, 0, 1.12, 0, 0.72, 0.05, 0.06, 0.012, "Mangle head")
        box(pine, 0, 0.66, 0.11, 0.62, 0.025, 0.22, 0.005, "Mangle board")
        roundbar((0, 1.14, 0), (0, 1.2, 0), 0.018, castiron, n=8)
        roundbar((-0.08, 1.2, 0), (0.08, 1.2, 0), 0.012, brasswork, n=8)
        sweep("Fly wheel", castiron, [(0.38, 0.78 + 0.2 * cos(tau * i / 24), 0.2 * sin(tau * i / 24)) for i in range(25)], 0.018, 6, caps=(False, False), up=(1, 0, 0))
        for i in range(5):
            a = i * tau / 5
            roundbar((0.38, 0.78, 0), (0.38, 0.78 + 0.19 * cos(a), 0.19 * sin(a)), 0.011, castiron, n=6, label="Wheel spoke")
        solid((0, 0.6, 0), (0.85, 1.2, 0.46))
    with frame(1.75, 0, 2.05, pi / 2):
        shelf_unit(1.5, (1.2, 1.62, 2.0), 0.22)
        for i in range(7):
            jar(-0.62 + i * 0.17, 1.633, 0.12, 0.055, u(0.13, 0.19), (u(0.35, 1.1), u(0.1, 0.5), 0.08))
        for i in range(6):
            tin(-0.6 + i * 0.1, 1.213, 0.11 + u(-0.02, 0.02), 0.042, 0.12, (u(0.2, 1.2), u(0.2, 0.7), u(0.1, 0.4)))
        bottle(0.3, 1.213, 0.11)
        bottle(0.42, 1.213, 0.12, 0.24, (0.35, 0.2, 0.08))
        jar(0.55, 1.213, 0.12, 0.07, 0.2, (1.3, 1.15, 0.8))
        bucket(-0.4, 2.013, 0.12)
    bucket(2.05, 0, 2.95)
    roundbar((1.83, 0.03, 2.95), (1.79, 1.35, 3.12), 0.018, pine, n=8, label="Mop handle")
    for i in range(14):
        a = i * tau / 14
        sweep("Mop strand", rope if False else linen, [(1.835, 0.1, 2.95), (1.86 + 0.05 * sin(a), 0.05, 2.95 + 0.05 * cos(a)), (1.87 + 0.09 * sin(a), 0.008, 2.95 + 0.09 * cos(a))], 0.008, 4)


# ---------------------------------------------------------------- engine house and fog signal

E_WALL = 3.6
E_PITCH = 27 * pi / 180
E_RIDGE = E_WALL + 3.5 * sin(E_PITCH) / cos(E_PITCH)
E_WIN = (-2.6, 0.0, 2.6)
E_SILL, E_SPRING, E_R = 1.15, 2.55, 0.5

machine = ("enamel", (0.17, 0.4, 0.3))
machine_dk = ("enamel", (0.1, 0.2, 0.16))
signal_red = ("enamel", (0.75, 0.13, 0.08))
hornblack = ("enamel", (0.07, 0.075, 0.08))
steelgrey = ("steel", (0.62, 0.66, 0.72))
redbrick = ("brick", (0.95, 0.8, 0.72))


def arc(cx, cy, radius, a0, a1, n):
    return [(cx + radius * cos(a0 + (a1 - a0) * i / n), cy + radius * sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def arched_window(x, side):
    """A tall round-headed iron window in a long wall. side = -1 (north) or +1 (south)."""
    z_out, z_in = side * 3.5, side * 3.1
    top = E_SPRING + E_R
    mid = side * 3.3
    outer = tinted("enamel", wall_weather(x, E_SPRING + 0.3, []), 0.035)
    inner = ("ivory", (1.28, 1.3, 1.34))
    for s in (-1, 1):
        a0, a1 = (pi, pi / 2) if s < 0 else (0, pi / 2)
        pts = arc(x, E_SPRING, E_R, a0, a1, 7) + [(x + s * E_R, top)]
        prism(outer, pts, min(z_out, mid), max(z_out, mid), "Spandrel")
        prism(inner, pts, min(z_in, mid), max(z_in, mid), "Spandrel")
    # A brick arch outside, stone sill below.
    for i in range(13):
        a0, a1 = pi * i / 13, pi * (i + 1) / 13 - 0.015
        pts = arc(x, E_SPRING, E_R, a0, a1, 1) + arc(x, E_SPRING, E_R + 0.21, a1, a0, 1)
        prism(tinted("brick", jit(redbrick[1], u(0.9, 1.08))), pts, side * 3.46, side * 3.522, "Brick arch")
    for s in (-1, 1):
        for j in range(5):
            w = 0.2 if j % 2 else 0.13
            box(tinted("brick", jit(redbrick[1], u(0.9, 1.08))), x + s * (E_R + w / 2), E_SILL + 0.14 + j * 0.28, side * 3.49, w, 0.266, 0.064, 0, "Window brick")
    box(dressed, x, E_SILL - 0.06, side * 3.48, 1.34, 0.12, 0.17, 0.016, "Sill")
    box(dressed, x, E_SILL - 0.02, side * 3.2, 1.0, 0.045, 0.24, 0.006, "Inner sill")
    # Iron frame and small panes, a few of them gone.
    zf = side * 3.37
    fr = ("enamel", (0.2, 0.3, 0.26))
    for s in (-1, 1):
        box(fr, x + s * (E_R - 0.025), (E_SILL + E_SPRING) / 2, zf, 0.05, E_SPRING - E_SILL, 0.055, 0, "Window frame")
    sweep("Window head", fr, [(px, py, zf) for px, py in arc(x, E_SPRING, E_R - 0.025, 0, pi, 14)], 0.028, 4, up=(0, 0, 1))
    box(fr, x, E_SILL + 0.028, zf, 1.0, 0.055, 0.06, 0, "Window frame")
    for dx in (-0.158, 0.158):
        box(fr, x + dx, (E_SILL + E_SPRING + 0.44) / 2, zf, 0.022, E_SPRING + 0.44 - E_SILL, 0.03, 0, "Glazing bar")
    rows = 4
    dy = (E_SPRING - E_SILL) / rows
    for j in range(rows + 1):
        box(fr, x, E_SILL + j * dy, zf, 0.96, 0.022, 0.032, 0, "Glazing bar")
    for j in range(rows):
        for c in range(3):
            if (j * 7 + c * 3 + int(x * 5) + side) % 11 == 0:
                continue
            x0, x1 = x - 0.474 + c * 0.316, x - 0.474 + (c + 1) * 0.316
            y0, y1 = E_SILL + j * dy, E_SILL + (j + 1) * dy
            mesh("Glass", pane, [(x0, y0, zf), (x1, y0, zf), (x1, y1, zf), (x0, y1, zf)], [(0, 1, 2, 3)], uvs=[[(0, 0), (1, 0), (1, 1), (0, 1)]], cast=False)
    head = [(px, py, zf) for px, py in arc(x, E_SPRING, E_R - 0.04, 0, pi, 14)]
    mesh("Glass head", pane, head, [tuple(range(len(head)))], uvs=[[(0.5 + 0.45 * cos(pi * i / 14), 0.5 + 0.45 * sin(pi * i / 14)) for i in range(15)]], cast=False)
    solid((x, (E_SILL + top) / 2, zf), (2 * E_R, top - E_SILL, 0.08))


def engine_house():
    section("Engine")
    out = lambda a: whitewash
    inside = lambda a: ("ivory", (1.28, 1.3, 1.34))
    wins = [(x - E_R, x + E_R, E_SILL, E_SPRING + E_R) for x in E_WIN]
    wall("x", -3.5, -3.1, -5.0, 5.0, E_WALL, wins, out, inside, inside(0), outside="lo", lm=0.35)
    wall("x", 3.1, 3.5, -5.0, 5.0, E_WALL, wins, inside, out, inside(0), outside="hi", lm=0.35)
    wall("z", -5.0, -4.6, -3.1, 3.1, E_WALL, [(-1.3, 1.3, 0.0, 2.9)], out, inside, ("brick", (0.95, 0.8, 0.72)), outside="lo", lm=0.35)
    wall("z", 4.6, 5.0, -3.1, 3.1, E_WALL, [], inside, out, inside(0), outside="hi", lm=0.35)
    for x in E_WIN:
        for side in (-1, 1):
            arched_window(x, side)
    # Gables with a louvred vent.
    for s in (-1, 1):
        with frame(0, 0, 0, s * pi / 2):
            prism(tinted("enamel", jit(WW, 0.95), 0.035), [(-3.5, E_WALL), (3.5, E_WALL), (0, E_RIDGE)], 4.6, 5.0, "Gable")
            box(dark, 0, 4.35, 5.004, 0.62, 0.62, 0.008, 0, "Vent dark")
            for j in range(6):
                box(("barnwood", (0.8, 0.85, 0.75)), 0, 4.09 + j * 0.104, 5.03, 0.62, 0.024, 0.09, 0, "Louvre", rot=Matrix.Rotation(0.55, 3, "X"))
            for dx, dy, w, h in [(-0.35, 0, 0.09, 0.8), (0.35, 0, 0.09, 0.8), (0, 0.36, 0.61, 0.09), (0, -0.36, 0.61, 0.09)]:
                box(dressed, dx, 4.35 + dy, 5.03, w, h, 0.09, 0.012, "Vent surround")
    # Plinth and quoins.
    for x0, x1, z0, z1 in [(-5.03, 5.03, -3.53, -3.5), (-5.03, 5.03, 3.5, 3.53), (5.0, 5.03, -3.5, 3.5), (-5.03, -5.0, -3.5, -1.3), (-5.03, -5.0, 1.3, 3.5)]:
        box(("ivory", (0.58, 0.56, 0.54)), (x0 + x1) / 2, 0.06, (z0 + z1) / 2, x1 - x0, 0.6, z1 - z0, 0.008, "Tarred plinth")
    for sx in (-1, 1):
        for sz in (-1, 1):
            for j in range(11):
                lx, lz = (0.5, 0.3) if j % 2 == 0 else (0.3, 0.5)
                t = stain(jit(BUFF, u(0.93, 1.07)), MOSSY, 0.65 - j * 0.22 + u(-0.08, 0.08))
                box(tinted("ivory", t, 0.035), sx * (5.035 - lx / 2), 0.36 + j * 0.3 + 0.14, sz * (3.535 - lz / 2), lx, 0.285, lz, 0.016, "Quoin")
    # Concrete floor in bays, and the apron outside the doors.
    for i in range(4):
        for j in range(3):
            box(tinted("slab", jit((0.95, 0.93, 0.9), u(0.93, 1.07))), -3.45 + i * 2.3, -0.05, -2.067 + j * 2.067, 2.29, 0.1, 2.057, 0, "Floor bay", 0.35)
    box(("slab", (0.3, 0.29, 0.27)), 0, -0.2, 0, 9.96, 0.2, 6.96, 0, "Floor bed")
    box(("slab", (0.9, 0.88, 0.84)), -4.8, -0.05, 0, 0.42, 0.1, 2.6, 0, "Door sill", 0.3)
    solid((0, -0.15, 0), (10.0, 0.3, 7.0))
    # Lintel and the double doors: the south leaf shut, the north one swung out.
    box(dressed, -4.99, 3.05, 0, 0.08, 0.3, 3.0, 0.02, "Door lintel")
    for z in (-1.36, 1.36):
        for j in range(7):
            box(tinted("brick", jit(redbrick[1], u(0.9, 1.08))), -5.0, 0.21 + j * 0.42, z + (0.03 if z > 0 else -0.03) * (j % 2), 0.05, 0.405, 0.12, 0, "Door brick")
    engine_leaf((-4.98, 0, 1.29), pi / 2)
    engine_leaf((-5.04, 0, -1.29), pi * 1.04, True)


def engine_leaf(hinge, yaw, mirrored=False):
    with frame(*hinge, yaw):
        paint_ = (0.13, 0.33, 0.27)
        for i in range(7):
            box(tinted("enamel", jit(paint_, u(0.88, 1.1))), 0.09 + i * 0.182, 1.46, 0, 0.176, 2.86, 0.055, 0.005, "Door board")
        for f in (-1, 1):
            for y in (0.28, 1.45, 2.66):
                box(("enamel", paint_), 0.637, y, f * 0.04, 1.24, 0.15, 0.026, 0.006, "Door ledge")
            for ya, yb in ((0.36, 1.37), (1.53, 2.58)):
                beam((0.1, ya, f * 0.038), (1.16, yb, f * 0.038), 0.12, 0.02, ("enamel", paint_), "Door brace", 0.004)
            for y in (0.28, 2.66):
                box(ironwork, 0.36, y, f * 0.057, 0.7, 0.055, 0.01, 0.003, "Strap hinge")
                for i in range(5):
                    bolt((0.06 + i * 0.14, y, f * 0.062), 0.012, (0, 0, f))
        for y in (0.28, 2.66):
            roundbar((0, y - 0.08, 0), (0, y + 0.08, 0), 0.024, ironwork, n=8)
        sweep("Door pull", ironwork, [(1.12, 1.25, 0.03), (1.12, 1.27, 0.09), (1.12, 1.43, 0.09), (1.12, 1.45, 0.03)], 0.012, 6, up=(1, 0, 0))
        solid((0.637, 1.46, 0), (1.27, 2.86, 0.09))


def corrugated(x0, x1, ze, ye, zr, yr, seed):
    """Real corrugations: sheets in three lapped rows from eave to ridge."""
    rr = Random(seed)
    length = sqrt((zr - ze) ** 2 + (yr - ye) ** 2)
    up = Vector((0, (yr - ye) / length, (zr - ze) / length))
    nrm = Vector((0, abs(zr - ze) / length, (yr - ye) / length * (1 if ze > zr else -1)))
    tints = [("enamel", (0.5, 0.52, 0.5)), ("enamel", (0.45, 0.47, 0.45)), ("enamel", (0.56, 0.57, 0.54)), ("steel", (0.6, 0.45, 0.34)), ("steel", (0.45, 0.33, 0.26))]
    step = 0.0375
    ncol = int((x1 - x0) / step)
    step = (x1 - x0) / ncol
    for row in range(3):
        verts, faces, fmat, back = [], [], [], []
        s0, s1 = length * row / 3 - 0.02, min(length, length * (row + 1) / 3 + 0.08)
        lift = 0.012 * (2 - row)
        sheet_ = 0
        for i in range(ncol + 1):
            x = x0 + i * step
            h = 0.018 * cos(i * pi / 2) + 0.02 + lift * 0.4
            for s, extra in ((s0, lift), (s1, 0)):
                verts.append(tuple(Vector((x, ye, ze)) + up * s + nrm * (h + extra)))
        for i in range(ncol):
            if i % 22 == 0:
                sheet_ = rr.choices(range(5), weights=(5, 4, 3, 2, 1))[0]
            a = 2 * i
            f = (a, a + 2, a + 3, a + 1)
            if newell([verts[j] for j in f]).dot(nrm) < 0:
                f = f[::-1]
            faces.append(f)
            fmat.append(sheet_)
        mesh("Corrugated sheet", tints, verts, faces, fmat, sm=1.2)
        mesh("Sheet underside", ("enamel", (0.32, 0.3, 0.27)), [tuple(Vector(p) - nrm * 0.006) for p in verts], [f[::-1] for f in faces], sm=1.2)


def engine_roof():
    section("EngineRoof")
    tan = sin(E_PITCH) / cos(E_PITCH)
    ze = 3.82
    ye = E_WALL - (ze - 3.5) * tan + 0.04
    for s, seed in ((-1, 3), (1, 8)):
        corrugated(-5.28, 5.28, s * ze, ye, 0, E_RIDGE + 0.08, seed)
        for x in (-5.29, 5.29):
            beam((x, ye - 0.03, s * ze), (x, E_RIDGE + 0.02, 0), 0.05, 0.18, ("enamel", (0.13, 0.3, 0.25)), "Barge board")
        gutter_e = s * (ze + 0.05)
        sweep("Gutter", ("steel", (0.3, 0.32, 0.34)), [(-5.25, ye - 0.04, gutter_e), (5.25, ye - 0.04, gutter_e)], 0.065, 8)
        x = s * 4.7
        sweep("Downpipe", ("steel", (0.3, 0.32, 0.34)), [(x, ye - 0.08, gutter_e), (x, ye - 0.4, s * 3.58), (x, 0.2, s * 3.58), (x, 0.06, s * 3.72)], 0.045, 8)
        # Purlins carried on the trusses.
        for f in (0.3, 0.62, 0.92):
            z, y = s * 3.5 * (1 - f), E_WALL + 3.5 * f * tan - 0.075
            box(("barnwood", (0.75, 0.68, 0.6)), 0, y, z, 9.3, 0.11, 0.08, 0.008, "Purlin")
    x = -5.25
    while x < 5.2:
        sweep("Ridge capping", ("steel", (0.5, 0.45, 0.42)), [(x, E_RIDGE + 0.12, 0), (min(x + 0.86, 5.27), E_RIDGE + 0.12, 0)], 0.085, 10)
        x += 0.88
    wood = ("barnwood", (0.68, 0.6, 0.52))
    for x in (-2.3, 0.1, 2.4):
        beam((x, E_WALL - 0.08, -3.1), (x, E_WALL - 0.08, 3.1), 0.12, 0.17, wood, "Tie beam", 0.012)
        for s in (-1, 1):
            beam((x, E_WALL - 0.02, s * 3.05), (x, E_RIDGE - 0.22, 0), 0.11, 0.13, wood, "Principal rafter", 0.012)
            beam((x, E_WALL - 0.02, 0), (x, E_WALL + 0.72, s * 1.55), 0.085, 0.09, wood, "Strut", 0.008)
            box(ironwork, x, E_WALL - 0.08, s * 2.95, 0.135, 0.19, 0.12, 0.006, "Truss shoe")
            bolt((x + 0.07, E_WALL - 0.08, s * 2.95), 0.022, (1, 0, 0), rusty)
        roundbar((x, E_WALL - 0.14, 0), (x, E_RIDGE - 0.2, 0), 0.016, ironwork, n=6, label="King rod")
    foghorns()


def foghorns():
    """Two great trumpets on a braced frame over the sea wall."""
    frame_ = ("steel", (0.3, 0.32, 0.36))
    for x in (-1.3, 1.3):
        for dx in (-0.36, 0.36):
            beam((x + dx, 3.42, 3.45), (x + dx, 3.42, 4.85), 0.075, 0.075, frame_, "Horn bearer", 0.006)
            beam((x + dx, 2.45, 3.52), (x + dx, 3.4, 4.65), 0.065, 0.065, frame_, "Horn strut", 0.006)
            box(frame_, x + dx, 2.9, 3.52, 0.12, 1.2, 0.03, 0.006, "Wall plate")
            for y in (2.42, 2.9, 3.4):
                bolt((x + dx, y, 3.54), 0.026, (0, 0, 1), rusty)
        for z in (3.9, 4.8):
            beam((x - 0.42, 3.42, z), (x + 0.42, 3.42, z), 0.07, 0.07, frame_, "Horn cross", 0.006)
        # Elbow out of the roof, long throat, flared bell.
        axis_y = 3.95
        tip = Matrix.Rotation(pi / 2, 3, "X")
        sweep("Horn elbow", hornblack, spline([(x, 3.9, 2.45), (x, 4.42, 2.85), (x, 4.2, 3.35), (x, axis_y, 3.9)], 0.12), 0.13, 14, up=(1, 0, 0))
        outer = [(0.13, 0.0), (0.145, 0.5), (0.185, 0.95), (0.25, 1.25), (0.35, 1.5), (0.49, 1.68), (0.55, 1.74)]
        revolve(outer + [(0.55, 1.77), (0.52, 1.77)], 24, hornblack, "Trumpet", sm=0.9, rot=tip, at=(x, axis_y, 3.9))
        revolve([(0.52, 1.77), (0.46, 1.68), (0.33, 1.48), (0.23, 1.22), (0.17, 0.95), (0.13, 0.5), (0.11, 0.05), (0.002, 0.05)], 24, dark, "Trumpet mouth", sm=0.9, rot=tip, at=(x, axis_y, 3.9))
        for zz, rr in ((0.04, 0.135), (0.62, 0.157), (1.22, 0.245)):
            sweep("Horn flange", rusty, [(x + (rr + 0.012) * sin(tau * i / 20), axis_y + (rr + 0.012) * cos(tau * i / 20), 3.9 + zz) for i in range(21)], 0.022, 5, caps=(False, False), up=(0, 0, 1))
            for i in range(8):
                a = i * tau / 8
                bolt((x + (rr + 0.012) * sin(a), axis_y + (rr + 0.012) * cos(a), 3.9 + zz + 0.02), 0.014, (0, 0, 1))
        for z in (3.9, 4.8):
            rr = 0.14 if z < 4 else 0.19
            box(frame_, x, (3.45 + axis_y - rr) / 2, z, 0.09, axis_y - rr - 3.45, 0.07, 0.006, "Saddle")
            solid_ = None
        sweep("Signal air pipe", rusty, [(x, 4.1, 3.6), (x * 0.5, 4.2, 3.4), (x * 0.3, 3.7, 3.55)], 0.035, 8, up=(1, 0, 0))


def gauge(x, y, z, r_=0.07, needle=0.6):
    """A dial facing +Z."""
    roundbar((x, y, z), (x, y, z + 0.035), r_, brasswork, n=16, label="Gauge body")
    roundbar((x, y, z + 0.035), (x, y, z + 0.038), r_ * 0.85, paperw, n=16, label="Gauge face")
    for i in range(7):
        a = -2.2 + i * 0.73
        box(ink, x + sin(a) * r_ * 0.66, y + cos(a) * r_ * 0.66, z + 0.039, 0.004, r_ * 0.2, 0.001, 0, "Tick", rot=Matrix.Rotation(-a, 3, "Z"))
    a = -2.2 + needle * 4.4
    box(("enamel", (0.8, 0.08, 0.05)), x + sin(a) * r_ * 0.3, y + cos(a) * r_ * 0.3, z + 0.041, 0.005, r_ * 0.75, 0.002, 0, "Needle", rot=Matrix.Rotation(-a, 3, "Z"))


def pipe(points, radius, spec=rusty, n=8, label="Pipe", joints=True):
    """A run of pipe with a collar at each bend."""
    for a, b in zip(points, points[1:]):
        roundbar(a, b, radius, spec, n=n, label=label)
    if joints:
        for i, p in enumerate(points[1:-1], 1):
            a, b = Vector(p) - Vector(points[i - 1]), Vector(points[i + 1]) - Vector(p)
            for v, d in ((a.normalized(), -1), (b.normalized(), 1)):
                c = Vector(p) + v * d * radius * 0.6
                roundbar(c - v * radius * 0.7, c + v * radius * 0.7, radius * 1.3, spec, n=n, label="Collar")


def generator():
    """Two-cylinder diesel on its bed, crank along X: flywheel at -X, dynamo at +X."""
    box(("slab", (0.85, 0.82, 0.78)), 0, 0.09, 0, 2.7, 0.18, 1.05, 0.025, "Engine plinth")
    for z in (-0.34, 0.34):
        box(castiron, 0, 0.23, z, 2.5, 0.1, 0.1, 0.012, "Bed rail")
        for x in (-1.1, -0.4, 0.4, 1.1):
            bolt((x, 0.285, z), 0.032, (0, 1, 0), tinmetal)
    rounded("Crankcase", machine, (-0.1, 0.53, 0), (1.05, 0.5, 0.66), 0.09, 3)
    for x in (-0.42, -0.1, 0.22):
        box(machine_dk, x, 0.5, 0.336, 0.25, 0.24, 0.016, 0.012, "Crankcase door")
        for sx in (-1, 1):
            for sy in (-1, 1):
                bolt((x + sx * 0.1, 0.5 + sy * 0.095, 0.346), 0.012, (0, 0, 1), tinmetal)
    for x in (-0.36, 0.16):
        lathe("Cylinder", machine, (x, 0.77, 0), (x, 1.22, 0), [(0, 0.23), (0.08, 0.23), (0.1, 0.19), (0.9, 0.19), (0.92, 0.225), (1, 0.225)], 20, up=(1, 0, 0))
        for y in (0.9, 0.99, 1.08):
            sweep("Cooling rib", machine, circle_at(x, y, 0, 0.196, 20), 0.016, 4, caps=(False, False))
        rounded("Cylinder head", castiron, (x, 1.31, 0), (0.42, 0.17, 0.46), 0.03, 2)
        rounded("Rocker cover", machine_dk, (x, 1.46, -0.02), (0.3, 0.13, 0.32), 0.05, 3)
        for dz in (-0.1, 0.08):
            bolt((x, 1.53, dz), 0.028, (0, 1, 0), brasswork)
        for sx in (-1, 1):
            for sz in (-1, 1):
                bolt((x + sx * 0.17, 1.397, sz * 0.19), 0.024, (0, 1, 0), tinmetal)
        pipe([(x, 1.31, -0.23), (x, 1.31, -0.36), (x, 1.42, -0.42)], 0.055, castiron, 10, "Exhaust branch")
        # Injector and its high pressure line down to the pump.
        lathe("Injector", tinmetal, (x + 0.11, 1.39, 0.13), (x + 0.11, 1.52, 0.17), [(0, 0.028), (0.6, 0.02), (1, 0.012)], 8)
        sweep("Injector line", ("enamel", (0.8, 0.5, 0.25)), spline([(x + 0.11, 1.52, 0.17), (x + 0.12, 1.55, 0.3), (x + 0.08, 1.15, 0.4), (x + 0.05, 0.86, 0.38)], 0.07), 0.007, 5)
    pipe([(-0.36, 1.42, -0.43), (0.62, 1.42, -0.43), (0.62, 3.2, -0.43), (0.62, 5.72, -0.43)], 0.08, ("steel", (0.55, 0.4, 0.32)), 12, "Exhaust")
    roundbar((0.62, 5.72, -0.43), (0.62, 5.8, -0.43), 0.13, castiron, n=12, label="Exhaust cowl")
    box(machine_dk, -0.1, 0.8, 0.38, 0.62, 0.14, 0.12, 0.014, "Fuel pump")
    # Flywheel.
    fx = -0.95
    for rr, t in ((0.6, 0.065), (0.52, 0.022)):
        sweep("Flywheel rim", castiron, [(fx, 0.72 + rr * cos(tau * i / 36), rr * sin(tau * i / 36)) for i in range(37)], t, 10, caps=(False, False), up=(1, 0, 0))
    for i in range(6):
        a = i * tau / 6
        sweep("Flywheel spoke", signal_red, [(fx, 0.72 + 0.1 * cos(a), 0.1 * sin(a)), (fx, 0.72 + 0.34 * cos(a + 0.12), 0.34 * sin(a + 0.12)), (fx, 0.72 + 0.55 * cos(a), 0.55 * sin(a))], [0.04, 0.03, 0.028], 8, squash=0.6, up=(1, 0, 0))
    lathe("Flywheel hub", castiron, (fx - 0.11, 0.72, 0), (fx + 0.11, 0.72, 0), [(0, 0.08), (0.15, 0.13), (0.85, 0.13), (1, 0.09)], 16)
    roundbar((fx - 0.19, 0.72, 0), (1.3, 0.72, 0), 0.05, tinmetal, n=12, label="Crankshaft")
    box(castiron, -1.17, 0.45, 0, 0.14, 0.5, 0.28, 0.02, "Outboard bearing")
    # Dynamo with ventilated end bells and its terminal box.
    lathe("Dynamo", machine, (0.66, 0.72, 0), (1.28, 0.72, 0), [(0, 0.2), (0.04, 0.33), (0.16, 0.35), (0.84, 0.35), (0.96, 0.33), (1, 0.16)], 24)
    for i in range(12):
        a = i * tau / 12
        box(dark, 1.285, 0.72 + 0.23 * cos(a), 0.23 * sin(a), 0.012, 0.1, 0.035, 0, "Vent slot", rot=Matrix.Rotation(a, 3, "X"))
    box(machine_dk, 0.97, 0.38, 0, 0.46, 0.2, 0.54, 0.02, "Dynamo feet")
    rounded("Terminal box", machine_dk, (0.97, 1.11, 0), (0.24, 0.13, 0.2), 0.02, 2)
    sweep("Power cable", dark, spline([(0.97, 1.17, 0), (1.25, 1.35, 0.05), (1.55, 0.7, 0.3), (1.65, 0.05, 0.45), (2.3, 0.03, 0.2), (3.0, 0.03, -0.55)], 0.1), 0.022, 6)
    box(("steel", (0.4, 0.42, 0.45)), 0.4, 1.02, 0.36, 0.34, 0.22, 0.05, 0.008, "Gauge board")
    gauge(0.32, 1.02, 0.386, 0.062, 0.1)
    gauge(0.48, 1.02, 0.386, 0.062, 0.05)
    sweep("Starting handle", tinmetal, [(-1.19, 0.72, 0), (-1.33, 0.72, 0), (-1.33, 0.5, 0.1), (-1.46, 0.5, 0.1)], 0.018, 8, up=(0, 0, 1))
    solid((0, 0.8, 0), (2.7, 1.6, 1.05))


def receiver(x, z, turn=0.0):
    """A riveted air bottle for the fog signal."""
    with frame(x, 0, z, turn):
        red_ = signal_red
        profile = [(0.0, 0.2), (0.2, 0.23), (0.36, 0.3), (0.43, 0.42), (0.43, 2.05), (0.36, 2.2), (0.2, 2.28), (0.0, 2.31)]
        revolve(profile, 28, red_, "Air receiver", sm=0.8)
        for y in (0.44, 0.98, 1.52, 2.03):
            revolve([(0.431, y - 0.045), (0.444, y - 0.04), (0.444, y + 0.04), (0.431, y + 0.045)], 28, red_, "Rivet band", sm=0.3)
            for i in range(26):
                a = i * tau / 26
                for dy in (-0.02, 0.022):
                    bolt((0.444 * sin(a), y + dy, 0.444 * cos(a)), 0.011, (sin(a), 0, cos(a)), red_)
        for j in range(12):
            bolt((0.431 * sin(0.3), 0.52 + j * 0.135, 0.431 * cos(0.3)), 0.012, (sin(0.3), 0, cos(0.3)), red_)
        for i in range(3):
            a = i * tau / 3 + 0.5
            beam((0.34 * sin(a), 0.36, 0.34 * cos(a)), (0.4 * sin(a), 0.0, 0.4 * cos(a)), 0.07, 0.07, castiron, "Receiver foot", 0.008)
        with frame(0, 0, 0, pi):
            gauge(0, 1.75, 0.43, 0.085, 0.3)
            rounded("Hand hole", castiron, (0, 0.72, 0.43), (0.24, 0.17, 0.03), 0.01, 2)
            for s in (-1, 1):
                bolt((s * 0.08, 0.72, 0.448), 0.018, (0, 0, 1), rusty)
        lathe("Safety valve", brasswork, (0, 2.3, 0), (0, 2.55, 0), [(0, 0.06), (0.25, 0.035), (0.5, 0.055), (0.8, 0.045), (1, 0.015)], 12, up=(1, 0, 0))
        solid((0, 1.2, 0), (0.88, 2.4, 0.88))


def wheel_valve(p, r_=0.08):
    x, y, z = p
    sweep("Valve wheel", signal_red, circle_at(x, y + 0.09, z, r_, 16), 0.011, 5, caps=(False, False))
    for i in range(3):
        a = i * tau / 3
        roundbar((x, y + 0.09, z), (x + r_ * sin(a), y + 0.09, z + r_ * cos(a)), 0.006, signal_red, n=4)
    lathe("Valve body", brasswork, (x, y - 0.05, z), (x, y + 0.095, z), [(0, 0.04), (0.45, 0.045), (0.6, 0.018), (1, 0.012)], 8, up=(1, 0, 0))


def compressor():
    """Single-stage air pump belted from a lay shaft motor, facing -Z."""
    box(("slab", (0.85, 0.82, 0.78)), 0, 0.07, 0, 1.55, 0.14, 0.6, 0.02, "Compressor plinth")
    rounded("Compressor case", machine, (-0.38, 0.37, 0), (0.46, 0.44, 0.36), 0.08, 3)
    lathe("Compressor barrel", machine, (-0.38, 0.58, 0), (-0.38, 0.95, 0), [(0, 0.15), (1, 0.14)], 16, up=(1, 0, 0))
    for j in range(6):
        sweep("Cooling fin", castiron, circle_at(-0.38, 0.63 + j * 0.052, 0, 0.158, 18), 0.011, 4, caps=(False, False))
    rounded("Compressor head", castiron, (-0.38, 1.02, 0), (0.3, 0.13, 0.3), 0.04, 2)
    lathe("Motor", machine_dk, (0.22, 0.34, 0), (0.66, 0.34, 0), [(0, 0.12), (0.06, 0.19), (0.94, 0.19), (1, 0.12)], 18)
    box(castiron, 0.44, 0.17, 0, 0.34, 0.08, 0.34, 0.012, "Motor feet")
    for x0, x1, y, rr in ((-0.38, -0.38, 0.45, 0.28), (0.12, 0.12, 0.34, 0.11)):
        zc = -0.26
        sweep("Pulley rim", castiron, [(x0 + rr * sin(tau * i / 24), y + rr * cos(tau * i / 24), zc) for i in range(25)], 0.024, 6, caps=(False, False), up=(0, 0, 1))
        for i in range(4):
            a = i * tau / 4 + 0.4
            roundbar((x0, y, zc), (x0 + rr * sin(a), y + rr * cos(a), zc), 0.018, castiron, n=6)
        roundbar((x0, y, zc - 0.03), (x0, y, -0.14 if x0 < 0 else 0.0), 0.035, tinmetal, n=10)
    belt = [(-0.38 - 0.305 * sin(a), 0.45 + 0.305 * cos(a), -0.26) for a in [pi * i / 12 for i in range(13)]]
    belt += [(0.12 + 0.135 * sin(a), 0.34 - 0.135 * cos(a), -0.26) for a in [pi * i / 8 for i in range(9)]]
    sweep("Drive belt", ("hide", (0.45, 0.32, 0.22)), belt + [belt[0]], 0.028, 6, squash=0.3, caps=(False, False), up=(0, 0, 1))
    solid((0, 0.55, 0), (1.55, 1.1, 0.66))


def switchboard():
    """Facing +Z, back on the wall at z = 0: slate panels in an angle iron frame."""
    for x in (-0.82, 0.82):
        box(castiron, x, 1.05, 0.13, 0.07, 2.1, 0.07, 0.008, "Board upright")
        beam((x, 1.9, 0.11), (x, 1.9, 0.0), 0.04, 0.04, castiron, "Board stay")
    for i in (-1, 0, 1):
        box(("slab", (0.3, 0.34, 0.4)), i * 0.525, 1.35, 0.13, 0.515, 1.25, 0.05, 0.012, "Slate panel")
        for sx in (-1, 1):
            for sy in (-1, 1):
                bolt((i * 0.525 + sx * 0.23, 1.35 + sy * 0.59, 0.157), 0.016, (0, 0, 1), brasswork)
        gauge(i * 0.525, 1.78, 0.155, 0.11, [0.02, 0.0, 0.04][i + 1])
    for i, x in enumerate((-0.62, -0.42, -0.1, 0.1, 0.42, 0.62)):
        # Knife switch: clips, hinge and a blade with a wooden grip, some thrown open.
        for y in (1.18, 1.38):
            box(brasswork, x, y, 0.17, 0.045, 0.03, 0.03, 0.004, "Switch clip")
        open_ = i % 3 == 0
        a = 1.1 if open_ else 0.08
        tip = (x, 1.18 + 0.2 * cos(a), 0.18 + 0.2 * sin(a))
        beam((x, 1.18, 0.18), tip, 0.022, 0.008, brasswork, "Switch blade", 0.002)
        roundbar(tip, (tip[0], tip[1] + 0.02, tip[2] + 0.07), 0.018, dark, n=8, label="Switch grip")
        box(paperw, x, 1.04, 0.158, 0.11, 0.04, 0.004, 0, "Circuit label")
        roundbar((x, 0.92, 0.155), (x, 0.92, 0.19), 0.028, castiron, n=10, label="Fuse")
    for x in (-0.5, 0.5):
        sweep("Board cable", dark, [(x, 0.75, 0.14), (x, 0.4, 0.12), (x * 1.2, 0.04, 0.1)], 0.022, 6, up=(1, 0, 0))
    pipe([(0.0, 1.98, 0.09), (0.0, 2.7, 0.05), (-1.4, 2.7, 0.05)], 0.022, ("steel", (0.4, 0.42, 0.45)), 8, "Conduit")
    solid((0, 1.05, 0.09), (1.72, 2.1, 0.18))


def workbench():
    """Facing +Z, back on the wall at z = 0."""
    wood = ("barnwood", (1.0, 0.9, 0.75))
    for i in range(4):
        box(tinted("barnwood", jit(wood[1], u(0.9, 1.08))), 0, 0.875, 0.1 + i * 0.165, 2.2, 0.065, 0.16, 0.007, "Bench plank")
    for x in (-1.0, 1.0):
        for z in (0.08, 0.6):
            box(wood, x, 0.42, z, 0.09, 0.84, 0.09, 0.01, "Bench leg")
    box(wood, 0, 0.28, 0.34, 1.92, 0.035, 0.52, 0.008, "Bench shelf")
    box(wood, 0, 0.78, 0.62, 2.05, 0.12, 0.028, 0.006, "Bench rail")
    # Engineer's vice on the near corner.
    x, z = 0.82, 0.6
    box(castiron, x, 0.93, z, 0.16, 0.045, 0.2, 0.01, "Vice base")
    for dz, h in ((0.0, 0.14), (0.14, 0.13)):
        rounded("Vice jaw", ("enamel", (0.12, 0.22, 0.4)), (x, 0.99 + h / 2 - 0.03, z + dz), (0.17, h, 0.055), 0.015, 2)
        box(tinmetal, x, 1.075, z + dz + (0.03 if dz == 0 else -0.03), 0.17, 0.035, 0.008, 0.002, "Jaw face")
    roundbar((x, 0.98, z - 0.02), (x, 0.98, z + 0.27), 0.022, tinmetal, n=10, label="Vice screw")
    roundbar((x - 0.11, 0.98, z + 0.25), (x + 0.11, 0.98, z + 0.25), 0.009, tinmetal, n=6, label="Vice handle")
    # Tools: spanners, hammer, oil can, a rag and a tool board.
    for i, ln in enumerate((0.34, 0.29, 0.24, 0.2)):
        xx, zz = -0.85 + i * 0.075, 0.42 + i * 0.012
        box(tinmetal, xx, 0.916, zz, 0.022, 0.01, ln, 0.003, "Spanner")
        for s in (-1, 1):
            sweep("Spanner jaw", tinmetal, [(xx + 0.022 * sin(a), 0.916, zz + s * (ln / 2 + 0.012) + 0.022 * cos(a) * s) for a in [-2.3 + 4.6 * j / 8 for j in range(9)]], 0.007, 4)
    roundbar((-0.35, 0.93, 0.3), (-0.05, 0.93, 0.48), 0.016, wood, n=8, label="Hammer shaft")
    box(castiron, -0.04, 0.937, 0.487, 0.055, 0.055, 0.13, 0.01, "Hammer head", rot=Matrix.Rotation(1.02, 3, "Y"))
    turned(("enamel", (0.6, 0.55, 0.2)), [(0.0, 0), (0.06, 0), (0.062, 0.1), (0.02, 0.14), (0.015, 0.16), (0.0, 0.16)], (0.25, 0.908, 0.22), 12, "Oil can")
    sweep("Oil spout", tinmetal, [(0.25, 1.06, 0.22), (0.3, 1.14, 0.22), (0.4, 1.15, 0.22)], [0.012, 0.007, 0.004], 6, up=(0, 0, 1))
    cloth_sheet(("cloth", (0.6, 0.45, 0.35)), 0.38, 0.66, 0.2, 0.42, 0.925, 0.03, 0.012, 7, 6, "Rag", 12)
    box(pine, 0, 1.55, 0.015, 1.9, 0.75, 0.028, 0.006, "Tool board")
    for i in range(9):
        xx = -0.8 + i * 0.2
        ln = 0.2 + (i * 7 % 4) * 0.07
        bolt((xx, 1.83, 0.035), 0.016, (0, 0, 1), rusty)
        box(tinmetal if i % 3 else wood, xx, 1.8 - ln / 2, 0.042, 0.028, ln, 0.016, 0.004, "Hanging tool")
        box(tinmetal if i % 2 else castiron, xx, 1.8 - ln, 0.045, 0.07 if i % 2 else 0.11, 0.05, 0.022, 0.006, "Tool head")
    for i in range(4):
        tin(-0.7 + i * 0.13, 0.298, 0.3, 0.055, 0.14, (0.2 + i * 0.25, 0.3, 0.25))
    rounded("Tool chest", ("enamel", (0.55, 0.1, 0.08)), (0.45, 0.41, 0.35), (0.6, 0.22, 0.3), 0.02, 2)
    solid((0, 0.46, 0.34), (2.2, 0.92, 0.68))


def drum(x, z, col, turn=0.0, lying=False):
    spec = ("enamel", col)
    profile = [(0.0, 0.02), (0.27, 0.02), (0.285, 0.0), (0.295, 0.03), (0.285, 0.06), (0.285, 0.27), (0.3, 0.29), (0.285, 0.31),
               (0.285, 0.57), (0.3, 0.59), (0.285, 0.61), (0.285, 0.83), (0.295, 0.86), (0.285, 0.89), (0.27, 0.87), (0.0, 0.87)]
    revolve(profile, 18, spec, "Oil drum", sm=0.5, at=(x, 0, z))
    for dx, dz, r_ in ((0.14, 0.08, 0.035), (-0.16, -0.05, 0.022)):
        roundbar((x + dx, 0.86, z + dz), (x + dx, 0.895, z + dz), r_, tinmetal, n=10, label="Bung")
    solid((x, 0.45, z), (0.56, 0.9, 0.56))


def fuel_tank():
    """A horizontal day tank on an angle iron stand, facing +Z."""
    for x in (-0.55, 0.55):
        for z in (-0.25, 0.25):
            box(castiron, x, 0.55, z, 0.055, 1.1, 0.055, 0.006, "Stand leg")
        box(castiron, x, 1.11, 0, 0.07, 0.06, 0.62, 0.006, "Saddle bar")
        beam((x, 0.15, -0.25), (x, 0.95, 0.25), 0.03, 0.03, castiron, "Stand brace")
    tank = ("enamel", (0.3, 0.34, 0.34))
    lathe("Fuel tank", tank, (-0.8, 1.46, 0), (0.8, 1.46, 0), [(0, 0.0), (0.02, 0.2), (0.06, 0.32), (0.94, 0.32), (0.98, 0.2), (1, 0.0)], 24)
    for x in (-0.55, 0.55):
        sweep("Tank strap", castiron, [(x, 1.46 + 0.33 * cos(tau * i / 24), 0.33 * sin(tau * i / 24)) for i in range(25)], 0.022, 4, caps=(False, False), up=(1, 0, 0))
    roundbar((0.3, 1.76, 0), (0.3, 1.86, 0), 0.06, brasswork, n=12, label="Filler cap")
    roundbar((0.82, 1.2, 0.05), (0.82, 1.72, 0.05), 0.014, pane, n=8, label="Sight glass")
    for y in (1.2, 1.72):
        pipe([(0.72, y, 0.05), (0.83, y, 0.05)], 0.02, brasswork, 8, "Glass cock", False)
    wheel_valve((-0.3, 1.0, 0.0), 0.06)
    solid((0, 0.9, 0), (1.65, 1.8, 0.66))


def engine_room():
    section("EngineRoom")
    with frame(-0.3, 0, 0.55, 0):
        generator()
    with frame(-2.9, 0, -2.6, 0):
        fuel_tank()
    pipe([(-3.2, 0.98, -2.6), (-3.2, 0.05, -2.6), (-3.2, 0.05, -0.2), (-1.7, 0.05, -0.05), (-0.75, 0.05, 0.9), (-0.45, 0.05, 0.93), (-0.45, 0.8, 0.93)], 0.018, ("enamel", (0.8, 0.5, 0.25)), 8, "Fuel line")
    receiver(3.95, 2.45, 0.6)
    receiver(2.95, 2.55, -0.1)
    with frame(1.35, 0, 2.55, 0):
        compressor()
    # Air main from the pump to the bottles and on up to the trumpets.
    pipe([(0.97, 1.05, 2.55), (0.75, 1.05, 2.55), (0.75, 2.75, 2.98), (3.95, 2.75, 2.98), (3.95, 2.75, 2.45), (3.95, 2.52, 2.45)], 0.035, rusty, 10, "Air main")
    pipe([(2.95, 2.5, 2.55), (2.95, 2.75, 2.98)], 0.035, rusty, 10, "Air branch", False)
    pipe([(1.9, 2.75, 2.98), (1.9, 3.3, 3.02), (0.0, 3.3, 3.02), (-1.3, 3.45, 3.02)], 0.035, rusty, 10, "Signal main")
    wheel_valve((1.9, 2.78, 2.98))
    wheel_valve((2.5, 2.78, 2.98))
    with frame(4.6, 0, -1.1, -pi / 2):
        switchboard()
    box(("hide", (0.12, 0.12, 0.12)), 4.05, 0.006, -1.1, 0.7, 0.012, 1.6, 0.003, "Rubber mat")
    with frame(-0.6, 0, -3.1, 0):
        workbench()
    # Spares racks along the north wall.
    with frame(2.45, 0, -2.83, 0):
        for x in (-0.95, 0, 0.95):
            for z in (-0.22, 0.22):
                box(castiron, x, 1.0, z, 0.045, 2.0, 0.045, 0.005, "Rack post")
        for y in (0.25, 0.8, 1.35, 1.9):
            box(pine, 0, y, 0, 1.96, 0.03, 0.5, 0.005, "Rack shelf")
        for i in range(3):
            x = -0.7 + i * 0.5
            box(("barnwood", (0.9, 0.82, 0.7)), x, 0.4, 0.02, 0.4, 0.27, 0.36, 0.012, "Spares crate")
            for yy in (0.33, 0.47):
                box(castiron, x, yy, 0.203, 0.41, 0.025, 0.005, 0, "Crate band")
        for i in range(8):
            tin(-0.82 + i * 0.16, 0.815, u(-0.05, 0.1), 0.06, u(0.12, 0.2), (u(0.2, 1.0), u(0.25, 0.5), 0.2))
        for i in range(4):
            x = -0.7 + i * 0.42
            sweep("Spare piston ring", tinmetal, circle_at(x, 1.375 + 0.008 * (i % 2), 0.0, 0.14, 18), 0.009, 4, caps=(False, False))
            sweep("Spare piston ring", tinmetal, circle_at(x + 0.02, 1.395, 0.02, 0.14, 18), 0.009, 4, caps=(False, False))
        for i in range(3):
            turned(tinmetal, [(0.0, 0), (0.09, 0), (0.09, 0.17), (0.06, 0.2), (0.06, 0.23), (0.0, 0.23)], (-0.6 + i * 0.55, 1.915, 0), 14, "Spare piston")
        solid((0, 1.0, 0), (1.96, 2.0, 0.5))
    drum(-4.2, 2.55, (0.12, 0.25, 0.42))
    drum(-3.55, 2.7, (0.55, 0.1, 0.07))
    drum(-4.2, 1.9, (0.2, 0.3, 0.2))
    # Fire buckets on their rail beside the doors.
    with frame(-4.6, 0, 1.95, pi / 2):
        pass
    box(pine, -4.57, 1.42, -2.0, 0.05, 0.1, 1.2, 0.008, "Bucket rail")
    for i in range(3):
        z = -2.4 + i * 0.4
        roundbar((-4.57, 1.4, z), (-4.42, 1.38, z), 0.01, castiron, n=6, label="Peg")
        bucket(-4.42, 1.03, z, signal_red)
    for i, (dx, dz) in enumerate([(0.0, 0.0), (0.12, 0.1)]):
        sweep("Hose coil", ("cloth", (0.9, 0.8, 0.55)), [(-4.54 + i * 0.05, 1.35 + (0.26 - j * 0.004) * cos(tau * j / 12), -0.0 - 2.85 + (0.26 - j * 0.004) * sin(tau * j / 12)) for j in range(25)], 0.028, 6, up=(1, 0, 0))
    # One bulkhead lamp over the board.
    pipe([(2.4, E_WALL - 0.16, -0.6), (2.4, 2.85, -0.6)], 0.015, ("steel", (0.4, 0.42, 0.45)), 6, "Lamp drop", False)
    turned(("enamel", (0.12, 0.26, 0.2)), [(0.2, 0.0), (0.21, 0.015), (0.09, 0.1), (0.045, 0.14), (0.0, 0.15)], (2.4, 2.72, -0.6), 16, "Lamp shade")
    revolve([(0.002, 0.095), (0.06, 0.09), (0.2, 0.004)], 16, ("enamel", (1.5, 1.45, 1.25)), "Shade lining", at=(2.4, 2.72, -0.6), sm=0.8)
    g = turned(glow, [(0.0, 0), (0.035, 0.015), (0.042, 0.045), (0.02, 0.075), (0.0, 0.08)], (2.4, 2.7, -0.6), 10, "Bulb")
    g["cast"] = False
    lampmark((2.4, 2.66, -0.6), 4.0, 6.5, (1.0, 0.66, 0.34), 0.6, 0.6)


# ---------------------------------------------------------------- oil store

def oil_store():
    section("OilStore")
    out = lambda a: whitewash
    inside = lambda a: ("ivory", (1.05, 1.02, 1.0))
    H = 2.4
    wall("x", -1.6, -1.34, -1.6, 1.6, H, [], out, inside, inside(0), outside="lo", lm=0.35)
    wall("x", 1.34, 1.6, -1.6, 1.6, H, [], inside, out, inside(0), outside="hi", lm=0.35)
    wall("z", -1.6, -1.34, -1.34, 1.34, H, [(-0.56, 0.56, 0.0, 2.16)], out, inside, ("ivory", BUFF), outside="lo", lm=0.35)
    wall("z", 1.34, 1.6, -1.34, 1.34, H, [], inside, out, inside(0), outside="hi", lm=0.35)
    box(("slab", (0.8, 0.78, 0.74)), 0, -0.08, 0, 3.2, 0.16, 3.2, 0, "Floor", 0.35)
    solid((0, -0.15, 0), (3.2, 0.3, 3.2))
    for z in (-0.66, 0.66):
        for j in range(5):
            w = 0.24 if j % 2 else 0.18
            box(tinted("ivory", stain(jit(BUFF, u(0.93, 1.07)), MOSSY, 0.5 - j * 0.25)), -1.6, 0.22 + j * 0.43, z + (w / 2 - 0.09) * (1 if z > 0 else -1), 0.05, 0.42, w, 0.012, "Jamb stone")
    box(dressed, -1.6, 2.28, 0, 0.07, 0.24, 1.6, 0.015, "Lintel")
    box(dressed, -1.56, 0.0, 0, 0.2, 0.05, 1.14, 0.012, "Sill stone")
    # Cornice and a pyramid roof of lapped lead with rolls on the hips.
    for x, z, w, d in [(0, -1.63, 3.44, 0.14), (0, 1.63, 3.44, 0.14), (-1.63, 0, 0.14, 3.12), (1.63, 0, 0.14, 3.12)]:
        box(dressed, x, H + 0.06, z, w, 0.13, d, 0.025, "Cornice")
    lead = [("steel", (0.46, 0.5, 0.56)), ("steel", (0.54, 0.55, 0.58)), ("steel", (0.62, 0.48, 0.38))]
    apex = Vector((0, H + 1.12, 0))
    corners = [Vector((-1.68, H + 0.12, -1.68)), Vector((-1.68, H + 0.12, 1.68)), Vector((1.68, H + 0.12, 1.68)), Vector((1.68, H + 0.12, -1.68))]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        for i in range(5):
            f0, f1 = i / 5, (i + 1) / 5
            pts = [a.lerp(apex, f0), b.lerp(apex, f0), b.lerp(apex, f1), a.lerp(apex, f1)]
            lift = Vector((0, 0.018, 0))
            pts = [pts[0] + lift, pts[1] + lift, pts[2], pts[3]]
            if i == 4:
                pts = pts[:3]
            f = tuple(range(len(pts)))
            if newell(pts)[1] < 0:
                f = f[::-1]
            mesh("Lead sheet", lead[(i * 2 + int(a.x > 0)) % 3], [tuple(p) for p in pts], [f])
            # The turned-down lip of the lap, closing the gap over the sheet below.
            lip = [tuple(pts[0] - lift), tuple(pts[1] - lift), tuple(pts[1]), tuple(pts[0])]
            out_ = (a + b) / 2
            mesh("Lead lap", lead[(i * 2 + int(a.x > 0)) % 3], lip, [(0, 1, 2, 3) if newell(lip).dot(Vector((out_.x, 0, out_.z))) > 0 else (3, 2, 1, 0)])
        sweep("Hip roll", ("steel", (0.5, 0.52, 0.56)), [tuple(a + Vector((0, 0.02, 0))), tuple(apex)], 0.045, 8)
    mesh("Soffit", ("barnwood", (0.6, 0.52, 0.42)), [(-1.68, H + 0.115, -1.68), (1.68, H + 0.115, -1.68), (1.68, H + 0.115, 1.68), (-1.68, H + 0.115, 1.68)], [(0, 1, 2, 3)])
    lathe("Roof vent", ("steel", (0.5, 0.52, 0.56)), (0, H + 1.05, 0), (0, H + 1.45, 0), [(0, 0.12), (0.4, 0.09), (0.5, 0.16), (0.75, 0.14), (1, 0.01)], 14, up=(1, 0, 0))
    # Iron door swung right back against the outer wall.
    with frame(-1.66, 0, -0.56, -pi / 2 - 1.45):
        iron_ = ("enamel", (0.14, 0.2, 0.22))
        box(iron_, 0.56, 1.09, 0, 1.08, 2.12, 0.035, 0.006, "Iron door")
        for f in (-1, 1):
            for y in (0.12, 1.09, 2.06):
                box(iron_, 0.56, y, f * 0.024, 1.04, 0.11, 0.014, 0.003, "Door strap")
                for i in range(8):
                    bolt((0.1 + i * 0.13, y, f * 0.032), 0.014, (0, 0, f), rusty)
            for x in (0.07, 1.05):
                box(iron_, x, 1.09, f * 0.022, 0.09, 1.86, 0.01, 0.003, "Door stile")
        for y in (0.35, 1.82):
            roundbar((0, y - 0.09, 0), (0, y + 0.09, 0), 0.026, ironwork, n=8)
        sweep("Hasp", ironwork, [(0.96, 1.2, -0.03), (0.96, 1.2, -0.08), (0.96, 1.05, -0.08), (0.96, 1.05, -0.03)], 0.012, 6, up=(1, 0, 0))
        solid((0.56, 1.09, 0), (1.08, 2.12, 0.06))
    # Shelves of cans at the back and down the north side.
    for yaw, pos, w in [(-pi / 2, (1.34, 0, 0.0), 2.6), (0.0, (-0.12, 0, -1.34), 1.9)]:
        with frame(*pos, yaw):
            for x in (-w / 2 + 0.03, 0, w / 2 - 0.03):
                box(pine, x, 0.85, 0.34, 0.05, 1.7, 0.05, 0.004, "Shelf post")
            for y in (0.55, 1.15, 1.7):
                box(pine, 0, y, 0.19, w, 0.035, 0.36, 0.005, "Shelf")
                box(pine, 0, y + 0.06, 0.365, w, 0.035, 0.02, 0, "Shelf lip")
                x = -w / 2 + 0.2
                while x < w / 2 - 0.15:
                    fuel_can(x, y + 0.018, 0.18, [(0.55, 0.1, 0.07), (0.2, 0.3, 0.2), (0.42, 0.44, 0.4)][int(abs(x) * 7 + y * 3) % 3])
                    x += 0.38 + u(0, 0.14)
            solid((0, 0.87, 0.19), (w, 1.74, 0.38))
    drum(0.1, 0.95, (0.55, 0.1, 0.07))
    turned(tinmetal, [(0.0, 0.0), (0.02, 0.0), (0.02, 0.1), (0.14, 0.24), (0.15, 0.26), (0.13, 0.24), (0.0, 0.11)], (0.1, 0.87, 0.95), 14, "Funnel")


def fuel_can(x, y, z, col):
    spec = ("enamel", col)
    box(spec, x, y + 0.17, z, 0.17, 0.34, 0.26, 0.028, "Fuel can")
    for f in (-1, 1):
        box(spec, x + f * 0.087, y + 0.17, z, 0.006, 0.02, 0.19, 0, "Pressed rib", rot=Matrix.Rotation(0.9, 3, "X"))
        box(spec, x + f * 0.087, y + 0.17, z, 0.006, 0.02, 0.19, 0, "Pressed rib", rot=Matrix.Rotation(-0.9, 3, "X"))
    sweep("Can handle", spec, [(x, y + 0.33, z - 0.08), (x, y + 0.39, z - 0.06), (x, y + 0.39, z + 0.03), (x, y + 0.33, z + 0.05)], 0.012, 4, up=(1, 0, 0))
    roundbar((x, y + 0.34, z + 0.085), (x, y + 0.385, z + 0.1), 0.026, tinmetal, n=10, label="Can cap")


#--MAIN--
tower()
gallery()
lantern()
lens()
cottage()
cottage_roof()
cottage_rooms()
engine_house()
engine_roof()
engine_room()
oil_store()
save("Light.blend", 46, (0, 0, 14))
