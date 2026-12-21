"""Blender source for the house wardrobes and kitchen presses.

Run from the project root: blender --background --factory-startup --python tools/wardrobe.py
It writes art_source/Wardrobes.blend with a body kit and one kit per door for each design.
A door kit's collection offset is its hinge, so the door can turn in the game. The
"_Hinges" kit holds a marker per door with the way it opens and where its knob is.
tools/export_carriage.py writes the kits to tools/cache/wardrobes.json.

Game space: metres, Y up, the front faces +Z and the back sits against the wall at
z = BACK. The kit origin is on the floor at the middle of the footprint.
"""

import sys
from math import cos, pi, sin
from pathlib import Path

from mathutils import Vector

sys.path.insert(0, str(Path.cwd() / "tools"))
import blendkit as k
from blendkit import frame, lathe, object_at, part, save, section, smooth, solid, sweep

wood = ("oak", (0.69, 0.648, 0.602))
dark_wood = ("oak", (0.56, 0.52, 0.48))
inside = ("oak", (0.93, 0.85, 0.74))
brass = ("steel", (1.29, 1.07, 0.65))
black = ("steel", (0.11, 0.1, 0.09))

BACK = -0.31
FRONT = 0.25  # front edge of the carcass. Doors and drawers overlay it.
T = 0.024  # door and drawer thickness
SIDE = 0.022  # carcass board thickness
PLINTH = 0.1
DOOR_LOW, DOOR_TOP = 0.345, 2.065
FLOOR = 0.36  # top of the interior floor
CEIL = 2.07
FRIEZE = 2.17
CORNICE = 0.12
GAP = 0.003
OPEN = 1.75  # widest swing in radians. make.py trims it where a door would meet something.

# Lightmap densities. The packer gives texels to rectangles at least 9.5 cm across and
# lights narrower trim per vertex, which the torch barely brightens. Frame members are
# sized to qualify.
LM_FRONT, LM_SIDE, LM_INSIDE = 0.62, 0.45, 0.34


def quad_uv(points, along):
    """Planar UVs with the oak grain (texture U) running along `along`."""
    a = Vector(along).normalized()
    n = (Vector(points[1]) - Vector(points[0])).cross(Vector(points[-1]) - Vector(points[0]))
    b = n.cross(a).normalized() if n.length > 1e-9 else Vector((0, 1, 0))
    if b.length < 0.5:
        b = Vector((0, 1, 0)) if abs(a.y) < 0.9 else Vector((1, 0, 0))
    du, dv = k.rng.random(), k.rng.random()
    return [(du + Vector(p).dot(a) / 1.25, dv + Vector(p).dot(b) / 1.25) for p in points]


def plate(label, spec, corners, facing, grain, lm=0.0):
    """One quad facing the given direction."""
    p = [Vector(c) for c in corners]
    if (p[1] - p[0]).cross(p[3] - p[0]).dot(Vector(facing)) < 0:
        corners = corners[::-1]
    return part(label, spec, corners, [(0, 1, 2, 3)], uv=quad_uv(corners, grain), lm=lm)


def board(label, spec, pos, size, grain="x", lm=0.0, bevel=0.0015):
    """Box with the grain along one axis and a hairline worn edge."""
    w, h, d = [s * 0.5 for s in size]
    x, y, z = pos
    pts = [(x + px, y + py, z + pz) for pz in (-d, d) for px, py in [(-w, -h), (w, -h), (w, h), (-w, h)]]
    axis = Vector({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[grain])
    verts, faces, uvs = [], [], []
    # Separate corners per face so each face carries its own grain direction.
    for f in k.sides:
        quad = [pts[i] for i in f]
        normal = (Vector(quad[1]) - Vector(quad[0])).cross(Vector(quad[3]) - Vector(quad[0])).normalized()
        along = axis if abs(normal.dot(axis)) < 0.9 else Vector((1, 0, 0) if grain != "x" else (0, 1, 0))
        faces.append(tuple(range(len(verts), len(verts) + 4)))
        verts += quad
        uvs += quad_uv(quad, along)
    ob = part(label, spec, verts, faces, uv=uvs, lm=lm)
    weld = ob.modifiers.new("Weld", "WELD")
    weld.merge_threshold = 1e-5
    if bevel:
        edge = ob.modifiers.new("Worn edges", "BEVEL")
        edge.width = bevel
        edge.segments = 1
        edge.limit_method = "ANGLE"
        edge.angle_limit = 0.65
    return ob


def moulding(label, spec, path, profile, origin, U, V, N, inside_ref, closed=False, sharp=0.9):
    """Sweep a profile along a polyline in the (U, V) plane through `origin`.

    profile: (out, up) pairs. `out` follows the path's outward normal within the plane
    and `up` follows N. inside_ref is a profile-space point inside the solid. Each strip
    faces away from it. Corners are mitred.
    """
    origin, U, V, N = (Vector(v) for v in (origin, U, V, N))
    flip = -1 if U.cross(V).dot(N) > 0 else 1
    pts2 = [Vector(p) for p in path]
    n = len(pts2)

    def outward(a, b):
        d = (b - a).normalized()
        return Vector((-d.y, d.x)) * flip

    miters = []
    for i in range(n):
        prev = outward(pts2[i - 1], pts2[i]) if (i > 0 or closed) else None
        nxt = outward(pts2[i], pts2[(i + 1) % n]) if (i < n - 1 or closed) else None
        if prev is None or nxt is None:
            miters.append(prev or nxt)
        else:
            miters.append((prev + nxt) / (1 + prev.dot(nxt)))
    verts, uvs, faces = [], [], []
    ring = len(profile)
    rows = n + (1 if closed else 0)
    along = 0.0
    for i in range(rows):
        j = i % n
        if i:
            along += (pts2[j] - pts2[i - 1]).length
        base = origin + U * pts2[j].x + V * pts2[j].y
        m = U * miters[j].x + V * miters[j].y
        for c, (o, h) in enumerate(profile):
            verts.append(tuple(base + m * o + N * h))
            uvs.append((along / 1.25, c * 0.03))
    for i in range(rows - 1):
        normal2 = outward(pts2[i % n], pts2[(i + 1) % n])
        out_dir = U * normal2.x + V * normal2.y
        for c in range(ring - 1):
            a = i * ring + c
            quad = [a, a + 1, a + 1 + ring, a + ring]
            (o0, h0), (o1, h1) = profile[c], profile[c + 1]
            pn = Vector((h1 - h0, -(o1 - o0)))
            if pn.dot(Vector(((o0 + o1) / 2 - inside_ref[0], (h0 + h1) / 2 - inside_ref[1]))) < 0:
                pn = -pn
            want = out_dir * pn.x + N * pn.y
            p0, p1, p3 = (Vector(verts[q]) for q in (quad[0], quad[1], quad[3]))
            if (p1 - p0).cross(p3 - p0).dot(want) < 0:
                quad.reverse()
            faces.append(tuple(quad))
    return smooth(part(label, spec, verts, faces, uv=uvs), sharp)


def frustum(label, spec, x0, y0, x1, y1, z0, z1, inset, lm=0.0):
    """Raised panel: a flat field on a chamfered border, facing +Z, grain up the panel."""
    a = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
    b = [(x0 + inset, y0 + inset, z1), (x1 - inset, y0 + inset, z1), (x1 - inset, y1 - inset, z1), (x0 + inset, y1 - inset, z1)]
    faces = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    grain = (0, 1, 0) if y1 - y0 > x1 - x0 else (1, 0, 0)
    return part(label, spec, a + b, faces, uv=quad_uv(a + b, grain), lm=lm)


def knob(x, y, z, scale=1.0):
    """Turned brass knob on a rosette, standing out along +Z."""
    s = scale
    profile = [(0, 0.017), (0.08, 0.017), (0.18, 0.011), (0.3, 0.0065), (0.45, 0.0065), (0.6, 0.012),
               (0.72, 0.0155), (0.84, 0.0148), (0.92, 0.0122), (0.97, 0.0082), (1, 0.0)]
    lathe("Knob", brass, (x, y, z), (x, y, z + 0.047 * s), [(f, r * s) for f, r in profile], 12, caps=(True, False))


def escutcheon(x, y, z):
    k.rounded("Escutcheon", brass, (x, y, z + 0.0012), (0.026, 0.05, 0.0024), 0.004, 2)
    plate("Keyhole", black, [(x - 0.003, y - 0.012, z + 0.0026), (x + 0.003, y - 0.012, z + 0.0026),
                             (x + 0.003, y + 0.004, z + 0.0026), (x - 0.003, y + 0.004, z + 0.0026)], (0, 0, 1), (0, 1, 0))
    lathe("Keyhole", black, (x, y + 0.006, z + 0.0026), (x, y + 0.006, z + 0.0029), [(0, 0.0055), (1, 0.0055)], 8)


HALF = [(-0.006 * cos(a), 0.006 * sin(a)) for a in [i * pi / 6 for i in range(7)]]


def bead(label, path, z):
    """Half-round bead applied to a flat face around a panel."""
    return moulding(label, wood, path, HALF, (0, 0, z), (1, 0, 0), (0, 1, 0), (0, 0, 1), (0, -0.01), closed=True)


def door(kit, hinge, width, side, keyhole=False, astragal=False, at=0.0):
    """A door kit with its hinge at the origin. side -1 hangs from the left, +1 from the right.

    The hinge line is the leaf's front outer corner, so a door clears its closed neighbour.
    The leaf is built from x = 0 towards the meeting edge and from its back z = 0 to z = T,
    then shifted back by T. Returns the knob position in the hinge frame.
    """
    section(kit, kit, (hinge[0] + at, hinge[1], hinge[2] + T))
    with frame(0, 0, -T):
        knob_at = panelled(width, side, keyhole, astragal)
    for ob in k.group.objects:
        # The bake treats the doors as open, so light reaches the interior.
        ob["cast"] = False
    return [knob_at[0], knob_at[1], knob_at[2] - T]


def panelled(width, side, keyhole, astragal):
    """A flat door with raised fields and applied beads, so every broad face takes a lightmap."""
    s = -side
    height = DOOR_TOP - DOOR_LOW
    stile, bottom, mid_lo, mid_hi, top = 0.1, 0.12, 0.47, 0.57, height - 0.1
    board("Door", wood, (s * width / 2, height / 2, T / 2), (width, height, T), "y", LM_FRONT)
    lo, hi = sorted((s * stile, s * (width - stile)))
    for y0, y1, label in ((bottom, mid_lo, "Lower panel"), (mid_hi, top, "Upper panel")):
        frustum(label, wood, lo, y0, hi, y1, T, T + 0.009, 0.034, LM_FRONT)
        e = 0.007
        bead("Panel bead", [(lo - e, y0 - e), (hi + e, y0 - e), (hi + e, y1 + e), (lo - e, y1 + e)], T)
    # Brass: two hinge knuckles on the hinge line, the knob and perhaps a keyhole.
    for y in (0.16, height - 0.16):
        lathe("Hinge", brass, (0, y - 0.04, T - 0.002), (0, y + 0.04, T - 0.002), [(0, 0.0058), (0.5, 0.0064), (1, 0.0058)], 8)
    knob_x = s * (width - stile / 2)
    knob_y = 1.02 - DOOR_LOW
    knob(knob_x, knob_y, T)
    if keyhole:
        escutcheon(knob_x, knob_y - 0.1, T)
    if astragal:
        # A flattened half-round strip on the meeting edge covers the gap between the pair.
        sweep("Astragal", wood, [(s * width, 0.01, T + 0.001), (s * width, height - 0.01, T + 0.001)], 0.008, 8, squash=0.6)
    solid((s * width / 2, height / 2, T / 2), (width, height, T))
    return [knob_x, knob_y, T + 0.035]


def body(name, width, bounds, store, at=0.0):
    """Carcass, plinth, drawers, frieze, cornice and interiors.

    bounds: x of the partitions between sections. store: "hang" or "shelves" per section.
    """
    section(name, name, (at, 0, 0))
    half = width / 2
    left, right = -half + SIDE, half - SIDE
    xs = [left] + list(bounds) + [right]
    # Plinth with an ovolo cap, standing proud of the carcass.
    proj = 0.02
    front = FRONT + T + proj
    board("Plinth", dark_wood, (0, PLINTH / 2, (BACK + front) / 2), (width + 2 * proj, PLINTH, front - BACK), "x", LM_SIDE, 0)
    ovolo = [(proj * cos(a) - proj, proj * sin(a)) for a in [i * pi / 10 for i in range(6)]]
    edge = [(-half - proj, BACK), (-half - proj, front), (half + proj, front), (half + proj, BACK)]
    moulding("Plinth cap", dark_wood, edge, ovolo, (0, PLINTH, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), (-0.012, 0.004))
    half_round = [(-0.008 * cos(a), 0.008 * sin(a)) for a in [i * pi / 6 for i in range(7)]]
    for s in (-1, 1):
        x = s * half
        plate("Side", wood, [(x, PLINTH, BACK), (x, PLINTH, FRONT), (x, CEIL, FRONT), (x, CEIL, BACK)], (s, 0, 0), (0, 1, 0), LM_SIDE)
        xi = x - s * SIDE
        plate("Side inside", inside, [(xi, FLOOR, BACK + 0.012), (xi, FLOOR, FRONT), (xi, CEIL, FRONT), (xi, CEIL, BACK + 0.012)],
              (-s, 0, 0), (0, 1, 0), LM_INSIDE)
        a, b = sorted((x, xi))
        plate("Side edge", wood, [(a, PLINTH, FRONT), (b, PLINTH, FRONT), (b, CEIL, FRONT), (a, CEIL, FRONT)], (0, 0, 1), (0, 1, 0))
        # An applied bead outlines a panel on each side.
        ring = [(BACK + 0.075, PLINTH + 0.09), (FRONT - 0.07, PLINTH + 0.09), (FRONT - 0.07, CEIL - 0.08), (BACK + 0.075, CEIL - 0.08)]
        moulding("Side bead", wood, ring, half_round, (x, 0, 0), (0, 0, 1), (0, 1, 0), (s, 0, 0), (0, -0.01), closed=True)
    # Interior: back, floor, ceiling, partitions, then rails or shelves.
    rear = BACK + 0.012
    plate("Back inside", inside, [(left, FLOOR, rear), (right, FLOOR, rear), (right, CEIL, rear), (left, CEIL, rear)], (0, 0, 1), (1, 0, 0), LM_INSIDE)
    plate("Floor inside", inside, [(left, FLOOR, rear), (right, FLOOR, rear), (right, FLOOR, FRONT), (left, FLOOR, FRONT)], (0, 1, 0), (1, 0, 0), LM_INSIDE)
    plate("Floor edge", wood, [(left, FLOOR - 0.022, FRONT), (right, FLOOR - 0.022, FRONT), (right, FLOOR, FRONT), (left, FLOOR, FRONT)], (0, 0, 1), (1, 0, 0))
    plate("Ceiling inside", inside, [(left, CEIL, rear), (right, CEIL, rear), (right, CEIL, FRONT), (left, CEIL, FRONT)], (0, -1, 0), (1, 0, 0), LM_INSIDE)
    for x in bounds:
        board("Partition", inside, (x, (FLOOR + CEIL) / 2, (rear + FRONT) / 2), (0.02, CEIL - FLOOR, FRONT - rear), "y", LM_INSIDE, 0)
        board("Partition edge", wood, (x, (FLOOR + CEIL) / 2, FRONT + 0.001), (0.03, CEIL - FLOOR, 0.004), "y", 0, 0)
    depth = FRONT - rear
    for i, kind in enumerate(store):
        a = xs[i] + (0.01 if i else 0)
        b = xs[i + 1] - (0.01 if i < len(store) - 1 else 0)
        mid = (a + b) / 2
        if kind == "hang":
            board("Hat shelf", inside, (mid, 1.83, rear + (depth - 0.06) / 2), (b - a, 0.02, depth - 0.06), "x", LM_INSIDE, 0.001)
            solid((mid, 1.83, rear + (depth - 0.06) / 2), (b - a, 0.02, depth - 0.06))
            rz = rear + depth * 0.48
            sweep("Hanging rail", brass, [(a + 0.012, 1.735, rz), (b - 0.012, 1.735, rz)], 0.0105, 10)
            for e, d in ((a, 1), (b, -1)):
                lathe("Rail socket", brass, (e, 1.735, rz), (e + d * 0.014, 1.735, rz), [(0, 0.024), (0.5, 0.02), (1, 0.013)], 12)
            for hx in (a + 0.09, b - 0.09):
                sweep("Coat hook", brass, [(hx, 1.6, rear + 0.001), (hx, 1.6, rear + 0.05), (hx, 1.588, rear + 0.074), (hx, 1.56, rear + 0.078)], 0.0042, 6)
        else:
            for y in (0.82, 1.28, 1.74):
                board("Shelf", inside, (mid, y, rear + (depth - 0.03) / 2), (b - a, 0.022, depth - 0.03), "x", LM_INSIDE, 0.001)
                solid((mid, y, rear + (depth - 0.03) / 2), (b - a, 0.022, depth - 0.03))
    # One drawer below each section, lined up with the doors above.
    for i in range(len(store)):
        a = -half + 0.004 if i == 0 else xs[i] + GAP / 2
        b = half - 0.004 if i == len(store) - 1 else xs[i + 1] - GAP / 2
        y0, y1 = PLINTH + 0.025, DOOR_LOW - 0.01
        z = FRONT + T / 2 + 0.001
        board("Drawer front", wood, ((a + b) / 2, (y0 + y1) / 2, z), (b - a, y1 - y0, T), "x", LM_FRONT, 0.002)
        bead("Drawer bead", [(a + 0.03, y0 + 0.03), (b - 0.03, y0 + 0.03), (b - 0.03, y1 - 0.03), (a + 0.03, y1 - 0.03)], FRONT + T + 0.001)
        span = b - a
        for kx in ((a + b) / 2,) if span < 0.6 else (a + span * 0.25, b - span * 0.25):
            knob(kx, (y0 + y1) / 2, FRONT + T + 0.001, 0.85)
    # Frieze and cornice.
    front = FRONT + T + 0.006
    board("Frieze", wood, (0, (CEIL + FRIEZE) / 2, (BACK + front) / 2), (width + 0.008, FRIEZE - CEIL, front - BACK), "x", LM_SIDE, 0)
    lip = [(-half - 0.004, BACK), (-half - 0.004, front), (half + 0.004, front), (half + 0.004, BACK)]
    small = [(0.007 * sin(a), 0.007 - 0.007 * cos(a)) for a in [i * pi / 8 for i in range(9)]]
    moulding("Frieze bead", wood, lip, small, (0, CEIL - 0.003, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), (-0.01, 0.007))
    cove = [(0.0, 0.0), (0.006, 0.0), (0.006, 0.012)]
    cove += [(0.05 - 0.044 * cos(a), 0.012 + 0.044 * sin(a)) for a in [i * pi / 16 for i in range(1, 9)]]
    cove += [(0.058, 0.056), (0.058, 0.064)]
    cove += [(0.058 + 0.012 * sin(a), 0.076 - 0.012 * cos(a)) for a in [i * pi / 8 for i in range(1, 5)]]
    cove += [(0.07, 0.108), (0.074, 0.108), (0.074, CORNICE), (-0.012, CORNICE)]
    moulding("Cornice", dark_wood, lip, cove, (0, FRIEZE, 0), (1, 0, 0), (0, 0, 1), (0, 1, 0), (-0.03, 0.05), sharp=0.6)
    lid = FRIEZE + CORNICE
    plate("Top", dark_wood, [(-half + 0.008, lid, BACK), (half - 0.008, lid, BACK), (half - 0.008, lid, front - 0.012),
                             (-half + 0.008, lid, front - 0.012)], (0, 1, 0), (1, 0, 0))
    # Collision: plinth and drawers, back, sides, partitions and the top. The shelves above
    # have their own, and the space between stays open.
    solid((0, DOOR_LOW / 2, (BACK + FRONT + T) / 2), (width, DOOR_LOW, FRONT + T - BACK))
    solid((0, FLOOR / 2, (BACK + FRONT) / 2), (width, FLOOR, FRONT - BACK))
    for x in bounds:
        solid((x, (FLOOR + CEIL) / 2, (BACK + FRONT) / 2), (0.02, CEIL - FLOOR, FRONT - BACK))
    solid((0, (FLOOR + CEIL) / 2, BACK + 0.006), (width, CEIL - FLOOR, 0.012))
    for s in (-1, 1):
        solid((s * (half - SIDE / 2), (FLOOR + CEIL) / 2, (BACK + FRONT) / 2), (SIDE, CEIL - FLOOR, FRONT - BACK))
    solid((0, (CEIL + lid) / 2, (BACK + front + 0.074) / 2), (width + 0.15, lid - CEIL, front + 0.074 - BACK))


def build(name, width, store, at):
    """A body with a pair of doors across one section, or one door per section."""
    span = width - 0.008
    n = len(store)
    doors = []
    if n == 1:
        leaf = (span - GAP) / 2
        bounds = []
        for side in (-1, 1):
            kit = f"{name}_Door{'L' if side < 0 else 'R'}"
            doors.append((kit, (side * span / 2, DOOR_LOW, FRONT + 0.001), side, leaf, dict(keyhole=side > 0, astragal=side > 0)))
    else:
        leaf = (span - GAP * (n - 1)) / n
        bounds = [-span / 2 + i * (leaf + GAP) - GAP / 2 for i in range(1, n)]
        for i in range(n):
            left = -span / 2 + i * (leaf + GAP)
            side = 1 if i == n - 1 else -1
            centre = i == n // 2
            hinge = (left + leaf if side > 0 else left, DOOR_LOW, FRONT + 0.001)
            doors.append((f"{name}_Door{'LCR'[i]}", hinge, side, leaf, dict(keyhole=centre)))
    # Designs stand side by side in the Blender file. Each kit exports from its own origin.
    body(name, width, bounds, store, at)
    handles = [door(kit, hinge, leaf, side, at=at, **extra) for kit, hinge, side, leaf, extra in doors]
    # One marker per door in the body frame, read by make.py.
    section(name + "_Hinges", name + "_Hinges", (at, 0, 0))
    for (kit, hinge, side, leaf, extra), handle in zip(doors, handles):
        ob = object_at("Hinge " + kit, (hinge[0], hinge[1], hinge[2] + T))
        ob.empty_display_type = "SINGLE_ARROW"
        ob["door"] = kit
        # Opening turns the hinge frame by this sign about +Y.
        ob["swing"] = -1.0 if side < 0 else 1.0
        ob["handle"] = handle
        ob["limit"] = OPEN


build("WardrobePair", 1.46, ["hang"], 0.0)
build("WardrobeTriple", 2.3, ["hang", "shelves", "hang"], 2.6)
build("PressPair", 1.46, ["shelves"], 5.4)
build("PressTriple", 2.3, ["shelves", "shelves", "shelves"], 8.0)
save("Wardrobes.blend", 9.0, (4.0, 1.2, 0))
