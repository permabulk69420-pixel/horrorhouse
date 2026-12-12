"""Architecture and joinery for Morrow House."""

import math
from math import atan2, ceil, cos, pi, sin

import geo as g
from craft import pull, sconce
from geo import (
    Y,
    add,
    beam,
    box,
    brass,
    collision,
    face,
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
    # Light is traced through the glazing from outside, including the shadow of each muntin.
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
                pull(x, 1.101, 0.059, 1.08)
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


def tower(up, room=None):
    if room is None:
        room = 3 + 5 * up
    a = 3.15
    b = a * math.tan(pi / 8)
    for j in range(-2, 3):
        x, z = 9 + a * sin(j * pi / 4), 9 + a * cos(j * pi / 4)
        dx, dz = b * cos(j * pi / 4), -b * sin(j * pi / 4)
        if abs(j) == 2:
            wall(x, 9 + b if j == 2 else 9, x, 9 if j == 2 else 9 + b, room)
        else:
            wall(x - dx, z - dz, x + dx, z + dz, room, -1, [(0, 1.72, "w")])
    deck(9, 9 + b / 2, a * 2, b)
    deck(9, 9 + (a + b) / 2, b * 2, a - b)
    for s in (-1, 1):
        p = [(9 + s * b, 0, 9 + b), (9 + s * b, 0, 9 + a), (9 + s * a, 0, 9 + b)]
        if s < 0:
            p.reverse()
        face("floor", p)
        face("ivory", [add(k, (0, 3.4, 0)) for k in p[::-1]])
        # support the triangular corner with overlapping boxes inside the outer wall
        for j in range(8):
            width = (a - b) * (8 - j) / 8
            collision(
                (9 + s * (b + width / 2), -0.1, 9 + b + (a - b) * (j + 0.5) / 8), (width, 0.2, (a - b) / 8)
            )


def structure():
    # 9 m bays. The 3.6 m garden passage connects all three behind the north wall.
    for up in range(2):
        q = up * 5
        with local(y=H * up, name=["Vestibule", "Gallery"][up]):
            ledges = [(-3.3, 0.3, 2.4, 10.2), (3.3, 0.3, 2.4, 10.2), (0, -6.9, 9, 4.2), (0, 7.2, 9, 3.6)]
            if not up:
                deck(0, 0, 9, 18, ceiling=False)
                for x, z, w, d in ledges:
                    plane("ivory", (x, 3.4, z), (w, 0, 0), (0, 0, d), cream)
            else:
                for rect in ledges:
                    deck(*rect)
                plane("ivory", (0, 3.4, 0.3), (4.2, 0, 0), (0, 0, 10.2), cream)
            front = [(-2.74, 1.48, "w"), (0, 1.76, "d"), (2.74, 1.48, "w")]
            if up:
                front = [(-2.36, 1.59, "w"), (0, 1.84, "w"), (2.36, 1.59, "w")]
            wall(-4.5, 9, 4.5, 9, q, -1, front)
            wall(4.5, -9, -4.5, -9, q, q, [(-2.95, 1.68, "a"), (2.95, 1.68, "a")] if up else [(0, 2.45, "a")])
            for side in (-1, 1):
                x = side * 4.5
                a = 1 if side < 0 else 3
                wall(
                    x,
                    4.5 + x,
                    x,
                    4.5 - x,
                    q,
                    q + a,
                    [(-side * 0.65, 1.43, "d")] if up else [(-side * 0.95, 2.84, "a")],
                )
                wall(
                    x,
                    -4.5 + x,
                    x,
                    -4.5 - x,
                    q,
                    q + a + 1,
                    [] if up and side < 0 else [(side * 0.68, 1.45, "d")],
                )
        with local(y=H * up, name=["Parlour", "BlueRoom"][up]):
            deck(-9, 6, 9, 12)
            wall(-13.5, 12, -4.5, 12, 1 + q, 1 + q, [(0, 3.72, "a")])
            wall(-4.5, 12, -4.5, 9, 1 + q)
            wall(-13.5, 0, -13.5, 12, 1 + q, -1, [(-3.55, 1.97, "c"), (3.55, 1.97, "c")])
            wall(-13.5, 0, -4.5, 0, 2 + q, 1 + q, [(2.27, 1.45, "d")])
        with local(y=H * up, name=["Library", "Bath"][up]):
            deck(-9, -4.5, 9, 9, "tile" if up else "floor")
            wall(-13.5, -9, -13.5, 0, 2 + q, -1, [(-1.571, 1.72, "w"), (1.2, 1.89, "w")])
            wall(-4.5, -9, -13.5, -9, 2 + q, q, [] if up else [(1.7, 1.45, "d")])
        with local(y=H * up, name=["Dining", "Nursery"][up]):
            deck(9, 4.5, 9, 9)
            tower(up)
            wall(4.5, 9, 5.85, 9, 3 + q)
            wall(12.15, 9, 13.5, 9, 3 + q)
            wall(13.5, 9, 13.5, 0, 3 + q, -1, [(-2, 1.82, "c"), (1.84, 1.82, "c")])
            wall(4.5, 0, 13.5, 0, 4 + q, 3 + q, [] if up else [(-2.48, 1.45, "d")])
        with local(y=H * up, name=["Kitchen", "GoldRoom"][up]):
            deck(9, -4.5, 9, 9, "floor" if up else "tile")
            wall(13.5, 0, 13.5, -4.5, 4 + q, -1, [(0.12, 1.86, "w")])
            wall(13.5, -4.5, 13.5, -9, 4 + q, 4 + q, [] if up else [(0.54, 1.47, "a")])
            wall(13.5, -9, 4.5, -9, 4 + q, q, [] if up else [(-1.7, 1.45, "d")])
        with local(y=H * up, name=["GardenWalk", "LongGallery"][up]):
            deck(0, -10.8, 27, 3.6, "floor" if up else "tile")
            # The garden gallery turns into the north wing and continues east to the service court.
            wall(-4.5, -12.6, -13.5, -12.6, q, 1 + q, [(-3, 2.03, "a")])
            windows = [(4.5 - i * 3, 1.71, "w") for i in range(-1, 5) if i]
            windows.append((4.5, 1.81, "w" if up else "d"))
            wall(13.5, -12.6, -4.5, -12.6, q, -1, windows)
            wall(-13.5, -12.6, -13.5, -9, q, -1, [(0, 1.56, "w")])
            wall(13.5, -9, 13.5, -12.6, q, q, [(0.16, 2.29, "a")])


def newel(x, y, z):
    join(x, y + 0.527, z, 0.147, 1.054, 0.147)
    for a, w, h in ((0.145, 0.204, 0.29), (0.306, 0.185, 0.041), (0.931, 0.182, 0.036), (1.03, 0.211, 0.071)):
        join(x, y + a, z, w, h, w, (0.93, 0.84, 0.69))
    turned(
        "steel",
        x,
        y + 1.058,
        z,
        [
            (0, 0.063),
            (0.016, 0.061),
            (0.027, 0.035),
            (0.039, 0.029),
            (0.05, 0.045),
            (0.065, 0.065),
            (0.086, 0.076),
            (0.11, 0.079),
            (0.139, 0.071),
            (0.163, 0.054),
            (0.179, 0.031),
            (0.184, 0.002),
        ],
        brass,
        20,
    )


def rails(a, b, posts=True):
    dist = length(sub(a, b))
    n = ceil(dist / 0.164)
    for j in range(n + 1):
        x, y, z = add(a, mul(sub(b, a), j / n))
        if j == 0 or j == n:
            if posts:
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
                14,
            )
    for h, w in ((0.064, 0.106), (0.975, 0.115), (1.024, 0.087)):
        beam("oak", add(a, (0, h, 0)), add(b, (0, h, 0)), w, 0.062, (0.941, 0.812, 0.72))
    if a[1] == b[1]:
        collision(mul(add(add(a, b), Y), 0.5), (abs(a[0] - b[0]) + 0.109, 1, abs(a[2] - b[2]) + 0.109))


def step_profile(y, rear, front, thickness, lip, bevel, pile=0):
    """Top, rounded nose and return of one tread in the YZ plane."""
    points = [(y + pile, rear + pile)]
    radius = bevel + pile
    for cy, angles in ((y - bevel, (0, pi/4, pi/2)), (y - thickness + bevel, (pi/2, 3*pi/4, pi))):
        for angle in angles:
            points.append((cy + radius * cos(angle), front + lip - bevel + radius * sin(angle)))
    points.append((y - thickness - pile, front + pile))
    return points


def strip(mat, left, right, path, tint, repeat=None):
    # Each pair of adjoining faces uses exactly the same edge. Keep the
    # runner's weave continuous as it folds around each nose and down the rise.
    for j, ((y, z), (ny, nz)) in enumerate(zip(path, path[1:])):
        uv = None
        if repeat:
            a, b = repeat[j:j+2]
            uv = ((1, a), (0, a), (0, b), (1, b))
        face(mat, [(right, y, z), (left, y, z), (left, ny, nz), (right, ny, nz)], tint, uv)


def step_cap(mat, half, path, tint, inset=0):
    # Only the edge strips of a carpeted tread are exposed. There is no
    # second face hiding just underneath the centre of the runner.
    if inset:
        for left, right in ((-half, -inset), (inset, half)):
            strip(mat, left, right, path, tint)
    else:
        strip(mat, -half, half, path, tint)
    rear = path[0][1]
    bottom = path[-1][0]
    end = path + [(bottom, rear)]
    strip(mat, -half, half, [end[-2], end[-1], end[0]], tint)
    for side in (-half, half):
        edge = [(side, y, z) for y, z in end]
        if side < 0:
            edge.reverse()
        # Fan from the middle keeps the collinear underside edges intact.
        centre = (side, (path[0][0] + bottom) / 2, (rear + path[-1][1]) / 2)
        for a, b in zip(edge, edge[1:] + edge[:1]):
            face(mat, [centre, a, b], tint)


def carpet_step(i, rise, step, count):
    y, front, rear = (i + 1) * rise, 3.3 - i * step, 3.3 - (i + 1) * step
    core = step_profile(y, rear, front, 0.042, 0.055, 0.010)
    step_cap("oak", 1.60, core, (1.04, 0.942, 0.787), 1.02)
    # One continuous envelope meets the following step with no protruding
    # horizontal planes. The stringers enclose the outer sides.
    core.append((i * rise, front))
    for left, right in ((-1.60, -1.02), (1.02, 1.60)):
        strip("oak", left, right, core[-2:], wood)
    box("oak", 0, y - (rise + .042)/2, (rear + front)/2, 3.14, rise - .042, step, wood, skip="ft")
    pile = .009
    rug_path = step_profile(y, rear, front, .042, .055, .010, pile)
    rug_path.append((i * rise + (pile if i else 0), front + pile))
    if i == count - 1:
        strip("rug", -1.02, 1.02, [core[0], rug_path[0]], white)
    distance = [0.]
    for a, b in zip(rug_path, rug_path[1:]):
        distance.append(distance[-1] + math.dist(a, b))
    strip("rug", -1.02, 1.02, rug_path, white, [(i+1-d/distance[-1])/8 for d in distance])
    for edge in (-1.02, 1.02):
        for j in range(len(core)-1):
            side = [(edge, *core[j]), (edge, *core[j+1]), (edge, *rug_path[j+1]), (edge, *rug_path[j])]
            face("rug", side if edge < 0 else side[::-1], (0.48, 0.39, 0.32), density=0)
    bar = i * rise + .046
    rod("steel", (-1.09, bar, front + .026), (1.09, bar, front + .026), .018, brass)
    for x in (-1.064, 1.064):
        rod("steel", (x, bar, front), (x, bar, front + .022), .024, brass, caps="end")


def stair():
    with local(name="Stair"):
        run = 8.1
        n = 24
        rise = H / n
        step = run / n
        for i in range(n):
            carpet_step(i, rise, step, n)
        pitch = atan2(H, run)
        collision((0, H / 2 - 0.028, -0.75), (3.18, 0.2, math.hypot(H, run)), pitch)
        beam("panel", (0, -0.142, 3.3), (0, H - 0.142, -4.8), 3.18, 0.216)
        for s in (-1, 1):
            x = s * 1.55
            beam("oak", (x, 0.063, 3.3), (x, H + 0.063, -4.8), 0.141, 0.205)
            rails((x, 0.082, 3.3), (x, H, -4.8))
            collision((x, H / 2 + 0.514, -0.75), (0.113, 1.14, math.hypot(H, run)), pitch)
            x = s * 2.1
            rails((x, H, 5.4), (x, H, -4.8))
            rails((x, H, -4.8), (s * 1.55, H, -4.8), posts=False)
            join(x, H - 0.12, 0.30, 0.12, 0.31, 10.28)
            join(x, H - 0.248, 0.30, 0.164, 0.046, 10.28)
            for z in (5.4, -4.8):
                box("oak", x, 1.778, z, 0.27, 3.557, 0.27, wood, True)
                for a in (0.126, 3.231, 3.381):
                    join(x, a, z, 0.309, 0.164, 0.309)
        rails((-2.1, H, 5.4), (2.1, H, 5.4), posts=False)
        for z in (-4.8, 5.4):
            join(0, H - 0.155, z, 4.3, 0.278, 0.131)
        rug(0, 0, 6.12, 3.2, 4.99)
        rug(0, H, -6.91, 5.32, 2.86)
        rug(0, 0, -6.91, 5.32, 2.86)


def front_steps(x, z, sign, width):
    with local(x, 0, z, pi if sign == -1 else 0):
        for j in range(4):
            y = -j * 0.15
            # Brick stops at the underside of the slab. The top slab begins
            # flush with the porch, without laying stone over the porch floor.
            bottom = y - .054
            box("brick", 0, (bottom - .671)/2, .16 + j*.32, width, bottom + .671, .32, skip="btu")
            path = step_profile(y, j*.32, (j+1)*.32, .054, .049, .011)
            step_cap("ivory", width/2 + .03, path, (.67, .665, .625))
        collision((0, -0.314, 0.64), (width, 0.155, 1.416), atan2(0.6, 1.28))


def porch():
    with local(name="Porch"):
        box("paint", 0.5, -0.137, 10.75, 10, 0.274, 3.5, wood, True)
        box("brick", 0.5, -0.417, 10.75, 9.95, 0.431, 3.46)
        front_steps(0, 12.5, 1, 3.89)
        box("paint", 0, -0.189, -13.66, 4.72, 0.378, 2.12, wood, True)
        front_steps(0, -14.72, -1, 3.4)
        for x in (-4.22, -2, 2, 5.24):
            collision((x, 1.5, 12.24), (0.275, 3.0, 0.275))
            trim(x, 0.43, 12.24, 0.277, 0.861, 0.277)
            turned(
                "paint",
                x,
                0.782,
                12.24,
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
                beam("paint", (x, 2.425, 12.24), (x + s * 0.602, 3.022, 12.24), 0.088, 0.083, cream)
        rails((-4.1, 0, 12.24), (-2.12, 0, 12.24))
        rails((2.12, 0, 12.24), (5.12, 0, 12.24))
        rails((5.24, 0, 12.12), (5.24, 0, 9.28))
        trim(0.5, 3.076, 12.24, 10.24, 0.255, 0.263)
        for j in range(52):
            trim(-4.4 + j * 0.191, 2.907, 12.246, 0.116, 0.167, 0.108)
        beam("roof", (0.5, 3.512, 8.99), (0.5, 3.229, 12.75), 10.23, 0.148)
        trim(0.5, 3.22, 12.744, 10.34, 0.167, 0.118)
        trim(0.5, 3.002, 10.61, 9.98, 0.075, 3.24, (0.536, 0.56, 0.545))
        picture("sign", 0, 2.766, 9.229, 1.48, 0.37)
        for x in (-1.186, 1.186):
            lantern(x, 1.93, 9.397, x > 0)
        with local(z=-12.6, yaw=pi):
            lantern(1.23, 1.95, 0.391)


def lantern(x, y, z, lit=True):
    with local(x, y, z, casts=False):
        sconce(lit)
        if lit:
            lamp((0, 0.02, 0.038), 2.95, 5.95, (1, 0.437, 0.155), 0.18, 0.85, 0.45)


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
        gable(-9, 0, 15.2, 9, 5.1, 38.2)
        gable(17.9, 0, -4.5, 8.8, 3.76, 8.1)
        # Main ridge runs across the house. The tower pierces the east eave.
        for s in (-1, 1):
            beam("roof", (3.21, -0.118, -1.8 + s * 11.19), (3.21, 4.32, -1.8), 21.36, 0.22)
            trim(3.21, -0.136, -1.8 + s * 11.15, 21.36, 0.214, 0.171)
        face("paint", [(13.5, 0, -12.6), (13.5, 4.37, -1.8), (13.5, 0, 9)], siding)
        for s in (-1, 1):
            beam("paint", (13.88, -0.159, -1.8 + s * 11.19), (13.88, 4.36, -1.8), 0.211, 0.181, cream)
        for x, z in ((-12.72, 6), (-6.48, -3.88), (11.7, -3.63)):
            box("brick", x, 2.76, z, 1.16, 5.24, 1.224)
            for h in (5.06, 5.39):
                box("brick", x, h, z, 1.181, 0.148, 1.402)
            for j in (-0.31, 0.31):
                rod("brick", (x, 5.42, z + j), (x, 6.11, z + j), 0.216, white, 0.19)
        with local(9, 0, 9, pi / 8):
            turned(
                "paint",
                0,
                -0.161,
                0,
                [(0, 3.451), (0.21, 3.541), (0.263, 3.676), (0.426, 3.676), (0.552, 3.612)],
                cream,
                8,
            )
            for j in range(8):
                a, b = j * pi / 4, (j + 1) * pi / 4

                def p(k, y, r):
                    return (r * cos(k), y, r * sin(k))

                pts = (p(b, 0.347, 3.879), p(a, 0.347, 3.879), p(a, 1.401, 2.981), p(b, 1.401, 2.981))
                face("roof", pts)
                face("roof", [pts[2], pts[3], (0, 6.238, 0)][::-1], uv=[(1, 0), (0, 2), (2, 2)])
                for v, w in ((pts[1], pts[2]), (pts[2], (0, 6.238, 0))):
                    beam("steel", v, w, 0.04, 0.042, iron)
            turned(
                "steel",
                0,
                6.113,
                0,
                [(0, 0.21), (0.24, 0.136), (0.38, 0.186), (0.563, 0.098), (1.327, 0.008)],
                iron,
                12,
            )
