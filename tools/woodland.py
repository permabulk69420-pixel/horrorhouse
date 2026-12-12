"""Winter oaks. Each bough has a tapered, twisted cross section and continuous bark UVs."""

from math import cos, pi, sin
from random import Random

import geo as g
from craft import path
from geo import Y, add, collision, cross, face, length, local, materials, mul, sub, unit

materials["twig"] = (1, (1, 1, 1), 0)
bark = (1.08, 0.981, 0.83)


def solid_wood(p):
    x, y, z = p
    return y < 14.8 and (
        (abs(x) < 14.31 and -13.5 < z < 13.16)
        or (-14.25 < x < -3.92 and -23.66 < z < 19.06)
        or (13 < x < 23 and -13.3 < z < -3.81)
    )


def sweep(knots, sectors, steps, root=False):
    line = path(knots, steps)
    u = None
    prev, pn = [], []
    vcoord = 0
    count = len(line) - 1
    # For distant oaks the renderer can reuse the same baked vertices with a lighter index buffer.
    if g.zone.startswith("Oak"):
        g.sweeps[g.zone][len(g.zones[g.zone]["bark"])] = (
            sectors,
            count,
            steps,
            knots[-1][3] > 0.015 and not root,
        )
    # Transport the normal frame along the centre line. No discontinuous axis changes at forks.
    circles = [(cos(k * 2 * pi / sectors), sin(k * 2 * pi / sectors)) for k in range(sectors)]
    wraps = max(0.14, round(knots[0][3] * pi * 2 / 0.95, 1))
    for i, knot in enumerate(line):
        p = knot[:3]
        d = sub(line[min(i + 1, count)], line[max(i - 1, 0)])
        t = unit(d)
        if u is None:
            u = unit(cross(t, (0, 0, 1) if abs(t[2]) < 0.9 else (1, 0, 0)))
        v = unit(cross(t, u))
        u = cross(v, t)
        f = i / count
        radius = max(0.001, knot[3])
        taper = (line[max(i - 1, 0)][3] - line[min(i + 1, count)][3]) / max(0.001, length(d))
        ring = []
        norm = []
        for j, (a, b) in enumerate(circles):
            k = j * 2 * pi / sectors
            warp = 1
            if sectors >= 8:
                warp += 0.073 * sin(k * 3 + f * 5) + 0.049 * cos(k * 5 - f * 3)
                if sectors >= 16:
                    warp += (0.064 + 0.104 * (1 - f) ** 6) * sin(8 * k + f * 4)
            radial = add(mul(u, a), mul(v, b))
            ring.append(add(p, mul(radial, radius * warp)))
            norm.append(unit(add(radial, mul(t, taper))))
        if sectors >= 8:
            # Follow the flutes and lobes around the bark instead of shading a perfect cylinder.
            for j in range(sectors):
                around = sub(ring[(j + 1) % sectors], ring[j - 1])
                normal = unit(cross(around, t))
                norm[j] = unit(add(normal, mul(t, taper)))
        if i:
            h = vcoord - length(sub(p, line[i - 1])) / 1.65
            for j in range(sectors):
                a = j * wraps / sectors
                b = (j + 1) * wraps / sectors
                face(
                    "bark",
                    (prev[j - 1], prev[j], ring[j], ring[j - 1]),
                    bark,
                    ((a, vcoord), (b, vcoord), (b, h), (a, h)),
                    (pn[j - 1], pn[j], norm[j], norm[j - 1]),
                    0,
                )
            vcoord = h
        prev, pn = ring, norm
    if radius > 0.015 and not root:
        for j in range(sectors):
            face("bark", (p, ring[j - 1], ring[j]), bark)


def oak(x, z, height, near=True):
    rng = Random(round(x * 1307 + z * 547))
    U = rng.uniform
    phase = U(-pi, pi)
    size = height / 14
    trunk_r = size * U(0.414, 0.639) if near else size * 0.358

    # The crown drifts away from the building. Low branches also clear the drive.
    def safe(p):
        return not solid_wood(p) and not (abs(p[0]) < 2.7 and p[1] < 4.1 and p[2] > 12.0)

    def sprig(p, t, r):
        ray = unit(t)
        axis = unit(cross(ray, (0, 0, 1) if abs(ray[2]) < 0.85 else Y))
        axis2 = cross(ray, axis)
        a = U(0, 2 * pi)
        u = mul(add(mul(axis, cos(a)), mul(axis2, sin(a))), r * 0.52)
        base = sub(p, mul(ray, 0.057))
        end = add(base, mul(ray, r))
        if not safe(end):
            return
        # Four different transparent sprays in a single atlas.
        i = rng.choice((0, 1, 2, 3))
        s, v = (i % 2) * 0.5, (i // 2) * 0.5
        pts = (sub(base, u), add(base, u), add(end, u), sub(end, u))
        with local(casts=False):
            face(
                "twig",
                pts,
                (1, 1, 1),
                [(s, v + 0.499), (s + 0.5, v + 0.499), (s + 0.5, v), (s, v)],
                (Y, Y, Y, Y),
                0,
            )

    def bough(p, vec, r, span, level):
        if not safe(p):
            return
        lengthwise = 7 if level == 3 else (5 if level == 2 else 3)
        points = [(*p, r * 1.21)]
        angle = U(0, pi * 2)
        heading = unit(vec)
        up = U(0.14, 0.53) if level == 3 else U(-0.32, 0.51)
        sway = U(0.08, 0.276)
        q = p
        for j in range(1, lengthwise + 1):
            f = j / lengthwise
            rot = sin(f * 7 + angle) * sway
            v = unit(
                (
                    heading[0] + heading[2] * rot + U(-0.153, 0.153),
                    heading[1] + up * (2 * f - 0.85) + cos(f * 6 + angle) * 0.192 + U(-0.126, 0.126),
                    heading[2] - heading[0] * rot + U(-0.153, 0.153),
                )
            )
            nxt = add(q, mul(v, span / lengthwise * U(0.78, 1.23)))
            if not safe(nxt) or nxt[1] < 1.32:
                break
            q = nxt
            points.append((*q, r * (1 - 0.945 * f) ** 0.84))
        if len(points) < 2:
            return
        if near:
            sectors = (4, 5, 7, 12)[level]
            steps = (1, 2, 2, 3)[level]
        else:
            sectors = (3, 3, 4, 5)[level]
            steps = 2 if level == 2 else 1
        sweep(points, sectors, steps)
        if level == 0:
            if near and rng.random() < 0.56:
                sprig(q, v, U(0.42, 0.813) * size)
            return
        if not near and level == 1:
            sprig(q, v, U(1.42, 2.22) * size)
            return
        if near and level == 1 and rng.random() < 0.794:
            sprig(q, v, U(0.74, 1.278) * size)
        shoots = (0, 2, 4, 6)[level] if near else (0, 0, 3, 4)[level]
        for j in range(shoots):
            k = max(1, round((len(points) - 1) * (0.221 + 0.757 * j / max(shoots - 1, 1))))
            a = points[k]
            d = unit(sub(a, points[k - 1]))
            u = unit(cross(d, Y if abs(d[1]) < 0.93 else (1, 0, 0)))
            w = cross(d, u)
            phi = angle + 2.4 * j + U(-0.61, 0.61)
            radial = add(mul(u, cos(phi)), mul(w, sin(phi)))
            child = add(add(mul(d, U(0.52, 1.06)), mul(radial, U(0.456, 1.1))), (0, U(-0.113, 0.32), 0))
            bough(
                sub(a, mul(d, a[3] * 0.279)),
                child,
                max(0.009, min(a[3] * 0.867, r * U(0.269, 0.505))),
                span * U(0.363, 0.612),
                level - 1,
            )

    if near:
        collision((x, 1.42, z), (trunk_r * 1.88, 3.56, trunk_r * 1.88))
        for j in range(10):
            a = phase + j * 0.628 + U(-0.134, 0.134)
            reach = trunk_r * U(2.876, 5.21)
            base = trunk_r * U(0.473, 0.848)
            pts = []
            for f, y, r in (
                (0.093, 1.34, 0.81),
                (0.201, 0.686, 0.963),
                (0.313, 0.327, 0.83),
                (0.438, 0.151, 0.697),
                (0.72, 0.054, 0.351),
                (1, -0.113, 0.126),
            ):
                a += U(-0.332, 0.332)
                pts.append((x + reach * f * cos(a), y * trunk_r * 1.68, z + reach * f * sin(a), r * base))
            sweep(pts, 12, 3, True)
        # Small knots of broken wood above the buttress.
        for j in range(3):
            a = phase + j * 2.41
            b = U(1.49, 2.869)
            sweep(
                [
                    (x, b, z, trunk_r * 0.35),
                    (x + 0.393 * cos(a), b + 0.21, z + 0.393 * sin(a), trunk_r * 0.282),
                    (x + 0.662 * cos(a), b + 0.389, z + 0.662 * sin(a), trunk_r * 0.152),
                ],
                10,
                3,
            )
        undergrowth(x, z, trunk_r)
    spine = []
    for f, r in [
        (-0.016, 1.68),
        (0.029, 1.328),
        (0.084, 1.026),
        (0.164, 0.892),
        (0.238, 0.937),
        (0.304, 0.766),
        (0.399, 0.65),
        (0.477, 0.596),
        (0.581, 0.438),
        (0.682, 0.348),
        (0.79, 0.19),
        (0.911, 0.096),
        (1, 0.012),
    ]:
        i = max(f, 0)
        spine.append(
            (
                x + height * i * (0.143 * cos(phase) + 0.092 * sin(i * 12)),
                f * height,
                z + height * i * (0.123 * sin(phase) + 0.085 * cos(i * 9)),
                r * trunk_r,
            )
        )
    sweep(spine, 32 if near else 9, 4 if near else 2)
    limbs = 13 if near else 7
    for j in range(limbs):
        k = 4 + int(j / limbs * 8)
        p = spine[k]
        a = phase + j * 2.399 + U(-0.41, 0.41)
        d = (cos(a), U(-0.218, 0.416) + j / limbs * 0.883, sin(a))
        bough(
            p[:3],
            d,
            p[3] * U(0.417, 0.813),
            height * U(0.311, 0.519) * (1 - 0.522 * j / limbs),
            3 if near else 2,
        )


def undergrowth(x, z, r):
    """Curved fern fronds, old leaves and bracket fungi on sheltered trunk faces."""
    rng = Random(round(x * 57 + z * 97))
    u = rng.uniform
    # Along a ground frond the leaflets gradually narrow and turn toward its tip.
    for clump in range(5):
        a = clump * 1.257 + u(-0.45, 0.45)
        d = u(2.5, 5.1) * r
        with local(x + d * sin(a), 0, z + d * cos(a)):
            for j in range(6):
                yaw = u(-0.24, 0.24) + j * pi / 3
                axis = (sin(yaw), 0, cos(yaw))
                perp = (cos(yaw), 0, -sin(yaw))
                reach = u(0.31, 0.63)
                h = u(0.142, 0.373)

                def pos(t):
                    return add(mul(axis, t * reach), (0, h * (sin(2.69 * t) + 0.183 * t), 0))

                color = rng.choice([(0.98, 1.39, 0.53), (1.53, 1.27, 0.58), (0.583, 1.347, 0.67)])
                for k in range(7):
                    t = k / 7
                    p, q = pos(t), pos(t + 1 / 7)
                    v = mul(perp, 0.008 - 0.005 * t)
                    face(
                        "soil",
                        (sub(p, v), sub(q, v), add(q, v), add(p, v)),
                        color,
                        normals=(Y,) * 4,
                        density=0,
                    )
                    if k < 1:
                        continue
                    for s in (-1, 1):
                        end = add(add(q, mul(perp, s * reach * 0.203 * (1 - t * t))), (0, u(-0.032, 0.03), 0))
                        end = add(end, mul(axis, 0.052))
                        leaf = [p, q, end, add(mul(add(p, end), 0.5), mul(axis, -0.027))]
                        if s < 0:
                            leaf.reverse()
                        face("soil", leaf, color, normals=(Y,) * 4, density=0)
    for k in range(303):
        a = u(-pi, pi)
        rad = u(1.2, 6.9) * r
        size = u(0.047, 0.103)
        with local(x + rad * sin(a), u(0.005, 0.011), z + rad * cos(a), u(0, pi * 2)):
            tint = rng.choice(
                [(1.32, 0.71, 0.263), (0.831, 0.496, 0.237), (0.81, 0.62, 0.331), (1.479, 0.984, 0.507)]
            )
            for s in [-1, 1]:
                pts = [
                    (-size, 0, 0),
                    (-0.21 * size, 0.016, 0.49 * size * s),
                    (0.66 * size, 0.009, 0.32 * size * s),
                    (size, 0.004, 0),
                ]
                if s < 0:
                    pts.reverse()
                face("paint", pts, tint, normals=(Y,) * 4, density=0)
    if x < 0 or z < 0:
        return
    for j in range(6):
        with local(x, 0.681 + j * 0.126, z, pi + u(-0.51, 0.77)):
            width = u(0.118, 0.303)
            rings = []
            for y, reach, c in [
                (-0.064, 0.1, (0.54, 0.41, 0.34)),
                (-0.036, 0.81, (0.614, 0.499, 0.359)),
                (-0.017, 1, (0.872, 0.654, 0.386)),
                (-0.002, 1, (1.35, 1.1, 0.768)),
                (0.012, 0.887, (1.53, 1.237, 0.927)),
                (0.023, 0.753, (0.946, 0.526, 0.315)),
                (0.04, 0.36, (0.668, 0.27, 0.13)),
                (0.064, 0.034, (0.465, 0.241, 0.196)),
            ]:
                loop = []
                for k in range(15):
                    a = pi * k / 14
                    loop.append(
                        (
                            width * reach * cos(a),
                            y + 0.014 * sin(a * 4 + j),
                            r * 0.736 + width * 1.44 * reach * sin(a),
                        )
                    )
                if rings:
                    for k in range(14):
                        face("oak", (rings[-1][k], loop[k], loop[k + 1], rings[-1][k + 1]), c, density=0)
                rings.append(loop)
