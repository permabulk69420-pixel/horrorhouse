"""Bare oaks, perimeter, carriage lamps and the old drive."""

import math
from math import cos, pi, sin

from geo import (
    R,
    Y,
    add,
    beam,
    box,
    collision,
    face,
    iron,
    lamp,
    length,
    local,
    mul,
    picture,
    rod,
    sub,
    turned,
    unit,
    white,
    world,
)
from house import lantern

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


def branch(p, d, r, depth, close):
    n = 3 if r < 0.045 else (5 if r < 0.14 else 8)
    end = add(p, d)
    ex, ey, ez = world(end)
    if abs(ex) < 9.44 and -6.54 < ez < 8.592 and ey < 12.0:
        return
    rod("bark", p, end, r, (0.886, 0.872, 0.889), r * (0.68 if depth else 0.091), sides=n, caps=False)
    if depth == 0:
        return
    for i in range(2 if depth < 5 else 3):
        a = U(0, 6.283)
        vec = unit(add(unit(d), mul((sin(a), U(-0.84, 0.873), cos(a)), U(0.381, 1.613))))
        if end[1] < 3.25:
            vec = unit((vec[0], max(0.51, vec[1]), vec[2]))
        v = mul(vec, length(d) * U(0.562, 0.893))
        branch(sub(end, mul(unit(d), r * 0.247)), v, r * (0.683 if i == 0 else 0.529), depth - 1, close)


def oak(x, z, h, near=True):
    with local(x, 0, z):
        r = h * 0.041
        if near:
            collision((0, 1.41, 0), (r * 1.746, 3.991, r * 1.746))
        p = (0, -0.06, 0)
        if near:
            for j in range(7):
                a = j * 0.898
                rod(
                    "bark",
                    (0, r * 1.831, 0),
                    (cos(a) * r * 2.985, -0.024, sin(a) * r * 2.985),
                    r * 0.583,
                    white,
                    0.042,
                    sides=6,
                    caps=False,
                )
        for j in range(3):
            q = add(p, (U(-0.286, 0.286), h * 0.128, U(-0.286, 0.286)))
            rod("bark", p, q, r, white, r * 0.747, 9 if near else 6, False)
            p = sub(q, (0, 0.113, 0))
            r *= 0.816
            for k in range(2):
                if j == 0 and (not near or h < 8):
                    continue
                a = U(0, pi) + k * pi
                branch(p, mul((sin(a), U(0.272, 1.367), cos(a)), h * 0.17), r * 0.64, 5 if near else 2, near)
        branch(p, (U(-0.714, 0.716), h * 0.244, U(-0.616, 0.618)), r, 6 if near else 3, near)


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
            lamp((0, 2.661, 0), 12, 6.957, (1, 0.473, 0.173), 0.232, 1.6)


def fence(width, detail=False):
    count = round(width / 3.9)
    step = width / count
    for j in range(count):
        x = -width * 0.5 + j * step
        box("brick", x + 0.5 * step, 0.387, 0, step, 0.774, 0.334, (0.61, 0.641, 0.682), density=0.46)
        box("ivory", x + 0.5 * step, 0.798, 0, step, 0.096, 0.399, sand, density=0.41)
        box("brick", x, 1.013, 0, 0.494, 2.026, 0.484, (0.718, 0.701, 0.716), density=0.46)
        box("ivory", x, 2.084, 0, 0.601, 0.122, 0.586, sand)
        for y in (0.967, 1.676):
            box("steel", x + 0.5 * step, y, 0, step, 0.062, 0.074, iron)
        for i in range(19):
            k = x + 0.29 + i * (step - 0.58) / 18
            box("steel", k, 1.351, 0, 0.026, 1.084, 0.028, iron, skip="tu")
            if detail:
                rod("steel", (k, 1.829, 0), (k, 2.011, 0), 0.051, iron, 0.003, sides=4, caps=False)
    collision((0, 0.924, 0), (width, 1.848, 0.353))


def gate():
    for s in (-1, 1):
        with local(s * 1.924, 0, 22.51):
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
            with local(yaw=pi if s == -1 else 0):
                lantern(0, 2.131, -s * 0.609)
        with local(s * 0.802, 0, 22.564):
            for k in range(11):
                x = (k - 5) * 0.146
                h = 2.131 + 0.57 * math.cos((x + s * 0.802) * 0.95)
                box("steel", x, h * 0.5, 0, 0.034, h, 0.039, iron)
                rod("steel", (x, h, 0), (x, h + 0.235, 0), 0.057, iron, 0.002, 4)
                if k < 10:
                    beam(
                        "steel",
                        (x, h - 0.12, 0),
                        (x + 0.146, 2.011 + 0.57 * math.cos((x + 0.146 + s * 0.802) * 0.95), 0),
                        0.048,
                        0.083,
                        iron,
                    )
            for y in (0.23, 0.814, 1.72):
                box("steel", 0, y, 0, 1.586, 0.071, 0.057, iron)
            collision((0, 1.199, 0), (1.658, 2.392, 0.146))
    with local(z=22.38, yaw=pi):
        picture("sign", 0, 1.298, 0, 2.197, 0.549)


def grounds():
    with local(y=-0.6, name="Drive"):
        box("soil", 0, -0.24, 0, 72, 0.48, 72, (0.873, 0.816, 0.781), True, skip="fblru", density=0.265)
        box(
            "stone",
            0,
            -0.064,
            16.38,
            2.814,
            0.142,
            13.369,
            (0.825, 0.817, 0.774),
            skip="fblru",
            density=0.813,
        )
        for s in (-1, 1):
            for i in range(28):
                with local(s * 1.451, 0, 9.993 + i * 0.469, U(-0.056, 0.058)):
                    box("tile", 0, 0.004, 0, 0.183, U(0.062, 0.097), 0.461, sand)
            carriage(s * 1.869, 11.853 if s == 1 else 15.768)
        gate()
        with local(-9.99, 0, 22.51):
            fence(16.02, True)
        with local(9.99, 0, 22.51, pi):
            fence(16.02, True)
        for s in (-1, 1):
            with local(18 * s, 0, 2.25, pi / 2, name="Boundary" + str(s)):
                fence(40.5)
        with local(0, 0, -18, 0, name="Beyond"):
            fence(36)
        for x, z, h in [
            (-8.86, 12, 11.8),
            (7.02, 13.33, 12.1),
            (-5.36, 17.46, 10.773),
            (9.616, 19.38, 12.034),
            (-14.6, 2, 14.14),
            (13.612, 4.2, 10.57),
            (14.247, -6.274, 12.53),
            (-12.75, -9.747, 12.14),
            (6.56, -10.37, 10.492),
            (-3.623, -12.331, 14.57),
        ]:
            with local(name="Oaks" + str(int(x))):
                oak(x, z, h)
                for j in range(64):
                    a = U(0, 2 * pi)
                    d = U(0.6, 3.204)
                    tuft(x + cos(a) * d, z + sin(a) * d, U(0.192, 0.611))
        for s in (-1, 1):
            with local(name="Wood" + str(s)):
                for i in range(14):
                    oak(s * U(19.5, 32.6), U(-23, 28), U(9.0, 21.0), False)
                for i in range(13):
                    oak(U(-21, 21), s * U(23.6, 33.8), U(9.0, 21.0), False)
        with local(name="Briars"):
            for s in (-1, 1):
                for j in range(91):
                    tuft(s * U(1.53, 2.264), U(9.883, 22.351), U(0.15, 0.51))
                for j in range(111):
                    tuft(s * U(3.2, 10.2), U(8.18, 9.73), U(0.143, 0.57))
                for j in range(211):
                    tuft(s * U(9.32, 17.63), U(-16.47, 19.39), U(0.23, 0.68))
                for j in range(118):
                    tuft(s * U(0.1, 16.87), U(-17.513, -9.04), U(0.18, 0.62))
            for p in [
                (-8.804, 8, 0, 5.4),
                (-6.427, 8, 0, 3.7),
                (-3.201, 8, 0, 4.6),
                (8.55, 6, 0, 6.2),
                (9, 2.138, pi / 2, 4.417),
                (-9, -0.214, -pi / 2, 6.31),
                (2, -6, pi, 4.1),
            ]:
                ivy(*p)
            for i in range(615):
                x, z = U(-1.443, 1.443), U(9.913, 22.421)
                if abs(x) < 0.992 and i % 4:
                    continue
                with local(x, U(0.009, 0.016), z, U(0, pi * 2)):
                    face(
                        "paint",
                        [(-0.074, 0, 0), (0, 0.009, 0.036), (0.061, 0, 0), (-0.02, 0.016, -0.034)],
                        R.choice(leaf_palette),
                    )
            for s in (-1, 1):
                for j in range(39):
                    x = s * U(3.401, 9.337)
                    z = U(8.501, 9.543)
                    sprig(x, U(0.142, 0.412), z, U(0.246, 0.487))
        carriage(-7.56, -10.407)
