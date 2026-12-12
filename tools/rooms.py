"""Furniture layout and handmade period details."""

from math import cos, pi, sin

from geo import (
    R,
    add,
    beam,
    box,
    brass,
    collision,
    dark,
    face,
    iron,
    lamp,
    local,
    model,
    picture,
    rod,
    rug,
    turned,
    wine,
)
from house import H, cream, join, newel, wood

bone = (0.888, 0.804, 0.62)
green = (0.19, 0.387, 0.314)
ebony = (0.319, 0.286, 0.254)
gold = (1.61, 1.197, 0.601)
books = [
    (0.786, 0.22, 0.167),
    (0.255, 0.516, 0.433),
    (0.781, 0.552, 0.382),
    (0.591, 0.349, 0.178),
    (0.254, 0.323, 0.44),
    (0.826, 0.652, 0.468),
]


def prop(name, x, y, z, yaw=0, scale=1, tint=None):
    model(name, x, y, z, yaw, scale, tint)
    if name in footprints:
        w, h, d = footprints[name]
        with local(x, y, z, yaw):
            collision((0, h * scale / 2, 0), (w * scale, h * scale, d * scale))


footprints = {
    "chair": (0.521, 0.842, 0.52),
    "table": (0.7, 0.714, 0.7),
    "wingback": (1.04, 0.96, 0.878),
    "settee": (2.26, 0.99, 0.821),
    "bed": (1.91, 0.79, 2.21),
    "tub": (1.854, 0.682, 0.83),
    "horse": (1.24, 0.87, 0.41),
}


def frame(x, y, z, w, h, idx, yaw=0):
    with local(x, y, z, yaw):
        a, b = idx % 2 * 0.5, idx // 2 * 0.5
        picture("portraits", 0, 0, 0.027, w, h, uv=(a + 0.005, b + 0.005, a + 0.495, b + 0.495))
        for s in (-1, 1):
            for j, d, mat, t in (
                (0.017, 0.085, "steel", gold),
                (0.067, 0.076, "oak", wood),
                (0.099, 0.103, "steel", brass),
                (0.126, 0.068, "oak", ebony),
            ):
                box(mat, s * (w / 2 + j), 0, 0.043, 0.041 if j != 0.067 else 0.064, h + 2 * j + 0.037, d, t)
                box(mat, 0, s * (h / 2 + j), 0.043, w + 2 * j, 0.041 if j != 0.067 else 0.064, d, t)
        box("steel", 0, -h / 2 - 0.069, 0.103, w * 0.25, 0.071, 0.026, brass)


def candle(x, y, z, h=0.213, lit=True):
    with local(x, y, z, casts=False):
        turned(
            "steel",
            0,
            0,
            0,
            [(0, 0.079), (0.017, 0.07), (0.049, 0.026), (0.14, 0.013), (0.164, 0.052), (0.19, 0.043)],
            brass,
            9,
        )
        rod("ivory", (0, 0.188, 0), (0, 0.188 + h, 0), 0.031, linen)
        if lit:
            turned(
                "glow", 0, 0.186 + h, 0, [(0, 0.013), (0.032, 0.027), (0.112, 0.001)], (1, 0.831, 0.496), 7
            )
            lamp((0, 0.234 + h, 0), 2.05, 3.95, (1, 0.379, 0.091), 0.06, 0.392)


linen = (0.922, 0.816, 0.622)


def petals(x, y, z):
    model("vase", x, y, z)
    for j in range(12):
        a = R.random() * 6.28
        r = R.uniform(0.051, 0.364)
        p = (x + r * cos(a), y + R.uniform(0.532, 0.813), z + r * sin(a))
        rod("oak", (x, y + 0.365, z), p, 0.004, green, sides=4, caps=False)
        for i in range(5):
            b = i * 1.257
            d = (cos(b) * 0.051, 0.039, sin(b) * 0.051)
            rod("cloth", p, add(p, d), 0.013, R.choice([wine, bone, wine]), 0.028, 5)


def light_table(x, y, z, lit=True):
    prop("table", x, y, z)
    if lit:
        with local(casts=False):
            model("lamp", x, y + 0.736, z)
        lamp((x, y + 1.179, z), 9.274, 5.693, (1, 0.468, 0.183), 0.218, 0.916)
    else:
        petals(x, y + 0.74, z)


def volumes(x, y, z, n=3):
    for j in range(n):
        with local(x, y + j * 0.057, z, R.uniform(-0.231, 0.231)):
            box("ivory", 0, 0.027, 0, 0.216, 0.04, 0.313, bone)
            for k in (0.005, 0.049):
                box("hide", 0, k, 0, 0.232, 0.009, 0.319, books[j % 6])
            box("hide", -0.113, 0.028, 0, 0.018, 0.055, 0.321, books[j % 6])


def case(x, z, w, h, yaw=0, kind="books", color=wood):
    with local(x, 0, z, yaw):
        deep = 0.413 if kind == "books" else 0.632
        collision((0, h / 2, 0), (w, h, deep))
        box("oak", 0, h / 2, -deep / 2 + 0.027, w, h, 0.054, ebony)
        for s in (-1, 1):
            join(s * (w / 2 - 0.041), h / 2, 0, 0.082, h, deep, color)
            join(s * (w / 2 - 0.046), h / 2, deep / 2 + 0.019, 0.06, h, 0.044, color)
        for a, b, d in ((0.113, 0.226, 0.053), (h - 0.068, 0.099, 0.06), (h, 0.069, 0.093)):
            join(0, a, 0, w + d, b, deep + d, color)
        if kind == "books":
            rows = int((h - 0.201) / 0.346)
            step = (h - 0.303) / rows
            for j in range(rows):
                y = 0.219 + j * step
                join(0, y, 0, w, 0.041, deep, color)
                left = -w * 0.5 + 0.089
                while left < w * 0.5 - 0.17:
                    width = R.uniform(0.039, 0.097)
                    height = step * R.uniform(0.614, 0.893)
                    depth = R.uniform(0.119, 0.179)
                    if R.random() < 0.085:
                        left += 0.166
                        continue
                    t = R.choice(books)
                    box(
                        "hide",
                        left + width / 2,
                        y + 0.021 + height / 2,
                        depth - 0.125,
                        width - 0.003,
                        height,
                        0.25,
                        t,
                        skip="blru",
                    )
                    for v in (0.199, 0.836):
                        box(
                            "steel",
                            left + width / 2,
                            y + 0.02 + height * v,
                            depth + 0.002,
                            width * 0.843,
                            0.008,
                            0.005,
                            brass,
                            skip="tblru",
                        )
                    left += width
        elif kind == "wardrobe":
            for s in (-1, 1):
                join(s * w * 0.225, h / 2, 0.274, w * 0.44, h - 0.214, 0.09, color)
                box("panel", s * w * 0.225, h * 0.516, 0.324, w * 0.358, h - 0.521, 0.028)
                rod("steel", (s * 0.072, 1.054, 0.324), (s * 0.072, 1.054, 0.391), 0.026, brass, 0.041)
        else:
            count = max(2, int(h / 0.265))
            dy = (h - 0.27) / count
            for j in range(count):
                y = 0.212 + (j + 0.5) * dy
                join(0, y, 0.29, w - 0.128, dy - 0.014, 0.049, color)
                join(0, y, 0.319, w - 0.232, dy * 0.657, 0.026, (0.837, 0.776, 0.695))
                for s in (-1, 1):
                    rod("steel", (s * w * 0.262, y, 0.325), (s * w * 0.262, y, 0.384), 0.021, brass, 0.038)


def desk(x, z, yaw=0):
    with local(x, 0, z, yaw):
        for s in (-1, 1):
            case(s * 0.657, 0, 0.479, 0.742, 0, "drawers")
        join(0, 0.787, 0, 1.876, 0.078, 0.794)
        collision((0, 0.77, 0), (1.889, 0.127, 0.782))
        volumes(-0.619, 0.831, -0.057, 4)
        candle(0.685, 0.828, -0.148)
        for j in range(5):
            with local(
                R.uniform(-0.257, 0.341), 0.835 + 0.002 * j, R.uniform(-0.123, 0.173), R.uniform(-0.42, 0.42)
            ):
                box("ivory", 0, 0, 0, 0.208, 0.002, 0.27, bone)
                for i in range(9):
                    box(
                        "oak",
                        0,
                        0.0016,
                        -0.094 + i * 0.017,
                        R.uniform(0.062, 0.174),
                        0.001,
                        0.003,
                        ebony,
                        skip="fblru",
                    )
        prop("chair", 0.082, 0, 0.951, pi - 0.349)


def clock(x, z, yaw):
    with local(x, 0, z, yaw):
        join(0, 1.106, 0, 0.579, 2.212, 0.372)
        collision((0, 1.106, 0), (0.566, 2.212, 0.374))
        for y, h, w in (
            (0.175, 0.35, 0.664),
            (0.388, 0.071, 0.63),
            (1.516, 0.073, 0.644),
            (2.16, 0.112, 0.666),
            (2.242, 0.06, 0.742),
        ):
            join(0, y, 0, w, h, 0.461)
        for s in (-1, 1):
            rod("oak", (0.229 * s, 0.401, 0.204), (0.229 * s, 1.494, 0.204), 0.046, wood)
            beam("oak", (0, 2.416, 0.12), (0.322 * s, 2.256, 0.12), 0.101, 0.083)
        picture("dial", 0, 1.838, 0.192, 0.531, 0.531)
        box("oak", 0, 0.947, 0.193, 0.358, 1.009, 0.026, dark)
        rod("steel", (0, 1.476, 0.226), (0, 0.638, 0.226), 0.019, gold)
        rod("steel", (0, 0.643, 0.229), (0, 0.643, 0.266), 0.119, brass, sides=20)
        for i in (-1, 1):
            rod("steel", (0.083 * i, 1.484, 0.226), (0.083 * i, 1.159 + 0.089 * i, 0.226), 0.006, gold)
            rod(
                "steel",
                (0.083 * i, 1.214 + 0.089 * i, 0.226),
                (0.083 * i, 0.931 + 0.089 * i, 0.226),
                0.028,
                gold,
            )


def fireplace():
    with local(-8.624, 0, 4, pi / 2):
        box("brick", 0, 1.7, -0.056, 2.319, 3.4, 0.456, (0.63, 0.57, 0.56), True)
        box("tile", 0, 0.057, 0.451, 2.535, 0.114, 1.036)
        box("oak", 0, 0.583, 0.186, 1.57, 0.991, 0.041, (0.088, 0.062, 0.053))
        for s in (-1, 1):
            box("tile", s * 0.951, 0.641, 0.389, 0.394, 1.201, 0.491)
            turned(
                "ivory",
                s * 0.974,
                0.091,
                0.631,
                [(0, 0.193), (0.219, 0.161), (0.268, 0.132), (0.94, 0.113), (1.04, 0.182), (1.164, 0.184)],
                (0.594, 0.527, 0.41),
            )
        for y, w, h, d in (
            (1.142, 2.16, 0.214, 0.401),
            (1.303, 2.421, 0.176, 0.53),
            (1.439, 2.79, 0.106, 0.768),
        ):
            join(0, y, 0.394, w, h, d)
        for j in range(13):
            x = R.uniform(-0.559, 0.556)
            rod(
                "bark",
                (x, 0.177, 0.378),
                (x + R.uniform(-0.143, 0.167), R.uniform(0.179, 0.385), 0.671),
                0.071,
                dark,
            )
            rod("glow", (x, 0.191, 0.67), (x + 0.09, 0.242, 0.61), 0.026, (0.856, 0.168, 0.012))
        for i in range(11):
            x = (i - 5) * 0.131
            rod("steel", (x, 0.112, 0.747), (x, 0.447, 0.747), 0.014, iron)
        for y in (0.166, 0.392):
            join(0, y, 0.748, 1.456, 0.043, 0.046, dark)
        lamp((0, 0.356, 0.689), 5.71, 4.4, (1, 0.191, 0.037), 0.216, 0.92)
        frame(0, 2.38, 0.201, 1.136, 1.259, 1)
        for s in (-1, 1):
            candle(s * 0.876, 1.501, 0.502, 0.298)


def hall():
    with local(name="Gallery"):
        frame(0, 5.526, -5.885, 1.544, 2.13, 0)
        lamp((0, 6.421, -4.923), 4.2, 3.7, (1, 0.551, 0.25), 0.17, 0)
        for s in (-1, 1):
            for i in range(3):
                frame(s * 2.865, 5.472, -0.868 + i * 1.103, 0.534, 0.753, (i + 2) % 4, -s * pi / 2)
        with local(y=H):
            case(0, 5.45, 1.733, 0.789, pi, "drawers")
        petals(0, H + 0.83, 5.448)
        candle(-0.611, H + 0.827, 5.423)
    with local(name="Vestibule"):
        clock(-2.586, 0.058, pi / 2)
        light_table(2.366, 0, 0.057)
        frame(2.863, 2.058, 0.119, 1.16, 1.272, 2, -pi / 2)
        frame(-2.864, 1.95, -4.853, 0.896, 1.175, 3, pi / 2)


def parlour():
    with local(name="Parlour"):
        fireplace()
        rug(-5.971, 0, 4.225, 3.442, 4.743, (0.761, 0.892, 0.842))
        prop("settee", -4.798, 0, 5.024, -1.814)
        prop("wingback", -6.514, 0, 2.37, 0.449)
        prop("wingback", -6.43, 0, 6.191, 2.641)
        prop("table", -5.962, 0, 4.266, 0, 1.105)
        volumes(-6.01, 0.839, 4.28)
        light_table(-4.153, 0, 6.697)
        clock(-3.33, 7.093, -pi / 2)
        frame(-6.895, 1.966, 0.118, 1.663, 1.327, 2)
        case(-6.942, 0.531, 2.166, 0.846, 0, "drawers")
        petals(-7.627, 0.892, 0.481)
        volumes(-6.443, 0.888, 0.53, 2)
        frame(-3.126, 1.987, 1.045, 0.805, 1.092, 3, -pi / 2)


def library():
    with local(name="Library"):
        for x in (-7.899, -6.011):
            case(x, -0.367, 1.856, 2.821, pi)
        for z in (-0.978, -4.99):
            case(-8.665, z, 1.582, 2.696, pi / 2)
        rug(-6, 0, -3, 3.652, 3.158, (0.549, 0.818, 0.722))
        desk(-6.253, -2.539, pi - 0.163)
        light_table(-7.93, 0, -4.279)
        prop("wingback", -7.264, 0, -5.133, 0.39, 1, {"hide": green})
        frame(-4.212, 1.953, -5.87, 1.078, 1.24, 1)
        case(-4.182, -5.485, 1.741, 0.841, 0, "drawers")
        for j in range(8):
            volumes(R.uniform(-7.913, -6.162), 0, R.uniform(-1.337, -0.789), R.randint(1, 4))


def dining():
    with local(name="Dining"):
        rug(6, 0, 3.061, 3.125, 4.684)
        join(0 + 6, 0.814, 3.042, 1.527, 0.113, 3.23)
        collision((6, 0.418, 3.042), (1.527, 0.837, 3.227))
        for s in (-1, 1):
            for j in (-1, 1):
                turned(
                    "oak",
                    6 + s * 0.577,
                    0,
                    3.033 + 1.4 * j,
                    [
                        (0, 0.078),
                        (0.057, 0.104),
                        (0.154, 0.056),
                        (0.411, 0.086),
                        (0.517, 0.05),
                        (0.641, 0.107),
                        (0.77, 0.104),
                    ],
                    wood,
                )
            for j in range(3):
                z = 2.04 + j * 0.992
                prop(
                    "chair",
                    6 + s * (1.061 + R.uniform(-0.045, 0.17)),
                    0,
                    z,
                    -s * pi / 2 + R.uniform(-0.13, 0.206),
                )
                x = 6 + s * 0.52
                turned(
                    "ivory", x, 0.872, z, [(0, 0.097), (0.03, 0.171), (0.035, 0.171), (0.04, 0.143)], bone, 16
                )
                rod("ivory", (x, 0.875, z), (x, 0.886, z), 0.134, bone, sides=16)
                for k in (-1, 1):
                    box("steel", x, 0.883, z + 0.213 * k, 0.191, 0.009, 0.015, brass)
                turned(
                    "steel",
                    x - s * 0.193,
                    0.875,
                    z - 0.185,
                    [(0, 0.044), (0.014, 0.009), (0.088, 0.007), (0.113, 0.045), (0.179, 0.052)],
                    brass,
                )
            candle(6, 0.889, 3.026 + s * 0.927, 0.299)
        box("cloth", 6, 0.879, 3.04, 0.413, 0.012, 3.282, wine)
        petals(6, 0.889, 3.042)
        frame(7.227, 1.94, 0.129, 1.923, 1.31, 3)
        case(7.192, 0.508, 2.529, 0.92, 0, "drawers")
        clock(8.596, 1.321, -pi / 2)
        prop("table", 6, 0, 7.276)
        model("vase", 6, 0.741, 7.28)
        for s in (-1, 1):
            prop("chair", 6 + s * 0.872, 0, 6.967, -s * 1.921)


def kitchen():
    with local(name="Kitchen"):
        for i in range(3):
            case(4.454 + 1.542 * i, -5.488, 1.524, 0.842, 0, "drawers", (0.638, 0.67, 0.637))
        box("tile", 6, 0.934, -5.432, 4.821, 0.112, 0.857, cream)
        box("steel", 7.537, 0.998, -5.43, 1.012, 0.033, 0.53, iron)
        rod("steel", (7.544, 1, -5.691), (7.544, 1.352, -5.691), 0.027, brass)
        rod("steel", (7.544, 1.352, -5.691), (7.544, 1.352, -5.429), 0.027, brass)
        for i in range(9):
            x = 4.273 + i * 0.246
            h = R.uniform(0.167, 0.397)
            turned(
                "steel",
                x,
                0.998,
                -5.44,
                [(0, 0.067), (h * 0.637, 0.066), (h * 0.771, 0.025), (h, 0.026)],
                R.choice((green, ebony, brass)),
            )
        with local(8.328, 0, -1.357, -pi / 2):
            box("steel", 0, 0.473, 0, 1.65, 0.943, 0.913, iron, True)
            for x in (-0.416, 0.416):
                box("steel", x, 0.52, 0.466, 0.772, 0.58, 0.056, (0.495, 0.485, 0.484))
                box("oak", x, 0.476, 0.503, 0.61, 0.385, 0.024, dark)
                rod("steel", (x - 0.26, 0.734, 0.533), (x + 0.26, 0.734, 0.533), 0.019, brass)
                rod("steel", (x, 0.95, 0), (x, 0.986, 0), 0.304, iron, sides=20)
            rod("steel", (0.581, 0.977, -0.302), (0.581, 3.4, -0.302), 0.122, iron)
            turned(
                "steel",
                -0.419,
                0.975,
                0,
                [(0, 0.201), (0.246, 0.213), (0.263, 0.222), (0.291, 0.061), (0.327, 0.039)],
                (0.713, 0.512, 0.401),
                16,
            )
        case(8.487, -4.897, 1.544, 2.403, -pi / 2, "wardrobe", (0.617, 0.719, 0.635))
        join(6, 0.788, -2.956, 1.542, 0.106, 1.043)
        collision((6, 0.418, -2.956), (1.51, 0.833, 1.01))
        for i in (-1, 1):
            for j in (-1, 1):
                join(6 + i * 0.637, 0.366, -2.956 + j * 0.406, 0.086, 0.733, 0.086)
        candle(5.618, 0.847, -3.209, 0.274)
        for k in range(6):
            rod(
                "ivory",
                (6.292, 0.845 + 0.019 * k, -2.742),
                (6.292, 0.858 + 0.019 * k, -2.742),
                0.161,
                bone,
                sides=16,
            )
        prop("chair", 6.289, 0, -1.91, pi - 0.234)
        with local(casts=False):
            rod("steel", (6, 3.39, -2.911), (6, 2.41, -2.911), 0.015, iron)
            turned("steel", 6, 2.315, -2.911, [(0, 0.299), (0.091, 0.145), (0.193, 0.063)], green, 20)
            rod("glow", (6, 2.226, -2.911), (6, 2.356, -2.911), 0.059, (1, 0.813, 0.468))
            lamp((6, 2.285, -2.911), 7.661, 5.69, (0.859, 1.0, 0.614), 0.159, 0.673)


def blue_room():
    with local(y=H, name="BlueRoom"):
        rug(-6.014, 0, 4.119, 3.993, 4.643, (0.581, 0.682, 0.931))
        prop("bed", -7.564, 0, 4, pi / 2)
        for s in (-1, 1):
            light_table(-8.216, 0, 4 + s * 1.523, s == 1)
            with local(-7.571, 0, 4, pi / 2):
                drape_bed(s)
        frame(-8.878, 1.974, 4, 0.658, 0.803, 3, pi / 2)
        case(-7.29, 0.494, 2.297, 2.577, 0, "wardrobe")
        case(-3.483, 5.681, 2.078, 0.92, -pi / 2, "drawers")
        frame(-3.142, 1.843, 5.681, 1.254, 1.217, 0, -pi / 2)
        candle(-3.568, 0.961, 6.406)
        prop("wingback", -4.577, 0, 6.874, -2.627, 1, {"hide": (0.231, 0.38, 0.493)})
        volumes(-4.119, 0, 6.211, 4)
        rug(-4.472, 0, 1.521, 1.315, 2.231)


def drape_bed(s):
    for j in range(16):

        def v(i, k):
            f = i / 16
            return (
                s * (0.96 + 0.056 * sin(f * 20)),
                2.337 - 0.208 * k,
                -1.074 + f * (0.667 - 0.267 * sin(k * 0.322)),
            )

        for k in range(10):
            pts = [v(j, k), v(j + 1, k), v(j + 1, k + 1), v(j, k + 1)]
            for p in (pts, pts[::-1]):
                face("cloth", p, (0.372, 0.082, 0.097))


def bath():
    with local(y=H, name="Bath"):
        prop("tub", -6.809, 0, -4.99, 0.091)
        case(-8.461, -1.111, 1.652, 2.36, pi / 2, "wardrobe", (0.739, 0.778, 0.704))
        case(-4.324, -5.391, 1.767, 0.806, 0, "drawers")
        turned(
            "ivory",
            -4.325,
            0.847,
            -5.37,
            [(0, 0.115), (0.124, 0.287), (0.15, 0.263), (0.091, 0.199)],
            cream,
            24,
        )
        candle(-4.967, 0.852, -5.389)
        frame(-4.333, 1.823, -5.855, 0.992, 1.361, 2)
        for i in range(8):
            rod(
                "steel",
                (-7.869 + 0.173 * i, 0.093, -0.429),
                (-7.869 + 0.173 * i, 0.891, -0.429),
                0.074,
                (0.799, 0.761, 0.649),
            )
        rod("steel", (-7.974, 0.178, -0.429), (-6.521, 0.178, -0.429), 0.034, iron)
        prop("chair", -7.873, 0, -3.592, 1.381)
        rug(-6.331, 0, -3.622, 2.348, 0.914, (0.39, 0.697, 0.646))
        lamp((-6.871, 2.133, -5.619), 7.7, 6.1, (0.253, 0.628, 0.916), 0.612, 0)


def nursery():
    with local(y=H, name="Nursery"):
        rug(6.143, 0, 3.071, 3.546, 3.892, (0.967, 0.906, 0.714))
        prop("horse", 5.796, 0, 3.541, -0.456)
        with local(7.886, 0, 2.25):
            join(0, 0.433, 0, 1.101, 0.16, 1.769)
            collision((0, 0.57, 0), (1.074, 1.14, 1.749))
            box("cloth", 0, 0.554, 0, 1.074, 0.123, 1.701, bone)
            for s in (-1, 1):
                for j in (-1, 1):
                    newel(s * 0.502, 0.026, j * 0.836)
                join(0, 1.13, s * 0.843, 1.11, 0.077, 0.061)
                join(s * 0.514, 1.13, 0, 0.067, 0.078, 1.754)
                for i in range(11):
                    join(s * 0.514, 0.82, (i - 5) * 0.144, 0.031, 0.61, 0.03)
                for i in range(6):
                    join((i - 2.5) * 0.136, 0.82, s * 0.843, 0.03, 0.608, 0.029)
        light_table(8.077, 0, 4.683)

        frame(6.326, 2.493, 0.119, 0.994, 0.865, 2)
        prop("wingback", 5.975, 0, 7.198, pi + 0.31, 0.923, {"hide": (0.491, 0.351, 0.237)})
        prop("chair", 4.308, 0, 4.884, 2.203, 0.64)
        light_table(6.93, 0, 6.399, False)
        for j in range(24):
            x, z = R.uniform(5.1, 7.03), R.uniform(2.068, 3.078)
            with local(x, 0.096, z, R.random() * 3):
                box("paint", 0, 0, 0, 0.159, 0.159, 0.16, R.choice(books))
        volumes(6.533, 0, 4.856, 2)
        # A small mobile suspended above the cot.
        rod("steel", (7.861, 3.38, 2.237), (7.861, 2.353, 2.237), 0.006, iron)
        for j in range(5):
            with local(7.861, 2.356, 2.237, j * pi * 0.4):
                rod("oak", (0, 0, 0), (0.452, 0, 0), 0.011, bone)
                rod("steel", (0.45, 0, 0), (0.45, -0.461, 0), 0.003, brass)
                turned("paint", 0.451, -0.663, 0, [(0, 0.005), (0.113, 0.093), (0.204, 0.003)], books[j], 5)


def study():
    with local(y=H, name="Study"):
        for x in (6.322, 8.008):
            case(x, -0.348, 1.639, 2.639)
        desk(6.314, -4.608, 0.076)
        rug(6.314, 0, -3.298, 3.528, 3.807)
        clock(8.528, -1.896, -pi / 2)
        prop("settee", 8.241, 0, -4.055, -pi / 2, 1, {"hide": green})
        light_table(8.231, 0, -5.487)
        case(3.525, -4.844, 1.432, 2.393, pi / 2, "wardrobe")
        volumes(7.277, 0, -1.324, 5)
        frame(3.141, 1.922, -1.411, 1.033, 1.252, 3, pi / 2)
