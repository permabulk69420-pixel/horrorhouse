"""Parked cars and loose trolleys at Suncrest. Static scenery in the same batches as the paving."""

from math import cos, pi, sin
from random import Random

from geo import add, box, collision, face, local, picture, plane, rod
from suncrest_art import rect

coal = (0.078, 0.088, 0.094)
tyre = (0.045, 0.05, 0.057)
metal = (0.72, 0.76, 0.79)
window = (0.097, 0.181, 0.23)
orange = (1.43, 0.52, 0.057)
red = (0.72, 0.214, 0.147)
cream = (1.18, 1.09, 0.89)
blue = (0.18, 0.43, 0.54)


def block(x, y, z, w, h, d, colour):
    box("enamel", x, y, z, w, h, d, colour, density=0)


def bar(a, b, radius=0.019, colour=metal):
    rod("enamel", a, b, radius, colour, sides=6, caps=False)


def wheel(x, z):
    s = 1 if x > 0 else -1
    for dx, r, mat in ((-0.10, 0.335, tyre), (0.12, 0.22, metal), (0.13, 0.159, coal), (0.14, 0.079, metal)):
        rod(
            "enamel",
            (x + dx * s, 0.335, z),
            (x + (dx + 0.216 if dx < 0 else dx + 0.018) * s, 0.335, z),
            r,
            mat,
            sides=12,
        )
    with local(x + s * 0.154, 0.335, z, s * pi / 2):
        for j in range(6):
            d = j * pi / 3
            bar((0, 0, 0), (0.193 * cos(d), 0.193 * sin(d), 0), 0.026)


def windscreen(pts, offset):
    face("enamel", pts, window, density=0)
    with local(casts=False):
        face("pane", [add(p, offset) for p in pts], uv=((0, 1), (1, 1), (1, 0), (0, 0)), density=0)


def car(paint, wagon, plate):
    """Loft the sill, wheel arches and bonnet along Z. The nose points towards +Z."""
    collision((0, 0.55, 0), (1.83, 0.84, 4.49))
    collision((0, 1.19, -0.5 if wagon else -0.22), (1.53, 0.61, 2.78 if wagon else 2.22))
    frame = []
    for z, sill in [
        (-2.23, 0.36),
        (-2.05, 0.26),
        (-1.86, 0.24),
        (-1.80, 0.51),
        (-1.68, 0.66),
        (-1.51, 0.72),
        (-1.27, 0.72),
        (-1.09, 0.64),
        (-0.99, 0.49),
        (-0.94, 0.24),
        (0.94, 0.24),
        (0.99, 0.49),
        (1.09, 0.64),
        (1.27, 0.72),
        (1.51, 0.72),
        (1.68, 0.66),
        (1.80, 0.51),
        (1.86, 0.24),
        (2.05, 0.26),
        (2.23, 0.36),
    ]:
        w = 0.83 if abs(z) > 2.1 else 0.934
        top = 0.967 - min(0.17, max(0, z - 0.88) * 0.12)
        section = [
            (s * w * k, y, z)
            for s in (1, -1)
            for k, y in (
                [(1, sill), (1, top - 0.101), (0.93, top)]
                if s > 0
                else [(0.93, top), (1, top - 0.101), (1, sill)]
            )
        ]
        if frame:
            for i in range(6):
                j = (i + 1) % 6
                face("enamel", [frame[i], frame[j], section[j], section[i]], paint if i < 5 else tyre, density=0)
        frame = section
    # Cabin glass with tapered pillars and rubber seals.
    rear, height = (-2.04, 1.60) if wagon else (-1.53, 1.444)
    top_rear = rear + (0.23 if wagon else 0.61)
    for s in (-1, 1):
        for z in (-1.4, 1.4):
            wheel(0.789 * s, z)
        block(s * 0.916, 0.355, 0, 0.072, 0.16, 1.93, coal)
        block(s * 0.935, 0.62, 0, 0.019, 0.054, 2.16, metal)
        block(s * 0.936, 0.60, -0.226, 0.012, 0.69, 0.019, coal)
        for z in (-0.846, -0.061):
            block(s * 0.945, 0.844, z, 0.029, 0.046, 0.205, metal)
        block(0.979 * s, 1.073, 0.71, 0.207, 0.11, 0.134, paint)
        block(1.013 * s, 1.07, 0.641, 0.139, 0.086, 0.022, metal)
        a, b = (s * 0.853, 0.959, rear), (s * 0.853, 0.959, 1.0)
        c, d = (s * 0.717, height, 0.28), (s * 0.717, height, top_rear)
        pts = [b, a, d, c]
        windscreen(pts if s > 0 else pts[::-1], (s * 0.007, 0, 0))
        for p, q in [(a, d), (b, c), (d, c), (a, b)]:
            bar(p, q, 0.047, paint)
        bar((s * 0.85, 0.95, -0.22), (s * 0.72, height, -0.32), 0.053, coal)
        if wagon:
            bar((s * 0.852, 0.96, -1.28), (s * 0.72, height, -1.21), 0.077, paint)
            bar((s * 0.63, height + 0.1, -1.61), (s * 0.63, height + 0.1, 0.14), 0.038, coal)
        with local(yaw=pi if s < 0 else 0):
            y = 0.784 if s > 0 else 0.84
            block(0, 0.537, 2.122, 1.68, 0.575, 0.226, paint)
            block(0, 0.437, 2.198, 1.813, 0.179, 0.192, coal)
            block(0, 0.477, 2.302, 0.46, 0.146, 0.022, coal)
            u, v = (0.75 + plate % 3 / 12, 0.75 + plate // 3 / 32)
            picture(
                "suncrest", 0, 0.477, 2.317, 0.421, 0.131, cream, (u + 0.002, v + 0.002, u + 0.081, v + 0.029)
            )
            block(0, 0.625, 2.253, 0.74, 0.168, 0.056, coal if s > 0 else paint)
            for k in (-1, 1):
                block(k * 0.594, y - 0.103, 2.25, 0.401, 0.169, 0.053, cream if s > 0 else red)
                block(k * 0.807, y - 0.103, 2.23, 0.107, 0.166, 0.086, orange)
                block(k * 0.659, 0.432, 2.29, 0.122, 0.08, 0.038, metal if s > 0 else red)
            if s > 0:
                for h in (0.6, 0.66):
                    block(0, h, 2.287, 0.73, 0.017, 0.018, metal)
            else:
                block(0, 0.906, 2.16, 1.654, 0.108, 0.16, paint)
        z, end = (1.0, 0.28) if s > 0 else (rear, top_rear)
        windscreen(
            [(-s * 0.86, 0.955, z), (s * 0.86, 0.955, z), (s * 0.72, height, end), (-s * 0.72, height, end)],
            (0, 0, s * 0.01),
        )
    block(0, height, (top_rear + 0.28) / 2, 1.456, 0.089, 0.35 - top_rear, paint)
    for x in (-0.48, 0.19):
        bar((x - 0.25, 0.993, 0.981), (x + 0.28, 1.016, 0.959), 0.016, coal)
    if wagon:
        for z in (-1.41, -0.06):
            block(0, height + 0.1, z, 1.59, 0.061, 0.074, coal)


def trolley():
    """A wire basket, child seat, red grip and four little castors."""
    collision((0, 0.51, 0), (0.59, 0.94, 1.03))
    for s in (-1, 1):
        x = 0.276 * s
        bar((x, 0.18, -0.39), (x, 0.18, 0.39), 0.026)
        bar((x, 0.18, 0.36), (x, 0.91, 0.49))
        bar((x, 0.19, 0.09), (x, 0.51, -0.31))
        for z in (-0.35, 0.34):
            rod("enamel", (x - 0.034, 0.072, z), (x + 0.034, 0.072, z), 0.072, coal, sides=7)
            block(x, 0.14, z, 0.034, 0.103, 0.033, metal)
        for y in (0.5, 0.68, 0.85):
            bar((x, y, 0.46), (x, y, -0.46), 0.013)
            bar((-x, y, s * 0.46), (x, y, s * 0.46), 0.013)
        for i in range(10):
            z = -0.45 + i * 0.10
            bar((x, 0.49, z), (x, 0.86, z), 0.009)
        for i in range(6):
            dx = -0.25 + i * 0.1
            bar((dx, 0.49, 0.46 * s), (dx, 0.86, 0.46 * s), 0.01)
    block(0, 0.49, 0, 0.55, 0.035, 0.93, metal)
    block(0, 0.716, 0.36, 0.39, 0.23, 0.047, red)
    rod("enamel", (-0.315, 0.93, 0.49), (0.315, 0.93, 0.49), 0.032, red, sides=8)


def corral(x, z):
    with local(x, 0, z):
        for s in (-1, 1):
            for end in (-2.21, 2.21):
                bar((s, 0, end), (s, 2.38, end), 0.049)
            for h in (0.48, 0.94, 2.24):
                bar((s, h, -2.21), (s, h, 2.21), 0.042)
        collision((0, 0.52, 0), (2.13, 1.04, 4.52))
        block(0, 2.39, 0, 2.4, 0.15, 4.9, blue)
        for yaw in (0, pi):
            with local(yaw=yaw):
                block(0, 2.11, 2.27, 2.37, 0.65, 0.09, coal)
                a, b, c, d = rect("trolley")
                plane(
                    "suncrest",
                    (0, 2.11, 2.33),
                    (2.27, 0, 0),
                    (0, 0.56, 0),
                    cream,
                    ((a, d), (c, d), (c, b), (a, b)),
                    0.67,
                )
        for dx, dz in [(-0.45, -1.6), (-0.45, -0.49), (0.43, -0.95)]:
            with local(dx, 0, dz):
                trolley()


def abandoned():
    rng = Random(9948)
    for side in (-1, 1):
        with local(name=f"Parked{side}"):
            corral(side * 18.6, 22)
            corral(side * 41, 58)
            for x, z, yaw in [(11.7, 12.4, 0.56), (23.5, 37.6, 1.04), (45.2, 51.2, -1.39)]:
                with local(x * side, 0, z, yaw if side > 0 else yaw + 1.23):
                    trolley()
    # Some left straight in their spaces, others halfway out, facing either way.
    for x, z, angle, colour, estate in [
        (10.2, 19.18, 0.075, red, True),
        (-13, 24.93, 3.05, cream, False),
        (37.9, 18.9, 0.04, blue, False),
        (-40.81, 26.48, -2.67, orange, True),
        (-35.4, 24.94, -0.07, coal, False),
        (26.94, 24.91, 3.12, metal, False),
        (12.9, 37.09, 3.26, metal, True),
        (-24.1, 42.94, -0.14, blue, False),
        (51.65, 42.86, 0.032, red, False),
        (-7.46, 56.72, -0.23, metal, False),
        (15.69, 60.95, 3.15, cream, True),
        (46.6, 55.03, 3.1, coal, True),
        (-57.5, -16.0, 1.38, blue, True),
        (14, -59.89, 0.13, cream, False),
    ]:
        with local(x, 0, z, angle, "ServiceVehicles" if z < 0 else f"Parked{1 if x > 0 else -1}"):
            car(colour, estate, round(abs(x * 15 + z * 81)) % 6)
    with local(name="Litter"):
        for x, z in [
            (3.4, 4.1),
            (-14.5, 10.0),
            (16.0, 24.0),
            (8.4, 35.0),
            (-28.0, 6.0),
            (18.0, -60.0),
            (-7.0, 59.0),
        ]:
            for j in range(17):
                with local(
                    x + rng.uniform(-3, 3),
                    0.019 + j * 0.001,
                    z + rng.uniform(-1.64, 1.63),
                    rng.uniform(-pi, pi),
                    casts=False,
                ):
                    w = rng.uniform(0.09, 0.26)
                    if j % 3:
                        plane(
                            "enamel",
                            (0, 0, 0),
                            (w, 0, 0),
                            (0, 0, -w * 1.4),
                            rng.choice([cream, metal, (0.72, 0.51, 0.29)]),
                            density=0,
                        )
                    else:
                        a, b, c, d = rect(rng.choice(["sale", "film", "juice"]))
                        plane(
                            "suncrest",
                            (0, 0, 0),
                            (w, 0, 0),
                            (0, 0, -w * 1.6),
                            cream,
                            ((a, d), (c, d), (c, b), (a, b)),
                            0,
                        )
