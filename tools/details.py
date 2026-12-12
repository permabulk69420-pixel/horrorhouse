"""Small pieces of the family's history, fixtures and architectural details."""

from math import cos, pi, sin

from geo import R, beam, box, brass, face, iron, local, picture, rod, turned, wine
from house import cream, join, trim, wood
from rooms import bone, candle, ebony, gold, volumes


def gramophone():
    # Bell flares along a quarter-circle from vertical into the room.
    with local(-10.1, 0.886, 0.577, 0.63):
        join(0, 0.071, 0, 0.509, 0.142, 0.399, ebony)
        for h in (0.029, 0.152):
            join(0, h, 0, 0.54, 0.031, 0.427)
        for s in (-1, 1):
            for t in (-1, 1):
                rod("steel", (0.234 * s, 0.041, 0.187 * t), (0.234 * s, 0.142, 0.187 * t), 0.018, gold)
        rod("steel", (-0.026, 0.159, 0), (-0.026, 0.189, 0), 0.171, (0.104, 0.103, 0.115), sides=32)
        rod("steel", (-0.026, 0.193, 0), (-0.026, 0.198, 0), 0.052, gold, sides=20)
        rod("steel", (0.249, 0.098, 0), (0.343, 0.098, 0), 0.013, brass)
        rod("steel", (0.348, 0.098, 0), (0.348, 0.063, 0.067), 0.014, brass)
        rod("oak", (0.345, 0.057, 0.072), (0.439, 0.057, 0.072), 0.019)
        rod("steel", (0.181, 0.162, -0.139), (0.181, 0.369, -0.139), 0.025, gold)
        rod("steel", (0.181, 0.33, -0.139), (0.055, 0.243, 0.074), 0.015, gold)
        rod("steel", (0.055, 0.242, 0.075), (0.056, 0.193, 0.07), 0.026, brass)
        for j in range(12):

            def rim(k, i):
                f = k / 12
                a = i * pi / 16
                theta = f * 1.276
                r = (0.029 + 0.285 * f**4.77) * (1 + 0.051 * cos(8 * a))
                return (
                    0.181 + r * cos(a),
                    0.371 + 0.346 * sin(theta) - r * sin(a) * sin(theta),
                    -0.139 + 0.346 * (1 - cos(theta)) + r * sin(a) * cos(theta),
                )

            for i in range(32):
                q = (rim(j, i), rim(j, i + 1), rim(j + 1, i + 1), rim(j + 1, i))
                face("steel", q, gold)
                face("steel", q[::-1], brass)
                if j == 11:
                    rod("steel", q[2], q[3], 0.008, gold, sides=5, caps=False)


def piano():
    with local(9.768, 0, 0.462):
        box("oak", 0, 0.719, -0.093, 1.581, 1.438, 0.461, ebony, True)
        for y in (0.107, 0.681, 0.886, 1.394):
            join(0, y, -0.074, 1.654, 0.081, 0.491, wood)
        box("panel", 0, 1.133, 0.142, 1.493, 0.423, 0.049)
        join(0, 0.719, 0.33, 1.618, 0.071, 0.489, ebony)
        join(0, 0.573, 0.244, 1.585, 0.236, 0.221)
        for i in range(52):
            x = (i - 25.5) * 0.027
            box("ivory", x, 0.772, 0.403, 0.025, 0.036, 0.285, bone)
            if i % 7 not in (1, 4) and i < 51:
                join(x + 0.0135, 0.806, 0.342, 0.016, 0.046, 0.168, (0.116, 0.087, 0.102))
        for s in (-1, 1):
            turned(
                "oak",
                s * 0.725,
                0,
                0.454,
                [
                    (0, 0.06),
                    (0.068, 0.078),
                    (0.192, 0.043),
                    (0.413, 0.071),
                    (0.575, 0.036),
                    (0.622, 0.069),
                    (0.711, 0.065),
                ],
                wood,
            )
            join(s * 0.761, 0.785, 0.379, 0.112, 0.187, 0.383, ebony)
            box("steel", s * 0.069, 0.062, 0.206, 0.046, 0.035, 0.216, gold)
            picture("ivory", s * 0.109, 1.11, 0.214, 0.212, 0.301, bone)
            for j in range(0, 5):
                for k in range(5):
                    box(
                        "oak",
                        s * 0.109,
                        1.009 + j * 0.048 + k * 0.004,
                        0.217,
                        0.164,
                        0.0014,
                        0.001,
                        ebony,
                        skip="blrtu",
                    )
                for i in range(8):
                    box(
                        "oak",
                        s * 0.109 + 0.018 * (i - 3.5),
                        1.01 + j * 0.048 + 0.004 * R.randint(0, 5),
                        0.218,
                        0.006,
                        0.006,
                        0.001,
                        ebony,
                        skip="blrtu",
                    )
        join(0, 0.944, 0.221, 0.496, 0.034, 0.079)
        candle(0.581, 1.448, -0.067, 0.239)
        volumes(-0.489, 1.451, -0.081, 3)
        box("hide", 0, 0.47, 1.018, 0.783, 0.099, 0.337, wine, True)
        for s in (-1, 1):
            for t in (-1, 1):
                join(s * 0.315, 0.213, 1.018 + t * 0.128, 0.063, 0.429, 0.058, ebony)


def plasterwork(x, y, z, w, d):
    with local(x, y, z):
        for a in (0.421, 0.518):
            for s in (-1, 1):
                box("ivory", 0, -0.018, (d * 0.5 - a) * s, w - 2 * a, 0.036, 0.063, (0.624, 0.578, 0.492))
                box("ivory", (w * 0.5 - a) * s, -0.018, 0, 0.063, 0.036, d - 2 * a, (0.624, 0.578, 0.492))
        for r, h in ((0.684, 0.036), (0.601, 0.063), (0.539, 0.074), (0.329, 0.096), (0.199, 0.143)):
            rod("ivory", (0, 0, 0), (0, -h, 0), r, (0.772, 0.633, 0.499), sides=28)
        for j in range(18):
            with local(yaw=j * pi / 9):
                rod("steel", (0, -0.082, 0.35), (0, -0.085, 0.544), 0.028, brass, 0.004, 5)


def cresting():
    for k in range(51):
        x = -4.13 + k * 0.344
        turned(
            "steel", x, 11.495, -1.8, [(0, 0.024), (0.415, 0.014), (0.486, 0.046), (0.607, 0.003)], iron, 5
        )
        for s in (-1, 1):
            beam("steel", (x, 11.927, -1.8), (x + s * 0.171, 11.72, -1.8), 0.021, 0.021, iron)
    for x in (-13.53, -4.68, 13.392):
        z = 15.42 if x < 0 else 9.24
        rod("steel", (x, 0.04, z), (x, 6.968, z), 0.066, iron, sides=10)
        for y in (0.63, 2.264, 3.971, 5.987):
            rod("steel", (x, y, z), (x, y + 0.075, z), 0.085, brass)
    for j in range(30):
        x = -4.156 + j * 0.312
        for s in (-1, 1):
            beam("paint", (x, 2.952, 12.24), (x + 0.156 * s, 2.737, 12.24), 0.037, 0.045, cream)
    for s in (-1, 1):
        with local(s * 3.984, 0, 9.292):
            trim(0, 1.641, 0, 0.184, 3.186, 0.166)
            for a in (0.157, 1.0, 2.676):
                trim(0, a, 0, 0.251, 0.113, 0.25)


def scattered(x, y, z, n):
    for j in range(n):
        with local(x + R.uniform(-0.417, 0.417), y + 0.003 * j, z + R.uniform(-0.212, 0.22), R.random() * pi):
            box("ivory", 0, 0.002, 0, 0.224, 0.003, 0.309, bone)
            for i in range(9):
                join(
                    R.uniform(-0.014, 0.014),
                    0.004,
                    -0.083 + i * 0.019,
                    R.uniform(0.104, 0.164),
                    0.0006,
                    0.003,
                    ebony,
                )


def details():
    with local(name="Slate"):
        cresting()
    with local(name="Parlour"):
        gramophone()
        plasterwork(-9, 3.397, 6, 9, 12)
        scattered(-9.3, 0.023, 7.442, 4)
    with local(name="Dining"):
        plasterwork(9, 3.397, 4.46, 9, 8.7)
    with local(-4.65, 0, 13.53 - 9.768, -pi / 2, name="Music"):
        piano()
        # A row of little silhouettes on the piano.
        for j in range(3):
            x = 9.508 + j * 0.194
            join(x, 1.569, 0.371, 0.174, 0.247, 0.038)
            a, b = j % 2 * 0.5, j // 2 * 0.5
            picture(
                "portraits", x, 1.569, 0.392, 0.148, 0.215, bone, (a + 0.01, b + 0.01, a + 0.49, b + 0.49)
            )
    with local(name="Library"):
        scattered(-7.8, 0.023, -5.96, 7)
    with local(name="Study"):
        scattered(-10.23, 0.023, -19.029, 5)
    with local(name="Gallery"):
        plasterwork(0, 6.999, 1.56, 9, 14.26)
    with local(name="Vestibule"):
        for s in (-1, 1):
            with local(2.1 * s, 0, 5.4):
                for y in (0.309, 2.956, 3.148):
                    join(0, y, 0, 0.283, 0.059, 0.283)
                for dx in (-1, 1):
                    beam("oak", (0, 2.796, 0), (dx * 0.5, 3.366, 0), 0.09, 0.092, wood)
