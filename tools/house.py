"""Architecture and joinery for Morrow House."""

import math
from math import atan2, ceil, cos, pi, sin

import geo as g
from geo import (
    Y,
    add,
    beam,
    box,
    brass,
    collision,
    face,
    halos,
    hinges,
    iron,
    lamp,
    length,
    local,
    materials,
    mul,
    picture,
    plane,
    rod,
    rug,
    sub,
    turned,
    white,
    world,
)

H = 3.6
room_tints = [
    (0.85, 0.92, 0.84),
    (0.82, 0.434, 0.367),
    (0.44, 0.655, 0.61),
    (0.92, 0.737, 0.532),
    (0.7, 0.766, 0.695),
    (0.616, 0.696, 0.711),
    (0.672, 0.485, 0.47),
    (0.87, 0.902, 0.86),
    (0.691, 0.599, 0.476),
    (0.548, 0.663, 0.627),
]
wood = (0.69, 0.648, 0.602)
siding = (0.64, 0.779, 0.774)
cream = (1.06, 1.02, 0.842)


def join(x, y, z, w, h, d, t=wood):
    box("oak", x, y, z, w, h, d, t)


def trim(x, y, z, w, h, d, t=cream):
    box("paint", x, y, z, w, h, d, t)


def skin(x, width, room, bottom=0, top=H - 0.2):
    # Outside is room -1. The wall's local +Z points towards the viewer.
    if room < 0:
        plane("paint", (x, (bottom + top) / 2, 0.101), (width, 0, 0), (0, top - bottom, 0), siding)
        for k in range(1, 20):
            h = k * 0.178
            if bottom < h < top:
                trim(x, h, 0.117, width, 0.021, 0.035, (0.544, 0.65, 0.65))
        if not bottom:
            trim(x, 0.064, 0.137, width, 0.128, 0.09)
        if top > 3.2:
            trim(x, top - 0.046, 0.14, width, 0.092, 0.12)
        return
    if bottom < 1.01:
        h = min(1.01, top) - bottom
        plane(
            "panel",
            (x, bottom + h / 2, 0.101),
            (width, 0, 0),
            (0, h, 0),
            uv=((0, 0.5), (width / 2.1, 0.5), (width / 2.1, 0), (0, 0)),
        )
        if not bottom:
            join(x, 0.086, 0.134, width, 0.172, 0.072)
            join(x, 0.18, 0.145, width, 0.034, 0.088, (1.03, 0.92, 0.794))
        if top >= 1.01:
            join(x, 0.962, 0.13, width, 0.125, 0.07)
            join(x, 1.031, 0.15, width, 0.048, 0.117, (1.13, 1, 0.77))
            box("steel", x, 0.981, 0.165, width, 0.012, 0.01, brass)
    start = max(bottom, 1.01)
    if top > start:
        mat = [
            "damask",
            "damask",
            "paper",
            "damask",
            "plaster",
            "paper",
            "damask",
            "tile",
            "paper",
            "damask",
        ][room]
        s = materials[mat][0]
        a, b, c, d = x / s - width / (2 * s), x / s + width / (2 * s), -start / s, -top / s
        plane(
            mat,
            (x, (start + top) / 2, 0.101),
            (width, 0, 0),
            (0, top - start, 0),
            room_tints[room],
            ((a, c), (b, c), (b, d), (a, d)),
        )
    if top > 3.3:
        for y, h, d in ((3.24, 0.085, 0.067), (3.309, 0.066, 0.135), (3.367, 0.067, 0.236)):
            join(x, y, 0.104 + d * 0.5, width, h, d, (0.89, 0.826, 0.74))


def opening(width, sill, top, window, outer):
    for s in (-1, 1):
        join(s * (width * 0.5 + 0.033), (top + sill) / 2, 0, 0.068, top - sill, 0.215)
    join(0, top + 0.035, 0, width, 0.07, 0.212)
    for sign in (-1, 1):
        ext = outer and sign == 1
        style = trim if ext else join
        edge = sign * 0.144
        for s in (-1, 1):
            x = s * (width / 2 + 0.068)
            style(x, (top + sill) / 2, edge, 0.143, top - sill, 0.1)
            style(x + s * 0.038, (top + sill) / 2, edge + sign * 0.062, 0.036, top - sill, 0.036)
            style(x, top - 0.064, edge + sign * 0.052, 0.15, 0.15, 0.041)
            if not window:
                style(x, 0.154, edge, 0.188, 0.308, 0.158)
        style(0, top + 0.057, edge, width + 0.306, 0.133, 0.109)
        style(0, top + 0.148, edge, width + 0.39, 0.056, 0.166)
        if window:
            style(0, sill - 0.04, edge, width + 0.343, 0.083, 0.218)


def drape(w):
    rod("steel", (-w / 2 - 0.36, 2.987, -0.257), (w / 2 + 0.36, 2.987, -0.257), 0.022, brass)
    for s in (-1, 1):
        for j in range(22):

            def point(i, k):
                f = i / 22
                y = 2.97 - k * 0.268
                width = 0.52 - 0.277 * sin(k * 0.242) + 0.073 * sin(2.21 * k)
                return (
                    s * (w / 2 + 0.2 - width * f + 0.02 * sin(k * 0.8)),
                    y + 0.038 * sin(i * 0.7) * k * 0.1,
                    -0.307 - 0.066 * sin(f * 25.1) - 0.042 * cos(k * 0.6),
                )

            for k in range(10):
                pts = [point(j, k), point(j + 1, k), point(j + 1, k + 1), point(j, k + 1)]
                face("cloth", pts, (0.48, 0.092, 0.094))
                face("cloth", pts[::-1], (0.48, 0.092, 0.094))
        box("steel", s * (w / 2 + 0.067), 1.362, -0.334, 0.325, 0.056, 0.152, brass)


def window(w, curtain=False):
    sill, top = 0.797, 2.803
    opening(w, sill, top, True, True)
    for x in (-w / 2 + 0.042, 0, w / 2 - 0.042):
        trim(x, 1.8, 0, 0.071, 2, 0.083)
    for y in (0.835, 1.463, 2.107, 2.756):
        trim(0, y, 0, w, 0.058, 0.094)
    for s in (-1, 1):
        trim(s * w * 0.25, 2.438, 0, 0.022, 0.617, 0.046)
    collision((0, 1.8, 0), (w, 2.0, 0.07))
    with local(casts=False):
        picture("pane", 0, 1.8, 0, w, 2.006)
    # Cold window light. Leave real openings to see the grounds from indoors.
    lamp((0, 1.98, -0.346), 3.8, 4.7, (0.228, 0.528, 1.0), 0.38, 0)
    if curtain:
        drape(w)


def leaf(w, h):
    name = "Door_%02d" % len(hinges)
    # Hinge frame is at the left jamb. Child geometry and collider are packed in this frame.
    with local(-w / 2 + 0.044, 0, -0.078, pi * 0.477, name):
        hinges[name] = (g.origin, g.angle)
        w -= 0.089
        join(w / 2, h / 2, 0, w, h - 0.042, 0.072)
        collision((w / 2, h / 2, 0), (w, h - 0.042, 0.072))
        for s in (-1, 1):
            with local(w / 2, 0, 0, pi if s < 0 else 0):
                for j in (-1, 1):
                    for y, k in ((0.56, 0.742), (1.65, 1.14)):
                        x = j * w * 0.211
                        join(x, y, 0.044, w * 0.35, k, 0.027, (1.03, 0.847, 0.73))
                        for a in (-1, 1):
                            join(x + a * w * 0.159, y, 0.066, 0.03, k, 0.024)
                            join(x, y + a * (k / 2 - 0.015), 0.066, w * 0.331, 0.03, 0.023)
                x = s * (w / 2 - 0.098)
                box("steel", x, 1.039, 0.045, 0.095, 0.273, 0.031, brass)
                rod("steel", (x, 1.101, 0.051), (x, 1.101, 0.135), 0.025, brass, 0.046)
                rod("steel", (x, 0.966, 0.061), (x, 0.966, 0.064), 0.014, iron)


def wall(x1, z1, x2, z2, inside, out=-1, holes=()):
    # Holes: offset measured from wall centre, clear width, kind (w/c window, d door, a arch)
    width = math.hypot(x2 - x1, z2 - z1)
    with local((x1 + x2) / 2, 0, (z1 + z2) / 2, atan2(z1 - z2, x2 - x1)):

        def part(a, b, lo=0, hi=3.4):
            if b - a < 0.001:
                return
            x = (a + b) / 2
            collision((x, (lo + hi) / 2, 0), (b - a, hi - lo, 0.2))
            skin(x, b - a, out, lo, hi)
            with local(yaw=pi):
                skin(-x, b - a, inside, lo, hi)

        prev = -width / 2
        for x, w, kind in sorted(holes):
            assert x - w / 2 >= prev - 0.001 and x + w / 2 <= width / 2 + 0.001, (x1, z1, x2, z2, x, w)
            part(prev, x - w / 2)
            prev = x + w / 2
            is_win = kind in "wc"
            top = 2.803 if is_win else (2.69 if kind == "a" else 2.414)
            part(x - w / 2, x + w / 2, top)
            if is_win:
                part(x - w / 2, x + w / 2, 0, 0.797)
            with local(x):
                if is_win:
                    window(w, kind == "c")
                else:
                    opening(w, 0, top, False, out < 0)
                    if kind == "d":
                        if inside in (0, 5) and out >= 0:
                            with local(yaw=pi):
                                leaf(w, top)
                        else:
                            leaf(w, top)
        part(prev, width / 2)
        if out < 0:
            trim(0, 3.5, 0.021, width + 0.06, 0.2, 0.342)
            trim(-width / 2, 1.746, 0.087, 0.175, 3.492, 0.16)
            if g.origin[1] == 0:
                box("brick", 0, -0.398, 0, width + 0.053, 0.752, 0.306)


def deck(x, z, w, d, t="floor", ceiling=True):
    box(t, x, -0.1, z, w, 0.2, d, white, True, skip="u")
    if ceiling:
        plane("ivory", (x, 3.4, z), (w, 0, 0), (0, 0, d), (0.72, 0.728, 0.692))


def tower(up):
    a = 2.15
    b = a * math.tan(pi / 8)
    for j in range(-2, 3):
        x, z = 6 + a * sin(j * pi / 4), 6 + a * cos(j * pi / 4)
        dx, dz = b * cos(j * pi / 4), -b * sin(j * pi / 4)
        if abs(j) == 2:
            wall(x, 6 + b if j == 2 else 6, x, 6 if j == 2 else 6 + b, 3 + 5 * up)
        else:
            wall(x - dx, z - dz, x + dx, z + dz, 3 + 5 * up, -1, [(0, 1.152, "w")])
    deck(6, 6 + b / 2, a * 2, b)
    deck(6, 6 + (a + b) / 2, b * 2, a - b)
    for s in (-1, 1):
        p = [(6 + s * b, 0, 6 + b), (6 + s * b, 0, 6 + a), (6 + s * a, 0, 6 + b)]
        if s < 0:
            p.reverse()
        face("floor", p)
        face("ivory", [add(k, (0, 3.4, 0)) for k in p[::-1]])
        # support the triangular corner with overlapping boxes inside the outer wall
        for j in range(8):
            width = (a - b) * (8 - j) / 8
            collision(
                (6 + s * (b + width / 2), -0.1, 6 + b + (a - b) * (j + 0.5) / 8), (width, 0.2, (a - b) / 8)
            )


def structure():
    for up in range(2):
        q = up * 5
        with local(y=H * up, name=["Vestibule", "Gallery"][up]):
            if not up:
                deck(0, 0, 6, 12, ceiling=False)
                for x in (-2.39, 2.39):
                    plane("ivory", (x, 3.4, 0.2), (1.22, 0, 0), (0, 0, 7.2), cream)
                for z, d in ((-4.7, 2.6), (4.9, 2.2)):
                    plane("ivory", (0, 3.4, z), (6, 0, 0), (0, 0, d), cream)
            else:
                for x in (-2.39, 2.39):
                    deck(x, 0.25, 1.22, 7.3)
                deck(0, -4.7, 6, 2.6)
                deck(0, 4.95, 6, 2.1)
                plane("ivory", (0, 3.4, 0.25), (3.56, 0, 0), (0, 0, 7.3), cream)
            wall(
                -3,
                6,
                3,
                6,
                q,
                -1,
                [(-1.888, 0.87, "w"), (0, 1.46, "d"), (1.888, 0.87, "w")]
                if not up
                else [(-1.68, 1.18, "w"), (0, 1.43, "w"), (1.68, 1.18, "w")],
            )
            wall(
                3,
                -6,
                -3,
                -6,
                q,
                -1,
                [(0, 1.35, "d")] if not up else [(-1.895, 1.12, "w"), (1.895, 1.12, "w")],
            )
            for s in (-1, 1):
                a = 1 if s == -1 else 3
                # +Z local faces out of centre into the wings.
                wall(
                    s * 3,
                    3 + 3 * s,
                    s * 3,
                    3 - 3 * s,
                    q,
                    q + a,
                    [(0, 1.193, "d")] if up else [(-s * 0.58, 2.17, "a")],
                )
                wall(s * 3, -3 + 3 * s, s * 3, -3 - 3 * s, q, q + a + 1, [(s * 0.2, 1.22, "d")])
        with local(y=H * up, name=["Parlour", "BlueRoom"][up]):
            deck(-6, 4, 6, 8)
            wall(-9, 8, -3, 8, 1 + q, -1, [(-1.57, 1.526, "c"), (1.57, 1.526, "c")])
            wall(-3, 8, -3, 6, 1 + q)
            wall(-9, 0, -9, 8, 1 + q, -1, [(-2.518, 1.424, "w"), (2.518, 1.424, "w")])
            wall(-9, 0, -3, 0, 2 + q, 1 + q, [(1.518, 1.216, "d")])
        with local(y=H * up, name=["Library", "Bath"][up]):
            deck(-6, -3, 6, 6, "tile" if up else "floor")
            wall(-9, -6, -9, 0, 2 + q, -1, [(0, 1.442, "w")])
            wall(-3, -6, -9, -6, 2 + q, -1, [(0.9, 1.56, "c" if not up else "w")])
        with local(y=H * up, name=["Dining", "Nursery"][up]):
            deck(6, 3, 6, 6)
            tower(up)
            wall(3, 6, 3.85, 6, 3 + q)
            wall(8.15, 6, 9, 6, 3 + q)
            wall(9, 6, 9, 0, 3 + q, -1, [(-0.89, 1.54, "c")])
            wall(3, 0, 9, 0, 4 + q, 3 + q, [(-1.66, 1.254, "d")])
        with local(y=H * up, name=["Kitchen", "Study"][up]):
            deck(6, -3, 6, 6, "floor" if up else "tile")
            wall(9, 0, 9, -6, 4 + q, -1, [(0.41, 1.51, "w")])
            wall(9, -6, 3, -6, 4 + q, -1, [(-1.48, 1.235, "w"), (1.48, 1.235, "w")])


def newel(x, y, z):
    join(x, y + 0.527, z, 0.147, 1.054, 0.147)
    for a, w, h in ((0.145, 0.204, 0.29), (0.306, 0.185, 0.041), (0.931, 0.182, 0.036), (1.03, 0.211, 0.071)):
        join(x, y + a, z, w, h, w, (0.93, 0.84, 0.69))
    turned(
        "steel",
        x,
        y + 1.058,
        z,
        [(0, 0.059), (0.046, 0.04), (0.104, 0.078), (0.167, 0.044), (0.18, 0.002)],
        brass,
    )


def rails(a, b):
    dist = length(sub(a, b))
    n = ceil(dist / 0.164)
    for j in range(n + 1):
        x, y, z = add(a, mul(sub(b, a), j / n))
        if j == 0 or j == n:
            newel(x, y, z)
        else:
            turned(
                "oak",
                x,
                y,
                z,
                [
                    (0, 0.033),
                    (0.217, 0.032),
                    (0.302, 0.016),
                    (0.48, 0.041),
                    (0.56, 0.02),
                    (0.772, 0.019),
                    (0.872, 0.035),
                    (0.967, 0.034),
                ],
                (0.954, 0.883, 0.812),
                6,
            )
    for h, w in ((0.064, 0.106), (0.975, 0.115), (1.024, 0.087)):
        beam("oak", add(a, (0, h, 0)), add(b, (0, h, 0)), w, 0.062, (0.941, 0.812, 0.72))
    if a[1] == b[1]:
        collision(mul(add(add(a, b), Y), 0.5), (abs(a[0] - b[0]) + 0.109, 1, abs(a[2] - b[2]) + 0.109))


def stair():
    with local(name="Stair"):
        run = 5.86
        n = 22
        rise = H / n
        step = run / n
        for i in range(n):
            z = 2.46 - step * (i + 0.5)
            y = (i + 1) * rise
            join(0, y - rise / 2, z, 2.69, rise, step)
            join(0, y - 0.021, z + 0.023, 2.744, 0.042, step + 0.065, (1.04, 0.942, 0.787))
            box("rug", 0, y - 0.079, z + 0.5 * step + 0.008, 1.618, rise + 0.003, 0.024)
            plane(
                "rug",
                (0, y + 0.008, z + 0.025),
                (1.618, 0, 0),
                (0, 0, -step - 0.072),
                uv=((0, (i + 1) / 8), (1, (i + 1) / 8), (1, i / 8), (0, i / 8)),
            )
            rod(
                "steel",
                (-0.88, y - rise + 0.046, z + step / 2 + 0.057),
                (0.88, y - rise + 0.046, z + step / 2 + 0.057),
                0.018,
                brass,
            )
        pitch = atan2(H, run)
        collision((0, H / 2 - 0.028, -0.47), (2.72, 0.2, math.hypot(H, run)), pitch)
        beam("panel", (0, -0.142, 2.46), (0, H - 0.142, -3.4), 2.726, 0.216)
        for s in (-1, 1):
            x = s * 1.324
            beam("oak", (x, 0.063, 2.46), (x, H + 0.063, -3.4), 0.141, 0.205)
            rails((x, 0.082, 2.46), (x, H, -3.4))
            collision((x, H / 2 + 0.514, -0.47), (0.113, 1.14, math.hypot(H, run)), pitch)
            x = s * 1.792
            rails((x, H, 3.895), (x, H, -3.394))
            rails((x, H, -3.398), (s * 1.435, H, -3.398))
            join(x, H - 0.12, 0.25, 0.12, 0.31, 7.374)
            join(x, H - 0.248, 0.25, 0.164, 0.046, 7.374)
            for z in (3.894, -3.4):
                join(x, 1.778, z, 0.202, 3.557, 0.202)
                for a in (0.126, 3.231, 3.381):
                    join(x, a, z, 0.309, 0.164, 0.309)
        rails((-1.705, H, 3.899), (1.706, H, 3.899))
        for z in (-3.408, 3.89):
            join(0, H - 0.137, z, 3.68, 0.278, 0.131)
        rug(0, 0, 4.168, 2.248, 3.076)
        rug(0, H, -4.669, 3.844, 1.791)
        rug(0, 0, -4.669, 3.844, 1.791)


def front_steps(x, z, sign, depth, width):
    with local(x, 0, z, pi if sign == -1 else 0):
        for j in range(4):
            y = -j * 0.15
            box("brick", 0, (y - 0.671) / 2, 0.16 + j * 0.32, width, y + 0.671, 0.32)
            box("ivory", 0, y - 0.027, 0.179 + j * 0.32, width + 0.06, 0.054, 0.38, (0.67, 0.665, 0.625))
        collision((0, -0.314, 0.64), (width, 0.155, 1.416), atan2(0.6, 1.28))


def porch():
    with local(name="Porch"):
        box("paint", 0.375, -0.137, 7.3, 6.75, 0.274, 2.6, wood, True)
        box("brick", 0.375, -0.417, 7.3, 6.675, 0.431, 2.52)
        front_steps(0, 8.6, 1, 0, 2.995)
        box("paint", 0, -0.189, -6.536, 3, 0.378, 1.073, wood, True)
        front_steps(0, -7.07, -1, 0, 2.62)
        for x in (-2.767, -1.494, 1.494, 3.532):
            trim(x, 0.43, 8.36, 0.277, 0.861, 0.277)
            turned(
                "paint",
                x,
                0.782,
                8.36,
                [
                    (0, 0.198),
                    (0.207, 0.18),
                    (0.256, 0.127),
                    (0.37, 0.108),
                    (0.439, 0.139),
                    (0.62, 0.104),
                    (1.664, 0.094),
                    (1.731, 0.161),
                    (1.91, 0.121),
                    (2.112, 0.187),
                    (2.278, 0.184),
                ],
                cream,
            )
            for s in (-1, 1):
                beam("paint", (x, 2.425, 8.36), (x + s * 0.602, 3.022, 8.36), 0.088, 0.083, cream)
        rails((-2.647, 0, 8.361), (-1.61, 0, 8.361))
        rails((1.621, 0, 8.361), (3.425, 0, 8.361))
        rails((3.538, 0, 8.187), (3.538, 0, 6.293))
        trim(0.316, 3.076, 8.345, 6.922, 0.255, 0.263)
        for j in range(35):
            trim(-2.921 + j * 0.191, 2.907, 8.369, 0.116, 0.167, 0.108)
        beam("roof", (0.359, 3.512, 5.99), (0.359, 3.229, 8.823), 6.922, 0.148)
        trim(0.342, 3.22, 8.794, 6.989, 0.167, 0.118)
        trim(0.322, 3.002, 7.2, 6.615, 0.075, 2.435, (0.536, 0.56, 0.545))
        picture("sign", 0, 2.766, 6.229, 1.176, 0.294)
        for x in (-0.981, 0.981):
            lantern(x, 1.93, 6.397)
        with local(z=-6, yaw=pi):
            lantern(1, 1.95, 0.391)


def lantern(x, y, z):
    with local(x, y, z, casts=False):
        box("glow", 0, 0, 0, 0.17, 0.297, 0.17, (1, 0.708, 0.337))
        for s in (-1, 1):
            box("steel", 0, s * 0.162, 0, 0.237, 0.042, 0.237, iron)
            for j in (-1, 1):
                box("steel", s * 0.087, 0, j * 0.087, 0.018, 0.303, 0.018, iron)
        turned("steel", 0, 0.186, 0, [(0, 0.19), (0.142, 0.03), (0.21, 0.016)], iron, 4)
        beam("steel", (0, -0.179, 0), (0, -0.296, -0.265), 0.04, 0.041, iron)
        lamp((0, 0.02, 0.038), 5.8, 5.1, (1, 0.415, 0.104), 0.145, 0.94)


def gable(x, y, z, w, height, depth):
    with local(x, y, z):
        for side in (-1, 1):
            with local(z=-depth if side == -1 else 0, yaw=pi if side == -1 else 0):
                face("paint", [(-w / 2, 0, 0), (w / 2, 0, 0), (0, height, 0)], siding)
                trim(0, 0.04, 0, w + 0.39, 0.151, 0.234)
                for i in range(1, 20):
                    h = i * height / 20
                    trim(0, h, 0.012, w * (1 - i / 20), 0.032, 0.044, siding)
                for s in (-1, 1):
                    beam(
                        "paint",
                        (s * (w / 2 + 0.22), -0.149, 0.23),
                        (0, height + 0.126, 0.23),
                        0.178,
                        0.15,
                        cream,
                    )
                    beam(
                        "paint", (s * w * 0.28, 0.122, 0.072), (0, height * 0.713, 0.072), 0.09, 0.081, cream
                    )
                rod("oak", (0, height * 0.42, 0.055), (0, height * 0.42, 0.149), 0.658, wood, sides=24)
                rod(
                    "glass",
                    (0, height * 0.42, 0.151),
                    (0, height * 0.42, 0.166),
                    0.554,
                    (0.125, 0.235, 0.314),
                    sides=24,
                )
                for k in range(4):
                    a = k * pi / 4
                    beam(
                        "paint",
                        (-0.559 * cos(a), height * 0.42 - 0.559 * sin(a), 0.177),
                        (0.559 * cos(a), height * 0.42 + 0.559 * sin(a), 0.177),
                        0.036,
                        0.042,
                        cream,
                    )
                trim(0, height * 0.84, 0.107, 0.108, height * 0.65, 0.111)
                turned(
                    "steel",
                    0,
                    height + 0.058,
                    0.106,
                    [(0, 0.103), (0.156, 0.084), (0.26, 0.133), (0.361, 0.048), (0.874, 0.011)],
                    iron,
                )
        for s in (-1, 1):
            beam(
                "roof",
                (s * (w / 2 + 0.321), -0.196, -depth / 2),
                (0, height + 0.123, -depth / 2),
                depth + 0.55,
                0.19,
            )
            trim(s * (w / 2 + 0.26), -0.168, -depth / 2, 0.178, 0.195, depth + 0.59)


def roof():
    with local(y=7.2, name="Slate"):
        gable(-6, 0, 8, 6, 3.599, 14)
        # Main ridge runs across the house. The tower pierces the east eave.
        for s in (-1, 1):
            beam("roof", (2.147, -0.118, s * 6.349), (2.147, 3.226, 0), 14.43, 0.22)
            trim(2.152, -0.136, s * 6.306, 14.43, 0.214, 0.171)
        face("paint", [(9, 0, 6), (9, 3.173, 0), (9, 0, -6)], siding)
        for s in (-1, 1):
            beam("paint", (9.348, -0.159, s * 6.352), (9.348, 3.256, 0), 0.211, 0.181, cream)
        for x, z in ((-8.34, 4), (-4.455, -2.504), (7.838, -3.111)):
            box("brick", x, 2.243, z, 0.997, 4.12, 1.224)
            for h in (3.948, 4.29):
                box("brick", x, h, z, 1.181, 0.148, 1.402)
            for j in (-0.31, 0.31):
                rod("brick", (x, 4.3, z + j), (x, 4.966, z + j), 0.216, white, 0.19)
        with local(6, 0, 6, pi / 8):
            turned(
                "paint",
                0,
                -0.161,
                0,
                [(0, 2.371), (0.21, 2.428), (0.263, 2.546), (0.426, 2.546), (0.552, 2.42)],
                cream,
                8,
            )
            for j in range(8):
                a, b = j * pi / 4, (j + 1) * pi / 4

                def p(k, y, r):
                    return (r * cos(k), y, r * sin(k))

                pts = (p(b, 0.347, 2.687), p(a, 0.347, 2.687), p(a, 1.208, 1.981), p(b, 1.208, 1.981))
                face("roof", pts)
                face("roof", [pts[2], pts[3], (0, 5.43, 0)][::-1], uv=[(1, 0), (0, 2), (2, 2)])
                for v, w in ((pts[1], pts[2]), (pts[2], (0, 5.43, 0))):
                    beam("steel", v, w, 0.04, 0.042, iron)
            turned(
                "steel",
                0,
                5.29,
                0,
                [(0, 0.21), (0.24, 0.136), (0.38, 0.186), (0.563, 0.098), (1.327, 0.008)],
                iron,
                12,
            )


def chandelier(x, y, z, r):
    with local(x, y, z, casts=False):
        rod("steel", (0, 0.09, 0), (0, r, 0), 0.024, iron)
        turned(
            "steel",
            0,
            -0.381,
            0,
            [
                (0, 0.009),
                (0.132, 0.076),
                (0.209, 0.123),
                (0.268, 0.273),
                (0.338, 0.24),
                (0.399, 0.114),
                (0.611, 0.083),
                (0.701, 0.143),
                (0.776, 0.038),
            ],
            brass,
        )
        for j in range(8):
            with local(yaw=j * pi / 4):
                for a, b in (
                    ((0, -0.039, 0.092), (0, -0.178, 0.486)),
                    ((0, -0.178, 0.486), (0, -0.079, 0.647)),
                    ((0, -0.079, 0.647), (0, 0.101, 0.647)),
                ):
                    rod("steel", a, b, 0.023, brass, sides=6, caps=False)
                turned(
                    "steel",
                    0,
                    0.064,
                    0.647,
                    [(0, 0.028), (0.046, 0.096), (0.076, 0.082), (0.1, 0.047)],
                    brass,
                )
                rod("ivory", (0, 0.164, 0.647), (0, 0.332, 0.647), 0.033)
                turned(
                    "glow",
                    0,
                    0.327,
                    0.647,
                    [(0, 0.011), (0.039, 0.039), (0.132, 0.002)],
                    (1, 0.803, 0.415),
                    6,
                )
                halos.append((world((0, 0.376, 0.647)), 0.31, (1, 0.544, 0.176)))
                for i in range(5):
                    a = i * pi / 20
                    rod(
                        "steel",
                        (0.647 * sin(a), 0.018 - 0.169 * sin(i * pi / 5), 0.647 * cos(a)),
                        (
                            0.647 * sin(a + pi / 20),
                            0.018 - 0.169 * sin((i + 1) * pi / 5),
                            0.647 * cos(a + pi / 20),
                        ),
                        0.011,
                        brass,
                        sides=5,
                        caps=False,
                    )
        lamp((0, 0.278, 0), 23, 7.67, (1, 0.479, 0.181), 0.447, 0.89)
