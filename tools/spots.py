"""Find free places on shelves and tops where things to find can lie.

geo.shelf() marks the surfaces. Each candidate is a box big enough for the largest find
(vr/finds.gd) and is kept only if no triangle of the scenery reaches into it, so nothing
appears inside the stock already on a shelf. Writes vr/finds_<area>.json.
"""

import json
from math import cos, sin
from random import Random

import numpy as np

import geo as g

# Half width, height and half depth kept clear, and the gap between two places.
CLEAR = (0.075, 0.13, 0.06)
APART = 0.24
MOST = 5  # per surface


def bounds():
    """Axis-aligned bounds of every face near a marked surface."""
    lo, hi = [], []
    for zone, mats in g.zones.items():
        for mat, faces in mats.items():
            for points, *_ in faces:
                p = np.asarray(points)
                lo.append(p.min(axis=0))
                hi.append(p.max(axis=0))
    return np.array(lo, np.float32), np.array(hi, np.float32)


def write_spots(area):
    lo, hi = bounds()
    rng = Random(1897)
    found = []
    for surface in g.shelves:
        (x0, x1), (z0, z1), y = surface["x"], surface["z"], surface["y"]
        (ox, oy, oz), a = surface["origin"], surface["angle"]

        def place(x, z):
            return (ox + x * cos(a) + z * sin(a), oy + y, oz + z * cos(a) - x * sin(a))

        ends = np.array([place(x, z) for x in (x0, x1) for z in (z0, z1)])
        low, high = ends.min(axis=0) - 0.2, ends.max(axis=0) + 0.2
        high[1] += CLEAR[1]
        near = np.all(hi > low, axis=1) & np.all(lo < high, axis=1)
        l, h = lo[near], hi[near]
        # The half extents swap along with the surface's quarter turns.
        turned = abs(sin(a)) > 0.7
        hx, hz = (CLEAR[2], CLEAR[0]) if turned else (CLEAR[0], CLEAR[2])
        taken = []
        tries = [(rng.uniform(x0 + CLEAR[0], x1 - CLEAR[0]),
                  rng.uniform(z0 + CLEAR[2], z1 - CLEAR[2]) if z1 - z0 > 2 * CLEAR[2] else (z0 + z1) / 2)
                 for _ in range(120)]
        for x, z in tries:
            p = np.array(place(x, z))
            if any(np.hypot(p[0] - q[0], p[2] - q[2]) < APART for q in taken):
                continue
            a0 = p + (-hx, 0.006, -hz)
            a1 = p + (hx, CLEAR[1], hz)
            if np.any(np.all(h > a0, axis=1) & np.all(l < a1, axis=1)):
                continue
            taken.append(p)
            if len(taken) == MOST:
                break
        yaw = a if surface["front"] > 0 else a + np.pi
        found += [dict(at=[round(float(k), 4) for k in p], yaw=round(float(yaw), 4), place=surface["place"]) for p in taken]
    with open(f"vr/finds_{area}.json", "w") as file:
        file.write("[\n" + ",\n".join(json.dumps(f) for f in found) + "\n]\n")
    counts = {}
    for f in found:
        counts[f["place"]] = counts.get(f["place"], 0) + 1
    print("places for finds", area, counts)
