"""Repair bay fittings for Rook Fuel: two-post lift, workbench, tool cabinet and tyres."""

from math import cos, pi, sin

from mathutils import Matrix, Vector

from blendkit import block, decal, frame, lathe, rounded, solid, spline, sweep
from brands import rect

blue = ("enamel", (0.09, 0.668, 0.694))
yellow = ("enamel", (1.76, 1.085, 0.196))
red = ("enamel", (1.446, 0.193, 0.128))
dark = ("enamel", (0.127, 0.155, 0.156))
grey = ("enamel", (0.409, 0.439, 0.431))
black = ("enamel", (0.063, 0.077, 0.078))
rubber = ("enamel", (0.042, 0.047, 0.05))
metal = ("steel", (0.731, 0.774, 0.816))
chrome = ("ivory", (0.779, 0.821, 0.838))
wood = ("barnwood", (0.993, 0.891, 0.736))


def bar(label, spec, a, b, w, d, r=0.01, seg=2):
    """Rounded box running from a to b."""
    a, b = Vector(a), Vector(b)
    y = (b - a).normalized()
    x = y.cross(Vector((0, 1, 0)) if abs(y.y) < 0.99 else Vector((1, 0, 0))).normalized()
    rot = Matrix((x, y, x.cross(y))).transposed()
    return rounded(label, spec, (a + b) / 2, (w, (b - a).length, d), r, seg, rot=rot)


def column(i):
    """One post of the lift. The open channel and the carriage face the bay centre (-i in X)."""
    rounded("Baseplate", metal, (0, 0.016, 0), (0.64, 0.032, 0.85), 0.008, 2)
    for x in (-0.24, 0.24):
        for z in (-0.34, 0.34):
            lathe("Anchor bolt", metal, (x, 0.032, z), (x, 0.06, z), [(0, 0.022), (0.4, 0.022), (0.5, 0.012), (1, 0.01)], 6)
    rounded("Lift column", blue, (i * 0.16, 1.98, 0), (0.04, 3.9, 0.42), 0.012, 2, lm=0.644)
    for z in (-0.19, 0.19):
        rounded("Lift column", blue, (i * 0.02, 1.98, z), (0.32, 3.9, 0.04), 0.012, 2, lm=0.644)
    block("Safety rack", metal, (i * 0.125, 1.6, 0), (0.03, 2.6, 0.08))
    for j in range(24):
        block("Rack tooth", dark, (i * 0.108, 0.42 + j * 0.1, 0), (0.008, 0.02, 0.07))
    rounded("Carriage", yellow, (-i * 0.04, 0.98, 0), (0.24, 1.1, 0.33), 0.02, 2)
    decal(rect("caution"), i * 0.02, 1.99, 0.2105, 0.27, 0.125, name="Caution")
    # Telescoping swing arms with screw pads.
    for s in (-1, 1):
        pivot = Vector((-i * 0.14, 0.45, s * 0.13))
        pad = Vector((-0.923 * i, 0.45, s * 1.281))
        mid = pivot.lerp(pad, 0.58)
        bar("Lift arm", yellow, pivot, mid, 0.15, 0.11, 0.015)
        bar("Arm extension", yellow, mid - (pad - pivot).normalized() * 0.08, pad, 0.11, 0.085, 0.012)
        lathe("Arm pin", metal, pivot - Vector((0, 0.08, 0)), pivot + Vector((0, 0.08, 0)), [(0, 0.035), (1, 0.035)], 10)
        lathe("Pad screw", metal, pad + Vector((0, 0.03, 0)), pad + Vector((0, 0.17, 0)), [(0, 0.03), (1, 0.03)], 10)
        lathe("Lift pad", rubber, pad + Vector((0, 0.17, 0)), pad + Vector((0, 0.21, 0)),
              [(0, 0.07), (0.7, 0.075), (1, 0.07)], 16)
    solid((-0.457 * i, 0.28, 0), (1.206, 0.56, 2.81))


def power_unit():
    """Motor and reservoir bolted to the outside of the +X post."""
    rounded("Motor", grey, (0.32, 1.45, -0.1), (0.16, 0.34, 0.2), 0.025, 3)
    lathe("Reservoir", black, (0.32, 1.08, -0.1), (0.32, 1.28, -0.1), [(0, 0.07), (0.9, 0.07), (1, 0.055)], 14)
    lathe("Filler", metal, (0.32, 1.62, -0.1), (0.32, 1.66, -0.1), [(0, 0.02), (1, 0.02)], 8)
    rounded("Switch box", black, (0.28, 1.4, 0.13), (0.06, 0.16, 0.12), 0.012, 2)
    hose = spline([(0.25, 1.2, -0.1), (0.21, 1.3, -0.12), (0.2, 2.2, -0.12), (0.2, 3.95, -0.12)], 0.08)
    sweep("Hydraulic hose", black, hose, 0.012, 8)


def lift(centre=(8.49, 0, -9.456), half=1.789):
    for i in (-1, 1):
        with frame(centre[0] + half * i, 0, centre[2]):
            column(i)
            if i > 0:
                power_unit()
    rounded("Lift rail", metal, (centre[0], 4.12, centre[2]), (2 * half + 0.39, 0.29, 0.38), 0.02, 2)
    sweep("Equaliser cable", black, [(centre[0] - half, 3.95, centre[2] + 0.14), (centre[0] + half, 3.95, centre[2] + 0.14)], 0.008, 6)


def workbench(x, z, length=5.21, depth=1.308):
    """Steel-framed bench with a timber top, under-shelf, drawer pedestal and vice."""
    top = 1.118
    rounded("Bench", wood, (x, top, z), (length + 0.29, 0.107, depth + 0.11), 0.01, 2, lm=0.86)
    for lx in (-length / 2 + 0.06, 0, length / 2 - 0.06):
        for lz in (-depth / 2 + 0.05, depth / 2 - 0.05):
            rounded("Bench leg", dark, (x + lx, 0.53, z + lz), (0.06, 1.06, 0.06), 0.008, 2)
    for y in (0.16, 1.03):
        for lz in (-depth / 2 + 0.05, depth / 2 - 0.05):
            rounded("Bench rail", dark, (x, y, z + lz), (length - 0.06, 0.05, 0.04), 0.006, 1)
    rounded("Under shelf", metal, (x, 0.2, z), (length - 0.1, 0.02, depth - 0.12), 0.006, 1)
    # Drawer pedestal at the right-hand end.
    px = x + length / 2 - 0.42
    rounded("Pedestal", red, (px, 0.6, z + 0.02), (0.62, 0.84, depth - 0.16), 0.015, 2)
    for j in range(4):
        y = 0.3 + j * 0.2
        rounded("Drawer", red, (px, y, z + depth / 2 - 0.06), (0.56, 0.17, 0.02), 0.006, 2)
        sweep("Drawer pull", chrome, [(px - 0.12, y + 0.04, z + depth / 2 - 0.04), (px + 0.12, y + 0.04, z + depth / 2 - 0.04)], 0.008, 6)
    # Bench vice on the left end.
    vx, vz = x - length / 2 + 0.32, z + depth / 2 - 0.05
    rounded("Vice body", blue, (vx, top + 0.12, vz - 0.12), (0.16, 0.14, 0.26), 0.012, 2)
    rounded("Vice jaw", blue, (vx, top + 0.13, vz + 0.06), (0.17, 0.12, 0.05), 0.01, 2)
    rounded("Vice jaw", blue, (vx, top + 0.13, vz - 0.27), (0.17, 0.12, 0.05), 0.01, 2)
    lathe("Vice screw", metal, (vx, top + 0.1, vz + 0.06), (vx, top + 0.1, vz + 0.18), [(0, 0.016), (1, 0.016)], 8)
    lathe("Vice handle", metal, (vx - 0.15, top + 0.1, vz + 0.17), (vx + 0.15, top + 0.1, vz + 0.17),
          [(0, 0.016), (0.06, 0.009), (0.94, 0.009), (1, 0.016)], 8)
    solid((x, 0.585, z), (length + 0.29, 1.17, depth + 0.11))


def oil(x, y, z, h, spec):
    """A plastic oil bottle with a handle."""
    rounded("Oil bottle", spec, (x, y + h / 2, z), (0.1, h, 0.075), 0.02, 2)
    lathe("Oil cap", black, (x + 0.02, y + h, z), (x + 0.02, y + h + 0.03, z), [(0, 0.017), (1, 0.017)], 8)
    sweep("Oil handle", spec, [(x - 0.04, y + h * 0.95, z), (x - 0.055, y + h * 0.8, z), (x - 0.04, y + h * 0.6, z)], 0.008, 6)


def tool_cabinet(x, z, w=1.666, h=1.424, d=0.787):
    with frame(x, 0, z):
        rounded("Tool cabinet", red, (0, 0.09 + h / 2, 0), (w, h, d), 0.025, 3, lm=0.623)
        rounded("Cabinet top", rubber, (0, 0.09 + h + 0.006, 0), (w + 0.01, 0.012, d + 0.01), 0.004, 1)
        for j in range(7):
            y = 0.27 + j * 0.173
            rounded("Drawer", red, (0, y, d / 2 + 0.008), (w - 0.09, 0.155, 0.016), 0.006, 2)
            sweep("Pull", chrome, [(-w * 0.38, y + 0.045, d / 2 + 0.03), (w * 0.38, y + 0.045, d / 2 + 0.03)], 0.009, 6)
        for sx in (-1, 1):
            for sz in (-1, 1):
                p = Vector((sx * (w / 2 - 0.09), 0.05, sz * (d / 2 - 0.09)))
                block("Castor plate", metal, p + Vector((0, 0.035, 0)), (0.08, 0.01, 0.08))
                lathe("Castor", rubber, p - Vector((0.018, 0, 0)), p + Vector((0.018, 0, 0)), [(0, 0.045), (1, 0.045)], 12)
        side = [(w / 2 + 0.005, 0.95, -0.2), (w / 2 + 0.06, 0.95, -0.17), (w / 2 + 0.06, 0.95, 0.17), (w / 2 + 0.005, 0.95, 0.2)]
        sweep("Cabinet handle", chrome, spline(side, 0.03), 0.012, 8)
        solid((0, 0.09 + h / 2, 0), (w, h, d))


def tyres(count):
    """A loose stack of truck tyres, about 0.9 m across."""
    profile = [(0, 0.25), (0.05, 0.33), (0.15, 0.42), (0.5, 0.452), (0.85, 0.42), (0.95, 0.33), (1, 0.25)]
    for j in range(count):
        y = 0.257 * j
        lathe("Tyre", rubber, (0, y, 0), (0, y + 0.249, 0), profile, 32, caps=(False, False))
        lathe("Tyre bore", ("enamel", (0.017, 0.016, 0.023)), (0, y + 0.03, 0), (0, y + 0.22, 0), [(0, 0.249), (1, 0.249)], 24)
    solid((0, 0.429, 0), (0.858, 0.883, 0.858))


def compressor(w=1.233, h=1.38, d=0.773):
    """Forecourt air compressor with a gauge, a coiled hose on a reel and the chuck in a holster."""
    cream = ("enamel", (1.11, 1.035, 0.876))
    front = d / 2
    rounded("Air plinth", ("slab", (1.0, 1.0, 1.0)), (0, 0.03, 0), (w + 0.08, 0.06, d + 0.08), 0.01, 1)
    rounded("Compressor", cream, (0, 0.06 + h / 2, 0), (w, h, d), 0.045, 3, lm=0.737)
    block("Lid seam", dark, (0, 1.3, 0), (w + 0.002, 0.008, d + 0.002))
    decal(rect("air"), -0.2, 1.12, front + 0.001, 0.6, 0.4, name="Air sign")
    # Pressure gauge and the plus and minus buttons.
    lathe("Gauge bezel", chrome, (0.33, 1.16, front), (0.33, 1.16, front + 0.035), [(0, 0.105), (0.7, 0.105), (1, 0.09)], 20)
    block("Gauge face", ("enamel", (1.05, 1.03, 0.95)), (0.33, 1.16, front + 0.0352), (0.15, 0.15, 0.001))
    block("Needle", ("enamel", (1.3, 0.1, 0.08)), (0.31, 1.18, front + 0.037), (0.008, 0.09, 0.002), rot=Matrix.Rotation(0.7, 3, "Z"))
    for x, spec in ((0.26, ("enamel", (0.2, 0.7, 0.25))), (0.4, ("enamel", (1.3, 0.12, 0.1)))):
        lathe("Button", spec, (x, 0.98, front), (x, 0.98, front + 0.025), [(0, 0.03), (0.8, 0.03), (1, 0.024)], 12)
    # Vent grilles on the front and the left side.
    for i in range(7):
        block("Vent", dark, (-0.3, 0.24 + i * 0.045, front + 0.004), (0.44, 0.012, 0.006), rot=Matrix.Rotation(-0.62, 3, "X"))
    block("Vent back", ("enamel", (0.03, 0.035, 0.037)), (-0.3, 0.375, front + 0.001), (0.46, 0.33, 0.002))
    for i in range(9):
        block("Vent", dark, (-w / 2 - 0.004, 0.3 + i * 0.07, 0), (0.006, 0.014, 0.5), rot=Matrix.Rotation(0.62, 3, "Z"))
    # Hose reel with the hose coiled flat against the cabinet.
    hub = Vector((0.24, 0.6, front))
    lathe("Reel hub", metal, hub, hub + Vector((0, 0, 0.07)), [(0, 0.11), (0.85, 0.11), (1, 0.06)], 16)
    coil = []
    turns = 3.4
    for i in range(int(turns * 24) + 1):
        t = 2 * pi * i / 24
        rad = 0.125 + 0.031 * t / (2 * pi)
        coil.append(hub + Vector((rad * cos(t), rad * sin(t), 0.045)))
    tail = spline([coil[-1], coil[-1] + Vector((0.04, -0.12, 0.02)), (0.5, 0.2, front + 0.12), (0.62, 0.16, front + 0.06),
                   (0.66, 0.5, 0.25), (0.656, 0.86, 0.2)], 0.035)
    sweep("Air hose", rubber, coil + tail[1:], 0.013, 8, up=(0, 0, 1))
    rounded("Holster", black, (w / 2 + 0.03, 0.93, 0.2), (0.06, 0.12, 0.08), 0.012, 2)
    lathe("Tyre chuck", chrome, (0.656, 0.86, 0.2), (0.656, 1.0, 0.2), [(0, 0.016), (0.5, 0.016), (0.6, 0.012), (1, 0.01)], 10)
    solid((0, 0.06 + h / 2, 0), (w, h, d))
