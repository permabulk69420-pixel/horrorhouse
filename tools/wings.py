"""The earlier north range, front bay, and the service wing added to the east."""

from math import cos, pi, sin

from craft import spin, taps, washstand
from geo import (
    beam,
    box,
    brass,
    collision,
    face,
    iron,
    local,
    model,
    rod,
    rug,
    skylight,
    turned,
)
from house import H, cream, deck, join, lantern, tower, trim, wall, wood
from rooms import (
    bone,
    candle,
    case,
    desk,
    footprints,
    frame,
    green,
    light_table,
    prop,
    volumes,
)

footprints.update(spindle=(1.81, 0.83, 2.113), ironbed=(1.212, 0.83, 2.113))
saffron = (0.685, 0.407, 0.148)
blue = (0.163, 0.31, 0.479)


def wc(x, z, yaw=0):
    # High cistern, exposed flush pipe, china pedestal and wooden seat.
    with local(x, 0, z, yaw):
        collision((0, 0.284, 0.312), (0.49, 0.568, 0.736))
        box("ivory", 0, 1.681, 0.078, 0.55, 0.446, 0.181, bone)
        join(0, 1.934, 0.077, 0.61, 0.06, 0.223)
        rod("steel", (0, 0.216, 0.061), (0, 1.5, 0.061), 0.023, brass)
        rod("steel", (0.199, 1.81, 0.155), (0.338, 1.81, 0.19), 0.009, brass)
        rod("steel", (0.338, 0.943, 0.19), (0.338, 1.81, 0.19), 0.004, brass, sides=6)
        rod("ivory", (0.338, 0.871, 0.19), (0.338, 0.96, 0.19), 0.019, bone)
        spin(
            "porcelain",
            (0, 0, 0.366),
            [
                (0, 0),
                (0, 0.155),
                (0.045, 0.157),
                (0.152, 0.109),
                (0.211, 0.118),
                (0.297, 0.208),
                (0.391, 0.237),
                (0.411, 0.236),
                (0.42, 0.202),
                (0.393, 0.188),
                (0.28, 0.126),
                (0.227, 0),
            ],
            bone,
            32,
        )
        spin(
            "oak",
            (0, 0.438, 0.366),
            [(0.027 * sin(i * pi / 5), 0.208 + 0.036 * cos(i * pi / 5)) for i in range(11)],
            wood,
            32,
        )
        box("porcelain", 0, 0.342, 0.126, 0.32, 0.116, 0.214, bone)


def vanity(x, z, yaw=0):
    with local(x, 0, z, yaw):
        case(0, 0, 1.18, 0.749, 0, "drawers")
        box("ivory", 0, 0.826, 0, 1.243, 0.077, 0.817, bone)
        washstand(0, 0.865, 0.016)


def south():
    for up in range(2):
        m = 1 + 5 * up
        with local(y=H * up, name="Retreat" if up else "Music"):
            deck(-9, 13.6, 9, 3.2)
            skylight((-8.28, 3.3, 20.44), (-0.28, -0.46, -1))
            wall(-13.5, 12, -13.5, 15.2, m, -1, [(0, 1.748, "c")])
            wall(-4.5, 15.2, -4.5, 12, m)
            for x in (-13.5, -5.85):
                wall(x, 15.2, x + 1.35, 15.2, m)
            with local(-18, 0, 6.2):
                tower(up, m)
            rug(-9, 0, 14.138, 4.65, 3.19, (0.731, 0.724, 0.583))
            if up:
                prop("settee", -9, 0, 17.141, pi, 1.04, {"hide": blue})
                prop("wingback", -7.291, 0, 14.945, -0.963, 1, {"hide": blue})
                prop("table", -9, 0, 15.716)
                volumes(-9, 0.739, 15.716, 2)
                case(-5.034, 13.592, 2.256, 0.859, -pi / 2, "drawers")
                frame(-4.631, 2.047, 13.592, 1.462, 1.184, 3, -pi / 2)
                candle(-5.01, 0.902, 13.82, 0.238)
            else:
                prop("wingback", -11.63, 0, 13.63, 0.993, 1, {"hide": green})
                light_table(-10.52, 0, 16.34, False)
                frame(-4.633, 2.394, 13.53, 1.091, 0.757, 2, -pi / 2)
    # Bell-shaped cap over the projecting, two-storey bay.
    with local(-9, 7.2, 15.2, pi / 8, name="Slate"):
        for i in range(8):
            a, b = i * pi / 4, (i + 1) * pi / 4

            def point(k, r, h):
                return (cos(k) * r, h, sin(k) * r)

            for r, h, r2, h2 in [
                (3.67, -0.057, 3.74, 0.135),
                (3.74, 0.135, 3.53, 0.27),
                (3.53, 0.27, 2.47, 0.892),
                (2.47, 0.892, 0.021, 1.363),
            ]:
                q = [point(b, r, h), point(a, r, h), point(a, r2, h2), point(b, r2, h2)]
                face("roof" if h > 0.1 else "paint", q, cream)
                beam("steel", q[1], q[2], 0.056, 0.051, iron)
        for i in range(5):
            with local(yaw=(i - 2) * pi / 4 - pi / 8):
                trim(0, 0.031, 3.355, 2.79, 0.213, 0.179)
                for k in range(9):
                    beam(
                        "paint",
                        ((k - 4) * 0.283, -0.363, 3.235),
                        ((k - 4) * 0.283, -0.041, 3.426),
                        0.058,
                        0.058,
                        cream,
                    )
    with local(y=H, name="Bath"):
        wall(-13.5, -2.85, -4.5, -2.85, 7, 6, [(0.417, 1.66, "a")])
        case(-10.394, -2.354, 2.972, 0.94, 0, "drawers")
        frame(-10.497, 1.906, -2.73, 1.114, 1.187, 0)
        wc(-12.014, -8.798)
        rug(-7.275, 0, -1.524, 2.51, 1.72, (0.467, 0.534, 0.834))


def north():
    for up in range(2):
        q = up * 5
        with local(y=H * up, name="NorthHall" if up else "BackHall"):
            deck(-9, -17.8, 9, 10.4)
            wall(-13.5, -23, -13.5, -12.6, 1 + q, -1, [(-2.49, 1.672, "c"), (2.63, 1.761, "c")])
            wall(
                -4.5, -12.6, -4.5, -23, q, -1, [(-2.928, 1.4, "w"), (0.041, 1.546, "w"), (3.884, 1.133, "w")]
            )
            wall(-4.5, -23, -13.5, -23, 1 + q, -1, [(2.96, 1.284, "w")])
            wall(-7.45, -23, -7.45, -12.6, q, 1 + q, [(-1.425, 1.268, "d"), (2.708, 1.268, "d")])
            wall(-13.5, -17.8, -7.45, -17.8, 1 + q, 1 + q)
            wall(-7.45, -20.31, -4.5, -20.31, 7, q, [(0, 1.22, "d")])
            rug(-5.925, 0, -16.368, 1.581, 6.534, (0.62, 0.511, 0.424))
            frame(-7.321, 1.817, -17.143, 0.899, 1.204, 0 if up else 3, pi / 2)
            with local(-7.45, 0, -17.98, pi / 2):
                lantern(0, 2.164, 0.399)
            skylight((-2.18, 3.1, -14.21), (-1, -0.6, -0.32), 14, 7.5, 0.16)
            skylight((-2.48, 2.77, -21.86), (-1, -0.5, 0.12), 7)
            skylight((-12.44, 3.04, -25.23), (0.32, -0.5, 1), 10)
            wc(-6.859, -22.787)
            vanity(-5.083, -21.228, -pi / 2)
            if up:
                prop("tub", -5.866, 0, -22.435, 0, 0.768)
                with local(-5.058, 0, -22.43, -pi / 2):
                    taps(0, 0, 0, True)
    with local(y=H, name="Fern"):
        prop("spindle", -12.068, 0, -15.194, pi / 2, 1, {"cloth": (0.4, 0.696, 0.501)})
        frame(-13.37, 2.14, -15.27, 1.242, 0.914, 1, pi / 2)
        light_table(-12.724, 0, -16.814, powered=True)
        rug(-10.201, 0, -15.248, 3.366, 3.07, (0.398, 0.784, 0.594))
        case(-9.387, -17.276, 2.08, 2.434, 0, "wardrobe")
        prop("wingback", -9.094, 0, -13.534, -2.461, 0.927, {"hide": green})
        frame(-10.331, 1.945, -12.722, 1.264, 1.124, 3, pi)
    with local(y=H, name="Twins"):
        for x in (-10.803, -8.67):
            prop("ironbed", x, 0, -21.589, 0, 1, {"cloth": (0.389, 0.549, 0.811)})
        case(-9.73, -22.491, 0.698, 0.61, 0, "drawers")
        candle(-9.732, 0.655, -22.46, 0.152)
        frame(-9.745, 2.149, -22.873, 1.21, 0.817, 0)
        rug(-10.182, 0, -19.629, 3.488, 1.823, (0.516, 0.653, 0.773))
        case(-12.959, -18.986, 1.612, 2.277, pi / 2, "wardrobe")
        volumes(-10.193, 0, -18.54, 3)
    with local(name="Study"):
        desk(-10.44, -20.892, 0.082)
        rug(-10.41, 0, -20.047, 4.111, 3.324, (0.675, 0.639, 0.491))
        for x in (-12.18, -10.05):
            case(x, -18.199, 1.94, 2.56, pi)
        frame(-9.619, 1.971, -22.874, 1.55, 1.23, 2)
        prop("wingback", -12.351, 0, -21.887, 0.752, 0.939, {"hide": green})
    with local(name="Billiards"):
        skylight((-15.62, 3.12, -14.54), (1, -0.44, -0.3), 15)
        rug(-10.591, 0, -15.21, 4.062, 3.703, (0.623, 0.613, 0.514))
        with local(-10.84, 0, -15.161):
            box("oak", 0, 0.687, 0, 2.877, 0.217, 1.579, wood, True)
            box("cloth", 0, 0.809, 0, 2.673, 0.04, 1.356, (0.087, 0.43, 0.248))
            for s in (-1, 1):
                join(0, 0.835, s * 0.744, 2.895, 0.123, 0.132)
                join(s * 1.397, 0.835, 0, 0.121, 0.127, 1.409)
                for j in (-1, 1):
                    turned(
                        "oak",
                        s * 1.236,
                        0,
                        j * 0.626,
                        [(0, 0.08), (0.09, 0.103), (0.229, 0.062), (0.51, 0.088), (0.619, 0.116)],
                        wood,
                        12,
                    )
                for j in (-1, 0, 1):
                    rod(
                        "hide",
                        (1.302 * j, 0.827, 0.658 * s),
                        (1.302 * j, 0.905, 0.658 * s),
                        0.069,
                        (0.052, 0.056, 0.063),
                        sides=20,
                    )
            for i, (x, z) in enumerate(
                [(-0.779, 0.177), (0.321, -0.242), (0.67, 0.246), (0.881, -0.432), (0.131, -0.366)]
            ):
                spin(
                    "ivory",
                    (x, 0.862, z),
                    [
                        (0.034 * sin(a * pi / 8), 0.034 * cos(a * pi / 8) if abs(a) < 4 else 0)
                        for a in range(-4, 5)
                    ],
                    [bone, (0.66, 0.075, 0.043), saffron, iron, blue][i],
                    14,
                )
            rod("oak", (-1.147, 0.914, 0.722), (0.246, 0.914, 0.712), 0.016, bone, 0.007)
        frame(-10.371, 1.897, -12.719, 2.188, 1.376, 3, pi)
        prop("settee", -10.711, 0, -17.169, 0, 1, {"hide": green})


def east():
    for up in range(2):
        q = 5 * up
        with local(y=H * up, name="EastHall" if up else "Service"):
            deck(17.9, -8.55, 8.8, 8.1, "floor" if up else "tile")
            wall(22.3, -12.6, 13.5, -12.6, q, -1, [(-2.346, 1.579, "w"), (2.085, 1.497, "w")])
            wall(13.5, -4.5, 22.3, -4.5, 4 + q, -1, [(-2.114, 1.578, "w"), (1.931, 1.646, "c")])
            wall(22.3, -4.5, 22.3, -12.6, 4 + q, -1, [(-1.631, 1.457, "w")])
            wall(13.5, -9.35, 22.3, -9.35, q, 4 + q, [(-2.149, 1.397, "d" if up else "a")])
            wall(18.2, -9.35, 18.2, -12.6, q, 7, [(0, 1.244, "d")])
            frame(17.212, 1.89, -9.477, 0.892, 1.324, 1 + up, pi)
            with local(14.43, 0, -9.35, pi):
                lantern(0, 2.16, 0.4)
            skylight((20.82, 3.15, -14.56), (-0.17, -0.55, 1), 8)
    with local(y=H, name="Rose"):
        prop("spindle", 20.849, 0, -6.877, -pi / 2, 1, {"cloth": (0.775, 0.237, 0.282)})
        case(14.054, -6.061, 1.989, 2.379, pi / 2, "wardrobe")
        rug(18.747, 0, -6.878, 4.022, 2.86)
        desk(18.13, -8.608)
        light_table(21.461, 0, -5.288, powered=True)
        frame(22.166, 1.946, -6.87, 1.11, 0.851, 0, -pi / 2)
        wc(21.858, -9.931, -pi / 2)
        vanity(20.372, -9.884, pi)
        prop("tub", 20.691, 0, -11.773, 0, 1.01)
        with local(21.796, 0, -11.779, -pi / 2):
            taps(0, 0, 0, True)
    with local(name="Scullery"):
        vanity(21.767, -6.294, -pi / 2)
        case(21.81, -8.116, 1.694, 0.738, -pi / 2, "drawers")
        for z in (-12.012, -9.817):
            case(
                20.543,
                z,
                2.663,
                0.812 if z < -11 else 2.37,
                0 if z < -11 else pi,
                "drawers" if z < -11 else "wardrobe",
            )
        case(17.779, -5.04, 2.479, 0.866, pi, "drawers")
        for i in range(3):
            model("vase", 17.05 + i * 0.56, 0.912, -5.09, 0, 0.9 + i * 0.09)
        box("oak", 18.603, 0.429, -7.31, 2.516, 0.86, 1.233, wood, True)
        box("ivory", 18.603, 0.897, -7.31, 2.625, 0.093, 1.362, bone)
        candle(19.481, 0.947, -7.688, 0.191)
    with local(name="GoldRoom", y=H):
        skylight((15.79, 3.24, -2.81), (-1, -0.6, 0.25), 12)
        prop("spindle", 9, 0, -7.539, 0, 1.083, {"cloth": (0.858, 0.577, 0.296)})
        frame(9, 2.368, -8.867, 1.914, 1.301, 1)
        for x in (7.267, 10.733):
            case(x, -8.477, 0.911, 0.683, 0, "drawers")
        candle(10.733, 0.729, -8.468, 0.186)
        with local(7.267, 0, -9):
            lantern(0, 1.697, 0.397)
        case(11.11, -0.532, 3.18, 2.612, pi, "wardrobe")
        rug(9, 0, -4.729, 4.903, 5.754, (0.84, 0.705, 0.52))
        desk(7.213, -0.77, pi)
        frame(7.14, 1.956, -0.133, 1.772, 1.146, 2, pi)
        prop("wingback", 12.445, 0, -2.863, -1.96, 0.966, {"hide": saffron})
        case(13.045, -6.77, 2.671, 0.794, -pi / 2, "drawers")
        frame(13.367, 2, -6.77, 1.758, 1.152, 0, -pi / 2)


def wings():
    south()
    north()
    east()
