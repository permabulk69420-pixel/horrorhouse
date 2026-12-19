"""Place the authored Blender kits and their light and collision markers."""

import json
from random import Random
from functools import lru_cache
from math import pi
from pathlib import Path

import geo as g

g.materials.update(
    barnwood=(1.85, (1.37, 1.36, 1.38), 0.088),
    fieldstone=(2.85, (1.29, 1.38, 1.55), 0.113),
    straw=(1.47, (1.26, 1.14, 1.05), 0.013),
    lawn=g.materials["soil"],
)


@lru_cache(None)
def pieces():
    return json.loads(Path("tools/cache/carriage.json").read_text())


def place(key, x=0, y=0, z=0, yaw=0):
    batch = pieces()[key]
    with g.local(x, y, z, yaw):
        for p, size, angle, pitch in batch["solids"]:
            with g.local(*p, angle):
                g.collision((0, 0, 0), size, pitch)
        for p, power, radius in batch["lamps"]:
            g.lamp(p, power, radius, (1, 0.463, 0.181), 0.178, 1.13, 0.21)
        for mat, pts, tint, uv, n, density, casts in batch["faces"]:
            with g.local(casts=casts):
                g.face(mat, pts, tint, uv, n if isinstance(n[0], list) else [n] * len(pts), density)


def scatter_straw(x, y, z, w, d):
    rng = Random(1857 + int(x * 81))
    with g.local(x, y, z, casts=False):
        for j in range(265):
            with g.local(
                rng.uniform(-w, w), rng.uniform(0.003, 0.014), rng.uniform(-d, d), rng.uniform(0, pi * 2)
            ):
                shade = rng.choice([(1.017, 0.882, 0.522), (0.734, 0.617, 0.334), (1.573, 1.217, 0.76)])
                g.plane(
                    "straw",
                    (0, 0, 0),
                    (rng.uniform(0.042, 0.207), 0, 0),
                    (0, 0.002, -rng.uniform(0.008, 0.028)),
                    shade,
                    density=0,
                )


def barn():
    with g.local(-33, 0, -33):
        for key in pieces():
            if key.startswith("Barn") or key == "Workshop":
                with g.local(name=key):
                    place(key)
        with g.local(name="BarnFrame"):
            # The high door admits a broad, cool patch into the central aisle.
            g.skylight((0, 3.68, 7.81), (0, -0.48, -1), 9.75, 9.39, 0.398)
            for z in (-5.72, 1.94):
                g.skylight((-5.82, 2.136, z), (1, -0.58, 0.35), 5.53, 5.636, 0.26)
        with g.local(name="BarnCourt"):
            place("wheel", 4.79, 0, 8.62, -0.145)
            place("barrel", 3.586, 0, 8.817, -0.389)
            place("barrel", -5.207, 0, 8.779)
            place("barrel", -4.38, 0, 8.93, 0.15)
            place("barrel", -4.897, 0, 9.569, -0.318)
            place("wheel", 11.252, 0, -0.73, 1.52)
        with g.local(name="BarnStores"):
            for x, z, yaw in [
                (0.716, -7.059, 0.17),
                (-0.142, -6.739, -0.07),
                (-2.334, -6.686, 0.26),
                (-1.419, -6.843, -0.48),
                (4.884, -1.558, -0.103),
                (4.546, -2.342, 0.11),
            ]:
                place("barrel", x, 0.033, z, yaw)
            place("wheel", 4.926, 0.033, 7.41, -0.13)
            with g.local(3.719, 0.033, 4.122, -0.076):
                place("bale", 0, 1.089, -0.479, -0.047)
                place("bale", 0, 1.089, 0.475, 0.052)
                place("bale", 0, 1.721, -0.209, -0.108)
            scatter_straw(3.48, 0.033, 4.262, 2.38, 2.22)
            scatter_straw(3.05, 0.033, -5.428, 2.49, 1.862)
            scatter_straw(-3.362, 0.033, 5.869, 2.13, 1.659)
            place("wheel", 5.334, 0.033, -4.91, pi / 2 + 0.088)
            place("bale", -4.619, 0.033, 6.672, 0.115)
            place("bale", -3.215, 0.033, 6.718, -0.11)
            place("bale", -3.951, 0.665, 6.733, 0.105)
            for x in [2.391, 3.715, 5.039]:
                for j in range(2):
                    place("bale", x, 0.033, -7.269 + 0.824 * j, 0.05 - 0.009 * x)
                place("bale", x - 0.03, 0.665, -6.963, 0.03)
        with g.local(name="BarnLoft"):
            for i, x in enumerate([-1.83, -0.53, 0.77, 2.07, 3.37]):
                for j in range(2 if i != 1 else 1):
                    place("bale", x, 3.25 + j * 0.632, -7.044, 0.049 - 0.017 * i)
            for x, z, yaw in [
                (2.925, -3.238, 0.093),
                (4.381, -3.516, 1.5),
                (4.238, -5.347, -0.134),
                (3.201, -4.39, 1.655),
                (-2.031, -3.355, -0.246),
            ]:
                place("bale", x, 3.25, z, yaw)
            place("bale", 3.86, 3.882, -3.703, 1.62)
            scatter_straw(0.461, 3.25, -5.447, 3.74, 1.732)
        with g.local(name="Workshop"):
            place("barrel", 9.973, 0.033, 4.128, 0.23)
            place("barrel", 9.11, 0.033, 4.347, -0.74)
            place("wheel", 6.731, 0.033, 4.513, 0.043)
            g.skylight((8.4, 2.1, -4.956), (0.14, -0.33, 1), 6.61, 5.429)


BEDS = [(x, z) for x in [16.151, 21.849] for z in [-27.36, -30.23]]


def garden():
    with g.local(name="KitchenGarden"):
        for x, z in BEDS:
            place("bed", x, 0, z)
        # A trellis on the cool side leaves both long edges of the beds accessible.
        wood = (0.982, 0.946, 0.765)
        for x in (15.9, 22.1):
            with g.local(x, 0, -33.37):
                for s in (-1, 1):
                    g.box("barnwood", s * 1.985, 1.049, 0, 0.133, 2.098, 0.147, wood)
                    g.turned(
                        "barnwood",
                        s * 1.985,
                        2.082,
                        0,
                        [(0, 0.109), (0.055, 0.097), (0.13, 0.049), (0.211, 0.013)],
                        wood,
                        8,
                    )
                for y in [0.353, 1.896]:
                    g.box("barnwood", 0, y, 0, 4.39, 0.117, 0.156, wood)
                for i in range(11):
                    for s in [-1, 1]:
                        u = i * 0.401 - 2.005
                        a, b = max(-1.974, u - 0.757), min(1.974, u + 0.757)
                        g.beam(
                            "barnwood",
                            (a, 1.124 + (a - u) * s, 0.033 * s),
                            (b, 1.124 + (b - u) * s, 0.033 * s),
                            0.053,
                            0.033,
                            wood,
                        )
                g.collision((0, 0.987, 0), (4.122, 1.974, 0.137))
        place("barrel", 13.245, 0, -32.979, 0.464)
        place("barrel", 12.498, 0, -32.432, -0.16)
        # Stakes mark the garden corners. Leave the north side free for an extension.
        for x in (13.289, 24.711):
            for z in [-25.624, -28.84, -32.056]:
                g.box("barnwood", x, 0.536, z, 0.134, 1.112, 0.143, wood, True)
            for y in (0.359, 0.853):
                g.box("barnwood", x, y, -28.84, 0.083, 0.097, 6.621, wood)
            g.collision((x, 0.468, -28.84), (0.096, 0.936, 6.558))
