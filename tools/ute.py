"""Single-cab 4x4 ute parked in the Rook Fuel yard. Built in the truck's own frame:
X across (driver on -X, right-hand drive), Y up from the ground, front towards +Z."""

from math import asin, cos, pi, sin, sqrt

from mathutils import Matrix, Vector

import blendkit as k
from blendkit import block, decal, frame, lathe, part, rounded, smooth, solid, spline, sweep
from brands import rect

faded = ("enamel", (0.334, 0.701, 0.624))
black = ("enamel", (0.063, 0.077, 0.078))
plastic = ("enamel", (0.12, 0.125, 0.122))
rubber = ("enamel", (0.042, 0.047, 0.05))
white = ("enamel", (1.02, 1.0, 0.92))
amber = ("enamel", (1.7, 0.78, 0.14))
tail = ("enamel", (1.25, 0.09, 0.065))
vinyl = ("hide", (0.42, 0.37, 0.33))
metal = ("steel", (0.731, 0.774, 0.816))
rust = ("steel", (1.09, 0.718, 0.464))
chrome = ("ivory", (0.779, 0.821, 0.838))
lamp = ("ivory", (1.08, 1.06, 0.98))
glass = ("pane", (1.0, 1.0, 1.0))

WHEELS = (1.6, -1.55)
ARCH = 0.44
HUB = 0.4


def ring(wb, wt, yb, yt, rt, rb, n=4):
    """Rounded trapezoid, anticlockwise seen from the front."""
    h = yt - yb
    rt, rb = min(rt, h / 2, wt), min(rb, h / 2, wb)
    centres = [(wt - rt, yt - rt, rt, 0), (rt - wt, yt - rt, rt, 1), (rb - wb, yb + rb, rb, 2), (wb - rb, yb + rb, rb, 3)]
    pts = []
    for cx, cy, r, q in centres:
        for i in range(n + 1):
            a = pi / 2 * (q + i / n)
            pts.append((cx + r * cos(a), cy + r * sin(a)))
    return pts


def hull(label, spec, sections):
    """Loft rounded sections (z, ring points) along +Z, capped at both ends."""
    repeat = k.repeats.get(spec[0], 1)
    count = len(sections[0][1])
    verts, uvs, faces = [], [], []
    for i, (z, pts) in enumerate(sections):
        around = 0.0
        for j in range(count + 1):
            x, y = pts[j % count]
            if j:
                px, py = pts[j - 1]
                around += sqrt((x - px) ** 2 + (y - py) ** 2)
            verts.append((x, y, z))
            uvs.append((around / repeat, z / repeat))
            if i and j < count:
                q = (i - 1) * (count + 1) + j
                faces.append((q, q + 1, q + count + 2, q + count + 1))
    for i in (0, len(sections) - 1):
        start = len(verts)
        z, pts = sections[i]
        for x, y in pts:
            verts.append((x, y, z))
            uvs.append((x / repeat, y / repeat))
        verts.append((0, sum(p[1] for p in pts) / count, z))
        uvs.append((0, 0))
        for j in range(count):
            a, b = start + j, start + (j + 1) % count
            faces.append((a, b, start + count) if i else (b, a, start + count))
    return smooth(part(label, spec, verts, faces, uv=uvs), 0.95)


def underside(z):
    """Sill height, raised over the wheel arches."""
    for c in WHEELS:
        if abs(z - c) < ARCH:
            return max(0.56, HUB + sqrt(ARCH**2 - (z - c) ** 2))
    return 0.56


def body():
    # Each entry: z, half width at the sill, half width on top, top height, shoulder radius.
    def top(z):
        if z > 2.3:
            t = (z - 2.3) / 0.07
            return 0.92 - 0.06 * t, 0.86 - 0.06 * t, 1.06 - 0.09 * t, 0.12
        if z > 1.05:
            t = (z - 1.05) / 1.25
            return 0.92, 0.9, 1.158 - 0.098 * t * t, 0.1
        if z > 0.95:
            return 0.92, 0.9, 1.16, 0.06
        if z > -0.7:
            return 0.92, 0.92, 0.66, 0.02
        if z > -0.79:
            return 0.92, 0.91, 1.17, 0.03
        if z > -2.32:
            return 0.92, 0.92, 0.9, 0.02
        return 0.91, 0.91, 0.9 + (z + 2.32), 0.04

    zs = {round(-2.37 + 0.08 * i, 4) for i in range(60) if -2.37 + 0.08 * i <= 2.37}
    zs |= {-2.37, 2.37, -2.32, 2.3, 2.34}
    for c in WHEELS:
        zs |= {round(c + ARCH * sin(pi / 2 * i / 8), 4) for i in range(-8, 9)}
    for edge in (0.95, -0.7, -0.79, 1.05):
        zs |= {edge - 0.0006, edge + 0.0006}
    sections = []
    for z in sorted(zs):
        wb, wt, yt, rt = top(z)
        yb = underside(z)
        if abs(z) > 2.3:
            yb = 0.56 + (abs(z) - 2.3) * 0.6
        sections.append((z, ring(wb, wt, yb, yt, rt, 0.04)))
    hull("Body", faded, sections)
    # Rolled lips around both wheel arches.
    for c in WHEELS:
        for s in (-1, 1):
            t0 = asin((0.56 - HUB) / ARCH)
            arc = []
            for i in range(19):
                t = pi - t0 - i / 18 * (pi - 2 * t0)
                arc.append((s * 0.915, HUB + ARCH * sin(t), c + ARCH * cos(t)))
            sweep("Arch lip", faded, arc, 0.024, 8, up=(1, 0, 0))


def cab():
    for s in (-1, 1):
        # Front quarter, door and the narrow panel behind it, with shut lines between.
        for z0, z1, name in [(0.556, 0.95, "Front quarter"), (-0.578, 0.55, "Door"), (-0.7, -0.584, "Rear quarter")]:
            rounded(name, faded, (s * 0.895, 0.882, (z0 + z1) / 2), (0.05, 0.564, z1 - z0), 0.012, 2)
        block("Door card", plastic, (s * 0.866, 0.9, -0.014), (0.008, 0.5, 1.08))
        rounded("Door handle", black, (s * 0.925, 1.09, -0.46), (0.022, 0.032, 0.14), 0.008, 2)
        lathe("Door lock", chrome, (s * 0.92, 1.09, -0.36), (s * 0.932, 1.09, -0.36), [(0, 0.013), (1, 0.011)], 10)
        rounded("Belt moulding", chrome, (s * 0.905, 1.171, 0.125), (0.034, 0.012, 1.65), 0.005, 2)
        # A pillar, roof rail and rear pillar in one sweep.
        rail = spline([(s * 0.865, 1.165, 0.94), (s * 0.8, 1.47, 0.62), (s * 0.748, 1.772, 0.3),
                       (s * 0.74, 1.792, 0.2), (s * 0.74, 1.8, -0.2), (s * 0.744, 1.79, -0.5),
                       (s * 0.76, 1.762, -0.585), (s * 0.82, 1.47, -0.645), (s * 0.874, 1.168, -0.69)], 0.04)
        sweep("Pillar", faded, rail, 0.033, 10, squash=0.75, up=(1, 0, 0))
        sweep("Door frame", black, [(s * 0.876, 1.17, -0.578), (s * 0.81, 1.47, -0.545), (s * 0.746, 1.762, -0.512)], 0.011, 6)
        pane = part("Side glass", glass, [(s * 0.873, 1.176, 0.9), (s * 0.873, 1.176, -0.67), (s * 0.744, 1.76, -0.57),
                                          (s * 0.744, 1.76, 0.33)], [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)])
        pane["cast"] = False
        # Mirror on a short arm.
        block("Mirror arm", black, (s * 0.96, 1.25, 0.86), (0.13, 0.025, 0.03), 0.006)
        rounded("Mirror", black, (s * 1.035, 1.3, 0.86), (0.05, 0.17, 0.12), 0.015, 2)
        block("Mirror glass", chrome, (s * 1.035, 1.3, 0.799), (0.035, 0.15, 0.003))
    rounded("Roof", faded, (0, 1.795, -0.15), (1.5, 0.04, 0.93), 0.02, 2)
    # Back of the cab with the rear window.
    tilt = Matrix.Rotation(0.13, 3, "X")
    for x, y, w, h in [(-0.7, 1.47, 0.32, 0.62), (0.7, 1.47, 0.32, 0.62), (0, 1.74, 1.08, 0.08), (0, 1.21, 1.08, 0.09)]:
        rounded("Back panel", faded, (x, y, -0.69 + (y - 1.165) * 0.13), (w, h, 0.04), 0.01, 2, rot=tilt)
    for pts, name in [
        ([(-0.83, 1.18, 0.925), (0.83, 1.18, 0.925), (0.715, 1.765, 0.315), (-0.715, 1.765, 0.315)], "Windscreen"),
        ([(0.54, 1.255, -0.678), (-0.54, 1.255, -0.678), (-0.54, 1.7, -0.62), (0.54, 1.7, -0.62)], "Rear glass"),
    ]:
        part(name, glass, pts, [(0, 1, 2, 3)])["cast"] = False
    for x in (-0.3, 0.22):
        sweep("Wiper", black, [(x - 0.26, 1.19, 0.905), (x, 1.2, 0.897), (x + 0.22, 1.212, 0.888)], 0.007, 5)
    sweep("Aerial", metal, [(0.86, 1.18, 0.93), (0.9, 1.6, 0.86), (0.94, 1.95, 0.8)], 0.0035, 5)


def interior():
    block("Floor mat", rubber, (0, 0.668, 0.12), (1.7, 0.012, 1.6))
    block("Seat frame", black, (0, 0.72, -0.26), (1.42, 0.1, 0.44))
    rounded("Bench seat", vinyl, (0, 0.84, -0.25), (1.52, 0.15, 0.52), 0.05, 3)
    rounded("Seat back", vinyl, (0, 1.2, -0.49), (1.52, 0.6, 0.13), 0.05, 3, rot=Matrix.Rotation(-0.2, 3, "X"))
    for x in (-0.42, 0.42):
        rounded("Headrest", vinyl, (x, 1.56, -0.57), (0.26, 0.17, 0.09), 0.035, 3)
    rounded("Dash", plastic, (0, 1.1, 0.83), (1.74, 0.2, 0.24), 0.04, 3)
    rounded("Dash top", plastic, (0, 1.2, 0.86), (1.72, 0.04, 0.2), 0.018, 2, rot=Matrix.Rotation(0.22, 3, "X"))
    rounded("Instrument hood", plastic, (-0.42, 1.235, 0.79), (0.42, 0.1, 0.17), 0.03, 3)
    for x in (-0.52, -0.32):
        lathe("Gauge", chrome, (x, 1.17, 0.708), (x, 1.17, 0.7), [(0, 0.06), (1, 0.06)], 16)
        block("Gauge face", black, (x, 1.17, 0.699), (0.1, 0.1, 0.001))
    rounded("Glovebox", plastic, (0.42, 1.04, 0.705), (0.42, 0.14, 0.02), 0.008, 2)
    # Right-hand drive. The wheel leans back towards the seat.
    hub = Vector((-0.42, 1.27, 0.53))
    n = Vector((0, 0.42, -0.91)).normalized()
    u = Vector((1, 0, 0))
    v = n.cross(u).normalized()
    rim = [hub + 0.19 * (u * cos(2 * pi * i / 28) + v * sin(2 * pi * i / 28)) for i in range(29)]
    sweep("Steering wheel", black, rim, 0.017, 8, caps=(False, False))
    for a in (0.0, pi, -pi / 2):
        tip = hub + 0.185 * (u * cos(a) + v * sin(a))
        sweep("Spoke", black, [hub, tip], 0.012, 6, squash=0.5)
    lathe("Wheel boss", black, hub - n * 0.01, hub + n * 0.04, [(0, 0.055), (0.7, 0.055), (1, 0.04)], 14)
    lathe("Column", black, hub - n * 0.04, Vector((-0.42, 1.1, 0.8)), [(0, 0.032), (1, 0.038)], 10)
    lathe("Gear lever", metal, (0.02, 0.67, 0.46), (0.0, 1.0, 0.38), [(0, 0.06), (0.06, 0.02), (0.12, 0.012), (1, 0.01)], 10)
    lathe("Gear knob", black, (0.0, 0.995, 0.381), (0.0, 1.06, 0.365), [(0, 0.02), (0.3, 0.03), (0.8, 0.028), (1, 0.0)], 12)
    rounded("Rear-view mirror", black, (0, 1.68, 0.37), (0.22, 0.065, 0.03), 0.012, 2)
    block("Mirror stalk", black, (0, 1.74, 0.335), (0.02, 0.1, 0.02))
    for x in (-0.42, 0.42):
        rounded("Sun visor", plastic, (x, 1.755, 0.26), (0.5, 0.015, 0.16), 0.006, 2)


def front():
    rounded("Grille", black, (0, 0.865, 2.37), (1.06, 0.25, 0.03), 0.01, 2)
    for i in range(4):
        rounded("Grille bar", chrome, (0, 0.78 + i * 0.056, 2.388), (1.02, 0.014, 0.012), 0.004, 1)
    for s in (-1, 1):
        rounded("Headlight bezel", chrome, (s * 0.69, 0.875, 2.36), (0.3, 0.2, 0.045), 0.012, 2)
        rounded("Headlight", lamp, (s * 0.69, 0.875, 2.384), (0.26, 0.16, 0.01), 0.004, 1)
        rounded("Indicator", amber, (s * 0.69, 0.725, 2.36), (0.26, 0.06, 0.035), 0.008, 2)
    # Steel bull bar with a centre hoop and wings around the lights.
    rounded("Bull bar", metal, (0, 0.64, 2.45), (1.92, 0.19, 0.17), 0.035, 3)
    decal(rect("plate"), 0, 0.64, 2.5355, 0.46, 0.153, name="Front plate")
    hoop = spline([(-0.4, 0.73, 2.5), (-0.4, 1.0, 2.505), (-0.36, 1.1, 2.5), (0.36, 1.1, 2.5), (0.4, 1.0, 2.505), (0.4, 0.73, 2.5)], 0.05)
    sweep("Bull bar hoop", metal, hoop, 0.028, 10)
    for s in (-1, 1):
        wing = spline([(s * 0.5, 0.73, 2.5), (s * 0.52, 0.98, 2.495), (s * 0.6, 1.04, 2.48), (s * 0.86, 1.02, 2.43),
                       (s * 0.94, 0.9, 2.37), (s * 0.95, 0.73, 2.33)], 0.05)
        sweep("Bull bar wing", metal, wing, 0.026, 10)
        sweep("Bull bar stay", metal, [(s * 0.38, 0.92, 2.5), (s * 0.5, 0.92, 2.5)], 0.016, 8)


def rear():
    for s in (-1, 1):
        rounded("Tub side", faded, (s * 0.8975, 1.04, -1.555), (0.045, 0.37, 1.51), 0.012, 2)
        sweep("Tub rail", faded, [(s * 0.9, 1.226, -2.31), (s * 0.9, 1.226, -0.8)], 0.024, 10)
        rounded("Wheel tub", faded, (s * 0.72, 0.99, WHEELS[1]), (0.32, 0.2, 0.9), 0.04, 3)
        rounded("Tail light", tail, (s * 0.875, 1.01, -2.336), (0.1, 0.2, 0.04), 0.01, 2)
        rounded("Tail light", amber, (s * 0.875, 1.155, -2.336), (0.1, 0.07, 0.04), 0.01, 2)
        lathe("Tie-down", metal, (s * 0.875, 1.2, -0.95), (s * 0.86, 1.2, -0.95), [(0, 0.02), (1, 0.02)], 8)
    rounded("Tub front", faded, (0, 1.04, -0.81), (1.84, 0.37, 0.04), 0.012, 2)
    block("Tub liner", black, (0, 0.906, -1.555), (1.66, 0.012, 1.48))
    for i in range(7):
        block("Liner rib", plastic, (-0.66 + i * 0.22, 0.918, -1.555), (0.05, 0.014, 1.44))
    rounded("Tailgate", faded, (0, 1.06, -2.333), (1.76, 0.34, 0.05), 0.012, 2)
    rounded("Tailgate handle", black, (0, 1.16, -2.362), (0.24, 0.045, 0.02), 0.008, 2)
    lathe("Fuel cap", chrome, (-0.92, 1.03, -0.98), (-0.934, 1.03, -0.98), [(0, 0.055), (1, 0.05)], 14)
    rounded("Rear bumper", black, (0, 0.62, -2.41), (1.84, 0.16, 0.14), 0.025, 2)
    with frame(0, 0, 0, pi):
        decal(rect("plate"), 0, 0.62, 2.4805, 0.46, 0.153, name="Rear plate")
    block("Tow tongue", metal, (0, 0.53, -2.56), (0.07, 0.06, 0.26), 0.008)
    lathe("Tow ball", chrome, (0, 0.56, -2.64), (0, 0.66, -2.64), [(0, 0.025), (0.3, 0.02), (0.55, 0.026), (0.8, 0.022), (1, 0.0)], 12)


def running_gear():
    for s in (-1, 1):
        block("Chassis rail", black, (s * 0.42, 0.48, -0.1), (0.08, 0.14, 4.3))
        for c in WHEELS:
            a, b = Vector((s * 0.668, HUB - 0.01, c)), Vector((s * 0.925, HUB - 0.01, c))
            tyre = [(0, 0.22), (0.03, 0.3), (0.08, 0.358), (0.17, 0.384), (0.5, 0.39), (0.83, 0.384), (0.92, 0.358),
                    (0.97, 0.3), (1, 0.225)]
            lathe("Tyre", rubber, a, b, tyre, 32, caps=(False, False))
            lathe("Rim", white, a.lerp(b, 0.05), a.lerp(b, 0.885), [(0, 0.214), (0.94, 0.214), (1, 0.222)], 24)
            lathe("Hubcap", chrome, a.lerp(b, 0.885), a.lerp(b, 1.02), [(0, 0.11), (0.4, 0.105), (0.8, 0.075), (1, 0.0)], 16)
            face_x = s * (0.668 + 0.257 * 0.885 + 0.001)
            for i in range(6):
                t = 2 * pi * i / 6 + pi / 6
                block("Rim slot", black, (face_x, HUB - 0.01 + 0.155 * sin(t), c + 0.155 * cos(t)), (0.003, 0.045, 0.045))
            block("Mud flap", rubber, (s * 0.8, 0.3, c - 0.5), (0.28, 0.36, 0.012))
    for c in WHEELS:
        lathe("Axle", black, (-0.68, HUB - 0.01, c), (0.68, HUB - 0.01, c), [(0, 0.045), (1, 0.045)], 10)
        lathe("Differential", black, (0, HUB - 0.01, c - 0.16), (0, HUB - 0.01, c + 0.12),
              [(0, 0.0), (0.15, 0.09), (0.45, 0.14), (0.75, 0.12), (1, 0.06)], 14, up=(1, 0, 0))
    block("Sump", black, (0, 0.47, 1.0), (0.7, 0.18, 0.7))
    pipe = spline([(0.3, 0.47, 0.9), (0.3, 0.47, -1.2), (0.32, 0.47, -2.0), (0.42, 0.45, -2.35), (0.44, 0.45, -2.46)], 0.12)
    sweep("Exhaust", rust, pipe, 0.025, 10)


def ute():
    body()
    cab()
    interior()
    front()
    rear()
    running_gear()
    solid((0, 0.85, 0), (2.07, 1.7, 5.04))
