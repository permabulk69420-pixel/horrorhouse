"""Furniture layout and handmade period details."""

from math import cos, pi, sin

import geo as g
from craft import (
    china_plate,
    flatware,
    goblet,
    pipe,
    plug,
    pull,
    spin,
    taper,
    taps,
    washstand,
)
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
    skylight,
    turned,
    wine,
)
from house import H, cream, join, lantern, newel, wood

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
            20,
        )
        taper(0, 0.188, 0, h, lit)
        if lit:
            lamp((0, 0.234 + h, 0), 1.31, 2.56, (1, 0.379, 0.091), 0.06, 0.392)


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


def light_table(x, y, z, lit=True, powered=False):
    prop("table", x, y, z)
    if lit:
        with local(casts=False):
            model("lamp", x, y + 0.736, z, overrides=None if powered else {"glow": (0.051, 0.032, 0.019)})
        if powered:
            lamp((x, y + 1.179, z), 4.2, 3.85, (1, 0.446, 0.171), 0.175, 0.884, 0.42)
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
                        skip="bu",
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
                pull(s * 0.072, 1.054, 0.32)
                for edge in (-1, 1):
                    join(s * w * 0.225 + edge * w * 0.182, h * 0.516, 0.341, 0.032, h - 0.48, 0.036, color)
                    join(
                        s * w * 0.225,
                        h * 0.516 + edge * (h - 0.512) * 0.5,
                        0.341,
                        0.372 * w,
                        0.036,
                        0.036,
                        color,
                    )
                for height in (0.453, h - 0.393):
                    rod(
                        "steel",
                        (s * w * 0.448, height - 0.078, 0.316),
                        (s * w * 0.448, height + 0.078, 0.316),
                        0.018,
                        brass,
                        sides=12,
                    )
        else:
            count = max(2, int(h / 0.265))
            dy = (h - 0.27) / count
            for j in range(count):
                y = 0.212 + (j + 0.5) * dy
                join(0, y, 0.29, w - 0.128, dy - 0.014, 0.049, color)
                join(0, y, 0.319, w - 0.232, dy * 0.657, 0.026, (0.837, 0.776, 0.695))
                for s in (-1, 1):
                    rod(
                        "steel", (s * w * 0.262, y, 0.328), (s * w * 0.262, y, 0.369), 0.019, brass, 0.021, 12
                    )
                    rod(
                        "steel", (s * w * 0.262, y, 0.368), (s * w * 0.262, y, 0.383), 0.034, brass, 0.029, 16
                    )


def desk(x, z, yaw=0):
    with local(x, 0, z, yaw):
        for s in (-1, 1):
            case(s * 0.657, 0, 0.479, 0.742, 0, "drawers")
        join(0, 0.787, 0, 1.876, 0.078, 0.794)
        collision((0, 0.77, 0), (1.889, 0.127, 0.782))
        volumes(-0.619, 0.831, -0.057, 4)
        candle(0.685, 0.828, -0.148, lit=g.zone in ("Study", "Library"))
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
    with local(-13.116, 0, 6, pi / 2):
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
        frame(0, 5.533, -8.885, 1.884, 2.328, 0)
        lamp((0, 6.421, -7.892), 3.65, 5.95, (1, 0.504, 0.214), 0.27, 0, 0.54)
        for sign in (-1, 1):
            for i in range(3):
                frame(sign * 4.37, 5.556, -1.715 + i * 2.296, 1.026, 1.34, (i + 2) % 4, -sign * pi / 2)
            with local(sign * 4.5, H, 0, -sign * pi / 2):
                # Stagger the two burning sconces along opposite balconies.
                for z in (-0.51, 1.736):
                    lantern(z * sign, 2.05, 0.417, z * sign > 0)
        with local(y=H):
            case(0, 8.46, 2.427, 0.789, pi, "drawers")
            petals(0, 0.83, 8.448)
            candle(-0.881, 0.827, 8.423)
            skylight((-2.89, 3.2, 11.3), (0.32, -0.5, -1))
            for x in (-3.281, 3.281):
                rug(x, 0, 0.2, 1.67, 8.785, (0.73, 0.69, 0.635))
    with local(name="Vestibule"):
        clock(-4.088, 0.058, pi / 2)
        skylight((2.25, 2.78, 11.37), (-0.27, -0.43, -1), 10)
        light_table(3.799, 0, 0.057, powered=True)
        frame(4.37, 2.058, 0.119, 1.474, 1.473, 2, -pi / 2)
        frame(-4.37, 1.95, -7.325, 1.27, 1.572, 3, pi / 2)
        for sign in (-1, 1):
            with local(sign * 4.5, 0, 0, -sign * pi / 2):
                for z in (-3.05, 2.981):
                    lantern(z * sign, 2.178, 0.416, sign < 0 and z > 0)
        light_table(-2.827, 0, -8.211, powered=True)
        case(2.907, -8.475, 1.947, 1.0, 0, "drawers")
        candle(2.711, 1.045, -8.426)
        for x in (-3.11, 3.11):
            rug(x, 0, -1.162, 1.517, 8.23, (0.749, 0.818, 0.88))
    for up in range(2):
        with local(y=up * H, name=["GardenWalk", "LongGallery"][up]):
            for x in (-10.5, -4.5, 0, 4.5, 10.5):
                join(x, 3.206, -10.8, 0.168, 0.386, 3.581)
                for sign in (-1, 1):
                    if x == 0 or (abs(x) > 9 and sign == 1):
                        continue
                    collision((x, 1.574, -10.8 + sign * 1.584), (0.175, 3.148, 0.222))
                    join(x, 1.574, -10.8 + sign * 1.584, 0.175, 3.148, 0.222)
                    beam(
                        "oak",
                        (x, 2.587, -10.8 + sign * 1.573),
                        (x, 3.186, -10.8 + sign * 0.924),
                        0.128,
                        0.129,
                        wood,
                    )
            for sign in (-1, 1):
                rug(sign * 6.573, 0, -10.923, 10.741, 1.937, (0.681, 0.741, 0.673))
                if up:
                    prop("settee", 6.76 * sign, 0, -9.747, pi, 1, {"hide": green})
                    frame(6.76 * sign, 1.964, -9.125, 1.923, 1.364, 1 if sign > 0 else 2, pi)
                else:
                    case(sign * 6.714, -9.524, 2.36, 0.914, pi, "drawers")
                    petals(sign * 7.375, 0.958, -9.514)
                    candle(sign * 6.127, 0.958, -9.505, lit=sign < 0)
                with local(sign * 8.379, 0, -9, pi):
                    lantern(0, 2.08, 0.4, up or sign > 0)
            # Leave dark gaps between the shafts of light crossing the runners.
            for x in (-3, 3, 12):
                skylight((x + 0.83, 3.32, -14.89), (-0.36, -0.56, 1), 13, 8.5, 0.15)
            skylight((-15.54, 2.93, -11.3), (1, -0.5, 0.2), 8)
            if up:
                frame(0, 1.97, -9.117, 1.456, 1.657, 3, pi)


def parlour():
    with local(name="Parlour"):
        fireplace()
        skylight((-15.75, 3.12, 1.86), (1, -0.5, 0.26), 12)
        rug(-9.644, 0, 6.035, 4.982, 6.551, (0.761, 0.892, 0.842))
        prop("settee", -7.693, 0, 6.218, -1.745, 1.075)
        prop("wingback", -10.956, 0, 3.967, 0.502, 1.071)
        prop("wingback", -10.299, 0, 8.256, 2.641, 1.071)
        prop("table", -9.659, 0, 6.049, 0, 1.145)
        volumes(-9.68, 0.851, 6.05)
        light_table(-7.533, 0, 8.542)
        light_table(-9.89, 0, 2.349)
        clock(-4.852, 10.417, -pi / 2)
        frame(-10.1, 2.183, 0.118, 2.107, 1.38, 2)
        case(-10.1, 0.528, 3.71, 0.846, 0, "drawers")
        petals(-11.517, 0.892, 0.524)
        volumes(-8.853, 0.888, 0.528, 2)
        frame(-4.626, 1.987, 1.991, 1.318, 1.596, 3, -pi / 2)
        prop("settee", -9, 0, 16.94, pi, 1, {"hide": green})
        rug(-7.114, 0, 1.729, 2.12, 2.936)


def library():
    with local(name="Library"):
        for x in (-12.262, -10.33, -8.39):
            case(x, -0.393, 1.896, 2.827, pi)
        for z in (-1.512, -7.921):
            case(-13.12, z, 1.56, 2.704, pi / 2)
        rug(-8.856, 0, -4.21, 5.042, 5.028, (0.549, 0.818, 0.722))
        desk(-9.156, -3.815, pi - 0.162)
        light_table(-12.427, 0, -4.968)
        prop("wingback", -11.834, 0, -6.252, 0.543, 1.107, {"hide": green})
        frame(-6.773, 1.953, -8.877, 1.346, 1.374, 1)
        case(-6.827, -8.467, 2.748, 0.841, 0, "drawers")
        candle(-6.007, 0.887, -8.464)
        for j in range(8):
            volumes(R.uniform(-12.182, -8.933), 0, R.uniform(-1.443, -0.872), R.randint(1, 4))
        light_table(-5.326, 0, -2.736, powered=True)
        prop("wingback", -5.386, 0, -1.213, -2.68)


def dining():
    with local(name="Dining"):
        rug(9, 0, 4.49, 4.10, 6.334)
        join(9, 0.814, 4.49, 1.68, 0.113, 4.32)
        collision((9, 0.418, 4.49), (1.67, 0.837, 4.31))
        for side in (-1, 1):
            for j in (-1, 1):
                spin(
                    "oak",
                    (9 + side * 0.649, 0, 4.49 + j * 1.884),
                    [
                        (0, 0),
                        (0, 0.078),
                        (0.057, 0.104),
                        (0.154, 0.056),
                        (0.411, 0.086),
                        (0.517, 0.05),
                        (0.641, 0.107),
                        (0.77, 0.104),
                        (0.77, 0),
                    ],
                    wood,
                    18,
                )
            for j in range(4):
                z = 2.915 + j * 1.05
                prop(
                    "chair",
                    9 + side * (1.17 + R.uniform(-0.044, 0.145)),
                    0,
                    z,
                    -side * pi / 2 + R.uniform(-0.109, 0.092),
                )
                x = 9 + side * 0.573
                china_plate(x, 0.871, z)
                flatware(x, 0.871, z, side)
                goblet(x - side * 0.243, 0.871, z - side * 0.209)
            candle(9, 0.883, 4.49 + side * 1.083, 0.298)
        box("cloth", 9, 0.877, 4.49, 0.467, 0.012, 4.346, wine)
        petals(9, 0.885, 4.49)
        frame(10.202, 2.124, 0.131, 2.196, 1.456, 3)
        case(10.202, 0.512, 3.231, 0.929, 0, "drawers")
        clock(13.114, 1.115, -pi / 2)
        prop("table", 9, 0, 10.834)
        model("vase", 9, 0.741, 10.83)
        for side in (-1, 1):
            prop("chair", 9 + side * 1.082, 0, 10.433, -side * 1.91)
        light_table(12.455, 0, 7.873)
        skylight((9.86, 3.07, 14.65), (-0.4, -0.48, -1), 10)


def kitchen():
    with local(name="Kitchen"):
        for i in range(3):
            case(5.875 + i * 1.54, -8.48, 1.512, 0.842, 0, "drawers", (0.638, 0.67, 0.637))
        box("tile", 7.411, 0.934, -8.407, 4.719, 0.112, 0.874, cream, True)
        spin(
            "porcelain",
            (8.826, 0.99, -8.352),
            [(0, 0), (0, 0.21), (0.091, 0.295), (0.132, 0.312), (0.144, 0.291), (0.047, 0.195), (0.041, 0)],
            bone,
            40,
        )
        taps(8.826, 0.99, -8.704)
        for i in range(9):
            x = 5.536 + i * 0.246
            h = R.uniform(0.167, 0.397)
            spin(
                "steel",
                (x, 0.992, -8.471),
                [
                    (0, 0),
                    (0, 0.067),
                    (h * 0.637, 0.066),
                    (h * 0.771, 0.025),
                    (h, 0.026),
                    (h, 0.018),
                    (h * 0.792, 0.019),
                    (h * 0.633, 0.059),
                    (0.013, 0.06),
                    (0.013, 0),
                ],
                R.choice((green, ebony, brass)),
                16,
            )
        # Separate wall for the pantry. Clear space in front for both doors to swing.
        case(9.181, -0.522, 2.036, 2.586, pi, "wardrobe", (0.617, 0.719, 0.635))
        with local(12.762, 0, -4.671, -pi / 2):
            box("steel", 0, 0.473, 0, 1.874, 0.943, 0.913, iron, True)
            for x in (-0.466, 0.466):
                box("steel", x, 0.52, 0.466, 0.802, 0.58, 0.056, (0.495, 0.485, 0.484))
                box("oak", x, 0.476, 0.503, 0.61, 0.385, 0.024, dark)
                pipe(
                    "gilt",
                    [
                        (x - 0.26, 0.734, 0.496),
                        (x - 0.26, 0.734, 0.56),
                        (x + 0.26, 0.734, 0.56),
                        (x + 0.26, 0.734, 0.496),
                    ],
                    0.017,
                    brass,
                    12,
                )
                rod("steel", (x, 0.94, 0), (x, 0.986, 0), 0.304, iron, sides=32)
            # Dull glow from the banked coals behind the cast iron grate.
            for i in range(9):
                c = (0.389, 0.094, 0.023) if i % 2 else (0.632, 0.148, 0.033)
                box("glow", 0.466 + (i - 4) * 0.057, 0.476, 0.518, 0.028, 0.153, 0.007, c)
            for y in (0.341, 0.61):
                rod("steel", (0.142, y, 0.524), (0.79, y, 0.524), 0.014, iron)
            lamp((0.466, 0.48, 0.582), 1.54, 3.82, (1, 0.178, 0.036), 0.221, 0.53)
            rod("steel", (0.581, 0.943, -0.302), (0.581, 3.4, -0.302), 0.122, iron, sides=20)
            for y in (1.015, 1.696, 2.721, 3.346):
                rod("steel", (0.581, y, -0.302), (0.581, y + 0.041, -0.302), 0.136, iron, sides=24)
            for sign in (-1, 1):
                pipe(
                    "steel",
                    [
                        (-0.466 + sign * 0.192, 1.188, -0.078),
                        (-0.466 + sign * 0.262, 1.207, -0.071),
                        (-0.466 + sign * 0.283, 1.216, 0),
                        (-0.466 + sign * 0.262, 1.207, 0.071),
                        (-0.466 + sign * 0.192, 1.188, 0.078),
                    ],
                    0.015,
                    iron,
                )
            spin(
                "steel",
                (-0.466, 0.986, 0),
                [
                    (0, 0),
                    (0, 0.201),
                    (0.246, 0.213),
                    (0.263, 0.222),
                    (0.291, 0.061),
                    (0.327, 0.039),
                    (0.327, 0),
                ],
                (0.713, 0.512, 0.401),
                32,
            )
        join(8.891, 0.788, -4.404, 2.295, 0.106, 1.257)
        collision((8.891, 0.418, -4.404), (2.291, 0.833, 1.252))
        for i in (-1, 1):
            for j in (-1, 1):
                spin(
                    "oak",
                    (8.891 + i * 0.973, 0, -4.404 + j * 0.477),
                    [
                        (0, 0),
                        (0, 0.047),
                        (0.03, 0.067),
                        (0.083, 0.061),
                        (0.127, 0.044),
                        (0.282, 0.054),
                        (0.337, 0.041),
                        (0.49, 0.063),
                        (0.58, 0.07),
                        (0.622, 0.052),
                        (0.64, 0.083),
                        (0.741, 0.083),
                        (0.742, 0),
                    ],
                    wood,
                    20,
                )
            join(8.891, 0.667, -4.404 + i * 0.473, 1.936, 0.168, 0.063)
        candle(8.178, 0.841, -4.719, 0.274)
        for k in range(5):
            china_plate(9.493, 0.841 + 0.014 * k, -4.254)
        prop("chair", 8.871, 0, -3.12, pi - 0.234)
        with local(casts=False):
            rod("steel", (9, 3.4, -4.408), (9, 2.341, -4.408), 0.018, iron)
            spin(
                "steel",
                (9, 2.285, -4.408),
                [(0, 0.31), (0.017, 0.321), (0.068, 0.206), (0.127, 0.11), (0.193, 0.063), (0.193, 0)],
                green,
                32,
            )
            spin(
                "glow",
                (9, 2.174, -4.408),
                [(0, 0), (0.059, 0.075), (0.127, 0.068), (0.166, 0)],
                (1, 0.81, 0.49),
                20,
            )
            lamp((9, 2.285, -4.408), 2.44, 3.73, (0.879, 1.0, 0.669), 0.159, 0.641, 0.945)
        with local(6.691, 0, -9):
            lantern(0, 1.913, 0.399, False)
        frame(11.873, 1.931, -0.128, 1.34, 1.42, 3, pi)
        # Lateral window light picks up the pantry mouldings.
        lamp((16.8, 3.32, -1.6), 5.3, 9.4, (0.279, 0.458, 0.783), 0.417, 0)
        with local(8.611, 1.985, -8.72):
            join(0, 0, 0, 1.921, 0.063, 0.306)
            for s in (-1, 1):
                beam("oak", (s * 0.776, -0.239, -0.158), (s * 0.776, 0, 0.132), 0.046, 0.047, wood)
            for i in range(6):
                with local(0.32 * (i - 2.5), 0.032, 0, (i - 2) * 0.811):
                    spin(
                        "porcelain",
                        (0, 0, 0),
                        [
                            (0, 0),
                            (0, 0.061),
                            (0.018, 0.053),
                            (0.028, 0.065),
                            (0.133, 0.084),
                            (0.147, 0.082),
                            (0.148, 0.076),
                            (0.124, 0.075),
                            (0.034, 0.058),
                            (0.02, 0.039),
                            (0.018, 0),
                        ],
                        bone,
                        24,
                    )
                    pipe(
                        "porcelain",
                        [(0.067, 0.125, 0), (0.116, 0.114, 0), (0.122, 0.075, 0), (0.068, 0.033, 0)],
                        0.009,
                        bone,
                        8,
                    )


def blue_room():
    with local(y=H, name="BlueRoom"):
        rug(-9.829, 0, 6.113, 5.41, 6.891, (0.581, 0.682, 0.931))
        prop("bed", -11.764, 0, 6, pi / 2, 1.12)
        for s in (-1, 1):
            light_table(-12.646, 0, 6 + s * 1.893, s == 1, True)
            with local(-11.77, 0, 6, pi / 2):
                drape_bed(s)
        lamp((-16.6, 3.45, 1.62), 8.27, 9.1, (0.226, 0.489, 1), 0.583, 0)
        frame(-13.371, 2.114, 6, 0.823, 0.933, 3, pi / 2)
        case(-10.453, 0.527, 3.147, 2.69, 0, "wardrobe")
        case(-5.017, 8.782, 2.734, 0.92, -pi / 2, "drawers")
        frame(-4.633, 1.987, 8.782, 1.671, 1.388, 0, -pi / 2)
        candle(-5.16, 0.961, 9.629, lit=False)
        prop("wingback", -6.134, 0, 10.727, -2.627, 1, {"hide": (0.231, 0.38, 0.493)})
        volumes(-6.89, 0, 10.228, 4)
        light_table(-10.723, 0, 15.932)
        rug(-6.661, 0, 2.359, 2.094, 3.871)
        desk(-12.48, 10.76, pi / 2)


def drape_bed(s):
    for j in range(16):

        def v(i, k):
            f = i / 16
            return (
                s * (0.96 * 1.12 + 0.056 * sin(f * 20)),
                2.62 - 0.235 * k,
                -1.205 + f * (0.667 - 0.267 * sin(k * 0.322)),
            )

        for k in range(10):
            pts = [v(j, k), v(j + 1, k), v(j + 1, k + 1), v(j, k + 1)]
            for p in (pts, pts[::-1]):
                face("cloth", p, (0.372, 0.082, 0.097))


def bath():
    with local(y=H, name="Bath"):
        with local(-11.003, 0, -4.982, 1.28):
            prop("tub", 0, 0, 0, 0, 1.13)
            with local(-1.228, 0, 0, pi / 2):
                taps(0, 0, 0, True)
            plug(-0.356, 0.242, 0)
        case(-12.923, -1.244, 1.69, 2.36, pi / 2, "wardrobe", (0.739, 0.778, 0.704))
        case(-7.517, -8.39, 3.723, 0.806, 0, "drawers")
        box("ivory", -7.517, 0.868, -8.392, 3.862, 0.073, 0.994, bone, True)
        for x in (-8.459, -6.575):
            washstand(x, 0.905, -8.326)
            frame(x, 1.995, -8.867, 1.12, 1.328, 2 if x < -8 else 3)
        candle(-7.517, 0.91, -8.396)
        with local(-7.517, 0, -9):
            lantern(0, 2.434, 0.397, False)
        for i in range(10):
            rod(
                "steel",
                (-11.517 + 0.173 * i, 0.093, -0.429),
                (-11.517 + 0.173 * i, 0.891, -0.429),
                0.074,
                (0.799, 0.761, 0.649),
                sides=16,
            )
        for h in (0.178, 0.824):
            rod("steel", (-11.517, h, -0.429), (-9.955, h, -0.429), 0.034, iron)
        prop("chair", -12.273, 0, -3.439, 1.381)
        rug(-8.389, 0, -4.416, 2.738, 4.511, (0.39, 0.697, 0.646))
        lamp((-16.19, 3.53, -5.18), 8.1, 9.31, (0.253, 0.628, 0.916), 0.612, 0)
        case(-5.0, -1.391, 1.943, 2.394, -pi / 2, "wardrobe")


def nursery():
    with local(y=H, name="Nursery"):
        rug(9.234, 0, 4.772, 4.791, 5.492, (0.967, 0.906, 0.714))
        lamp((10.2, 3.82, 14.94), 16.9, 11.6, (0.21, 0.47, 0.964), 0.357, 0)
        prop("horse", 8.743, 0, 5.641, -0.456)
        with local(11.654, 0, 3.41):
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
        light_table(12.413, 0, 5.415)

        frame(9.828, 2.493, 0.119, 0.994, 0.865, 2)
        prop("wingback", 8.913, 0, 10.92, pi + 0.31, 0.923, {"hide": (0.491, 0.351, 0.237)})
        prop("chair", 6.393, 0, 7.445, 2.203, 0.64)
        light_table(10.213, 0, 10.403, False)
        for j in range(24):
            x, z = R.uniform(7.383, 10.51), R.uniform(2.662, 4.719)
            with local(x, 0.096, z, R.random() * 3):
                box("paint", 0, 0, 0, 0.159, 0.159, 0.16, R.choice(books))
        volumes(9.772, 0, 7.448, 2)
        # A small mobile suspended above the cot.
        rod("steel", (11.654, 3.38, 3.41), (11.654, 2.353, 3.41), 0.006, iron)
        for j in range(5):
            with local(11.654, 2.356, 3.41, j * pi * 0.4):
                rod("oak", (0, 0, 0), (0.452, 0, 0), 0.011, bone)
                rod("steel", (0.45, 0, 0), (0.45, -0.461, 0), 0.003, brass)
                turned("paint", 0.451, -0.663, 0, [(0, 0.005), (0.113, 0.093), (0.204, 0.003)], books[j], 5)

        case(12.975, 8.156, 1.35, 1.147, -pi / 2, "books")
        with local(4.5, 0, 2.181, pi / 2):
            lantern(0, 2.168, 0.412, False)
