"""Build the crossroads, roads to Rook Fuel and Suncrest, and the petrol station."""

import json
import sys
from math import atan2, cos, hypot, pi, sin, sqrt
from pathlib import Path
from random import Random

import coast
import geo as g
from brands import rect
from grounds import tuft
from pack import write
from spots import write_spots
from woodland import oak

g.materials.update(
    gravel=(2.41, (1.241, 1.317, 1.347), 0.022),
    bitumen=(5.8, (0.974, 1.024, 1.101), 0.147),
    slab=(4.35, (1.092, 1.123, 1.194), 0.12),
    blockwork=(2.92, (1.312, 1.369, 1.447), 0.017),
    zinc=(2.5, (1.22, 1.253, 1.276), 0.18),
    enamel=(1.79, (1.063, 1.057, 1.139), 0.16),
    shutter=(2.4, (0.832, 0.95, 1.091), 0.127),
    shale=(3.51, (1.093, 1.219, 1.356), 0.012),
    shops=(1, g.white, 0.083),
    labels=(1, (1.011, 1.02, 1.061), 0.083),
    electric=(1, g.white, 0),
    fault=(1, g.white, 0),
)
r = Random(612)
u = r.uniform
rust = (0.632, 0.587, 0.531)
cream = (1.061, 1.038, 0.949)
paint = (1.241, 1.164, 0.946)
tar = (0.153, 0.173, 0.187)
wood = (0.69, 0.681, 0.674)
orange = (1.56, 0.469, 0.113)
FLOOR = -0.6


def import_station():
    for zone, batch in json.loads(Path("tools/cache/station.json").read_text()).items():
        with g.local(name=zone):
            for p, size, angle, pitch in batch["solids"]:
                with g.local(*p, angle):
                    g.collision((0, 0, 0), size, pitch)
            for p, power, reach, r, b, c, glow, down in batch["lamps"]:
                g.lamp(p, power, reach, (r, b, c), 0.162, glow, down)
            for m, pts, col, uv, n, density, casts in batch["faces"]:
                with g.local(casts=casts):
                    g.face(m, pts, col, uv, n if isinstance(n[0], list) else [n] * len(pts), density)


def ground(tex, x, z, w, d, tint=g.white, h=0, density=0.4):
    # UVs meet on a common metre grid even across independently streamed scenes.
    a, b = g.world((x - w / 2, h, z + d / 2)), g.world((x + w / 2, h, z - d / 2))
    scale = g.materials[tex][0]
    s, t = a[0] / scale, a[2] / scale
    f, e = b[0] / scale, b[2] / scale
    g.plane(tex, (x, h, z), (w, 0, 0), (0, 0, -d), tint, [(s, t), (f, t), (f, e), (s, e)], density)


def fence(a, b, steel=False):
    x, z = a
    dx, dz = b[0] - x, b[1] - z
    length = hypot(dx, dz)
    with g.local(x + dx / 2, 0, z + dz / 2, atan2(-dz, dx)):
        mat, col = ("steel", rust) if steel else ("barnwood", wood)
        n = max(1, round(length / 3.09))
        for i in range(n):
            with g.local(-length * 0.5 + i * length / n, 0, 0, u(-0.093, 0.094)):
                g.box(mat, 0, 0.574, 0, 0.159, 1.148, 0.181, col, skip="u", density=0)
                if steel:
                    g.box("enamel", 0, 0.987, 0, 0.166, 0.143, 0.188, paint, density=0)
        if steel:
            for y, d in [(0.519, 0.088), (0.667, 0.138), (0.791, 0.093)]:
                g.box(
                    mat, 0, y, 0, length + 0.011, 0.129, d, (0.875, 0.938, 1.037), skip="lr", density=0.347
                )
        else:
            for y in [0.45, 0.898]:
                g.box(mat, 0, y, 0.094, length, 0.109, 0.082, col, density=0)
        g.collision((0, 0.575, 0), (length + 0.106, 1.15, 0.247))


def lamp(x, z, yaw):
    with g.local(x, 0, z, yaw):
        g.rod("steel", (0, 0, 0), (0, 6.93, 0), 0.125, rust, 0.062, 10)
        g.beam("steel", (0, 6.89, 0), (0, 7.068, 2.04), 0.107, 0.109, rust)
        g.beam("steel", (0, 6.057, 0), (0, 7.001, 1.328), 0.076, 0.064, rust)
        g.box("steel", 0, 7.031, 2.137, 0.526, 0.194, 1.061, rust, skip="u")
        with g.local(casts=False):
            g.box("glow", 0, 6.934, 2.129, 0.43, 0.059, 0.928, (1.0, 0.624, 0.274))
            g.lamp((0, 6.777, 2.122), 39.89, 15.41, (1.0, 0.493, 0.17), 0.348, 1.827, 0.736)
        g.collision((0, 3.52, 0), (0.278, 7.04, 0.278))


def sign(txt, x, z, angle, w=2.77, h=1.36, y=2.18):
    with g.local(x, 0, z, angle):
        for s in [-1, 1]:
            g.box("steel", s * w * 0.286, y * 0.5, 0, 0.076, y, 0.094, rust, skip="u")
        g.box("enamel", 0, y, 0, w + 0.061, h + 0.067, 0.093, rust, density=0.65)
        if txt in ("shops", "east_home"):
            v = 0.5 if txt == "east_home" else 0
            g.picture("shops", 0, y, 0.05, w, h, g.white, (0.01, v + 0.01, 0.99, v + 0.49))
        else:
            g.picture("labels", 0, y, 0.05, w, h, g.white, rect(txt))
        g.collision((0, y * 0.5, 0), (w, y + h, 0.174))


def barrier(x, z, yaw):
    with g.local(x, 0, z, yaw):
        for i in [-1.5, -0.5, 0.5, 1.5]:
            with g.local(4.051 * i, 0, 0, u(-0.123, 0.123)):
                for y, w, h, d in [(0.17, 3.978, 0.34, 0.748), (0.578, 3.978, 0.548, 0.417)]:
                    g.box("slab", 0, y, 0, w, h, d, cream, density=0.572)
                for k in range(7):
                    a = -1.862 + k * 0.539
                    g.beam("enamel", (a, 0.381, 0), (a + 0.245, 0.809, 0), 0.195, 0.441, orange)
                for s in [-1, 1]:
                    g.box("enamel", 1.66 * s, 0.923, 0, 0.14, 0.148, 0.14, orange)
                g.collision((0, 0.486, 0), (4.117, 0.972, 0.782))
        sign("closed", 0, -0.59, 0, 3.234, 1.12, 1.835)


def forest(x, z, h, index=None):
    if index is not None:
        # The detailed roadside oaks stand behind a rail. Avoid extra foliage
        # batches while keeping the actual Blender roots, silhouettes and UVs.
        with g.local(x, 0, z, u(-pi, pi)):
            from woodland import library
            from woodland import grove

            scale = h / grove()[index][2]
            for m in ("oak_bark", "twig"):
                with g.local(casts=m != "twig"):
                    for f in library()[f"garden{index}" + m]:
                        g.face(
                            m,
                            [g.mul(v, scale) for v in f],
                            g.white,
                            [v[6:] for v in f],
                            [v[3:6] for v in f],
                            0,
                        )
    else:
        oak(x, z, h)


def shop_shelves():
    """Where things to find can lie at Rook Fuel. Positions follow tools/rook.py and garage.py."""

    def gondola(length, place, sides):
        for j in range(1, 5):
            for s in sides:
                near, far = sorted((s * 0.17, s * 0.39))
                g.shelf(-length / 2 + 0.12, length / 2 - 0.12, near, far, 0.2365 + j * 0.354, 0.29, place, s)

    for x in (-11.68, -8.638):
        with g.local(x, 0.027, -7.627, pi / 2):
            gondola(3.782, "shop", (-1, 1))
    with g.local(-10.96, 0.03, -14.223):
        gondola(4.22, "stockroom", (1,))
    with g.local(-0.874, 0.026, -8.269, -pi / 2):
        for s in (-1, 1):
            near, far = sorted((s * 0.12, s * 0.44))
            g.shelf(-1.9, 1.9, near, far, 1.073, 0.5, "counter", s)
    g.shelf(6.5, 11.0, -13.86, -13.45, 1.172, 0.5, "garage")


def station():
    with g.local(-400, 0, 175, name="Lot"):
        import_station()
        shop_shelves()
        # The forecourt meets the road on the same plane without layered asphalt.
        ground("slab", 0, 0, 46, 40, (0.843, 0.881, 0.932), density=0.699)
        ground("bitumen", -6, 24, 102, 8, density=0.514)
        for x, w in [(-40, 34), (34, 22)]:
            ground("soil", x, -10, w, 60, density=0.217)
        ground("soil", 0, -30, 46, 20, density=0.234)
        ground("soil", -6, 48, 102, 40, density=0.188)
        g.collision((-6, -0.281, 14), (102, 0.562, 108))
        for j in range(-9, 7):
            ground("enamel", j * 6.46, 24, 3.14, 0.118, paint, 0.009, 0)
        for z in (20.283, 27.721):
            for x, w in [(-40, 34), (34, 22)] if z < 24 else [(-6, 102)]:
                ground("enamel", x, z, w, 0.107, paint, 0.01, 0)
        # Painted bays and grated drains.
        for x in [-19.943, -16.417, 11.33, 14.848, 18.366]:
            ground("enamel", x, 8.06, 0.126, 6.372, (1.29, 1.029, 0.576), 0.01, 0)
        for x, z in [(-13.233, 1.96), (8.159, 1.96), (-2.961, 16.708), (15.576, 14.651)]:
            ground("steel", x, z, 1.53, 0.604, tar, 0.011, 0)
            for j in range(14):
                ground("steel", x - 0.703 + j * 0.108, z, 0.036, 0.591, rust, 0.018, 0)
        for j in range(3):
            for x in [-19.75, 17.627]:
                g.box("slab", x, 0.096, 4.34 + j * 0.143, 1.675, 0.188, 0.142, cream, density=0.37)
        for x in [-22.91, 22.91]:
            fence((x, -20), (x, 18))
        fence((-23, -20), (23, -20))
        fence((-47, 31), (45, 31), True)
        fence((-47, 17.58), (-23, 17.58))
        fence((23, 17.58), (45, 16.917))
        barrier(-41.4, 24, pi / 2)
        lamp(-34, 29.65, pi)
        lamp(-21.864, 13.45, pi * 0.5)
        lamp(20.714, -14.491, -pi / 2)
        sign("home", 25.28, 28.91, pi)
        for i in range(25):
            with g.local(u(-39, -34), 0, u(18.09, 29.01), u(-pi, pi)):
                g.box(
                    "shale", 0, 0.125, 0, u(0.241, 0.928), u(0.234, 0.71), u(0.204, 0.786), wood, density=0
                )
        for j in range(9):
            x = -51 + j * 11.5
            for i in range(3):
                forest(x + u(-4, 4), u(-39, -22), u(11, 24))
                forest(x + u(-4, 4), u(34, 62), u(11, 26))
        for s in [-1, 1]:
            for i in range(17):
                forest(s * u(25.6, 44.4), u(-24, 15.97), u(11, 24))
        for j, (x, z) in enumerate(
            [(-28, 13.26), (-27.45, -7.84), (26.48, 1.346), (-9, -22.844), (9, 33.57)]
        ):
            with g.local(name="OakStation" + str(j)):
                forest(x, z, u(13, 19), j)
        for i in range(7):
            forest(-48, u(15, 31), u(11, 19))
        for k in range(885):
            x, z = u(-43, 44), u(-21, 34)
            if 18 < z < 30 or (abs(x) < 22 and z > -19 and z < 20):
                continue
            tuft(x, z, u(0.219, 0.766))
        for x, z in [
            (8.44, 17.11),
            (-17.0, -3.41),
            (-18.442, 16.06),
            (-13.91, -3.341),
            (12.334, 14.564),
            (2.608, -3.172),
        ]:
            for i in range(26):
                tuft(x + u(-0.476, 0.428), z + u(-0.218, 0.246), u(0.089, 0.359))


def power_line(points, continuation=False):
    # Roadside electricity poles, insulators and slack spans.
    for i, (x, z) in enumerate(points):
        with g.local(x, 0, z):
            if i == 0 and continuation:
                continue
            g.rod("barnwood", (0, 0, 0), (0, 9.341, 0), 0.178, wood, 0.114, 10)
            g.collision((0, 4.675, 0), (0.302, 9.35, 0.302))
            g.box("barnwood", 0, 8.593, 0, 0.185, 0.183, 3.713, wood, density=0.293)
            for s in [-1, 1]:
                g.beam("steel", (0, 7.34, 0), (0, 8.578, s * 1.425), 0.053, 0.062, rust)
            if i % 4 == 1:
                g.rod(
                    "enamel", (0.332, 6.731, 0), (0.332, 7.616, 0), 0.296, (0.772, 0.797, 0.848), sides=12
                )
                for h in (6.912, 7.474):
                    g.box("steel", 0.127, h, 0, 0.795, 0.114, 0.224, rust)
            for j, d in enumerate([-1.562, -0.393, 1.562]):
                g.turned(
                    "ivory",
                    0,
                    8.657,
                    d,
                    [(0, 0.081), (0.204, 0.065), (0.267, 0.111), (0.375, 0.065)],
                    cream,
                    7,
                )
                if i == 0:
                    continue
                dx, dz = points[i - 1][0] - x, points[i - 1][1] - z

                def wire(t):
                    return dx * t, 8.966 - (1.164 + 0.031 * j) * sin(pi * t), d + dz * t

                for k in range(7):
                    g.rod("enamel", wire(k / 7), wire((k + 1) / 7), 0.021, tar, sides=4, caps=False)


def approach():
    with g.local(name="Crossroads"):
        # Shared floor edge z=41.4. A gravel apron continues past the open gates.
        g.collision((-12, -0.28, 85.7), (120, 0.56, 88.6))
        ground("soil", -12, 58.7, 120, 34.6, density=0.294)
        ground("soil", -12, 107, 120, 46, density=0.188)
        ground("gravel", 0, 53.856, 4.28, 44.288, (1.34, 1.418, 1.45), 0.013, 0.713)
        ground("bitumen", -12, 80, 120, 8, density=0.61)
        ground("bitumen", 0, 106.941, 7.894, 45.882, h=0.012, density=0.404)
        ground("enamel", 0, 74.859, 4.149, 0.218, cream, 0.021, 0)
        for i in range(-11, 8):
            if i not in (0, -1):
                ground("enamel", i * 6.43, 80, 3.056, 0.116, cream, 0.008, 0)
        for s in [-1, 1]:
            for x, w in [(-38.86, 66.28), (26.71, 42.58)]:
                ground("enamel", x, 80 + s * 3.785, w, 0.111, cream, 0.008, 0)
            fence((s * 5, 31.87), (s * 5, 69.8))
            fence((s * 5, 69.8), (s * 9.6, 73.516))
            fence((s * 6.81, 87.522), (s * 6.81, 112.81))
            fence((s * 9.6, 73.516), (s * 34, 73.516))
            fence((s * 6.81, 87.522), (s * 34, 87.522))
            for k in range(14):
                forest(s * u(7.81, 29.06), u(44.36, 69.497), u(10.1, 22.41))
            for k in range(14):
                forest(s * u(9.657, 39.557), u(89.638, 121.8), u(11.1, 25.71))
            for i in range(211):
                tuft(s * u(2.314, 5.603), u(36.513, 74.591), u(0.173, 0.729))
            for j, z in enumerate([47.19, 63.4, 91.646]):
                with g.local(name="OakSpur" + str(s) + "_" + str(j)):
                    forest(s * (7.63 if j < 2 else 15.376), z, u(11.03, 17.49), j + (4 if s == 1 else 0))
        for z in [73.516, 87.522]:
            fence((-34, z), (-72, 72.917 if z < 80 else 87.083))
        lamp(-3.348, 45.586, pi / 2)
        lamp(4.417, 70.334, -pi * 0.5)
        lamp(-18.532, 85.3, pi)
        sign("fuel", -2.987, 72.865, pi)
        sign("shops", 2.987, 72.865, pi)
        sign("east_home", 11.52, 74.518, pi / 2)
        sign("home", -9.39, 74.518, -pi / 2)
        for z in (73.516, 87.522):
            fence((34, z), (48, 72.917 if z < 80 else 87.083))
        # An old letterbox marks the turn home.
        with g.local(-3.951, 0, 68.652, -0.144):
            g.box("barnwood", 0, 0.558, 0, 0.125, 1.116, 0.12, wood, True)
            g.box("steel", 0, 1.191, 0, 0.432, 0.371, 0.614, rust, density=0.63)
            g.box("enamel", 0, 1.191, 0.317, 0.364, 0.317, 0.04, tar)
            g.box("enamel", 0.236, 1.416, 0, 0.044, 0.48, 0.042, orange)
            g.box("enamel", 0.236, 1.586, 0.064, 0.044, 0.142, 0.172, orange)
        for i in range(12):
            forest(u(31, 46), u(48, 70), u(11, 23))
            forest(u(36, 46), u(91, 117), u(11, 21))
        for i in range(30):
            forest(u(-71, -31), r.choice([u(42, 71), u(90, 116)]), u(11, 24))
        for i in range(421):
            tuft(u(-68, -11), r.choice([u(73.17, 75.776), u(84.429, 87.341)]), u(0.146, 0.605))
        power_line([(26, 86.36), (8, 86.36), (-20, 86.36), (-49, 86.36), (-71.8, 86.36)])
        # A fallen oak, dragged clear of the road.
        g.rod("oak_bark", (9.6, 0.42, 116.4), (12.9, 0.86, 103.2), 0.573, (1.17, 1.16, 1.11), 0.182, 14)
        g.collision((11.2, 0.6, 109.8), (3.4, 1.4, 13.2))
        for j in range(9):
            g.rod(
                "oak_bark",
                (12.2 + 0.08 * j, 0.7 + 0.03 * j, 107.6 - j * 0.42),
                (11.2 + u(-1.3, 3.2), u(1.3, 2.9), 105.2 - j * 0.6 + u(-1.2, 1.2)),
                0.129,
                wood,
                0.022,
                6,
            )
    lane_south()


def lane_south():
    """The lane from the crossroads to the headland. It narrows and climbs as the trees give out."""
    turf = (0.937, 1.041, 0.891)
    height = lambda x, z: float(coast.ground(x, z))
    half = lambda z: 3.947 + (3.0 - 3.947) * coast.step(131, 196, z)
    offsets = [0, 3.4, 6.5, 9.5, 13.5, 19, 26, 35, 46, 60]
    solid = []

    def at(d, z):
        side = -1 if d < 0 else 1
        x = float(coast.lane(z)) + side * (float(half(z)) + abs(d))
        return x, height(x, z), z

    stops = [130 + 2 * i for i in range(37)]
    for a, b in zip(stops, stops[1:]):
        with g.local(name="South%d" % ((a - 130) // 18)):
            for s in (-1, 1):
                w = [(float(coast.lane(z)) + s * float(half(z)), z) for z in (a, b)]
                m = [(float(coast.lane(z)), z) for z in (a, b)]
                p = [(x, height(x, z) + 0.012, z) for x, z in (m[1], w[1], w[0], m[0])]
                if s < 0:
                    p = [p[1], p[0], p[3], p[2]]
                g.face("bitumen", p, (0.95, 0.97, 0.99), [(q[0] / 5.8, q[2] / 5.8) for q in p], density=0.42)
                solid.extend((p[0], p[1], p[2], p[0], p[2], p[3]))
                if a < 172:
                    e = [(x - s * k, height(x, z) + 0.022, z) for (x, z), k in ((w[1], 0.21), (w[1], 0.1), (w[0], 0.1), (w[0], 0.21))]
                    if s < 0:
                        e = [e[1], e[0], e[3], e[2]]
                    if u(0, 1) > (a - 130) / 60:
                        g.face("enamel", e, cream, density=0)
                for d0, d1 in zip(offsets, offsets[1:]):
                    p = [at(s * d0 or s * 1e-9, b), at(s * d1, b), at(s * d1, a), at(s * d0 or s * 1e-9, a)]
                    if s < 0:
                        p = [p[1], p[0], p[3], p[2]]
                    # Nothing past the cliffs on either hand.
                    if min(float(coast.inside(q[0], q[2])) for q in p) < 0.5:
                        continue
                    g.face("soil", p, turf, [(q[0] / 4.2, q[2] / 4.2) for q in p], density=0.36 if d1 < 14 else 0)
                    solid.extend((p[0], p[1], p[2], p[0], p[2], p[3]))
    for z in range(130, 200, 2):
        for s in (-1, 1):
            for k in range(8):
                x, y, w = at(s * u(0.15, 3.4), z + u(0, 2))
                with g.local(0, y, 0, name="South%d" % ((z - 130) // 18)):
                    tuft(x, w, u(0.21, 0.68))
    # The fences run on until the wind has had them.
    last = {}
    for z in [112.81, 119, 125.5, 132, 138.5, 145, 151.5, 158, 164.5, 171]:
        for s in (-1, 1):
            x = s * 6.81 if z < 126 else float(coast.lane(z)) + s * (float(half(z)) + 2.9)
            if s in last and not (s == 1 and 144 < z < 153):
                a, b = last[s], (x, z)
                y = (height(*a) + height(*b)) / 2
                with g.local(0, y - 0.03, 0, name="South%d" % max(0, (z - 130) // 18)):
                    fence(a, b)
            last[s] = (x, z)
    # Trees: close at first, then wind-bent and few.
    for i in range(150):
        z = 131 + 66 * u(0, 1) ** 1.35
        s = 1 if i % 2 else -1
        d = u(5.2, 44)
        x = float(coast.lane(z)) + s * (float(half(z)) + d)
        if float(coast.inside(x, z)) < 9 or z > 186 and i % 3:
            continue
        with g.local(0, height(x, z) - 0.12, 0, name="South%d" % ((z - 130) // 18)):
            forest(x, z, u(12, 23) * (1 - 0.42 * float(coast.step(150, 196, z))))
    for j, (z, s, d) in enumerate([(139.5, -1, 4.9), (156, 1, 5.2), (174, -1, 6.2), (187.5, 1, 7.5)]):
        x = float(coast.lane(z)) + s * (float(half(z)) + d)
        with g.local(0, height(x, z) - 0.1, 0, name="OakSouth" + str(j)):
            forest(x, z, u(11.5, 15.5) - j, j + 3)
            g.collision((x, 1.42, z), (0.9, 3.56, 0.9))
    g.collider.append(["Lane", [round(k, 3) for q in solid for k in g.world(q)]])
    line = [(8, 86.36), (7.2, 112), (float(coast.lane(140)) + 6.3, 140), (float(coast.lane(168)) + 6.0, 168), (float(coast.lane(196)) + 6.4, 196)]
    poles(line, "South")


def poles(points, label, first=1):
    """An electricity line that follows the ground."""
    height = lambda x, z: float(coast.ground(x, z)) if z > 126 else 0.0
    old = None
    for i, (x, z) in enumerate(points):
        y = height(x, z)
        with g.local(x, y, z, name="%sLine%d" % (label, i // 2)):
            if i >= first:
                g.rod("barnwood", (0, 0, 0), (0, 8.4, 0), 0.165, wood, 0.108, 10)
                g.collision((0, 4.2, 0), (0.302, 8.4, 0.302))
                g.box("barnwood", 0, 7.75, 0, 2.6, 0.165, 0.165, wood, density=0)
                for s in (-1, 1):
                    g.beam("steel", (0, 6.75, 0), (s * 0.95, 7.7, 0), 0.05, 0.05, rust)
                    g.turned("ivory", s * 1.12, 7.82, 0, [(0, 0.075), (0.18, 0.06), (0.24, 0.1), (0.33, 0.06)], cream, 7)
            if old:
                ox, oy, oz = old
                for s in (-1, 1):

                    def wire(t):
                        return (ox - x) * t + s * 1.12, 8.13 + (oy - y) * t - 1.05 * sin(pi * t), (oz - z) * t

                    for k in range(8):
                        g.rod("enamel", wire(k / 8), wire((k + 1) / 8), 0.02, tar, sides=4, caps=False)
        old = (x, y, z)


# Hermite tangents keep the lane and verge continuous across each bend.
bends = [
    (72, 80, 0),
    (125, 110, 0.51),
    (165, 117, -0.21),
    (205, 115, 0.31),
    (253, 159, 1.12),
    (305, 196, 0.22),
    (355, 199, 0),
]


# Both roads are modelled towards local -X. The east one is turned about the junction.
east_bends = [
    (48, 80, 0),
    (92, 83, .24),
    (150, 117, .28),
    (195, 116, -.33),
    (239, 91, -.12),
    (292, 106, .19),
    (336, 106, 0),
]


def lane(t, profile):
    for (a, b, m), (c, d, n) in zip(profile, profile[1:]):
        if a <= t <= c:
            v = (t - a) / (c - a)
            k = 3 * (d - b) / (c - a) - 2 * m - n
            f = m + n - 2 * (d - b) / (c - a)
            z = b + (t - a) * (m + v * (k + v * f))
            return z, m + v * (2 * k + v * 3 * f)
    raise ValueError(t)


def bridge():
    with g.local(-176, 0, 115.4, name="Causeway"):
        for s in [-1, 1]:
            for i in [-1, 1]:
                with g.local(i * 13.5, 0, s * 5.869 + 0.151 * i * 13.5):
                    g.box("fieldstone", 0, 1.011, 0, 0.832, 2.022, 0.869, cream, True, density=0.676)
                    g.box("ivory", 0, 2.033, 0, 1.019, 0.182, 0.983, (0.64, 0.63, 0.609), density=0)
                    g.box("steel", 0, 2.217, 0, 0.48, 0.178, 0.469, rust)
                    if i == s:
                        with g.local(casts=False):
                            g.box("glow", 0, 2.497, 0, 0.29, 0.501, 0.287, (0.78, 0.924, 1.0))
                            g.lamp((0, 2.468, 0), 5.012, 6.889, (0.323, 0.686, 1.0), 0.163, 0.893)
                    else:
                        g.box("steel", 0, 2.497, 0, 0.29, 0.501, 0.287, tar)
                    g.box("steel", 0, 2.82, 0, 0.411, 0.173, 0.414, rust)


def east():
    with g.local(0, 0, 160, pi):
        cutting(eastern=True)


def cutting(eastern=False):
    profile = east_bends if eastern else bends

    def roadside(t, s):
        z, m = lane(t, profile)
        return -t, z + s * sqrt(1 + m * m)

    # Short road panels share vertices along each cross section. The lane sits
    # on a flat collision surface. Beyond the rails the banks rise, then recede.
    def track(t, d, h=0):
        x, z = roadside(t, d)
        return x, h, z

    def bank(t, side):
        jag = sin(t * 0.16) * 0.526 + sin(t * 0.33 + side) * 0.42
        level = 1 + cos(t * 0.051 + side)
        return [
            (4.0, 0.0),
            (8.0, 0.0),
            (10 + jag, 0.284 + jag * 0.271),
            (15 + jag, 1.613 + level * 1.291 + jag * 0.837),
            (25 + jag, 1.661 + level * 2.674 + jag),
            (45, 6.74 + level * 2.46 + jag),
        ]

    # Each piece has its own rendering bounds.
    stops = range(48, 337, 32) if eastern else [72, 106, 139, 171, 203, 236, 267, 297, 326, 355]
    near_oaks = (1, 3, 5, 7) if eastern else (0, 2, 3, 4, 6, 7, 8)
    last = (-26, 73.64) if eastern else (-71.8, 86.36)
    for index, (start, end) in enumerate(zip(stops, stops[1:])):
        with g.local(name="Bend%d" % index):
            run = end - start
            z = lane((start + end) / 2, profile)[0]
            g.collision((-(start + end) / 2, -0.28, z), (run, 0.56, 104))
            for i in range(12):
                a = start + i * run / 12
                b = start + (i + 1) * run / 12

                def strip(mat, d0, d1, col, y, dens):
                    pts = [track(a, d0, y), track(b, d0, y), track(b, d1, y), track(a, d1, y)]
                    # The two longitudinal edges point west and east.
                    uv = [(t / 5.8, (d + 4) / 5.8) for t, d in [(a, d0), (b, d0), (b, d1), (a, d1)]]
                    g.face(mat, pts, col, uv, density=dens)

                strip("bitumen", -4.0, 4.0, g.white, 0.0, 0.751)
                if i % 2 == 0:
                    strip("enamel", -0.071, 0.071, paint, 0.009, 0)
                for s in [-1, 1]:
                    strip("enamel", s * 3.754 - 0.067, s * 3.754 + 0.067, paint, 0.01, 0)
                    va, vb = bank(a, s), bank(b, s)
                    for j in range(5):
                        pts = [
                            track(a, s * va[j][0], va[j][1]),
                            track(b, s * vb[j][0], vb[j][1]),
                            track(b, s * vb[j + 1][0], vb[j + 1][1]),
                            track(a, s * va[j + 1][0], va[j + 1][1]),
                        ]
                        if s < 0:
                            pts.reverse()
                        mat = "shale" if j == 2 and index in (1, 2, 4, 5, 6) else "soil"
                        g.face(mat, pts, (0.937, 1.041, 0.891), density=0.492 if j == 0 else 0)
                    for k in range(6):
                        x, p = roadside(u(a, b), s * u(4.176, 7.311))
                        tuft(x, p, u(0.209, 0.663))
                    if i % 4 == 1:
                        x, p = roadside(a, s * 4.78)
                        g.box("enamel", x, 0.436, p, 0.084, 0.872, 0.166, cream, density=0)
                        g.box("enamel", x, 0.754, p, 0.097, 0.179, 0.174, tar, density=0)
                        g.box("enamel", x, 0.777, p, 0.11, 0.072, 0.122, orange, density=0)
                    if i % 2 == 0:
                        fence(
                            roadside(a, s * 7.083),
                            roadside(a + run / 6, s * 7.083),
                            index in (1, 2, 3, 5, 6, 7),
                        )
                        forest(*roadside(u(a, b), s * u(9.3, 18.7)), u(12.31, 23.94))
                    forest(*roadside(u(a, b), s * u(18, 36)), u(14.41, 28.3))
            point = roadside(end - 0.35, -6.228 if eastern else 6.228)
            power_line([last, point], continuation=True)
            last = point
            if index in (0, 2, 4, 6, 8):
                side = 1 if index % 4 == 0 else -1
                x, p = roadside(start + 11.62, side * 5.487)
                lamp(x, p, pi if side == 1 else 0)
            if index in near_oaks:
                with g.local(name="OakRoad%d" % index):
                    forest(
                        *roadside(start + 18.54, (-1 if index % 2 else 1) * 8.46), u(12.79, 16.542), index
                    )
    if not eastern:
        bridge()


if __name__ == "__main__":
    target = sys.argv[1]
    with g.local(y=FLOOR):
        {"station": station, "approach": approach, "cutting": cutting, "east": east}[target]()
    if target == "station":
        write_spots(target)
    write(district=target, size=2048, density_scale=23 if target == "station" else 22)
