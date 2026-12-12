"""Bare oaks, perimeter, carriage lamps and the old drive."""

import math
from math import cos, pi, sin

from geo import (
    R,
    Y,
    add,
    box,
    collision,
    face,
    iron,
    lamp,
    local,
    mul,
    picture,
    rod,
    sub,
    turned,
    white,
)
from house import lantern
from woodland import oak

U = R.uniform
leaf_palette = [
    (0.573, 0.328, 0.15),
    (0.357, 0.334, 0.209),
    (0.426, 0.474, 0.204),
    (0.29, 0.357, 0.143),
    (0.351, 0.242, 0.084),
]
moss = (0.319, 0.435, 0.227)
sand = (0.647, 0.673, 0.625)


def tuft(x, z, size):
    for j in range(9):
        a = U(0, 2 * pi)
        q = (sin(a), 0, cos(a))
        p = add((x, -0.035, z), mul(q, U(0.015, 0.201)))
        v = mul((cos(a), 0, -sin(a)), U(0.013, 0.036))
        tip = add(add(p, mul(q, size * U(0.161, 0.884))), (0, size * U(0.458, 1.297), 0))
        face(
            "soil",
            (sub(p, v), add(p, v), tip),
            R.choice(((0.812, 1.09, 0.64), (0.831, 0.739, 0.492), (1.38, 1.235, 0.924))),
            normals=(Y, Y, Y),
        )


def sprig(x, y, z, s):
    for i in range(8):
        a = U(0, 2 * pi)
        u = (cos(a) * s, 0, sin(a) * s)
        v = (-sin(a) * s, 0, cos(a) * s)
        p = (x, y, z)
        tip = add(add(p, u), (0, s * U(-0.4, 0.904), 0))
        center = mul(add(tip, p), 0.5)
        pts = [p, add(center, mul(v, 0.38)), tip, sub(center, mul(v, 0.248))]
        tint = R.choice(leaf_palette)
        for loop in (pts, pts[::-1]):
            face("paint", loop, tint, density=0)


def ivy(x, z, yaw, h):
    with local(x, 0, z, yaw):
        for i in range(4):
            p = (U(-0.3, 0.3), 0.27, 0.24)
            for j in range(int(h * U(2.3, 5.27))):
                q = add(p, (U(-0.153, 0.149), U(0.116, 0.279), U(-0.018, 0.019)))
                rod("bark", p, q, 0.027 * (1 - j / (h * 6)), moss, sides=4, caps=False)
                sprig(*q, U(0.091, 0.249))
                p = q


def carriage(x, z):
    with local(x, 0, z):
        turned(
            "steel",
            0,
            0,
            0,
            [
                (0, 0.206),
                (0.093, 0.197),
                (0.121, 0.154),
                (0.67, 0.126),
                (0.78, 0.087),
                (0.843, 0.119),
                (0.931, 0.071),
                (2.291, 0.042),
                (2.393, 0.097),
                (2.436, 0.179),
            ],
            iron,
            10,
        )
        collision((0, 1.218, 0), (0.242, 2.436, 0.242))
        with local(casts=False):
            rod("glow", (0, 2.429, 0), (0, 2.887, 0), 0.136, (1.0, 0.714, 0.361), 0.185, 6)
            for j in range(6):
                a = j * pi / 3
                rod(
                    "steel",
                    (0.14 * cos(a), 2.421, 0.14 * sin(a)),
                    (0.192 * cos(a), 2.886, 0.192 * sin(a)),
                    0.018,
                    iron,
                    sides=5,
                )
            turned(
                "steel",
                0,
                2.867,
                0,
                [(0, 0.258), (0.054, 0.254), (0.222, 0.074), (0.313, 0.072), (0.44, 0.006)],
                iron,
                6,
            )
            lamp((0, 2.661, 0), 7.5, 5.68, (1, 0.473, 0.173), 0.232, 1.6)


def pier(x):
    box("brick", x, 1.013, 0, .494, 2.026, .484, (.718, .701, .716), density=.46)
    box("ivory", x, 2.084, 0, .601, .122, .586, sand)


def fence(width, detail=False, start_post=True, end_post=False):
    count = round(width / 3.9)
    step = width / count
    for j in range(count):
        x = -width * .5 + j * step
        if j or start_post:
            pier(x)
        # End inside the piers instead of overlapping the perpendicular bay.
        mid = x + .5 * step
        span = step - .44
        box("brick", mid, .387, 0, span, .774, .334, (.61, .641, .682), density=.46)
        box("ivory", mid, .798, 0, span, .096, .399, sand, density=.41)
        for y in (.967, 1.676):
            box("iron", mid, y, 0, span, .078, .088, iron, skip="lr")
        for i in range(19):
            k = x + .32 + i * (step - .64) / 18
            top = 1.843 if detail else 1.893
            box("iron", k, (.82 + top)/2, 0, .042, top - .82, .042, iron, skip="u")
            if detail:
                turned("iron", k, 1.826, 0, [(0, .036), (.031, .052), (.158, .015), (.176, .010)], iron, 8)
    if end_post:
        pier(width * .5)
    collision((0, .924, 0), (width, 1.848, .353))


def gate_arch(points):
    # Shared cross-sections keep the curved rail sides flush at each bend.
    def section(x, y):
        return [(x, y + dy, dz) for dy, dz in ((-.043, .036), (.043, .036), (.043, -.036), (-.043, -.036))]
    rings = [section(*p) for p in points]
    for a, b in zip(rings, rings[1:]):
        for i in range(4):
            face("iron", (a[i-1], b[i-1], b[i], a[i]), iron, density=0)
    face("iron", rings[0], iron)
    face("iron", rings[-1][::-1], iron)


def gate():
    for s in (-1, 1):
        with local(s * 1.924, 0, 31.51):
            box("brick", 0, 1.376, 0, 0.731, 2.752, 0.714, white, True)
            for a in (0.402, 2.571, 2.763):
                box("ivory", 0, a, 0, 0.879, 0.127, 0.862, sand)
            turned(
                "steel",
                0,
                2.818,
                0,
                [(0, 0.238), (0.122, 0.108), (0.281, 0.176), (0.424, 0.141), (0.879, 0.012)],
                iron,
            )
            with local(yaw=pi):
                lantern(0, 2.131, 0.609)
        with local(s * 0.802, 0, 31.564):
            arch = []
            for k in range(11):
                x = (k - 5) * 0.146
                h = 2.131 + 0.57 * math.cos((x + s * 0.802) * 0.95)
                box("iron", x, h * .5, 0, .044, h, .046, iron, skip="u")
                turned("iron", x, h - .016, 0, [(0, .037), (.039, .058), (.218, .014), (.24, .009)], iron, 8)
                arch.append((x, h - .12))
            gate_arch(arch)
            for y in (.23, .814, 1.72):
                box("iron", 0, y, 0, 1.586, .071, .062, iron)
            collision((0, 1.199, 0), (1.658, 2.392, 0.146))
    with local(z=31.38, yaw=pi):
        picture("sign", 0, 1.298, 0, 2.197, 0.549)


def grounds():
    with local(y=-0.6, name="Drive"):
        box("soil", 0, -0.24, 0, 108, 0.48, 108, (0.873, 0.816, 0.781), True, skip="fblru", density=0.192)
        box("stone", 0, -0.064, 22.64, 3.295, 0.142, 17.82, (0.825, 0.817, 0.774), skip="fblru", density=0.86)
        for s in (-1, 1):
            for i in range(38):
                with local(s * 1.712, 0, 13.974 + i * 0.469, U(-0.039, 0.039)):
                    box("tile", 0, 0.004, 0, 0.183, U(0.062, 0.097), 0.461, sand)
            carriage(s * 2.236, 16.737 if s == 1 else 21.731)
        gate()
        with local(-14, 0, 31.51):
            fence(24, True)
        with local(14, 0, 31.51, pi):
            fence(24, True)
        for s in (-1, 1):
            with local(26 * s, 0, 2.75, pi / 2, name="Boundary" + str(s)):
                fence(57.5, start_post=False)
        with local(0, 0, -26, name="Beyond"):
            fence(52, end_post=True)
        for i, (x, z, h) in enumerate(
            [
                (-15.79, 20.95, 15.37),
                (10.137, 18.57, 15.1),
                (-6.28, 24.37, 13.1),
                (7.92, 25.28, 15.864),
                (-20.61, 6.21, 17.2),
                (19.837, 7.887, 14.66),
                (22.778, 0.773, 13.78),
                (-18.63, -11.3, 16.273),
                (8.121, -18.911, 13.921),
                (-1.183, -22.927, 16.713),
            ]
        ):
            with local(name="Oak%02d" % i):
                oak(x, z, h)
                for j in range(87):
                    a = U(0, 2 * pi)
                    d = U(0.639, 4.06)
                    tuft(x + cos(a) * d, z + sin(a) * d, U(0.192, 0.611))
        for s in (-1, 1):
            with local(name="Wood" + str(s)):
                for i in range(22):
                    oak(s * U(27.45, 42.11), U(-33, 36), U(11, 25), False)
            with local(name="Grove" + str(s)):
                for i in range(21):
                    oak(U(-29, 29), s * U(32.86, 46), U(12, 24), False)
        with local(name="Briars"):
            for s in (-1, 1):
                for j in range(169):
                    tuft(s * U(1.832, 2.77), U(13.82, 31.35), U(0.15, 0.48))
                for j in range(187):
                    tuft(s * U(5.82, 15.24), U(18.5, 20.16) if s < 0 else U(12.218, 14.62), U(0.14, 0.573))
                for j in range(279):
                    tuft(s * U(13.651, 25.34), U(-25, 27), U(0.21, 0.71))
                for j in range(166):
                    tuft(s * U(0.1, 25.35), U(-25.35, -16.27), U(0.19, 0.69))
            for p in [
                (-13.293, 15.2, 0, 5.76),
                (-12.411, 15.2, 0, 3.55),
                (-4.714, 15.2, 0, 4.88),
                (12.794, 9, 0, 6.12),
                (13.5, 4.719, pi / 2, 5.337),
                (-13.5, -0.376, -pi / 2, 6.2),
                (3.976, -12.6, pi, 5.73),
            ]:
                ivy(*p)
            for i in range(842):
                x, z = U(-1.627, 1.627), U(13.901, 31.287)
                if abs(x) < 1.119 and i % 4:
                    continue
                with local(x, U(0.009, 0.016), z, U(0, pi * 2)):
                    face(
                        "paint",
                        [(-0.074, 0, 0), (0, 0.009, 0.036), (0.061, 0, 0), (-0.02, 0.016, -0.034)],
                        R.choice(leaf_palette),
                    )
            for s in (-1, 1):
                for j in range(61):
                    x = s * U(5.796, 13.841)
                    z = U(18.56, 19.33) if s < 0 else U(12.361, 13.487)
                    sprig(x, U(0.142, 0.412), z, U(0.246, 0.487))
        carriage(-3.481, -16.28)
