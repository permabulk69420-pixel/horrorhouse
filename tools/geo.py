"""Metre-scale modelling primitives. Coordinates follow Godot, +Z faces the drive."""

import contextlib
import random
from collections import defaultdict
from math import cos, pi, sin, sqrt

library = {}
zones = defaultdict(lambda: defaultdict(list))
bodies = defaultdict(list)
lamps = []
halos = []
hinges = {}
zone = "Grounds"
origin = (0, 0, 0)
angle = 0.0
shadow = True
R = random.Random(1859)
Y = (0, 1, 0)
X = (1, 0, 0)
Z = (0, 0, 1)


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def length(a):
    return sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)


def unit(a):
    return mul(a, 1 / max(1e-10, length(a)))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def rotate(p, t):
    c, s = cos(t), sin(t)
    x, y, z = p
    return (x * c + z * s, y, z * c - x * s)


def world(p):
    return add(origin, rotate(p, angle))


@contextlib.contextmanager
def local(x=0, y=0, z=0, yaw=0, name=None, casts=None):
    global origin, angle, zone, shadow
    old = (origin, angle, zone, shadow)
    origin = world((x, y, z))
    angle += yaw
    if name:
        zone = name
    if casts != None:
        shadow = casts
    yield
    origin, angle, zone, shadow = old


def collision(p, size, pitch=0):
    bodies[zone].append((world(p), size, angle, pitch))


def lamp(p, power=8, r=6, shade=(1, 0.45, 0.16), size=0.13, glow=0.6):
    lamps.append((*world(p), *mul(shade, power), size, r))
    if glow:
        halos.append((world(p), glow, shade))


# Material base repeats (metres), gain in sRGB, polish.
materials = {
    "oak": (1.25, (1.24, 1.31, 1.48), 0.36),
    "floor": (3.1, (1.0, 1.02, 1.17), 0.54),
    "panel": (2.1, (2.05, 2.46, 2.36), 0.38),
    "paper": (2, (1.36, 1.36, 1.31), 0.015),
    "plaster": (2.75, (1.26, 1.32, 1.38), 0.02),
    "brick": (2.4, (0.86, 0.89, 0.96), 0.03),
    "paint": (1.55, (1.7, 1.85, 1.92), 0.14),
    "roof": (2.35, (0.54, 0.64, 0.72), 0.24),
    "soil": (4.2, (1.09, 1.26, 1.14), 0.01),
    "bark": (1.8, (1.45, 1.52, 1.63), 0.02),
    "stone": (2.4, (1.18, 1.25, 1.33), 0.12),
    "cloth": (1, (1.37, 1.37, 1.36), 0.08),
    "hide": (0.82, (1.85, 2.12, 3.41), 0.39),
    "steel": (0.72, (1.15, 1.22, 1.42), 0.66),
    "tile": (2.5, (1.52, 1.55, 1.63), 0.45),
    "ivory": (1, (1.67, 1.73, 1.81), 0.18),
    "portraits": (1, (1.45, 1.45, 1.45), 0.11),
    "rug": (1, (1.23, 1.23, 1.23), 0.01),
    "dial": (1, (1, 1, 1), 0.25),
    "glow": (1, (1, 1, 1), 0),
    "damask": (1.55, (1.45, 1.45, 1.45), 0.02),
    "glass": (1, (1, 1, 1), 0.5),
    "sign": (1, (1, 1, 1), 0.25),
    "pane": (1, (1, 1, 1), 0),
}
white = (1.0, 1.0, 1.0)
dark = (0.26, 0.23, 0.21)
brass = (1.29, 1.07, 0.65)
iron = (0.24, 0.28, 0.33)
wine = (0.66, 0.13, 0.16)


def face(mat, pts, tint=white, uv=None, normals=None, density=1):
    if uv is None:
        s = materials[mat][0]
        w, h = length(sub(pts[1], pts[0])) / s, length(sub(pts[-1], pts[0])) / s
        uv = ((0, h), (w, h), (w, 0), (0, 0)) if len(pts) == 4 else ((0, h), (w, h), (0, 0))
    if normals is None:
        n = unit(cross(sub(pts[1], pts[0]), sub(pts[-1], pts[0])))
        normals = [n] * len(pts)
    zones[zone][mat].append(
        (
            tuple(world(p) for p in pts),
            tuple(rotate(n, angle) for n in normals),
            uv,
            tint,
            shadow and mat not in ("glow", "glass"),
            density,
        )
    )


def plane(mat, p, u, v, tint=white, uv=None, density=1):
    a = sub(p, mul(add(u, v), 0.5))
    face(mat, (a, add(a, u), add(a, add(u, v)), add(a, v)), tint, uv, density=density)


def box(mat, x, y, z, w, h, d, tint=white, solid=False, skip="", density=1):
    if solid:
        collision((x, y, z), (w, h, d))
    for side, off, u, v in (
        ("f", (0, 0, d / 2), (w, 0, 0), (0, h, 0)),
        ("b", (0, 0, -d / 2), (-w, 0, 0), (0, h, 0)),
        ("r", (w / 2, 0, 0), (0, 0, -d), (0, h, 0)),
        ("l", (-w / 2, 0, 0), (0, 0, d), (0, h, 0)),
        ("t", (0, h / 2, 0), (w, 0, 0), (0, 0, -d)),
        ("u", (0, -h / 2, 0), (w, 0, 0), (0, 0, d)),
    ):
        if side not in skip:
            plane(mat, add((x, y, z), off), u, v, tint, density=density)


def beam(mat, a, b, w, h=None, tint=white):
    t = sub(b, a)
    n = unit(cross(Y if abs(unit(t)[1]) < 0.99 else Z, t))
    v = mul(unit(cross(t, n)), h or w)
    u = mul(n, w)
    center = mul(add(a, b), 0.5)
    for k in (1, -1):
        plane(mat, add(center, mul(v, k * 0.5)), mul(t, k), u, tint)
        plane(mat, add(center, mul(u, k * 0.5)), mul(v, k), t, tint)
        plane(mat, add(center, mul(t, k * 0.5)), mul(u, k), v, tint)


def rod(mat, a, b, r, tint=white, r2=None, sides=9, caps=True):
    t = unit(sub(b, a))
    u = unit(cross(t, Z if abs(t[2]) < 0.98 else X))
    v = cross(t, u)
    if r2 == None:
        r2 = r
    ring = [add(mul(u, cos(i * 2 * pi / sides)), mul(v, sin(i * 2 * pi / sides))) for i in range(sides)]
    for i, n in enumerate(ring):
        m = ring[(i + 1) % sides]
        p, q = add(a, mul(n, r)), add(a, mul(m, r))
        s, l = add(b, mul(m, r2)), add(b, mul(n, r2))
        slope = mul(t, (r - r2) / length(sub(a, b)))
        nn, mm = unit(add(n, slope)), unit(add(m, slope))
        face(mat, (p, q, s, l), tint, normals=(nn, mm, mm, nn), density=0)
        if caps:
            face(mat, (a, q, p), tint)
            face(mat, (b, l, s), tint)


def turned(mat, x, y, z, profile, tint=white, n=10):
    for (a, r), (b, s) in zip(profile, profile[1:]):
        rod(mat, (x, y + a, z), (x, y + b, z), r, tint, s, n, False)


def picture(mat, x, y, z, w, h, tint=white, uv=(0, 0, 1, 1)):
    a, b, c, d = uv
    plane(mat, (x, y, z), (w, 0, 0), (0, h, 0), tint, ((a, d), (c, d), (c, b), (a, b)))


def rug(x, y, z, w, d, tint=white):
    plane("rug", (x, y + 0.012, z), (w, 0, 0), (0, 0, -d), tint, ((0, 1), (1, 1), (1, 0), (0, 0)))


def model(name, x, y, z, yaw=0, scale=1, overrides=None):
    with local(x, y, z, yaw):
        for m, p, n, uv, t in library[name]:
            if overrides:
                t = overrides.get(m, t)
            face(m, [mul(v, scale) for v in p], t, uv, n, 0)
