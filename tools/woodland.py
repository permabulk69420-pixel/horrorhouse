"""Place the garden and skyline collections from art_source/Oaks.blend."""

from functools import lru_cache
from math import cos, pi, sin
from random import Random

import numpy as np
from geo import Y, add, collision, face, local, materials, mul, sub

materials["twig"] = (1, (1, 1, 1), 0)
materials["oak_bark"] = (1.22, (1.28, 1.30, 1.33), 0.014)


@lru_cache(None)
def library():
    with np.load("tools/cache/trees.npz") as file:
        return {key: file[key].tolist() for key in file.files}


def grove():
    return library()["sites"]


def oak(x, z, h, index=None, yaw=0):
    near = index is not None
    rng = Random(round(x * 1307 + z * 547))
    if near:
        key = f"garden{index}"
        radius = grove()[index][3] * h / grove()[index][2]
        collision((x, 1.42, z), (radius * 1.87, 3.56, radius * 1.87))
        undergrowth(x, z, radius)
    else:
        key = f"skyline{rng.randrange(5)}"
    scale = h / grove()[index][2] if near else h / 15.0
    warmth = rng.uniform(0.87, 1.14)
    bark = (1.11 * warmth, 1.0, 0.94 / warmth)
    with local(x, 0, z, yaw if near else rng.uniform(-pi, pi)):
        for mat in ("oak_bark", "twig"):
            with local(casts=mat != "twig"):
                for corners in library()[key + mat]:
                    vertices = [mul(v, scale) for v in corners]
                    uv = [v[6:] for v in corners]
                    normals = [v[3:6] for v in corners]
                    tint = bark if mat == "oak_bark" else (1.0, 1.0, 1.0)
                    face(mat, vertices, tint, uv, normals, 0)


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

                def pos(t, axis=axis, reach=reach, h=h):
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
                        end = add(
                            add(q, mul(perp, s * reach * 0.203 * (1 - t * t))), (0, u(-0.032, 0.03), 0)
                        )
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
