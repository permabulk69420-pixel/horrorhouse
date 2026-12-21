"""Place the Blender wardrobes from tools/cache/wardrobes.json with doors that turn.

Each door is its own zone, Wardrobe_NN_L/C/R, framed at its hinge like the house doors.
geo.swings carries the opening sign, knob position, widest swing and lock for each one.
make.py calls trim() once the house is laid out, so no door opens into a wall or bed.
"""

import json
from functools import lru_cache
from math import cos, hypot, sin
from pathlib import Path

import geo as g

# Rooms whose wardrobes start locked. Keys and contents come later.
LOCKED = ("GoldRoom", "Fern")
# Kitchen presses hold shelves rather than a hanging rail.
PRESSES = ("Kitchen", "Scullery")
WOOD = (0.69, 0.648, 0.602)
count = 0


@lru_cache(None)
def kits():
    return json.loads(Path("tools/cache/wardrobes.json").read_text())


def put(key, tint):
    batch = kits()[key]
    for p, size, angle, pitch in batch["solids"]:
        with g.local(*p, angle):
            g.collision((0, 0, 0), size, pitch)
    for mat, pts, col, uv, n, density, casts in batch["faces"]:
        if mat == "oak":
            # The kits are authored in the house's stained oak. Recolour painted pieces.
            col = [c * t / w for c, t, w in zip(col, tint, WOOD)]
        with g.local(casts=casts):
            g.face(mat, pts, tuple(col), uv, n if isinstance(n[0], list) else [n] * len(pts), density)


def stock(design, room):
    """Offer the floor and shelves inside to spots.py. Sizes follow tools/wardrobe.py."""
    half = (1.46 if design.endswith("Pair") else 2.3) / 2
    kinds = {"WardrobePair": "h", "WardrobeTriple": "hsh", "PressPair": "s", "PressTriple": "sss"}[design]
    step = 2 * half / len(kinds)
    for i, kind in enumerate(kinds):
        a, b = -half + i * step + 0.04, -half + (i + 1) * step - 0.04
        g.shelf(a, b, -0.24, 0.2, 0.36, 0.4, room)
        for y in (0.831, 1.291) if kind == "s" else ():
            g.shelf(a, b, -0.24, 0.2, y, 0.4, room)


def wardrobe(x, z, space, yaw, tint=WOOD):
    """Stand a wardrobe against the wall where a case of width `space` stood."""
    global count
    room = g.zone
    design = ("Press" if room in PRESSES else "Wardrobe") + ("Triple" if space > 2.4 else "Pair")
    with g.local(x, 0, z, yaw):
        put(design, tint)
        if room not in LOCKED:
            stock(design, room)
        for kit, hinge, sign, handle, limit in kits()[design + "_Hinges"]["doors"]:
            name = "Wardrobe_%02d_%s" % (count, kit[-1])
            with g.local(*hinge, 0, name):
                g.hinges[name] = (g.origin, g.angle)
                g.swings[name] = dict(sign=sign, handle=handle, limit=limit, locked=room in LOCKED, room=room)
                put(kit, tint)
    count += 1


def corners(c, size, a):
    w, d = size[0] / 2, size[2] / 2
    return [(c[0] + x * cos(a) + z * sin(a), c[2] + z * cos(a) - x * sin(a)) for x, z in ((-w, -d), (w, -d), (w, d), (-w, d))]


def overlap(p, q):
    """Separating axis test for two convex footprints."""
    for poly in (p, q):
        for i in range(len(poly)):
            (x0, z0), (x1, z1) = poly[i], poly[(i + 1) % len(poly)]
            ax, az = z0 - z1, x1 - x0
            a = [x * ax + z * az for x, z in p]
            b = [x * ax + z * az for x, z in q]
            if max(a) <= min(b) or max(b) <= min(a):
                return False
    return True


def trim(step=0.02, margin=0.06):
    """Shorten each door's swing to stop just before the first wall or piece of furniture."""
    for name, swing in g.swings.items():
        (hx, hy, hz), rest = g.hinges[name]
        (centre, size, angle, _), = g.bodies[name]
        # Shrink the leaf a touch so resting contact with the carcass does not count.
        leaf = (size[0] - 0.004, size[1] - 0.004, size[2] - 0.004)
        lo, hi = centre[1] - leaf[1] / 2, centre[1] + leaf[1] / 2
        reach = hypot(centre[0] - hx, centre[2] - hz) + size[0] / 2 + 0.05
        near = []
        for zone, shapes in g.bodies.items():
            if zone.startswith("Wardrobe_"):
                continue
            for c, s, a, _ in shapes:
                if c[1] + s[1] / 2 <= lo or c[1] - s[1] / 2 >= hi:
                    continue
                if hypot(c[0] - hx, c[2] - hz) > reach + hypot(s[0], s[2]) / 2:
                    continue
                near.append(corners(c, s, a))

        def footprint(t):
            turn = swing["sign"] * t
            dx, dz = centre[0] - hx, centre[2] - hz
            c = (hx + dx * cos(turn) + dz * sin(turn), 0, hz + dz * cos(turn) - dx * sin(turn))
            return corners(c, leaf, angle + turn)

        start = footprint(0)
        near = [n for n in near if not overlap(start, n)]
        free = 0.0
        t = step
        while t <= swing["limit"] + 1e-6:
            if any(overlap(footprint(t), n) for n in near):
                break
            free = t
            t += step
        swing["limit"] = round(max(0.0, free - margin if free < swing["limit"] else free), 3)
        print("%s %s swings to %.0f degrees%s" % (name, swing["room"], swing["limit"] * 57.3, ", locked" if swing["locked"] else ""))
