"""Continuous curved profiles for close-range metalwork, tableware and fittings."""

from math import cos, hypot, pi, sin

from geo import (
    add,
    brass,
    cross,
    face,
    halos,
    iron,
    lamp,
    local,
    materials,
    mul,
    rod,
    sub,
    unit,
    white,
    world,
)

gold = (1.55, 1.32, 0.91)
china = (1.07, 1.02, 0.865)
crystal = (0.81, 0.986, 1.19)
materials["porcelain"] = (0.46, (1.75, 1.79, 1.86), 0.47)
materials["gilt"] = (0.36, (1.43, 1.37, 1.31), 0.91)
materials["crystal"] = (0.416, (1.24, 1.51, 1.79), 1.26)


def spin(mat, p, profile, tint=white, n=28, soft=True):
    """Closed meridian from the underside axis, over the lip, down to the inside axis.
    A point on the axis is a fan, never a degenerate quad. Order is (height, radius).
    """

    def ring(y, r):
        return [add(p, (r * cos(i * 2 * pi / n), y, r * sin(i * 2 * pi / n))) for i in range(n)]

    rings = [ring(*q) for q in profile]
    slopes = []
    distance = [0.0]
    repeat = materials[mat][0]
    wraps = max(0.5, round(max(v[1] for v in profile) * 2 * pi / repeat))
    for (y, r), (h, b) in zip(profile, profile[1:]):
        slopes.append(unit((h - y, r - b, 0)))
        distance.append(distance[-1] + hypot(h - y, r - b) / repeat)

    def normal(k, i):
        a = slopes[max(0, k - 1)]
        b = slopes[min(k, len(slopes) - 1)]
        if profile[k][1] == 0:
            return (0, 1 if k else -1, 0)
        x, y, _ = unit(add(a, b))
        return (x * cos(i * 2 * pi / n), y, x * sin(i * 2 * pi / n))

    for k, (u, v) in enumerate(zip(rings, rings[1:])):
        for i in range(n):
            j = (i + 1) % n
            idx = [(k, i), (k + 1, i), (k + 1, j), (k, j)]
            if not profile[k][1]:
                idx.pop()
            if not profile[k + 1][1]:
                idx.pop(2)
            ns = [normal(a, b) for a, b in idx] if soft else None
            uv = [(wraps * (i + (b == j)) / n, -distance[a]) for a, b in idx]
            face(mat, [rings[a][b] for a, b in idx], tint, uv, normals=ns, density=0)


def path(points, steps=5):
    out = []
    for i in range(len(points) - 1):
        a, b, c, d = points[max(0, i - 1)], points[i], points[i + 1], points[min(i + 2, len(points) - 1)]
        for j in range(steps):
            t = j / steps
            out.append(
                tuple(
                    0.5
                    * (
                        2 * v
                        + (w - u) * t
                        + (2 * u - 5 * v + 4 * w - q) * t * t
                        + (3 * v - u - 3 * w + q) * t**3
                    )
                    for u, v, w, q in zip(a, b, c, d)
                )
            )
    return out + [points[-1]]


def pipe(mat, points, r, tint=gold, n=10, steps=5, flat=1.0):
    pts = path(points, steps)
    u = None
    prev, pn = [], []
    along = 0
    for i, p in enumerate(pts):
        t = unit(sub(pts[min(i + 1, len(pts) - 1)], pts[max(i - 1, 0)]))
        if u is None:
            u = unit(cross(t, (0, 0, 1) if abs(t[2]) < 0.9 else (1, 0, 0)))
        v = unit(cross(t, u))
        u = cross(v, t)
        angles = [k * 2 * pi / n for k in range(n)]
        ring = [add(p, add(mul(u, r * cos(a)), mul(v, r * flat * sin(a)))) for a in angles]
        ns = [unit(add(mul(u, cos(a)), mul(v, sin(a) / flat))) for a in angles]
        last = along
        if i:
            along += hypot(*sub(p, pts[i - 1])) / materials[mat][0]
        for j in range(n):
            if i:
                a, b = j / n, (j + 1) / n
                face(
                    mat,
                    (prev[j - 1], prev[j], ring[j], ring[j - 1]),
                    tint,
                    ((a, last), (b, last), (b, along), (a, along)),
                    normals=(pn[j - 1], pn[j], ns[j], ns[j - 1]),
                    density=0,
                )
            if i in (0, len(pts) - 1):
                face(mat, (p, ring[j - 1], ring[j]) if i else (p, ring[j], ring[j - 1]), tint, density=0)
        prev, pn = ring, ns


def rim(x, y, z, r, t, n=36):
    spin("gilt", (x, y, z), [(t * sin(k * pi / 4), r + t * cos(k * pi / 4)) for k in range(9)], gold, n)


def china_plate(x, y, z):
    spin(
        "porcelain",
        (x, y, z),
        [
            (0.002, 0),
            (0.002, 0.079),
            (0, 0.086),
            (0, 0.092),
            (0.006, 0.096),
            (0.009, 0.12),
            (0.028, 0.155),
            (0.03, 0.156),
            (0.034, 0.154),
            (0.032, 0.147),
            (0.015, 0.114),
            (0.013, 0.101),
            (0.013, 0),
        ],
        china,
        40,
    )
    rim(x, y + 0.033, z, 0.151, 0.0018)
    rim(x, y + 0.015, z, 0.111, 0.0012)


def goblet(x, y, z):
    spin(
        "gilt",
        (x, y, z),
        [
            (0.002, 0),
            (0.001, 0.042),
            (0.004, 0.046),
            (0.008, 0.044),
            (0.014, 0.022),
            (0.02, 0.01),
            (0.072, 0.006),
            (0.083, 0.011),
            (0.09, 0.008),
            (0.099, 0.018),
            (0.111, 0.041),
            (0.14, 0.052),
            (0.174, 0.054),
            (0.196, 0.058),
            (0.198, 0.056),
            (0.197, 0.053),
            (0.174, 0.05),
            (0.141, 0.048),
            (0.116, 0.037),
            (0.105, 0.014),
            (0.105, 0),
        ],
        gold,
        36,
    )
    rim(x, y + 0.176, z, 0.054, 0.0018)
    rim(x, y + 0.161, z, 0.053, 0.0016)
    # Dark wine, recessed well below a solid rolled gold rim.
    rod("hide", (x, y + 0.143, z), (x, y + 0.145, z), 0.048, (0.36, 0.029, 0.07), sides=36)


def taps(x, y, z, high=False):
    """Deck-mounted bridge mixer with a continuous plumbing path to both porcelain handles."""
    with local(x, y, z):
        h = 0.803 if high else 0.207
        w = 0.133 if high else 0.111
        for s in (-1, 1):
            xx = s * w
            spin(
                "gilt",
                (xx, 0, 0),
                [
                    (0, 0),
                    (0, 0.058),
                    (0.012, 0.056),
                    (0.022, 0.038),
                    (0.05, 0.024),
                    (h - 0.054, 0.018),
                    (h - 0.021, 0.028),
                    (h + 0.024, 0.028),
                    (h + 0.039, 0.013),
                    (h + 0.071, 0.011),
                    (h + 0.082, 0.023),
                    (h + 0.098, 0.018),
                    (h + 0.099, 0),
                ],
                gold,
                24,
            )
            for a in (0, pi / 2):
                with local(xx, h + 0.088, 0, a):
                    rod("gilt", (-0.058, 0, 0), (0.058, 0, 0), 0.008, gold, sides=12)
                    for t in (-1, 1):
                        spin(
                            "porcelain",
                            (t * 0.058, 0, 0),
                            [(-0.013, 0), (-0.01, 0.012), (0, 0.016), (0.01, 0.012), (0.013, 0)],
                            china,
                            14,
                        )
            spin(
                "porcelain",
                (xx, h + 0.103, 0),
                [(-0.006, 0), (-0.005, 0.017), (0.005, 0.016), (0.007, 0)],
                (0.573, 0.778, 1) if s > 0 else (1, 0.423, 0.312),
                16,
            )
        rod("gilt", (-w, h, 0), (w, h, 0), 0.018, gold, sides=20)
        reach = 0.419 if high else 0.261
        pipe(
            "gilt",
            [
                (0, h - 0.013, 0),
                (0, h + 0.105, 0),
                (0, h + 0.174, 0.074),
                (0, h + 0.203, reach * 0.67),
                (0, h + 0.14, reach),
                (0, h + 0.07, reach),
            ],
            0.021,
            gold,
            18,
            7,
        )
        spin(
            "gilt",
            (0, h + 0.043, reach),
            [(0, 0), (0, 0.032), (0.012, 0.035), (0.029, 0.025), (0.043, 0.022), (0.043, 0)],
            gold,
            24,
        )
        rod("steel", (0, h + 0.04, reach), (0, h + 0.044, reach), 0.021, iron, sides=24)


def washstand(x, y, z):
    spin(
        "porcelain",
        (x, y, z),
        [
            (0, 0),
            (0, 0.134),
            (0.016, 0.136),
            (0.03, 0.126),
            (0.05, 0.178),
            (0.105, 0.241),
            (0.18, 0.289),
            (0.197, 0.31),
            (0.21, 0.307),
            (0.216, 0.294),
            (0.209, 0.28),
            (0.187, 0.272),
            (0.125, 0.228),
            (0.082, 0.173),
            (0.052, 0.091),
            (0.048, 0.043),
            (0.048, 0),
        ],
        china,
        56,
    )
    rim(x, y + 0.212, z, 0.302, 0.004, 56)
    plug(x, y + 0.048, z)
    taps(x, y, z - 0.34)


def plug(x, y, z):
    rod("gilt", (x, y, z), (x, y + 0.004, z), 0.037, gold, sides=28)
    for i in range(7):
        a = i * 2 * pi / 7
        xx, zz = x + 0.021 * cos(a), z + 0.021 * sin(a)
        rod("steel", (xx, y + 0.004, zz), (xx, y + 0.006, zz), 0.004, iron, sides=8)


def drop(x, y, z, f=1):
    spin(
        "crystal",
        (x, y, z),
        [
            (a * f, b * f)
            for a, b in [
                (-0.188, 0),
                (-0.157, 0.036),
                (-0.118, 0.045),
                (-0.047, 0.014),
                (-0.032, 0.018),
                (-0.022, 0.011),
                (-0.019, 0),
            ]
        ],
        crystal,
        9,
        False,
    )
    rod("gilt", (x, y, z), (x, y - 0.032 * f, z), 0.005, gold, sides=7)


def chandelier(x, y, z, r):
    with local(x, y, z, casts=False, name="Lustre" if x else "Crown"):
        rod("gilt", (0, 0.41, 0), (0, r, 0), 0.016, brass, sides=16)
        for k in range(int((r - 0.54) / 0.097)):
            with local(0, 0.532 + k * 0.097, 0, k * pi / 2):
                pipe(
                    "gilt",
                    [(0.033 * sin(i * pi / 6), 0.062 * cos(i * pi / 6), 0) for i in range(13)],
                    0.007,
                    brass,
                    6,
                    1,
                )
        spin(
            "gilt",
            (0, 0, 0),
            [
                (-0.378, 0),
                (-0.357, 0.041),
                (-0.29, 0.066),
                (-0.26, 0.129),
                (-0.21, 0.158),
                (-0.186, 0.237),
                (-0.15, 0.278),
                (-0.12, 0.282),
                (-0.1, 0.249),
                (-0.066, 0.137),
                (-0.018, 0.102),
                (0.065, 0.082),
                (0.136, 0.184),
                (0.175, 0.143),
                (0.214, 0.068),
                (0.31, 0.054),
                (0.422, 0.108),
                (0.47, 0.173),
                (0.507, 0.177),
                (0.55, 0.076),
                (0.634, 0.021),
                (0.64, 0),
            ],
            gold,
            40,
        )
        drop(0, -0.37, 0, 1.47)
        for j in range(10):
            with local(yaw=j * pi / 5):
                pipe(
                    "gilt",
                    [
                        (0, -0.04, 0.08),
                        (0, 0.03, 0.319),
                        (0, -0.092, 0.515),
                        (0, -0.156, 0.676),
                        (0, -0.096, 0.834),
                        (0, 0.034, 0.874),
                        (0, 0.131, 0.841),
                    ],
                    0.026,
                    gold,
                    12,
                )
                pipe(
                    "gilt",
                    [
                        (0, -0.153, 0.661),
                        (0, -0.047, 0.569),
                        (0, 0.026, 0.626),
                        (0, 0.014, 0.691),
                        (0, -0.041, 0.68),
                    ],
                    0.012,
                    gold,
                    8,
                )
                spin(
                    "gilt",
                    (0, 0.094, 0.842),
                    [
                        (0, 0),
                        (0, 0.029),
                        (0.04, 0.047),
                        (0.065, 0.099),
                        (0.082, 0.107),
                        (0.092, 0.087),
                        (0.103, 0.044),
                        (0.153, 0.039),
                        (0.153, 0),
                    ],
                    gold,
                    20,
                )
                spin(
                    "porcelain",
                    (0, 0.236, 0.842),
                    [(0, 0), (0, 0.032), (0.222, 0.031), (0.225, 0)],
                    china,
                    16,
                )
                if not x and j in (0, 1, 4, 5, 7, 8):
                    spin(
                        "glow",
                        (0, 0.453, 0.842),
                        [(0, 0), (0.024, 0.034), (0.059, 0.026), (0.146, 0)],
                        (1, 0.823, 0.462),
                        14,
                    )
                    halos.append((world((0, 0.509, 0.842)), 0.37, (1, 0.534, 0.196)))
                    lamp((0, 0.509, 0.842), 2.85, 8.85, (1, 0.49, 0.19), 0.17, 0, 0.57)
                drop(0, -0.152, 0.679, 1.25)
                for k in range(1, 10):
                    t = k * 0.1
                    pos = (0, 0.503 * (1 - t) + 0.167 * t - 0.182 * sin(t * pi), 0.16 + 0.663 * t)
                    spin("crystal", pos, [(-0.029, 0), (0, 0.027), (0.029, 0)], crystal, 8, False)
                pipe(
                    "gilt",
                    [
                        (0, 0.503 * (1 - t) + 0.167 * t - 0.182 * sin(t * pi), 0.16 + 0.663 * t)
                        for t in [i * 0.1 for i in range(11)]
                    ],
                    0.005,
                    gold,
                    6,
                    1,
                )
                garland = [
                    (0.842 * sin(t * pi / 5), 0.12 - 0.25 * sin(t * pi), 0.842 * cos(t * pi / 5))
                    for t in [i / 12 for i in range(13)]
                ]
                pipe("gilt", garland, 0.009, gold, 7, 1)
                for k in (3, 6, 9):
                    drop(*garland[k], 1 if k == 6 else 0.612)


def flatware(x, y, z, side):
    """Paired silver fork and spoon. Local positive Z points toward the diner."""
    silver = (0.917, 0.933, 0.96)
    for s in (-1, 1):
        with local(x, y, z, side * pi / 2):
            with local(s * 0.199, 0, 0):
                pipe(
                    "gilt",
                    [
                        (0, 0.01, -0.054),
                        (0, 0.014, -0.022),
                        (0, 0.009, 0.03),
                        (0, 0.004, 0.093),
                        (0, 0.005, 0.123),
                    ],
                    0.0045,
                    silver,
                    8,
                    3,
                    1.45,
                )
                pipe(
                    "gilt",
                    [(0, 0.006, 0.073), (0, 0.006, 0.115), (0, 0.006, 0.129)],
                    0.006,
                    brass,
                    8,
                    2,
                    1.66,
                )
                if s < 0:
                    for j in range(4):
                        q = (j - 1.5) * 0.006
                        pipe(
                            "gilt",
                            [(0, 0.01, -0.035), (q, 0.004, -0.059), (q, 0.004, -0.076), (q, 0.011, -0.106)],
                            0.00165,
                            silver,
                            6,
                            2,
                        )
                else:
                    # A concave bowl with a continuous rolled edge and underside.
                    with local(0, 0.001, -0.073):
                        spin(
                            "gilt",
                            (0, 0, 0),
                            [
                                (0, 0),
                                (0.001, 0.009),
                                (0.006, 0.019),
                                (0.011, 0.024),
                                (0.012, 0.023),
                                (0.007, 0.018),
                                (0.003, 0.009),
                                (0.002, 0),
                            ],
                            silver,
                            20,
                        )


def pull(x, y, z, scale=1):
    """Domed knob, shaft and rosette, pointing out from the local front face."""
    profile = [
        (0, 0.043),
        (0.009, 0.046),
        (0.014, 0.035),
        (0.017, 0.018),
        (0.042, 0.014),
        (0.05, 0.027),
        (0.058, 0.033),
        (0.07, 0.035),
        (0.082, 0.03),
        (0.091, 0.018),
        (0.094, 0.003),
    ]
    for i, ((a, r), (b, t)) in enumerate(zip(profile, profile[1:])):
        rod(
            "steel",
            (x, y, z + a * scale),
            (x, y, z + b * scale),
            r * scale,
            brass,
            t * scale,
            16,
            i == len(profile) - 2,
        )


def taper(x, y, z, h, lit):
    spin(
        "ivory",
        (x, y, z),
        [
            (0, 0),
            (0, 0.032),
            (0.011, 0.033),
            (h - 0.017, 0.032),
            (h, 0.03),
            (h - 0.003, 0.025),
            (h - 0.008, 0),
        ],
        china,
        22,
    )
    for a, f in ((0.33, 0.56), (1.1, 0.68), (2.5, 0.77), (4.9, 0.49), (5.2, 0.84)):
        spin(
            "ivory",
            (x + 0.031 * sin(a), y + h, z + 0.031 * cos(a)),
            [(-h * f * 0.51, 0), (-h * f * 0.49, 0.0045), (-0.024, 0.003), (-0.014, 0.005), (-0.003, 0)],
            china,
            7,
        )
    rod("steel", (x, y + h - 0.01, z), (x + 0.004, y + h + 0.019, z), 0.003, iron, sides=7)
    if lit:
        spin(
            "glow",
            (x, y + h + 0.006, z),
            [(0, 0), (0.009, 0.014), (0.026, 0.019), (0.052, 0.014), (0.071, 0.008), (0.098, 0)],
            (1, 0.754, 0.328),
            12,
        )


def sconce(lit=True):
    """Antique hurricane lamp with a scroll bracket and tulip-shaped chimney."""
    rod("steel", (0, -0.235, -0.345), (0, -0.235, -0.274), 0.087, iron, 0.08, 20)
    rod("steel", (0, -0.235, -0.278), (0, -0.235, -0.262), 0.058, brass, 0.044, 16)
    pipe(
        "steel",
        [(0, -0.236, -0.279), (0, -0.315, -0.146), (0, -0.298, -0.028), (0, -0.211, 0), (0, -0.136, 0)],
        0.022,
        iron,
        10,
        4,
    )
    pipe(
        "steel",
        [(0, -0.222, -0.301), (0, -0.226, -0.088), (0, -0.286, -0.096), (0, -0.249, -0.141)],
        0.011,
        brass,
        7,
        4,
    )
    spin(
        "steel",
        (0, 0, 0),
        [
            (-0.211, 0),
            (-0.204, 0.037),
            (-0.178, 0.052),
            (-0.153, 0.092),
            (-0.143, 0.124),
            (-0.128, 0.117),
            (-0.114, 0.069),
            (-0.1, 0),
        ],
        brass,
        24,
    )
    spin(
        "glow" if lit else "steel",
        (0, 0, 0),
        [
            (-0.122, 0),
            (-0.122, 0.072),
            (-0.083, 0.099),
            (-0.032, 0.106),
            (0.007, 0.097),
            (0.057, 0.07),
            (0.117, 0.062),
            (0.141, 0.066),
            (0.15, 0),
        ],
        (1.0, 0.668, 0.283) if lit else (0.33, 0.397, 0.441),
        24,
    )
    for j in range(6):
        with local(yaw=pi * j / 3):
            pipe(
                "steel",
                [(0, -0.137, 0.108), (0, -0.062, 0.125), (0, 0.023, 0.115), (0, 0.141, 0.072)],
                0.006,
                iron,
                6,
                4,
            )
    spin(
        "steel",
        (0, 0, 0),
        [
            (0.132, 0),
            (0.132, 0.093),
            (0.146, 0.095),
            (0.154, 0.064),
            (0.208, 0.043),
            (0.214, 0.053),
            (0.223, 0.048),
            (0.232, 0),
        ],
        iron,
        20,
    )
    spin("steel", (0, 0.219, 0), [(0, 0), (0, 0.019), (0.024, 0.023), (0.047, 0.011), (0.058, 0)], brass, 12)
