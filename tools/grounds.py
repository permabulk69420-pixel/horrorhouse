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
from outbuildings import barn, garden, place
from woodland import grove, oak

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


def creepers(x, top):
    # Drooping lengths of ivy, broad at the coping and sparse at the tips.
    with local(x, top, 0.325):
        for j in range(6):
            p = (j * 0.177 - 0.48, 0.029, U(0.008, 0.056))
            for k in range(R.randint(3, 13)):
                q = add(p, (U(-0.082, 0.082), U(-0.161, -0.123), U(-0.009, 0.009)))
                face("soil", [p, q, add(q, (0.022, 0, 0)), add(p, (0.022, 0, 0))], moss, density=0)
                for s in [-1, 1]:
                    a = U(0.061, 0.156) * (1.0 - k * 0.036)
                    end = add(q, (s * a, -a * 1.493, 0.048))
                    left = add(q, (-s * 0.27 * a, -a * 0.593, 0.041))
                    right = add(q, (s * 1.19 * a, -a * 0.32, 0.017))
                    points = [q, left, end, right]
                    shade = R.choice([(0.49, 0.657, 0.209), (0.25, 0.407, 0.176), (0.414, 0.446, 0.170)])
                    face("paint", points if s > 0 else points[::-1], shade, density=0)
                p = q


def boundary(start, end, name, first=True, last=False):
    x0, z0 = start
    dx, dz = end[0] - x0, end[1] - z0
    length = math.hypot(dx, dz)
    bays = round(length / 5.69)
    step = length / bays
    # Facing into the grounds, with each bay buried slightly into the piers.
    with local(x0, 0, z0, math.atan2(-dz, dx), name="Boundary" + name):
        for i in range(0 if first else 1, bays + int(last)):
            place("pier", i * step)
        for i in range(bays):
            w = step - 0.607
            with local((i + 0.5) * step):
                patched = R.random() < 0.17
                height = U(2.232, 2.293)
                tint = (U(0.82, 0.98), U(0.89, 1.023), U(0.918, 1.043))
                if patched:
                    # An old repair in courses of the house brick.
                    for s in [-1, 1]:
                        box(
                            "fieldstone",
                            s * w * 0.373,
                            height * 0.5,
                            0,
                            w * 0.254,
                            height,
                            0.46,
                            tint,
                            skip="lru",
                            density=0.353,
                        )
                    box("fieldstone", 0, 0.552, 0, w * 0.493, 1.104, 0.46, tint, skip="lru", density=0.353)
                    box(
                        "brick",
                        0,
                        (height + 1.087) * 0.5,
                        0,
                        w * 0.493,
                        height - 1.087,
                        0.424,
                        (0.762, 0.787, 0.733),
                        skip="lru",
                        density=0.358,
                    )
                else:
                    box("fieldstone", 0, height * 0.5, 0, w, height, 0.46, tint, skip="lru", density=0.367)
                collision((0, height * 0.5, 0), (w, height, 0.46))
                box(
                    "fieldstone",
                    0,
                    0.168,
                    0,
                    w,
                    0.336,
                    0.568,
                    (0.633, 0.78, 0.612),
                    skip="lru",
                    density=0.293,
                )
                stones = round(w / 1.04)
                for j in range(stones):
                    cap = R.choice([(0.625, 0.673, 0.601), (0.528, 0.597, 0.534), (0.634, 0.631, 0.581)])
                    with local((j + 0.5) * w / stones - w / 2, height + 0.063, 0, U(-0.009, 0.009)):
                        box("ivory", 0, 0, 0, w / stones - 0.009, U(0.156, 0.183), 0.618, cap, density=0)
                if R.random() < 0.61:
                    creepers(U(-1.55, 1.55), height + 0.113)
                for j in range(22):
                    tuft(U(-w / 2, w / 2), U(0.39, 0.924), U(0.144, 0.801))


def perimeter():
    back, front = -58.49, 31.51
    boundary((35, front), (1.924, front), "FrontEast")
    boundary((-1.924, front), (-50, front), "FrontWest", first=False)
    boundary((-50, front), (-50, back), "West")
    boundary((-50, back), (10.816, back), "North", last=True)
    boundary((13.184, back), (35, back), "Orchard")
    boundary((35, back), (35, front), "East")
    with local(12, 0, back, name="GardenGate"):
        place("wicket")
        lantern(1.184, 2.041, 0.607)
        for s in [-1, 1]:
            turned(
                "steel",
                s * 1.184,
                2.69,
                0,
                [
                    (0, 0.153),
                    (0.066, 0.157),
                    (0.163, 0.092),
                    (0.239, 0.147),
                    (0.311, 0.104),
                    (0.533, 0.021),
                ],
                iron,
                10,
            )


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
        # Both gate leaves are held open, including their collision and shadows.
        with local(s * 1.426, 0, 32.392, s * pi/2):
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
    with local(4.735,0,31.252,pi):
        picture("sign", 0, 1.298, 0, 2.197, 0.549)


def grounds():
    with local(y=-0.6, name="Drive"):
        box("lawn", -8.4, -0.24, -12.6, 108, 0.48, 108, (0.873, 0.816, 0.781), True, skip="fblru", density=0.192)
        box("stone", 0, -0.064, 22.64, 3.295, 0.142, 17.82, (0.825, 0.817, 0.774), skip="fblru", density=0.86)
        for s in (-1, 1):
            for i in range(38):
                with local(s * 1.712, 0, 13.974 + i * 0.469, U(-0.039, 0.039)):
                    box("tile", 0, 0.004, 0, 0.183, U(0.062, 0.097), 0.461, sand)
            carriage(s * 2.236, 16.737 if s == 1 else 21.731)
        with local(name="Gate"):
            gate()
        for i, (x, z, h, _) in enumerate(grove()):
            with local(name="Oak%02d" % i):
                oak(x, z, h, i)
                for j in range(87):
                    a = U(0, 2 * pi)
                    d = U(0.639, 4.06)
                    tuft(x + cos(a) * d, z + sin(a) * d, U(0.192, 0.611))
        for s in (-1,1):
            with local(name="Wood" + str(s)):
                for i in range(22):
                    x = -50 if s < 0 else 35
                    oak(x + s * U(1.85, 14.69), U(-64, 35), U(12, 25))
            with local(name="Grove" + str(s)):
                for i in range(21):
                    z = -58.49 if s < 0 else 31.51
                    x = U(-54, 41)
                    if s == 1 and abs(x) < 6.2:
                        x += 7.0 if x>0 else -7.0
                    oak(x, z + s * U(1.95, 14.49), U(12, 24))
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
        perimeter()
        barn()
        garden()
        # The lane is dark between the lights, with a lit landmark at each fork.
        with local(name="Lane"):
            for x, z in [
                (-10.43, 25.19),
                (-25.63, 14.76),
                (-31.76, 1.73),
                (-30.813, -16.19),
                (-15.24, -27.929),
                (4.82, -24.291),
                (13.968, -28.752),
                (21.076, -32.491),
                (12.828, -41.398),
            ]:
                carriage(x, z)
        for j, (x, z, i, scale) in enumerate(
            [
                (-39.36, 16.29, 5, 1.0),
                (-24.11, -6.61, 2, 0.89),
                (-38.98, -12.37, 4, 1.05),
                (-44.52, -28.07, 6, 0.88),
                (-27.23, -46.88, 0, 1.07),
                (-12.47, -41.96, 7, 0.91),
                (1.68, -36.17, 1, 1.0),
                (23.14, -44.42, 3, 0.91),
                (28.97, -18.52, 8, 1.14),
                (28.987, 15.11, 9, 0.86),
            ]
        ):
            with local(name="Oak%02d" % (len(grove()) + j)):
                oak(x, z, grove()[i][2] * scale, i, j * 1.63 + 0.53)
                for k in range(123):
                    a, d = U(0, 2 * pi), U(0.64, 4.02)
                    tuft(x + cos(a) * d, z + sin(a) * d, U(0.143, 0.639))
