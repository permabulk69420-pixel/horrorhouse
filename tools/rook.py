"""Blender source builder for Rook Fuel. The saved collections can also be edited directly."""

import sys
from math import sin, cos, pi
from pathlib import Path
from random import Random
import bpy
from mathutils import Vector, Matrix

sys.path.insert(0, str(Path.cwd() / "tools"))
from blendkit import section, frame, part, block, beam, roundbar, ring, object_at, solid, save
from brands import rect

r = Random(428)
u = r.uniform
white = (1.0, 1.0, 1.0)
cream = ("enamel", (1.11, 1.035, 0.876))
red = ("enamel", (1.446, 0.193, 0.128))
blue = ("enamel", (0.09, 0.668, 0.694))
dark = ("enamel", (0.127, 0.155, 0.156))
black = ("enamel", (0.063, 0.077, 0.078))
grey = ("enamel", (0.409, 0.439, 0.431))
metal = ("steel", (0.731, 0.774, 0.816))
rust = ("steel", (1.09, 0.718, 0.464))
yellow = ("enamel", (1.76, 1.085, 0.196))
chrome = ("ivory", (0.779, 0.821, 0.838))
tin = ("zinc", white)
cement = ("slab", white)
masonry = ("blockwork", (1.362, 1.364, 1.348))
wood = ("barnwood", (0.993, 0.891, 0.736))
glass = ("pane", white)
cold = (0.417, 0.905, 1.0)
gold = (1.0, 0.525, 0.204)
coral = (1.0, 0.075, 0.034)


def box(mat, x, y, z, w, h, d, name="Panel", b=0, lm=0.53, hit=False, rot=None):
    ob = block(name, mat, (x, y, z), (w, h, d), b, lm, hit, rot)
    if mat[0] in ("glow", "pane"):
        ob["cast"] = False
    return ob


def line(a, b, width, spec=dark, n=10, label="Pipe"):
    roundbar(a, b, width, spec, n=n, label=label)


def light(p, power, reach, tint=cold, glow=0.59, down=0.19):
    bulb = bpy.data.lights.new("Baked spill", "POINT")
    bulb.energy = 65 * power
    bulb.color = tint
    ob = object_at("Spill", p, bulb)
    ob["lamp"] = (power, reach, *tint, glow, down)


def label(txt, x, y, z, w, h, key="labels", tilt=0, lying=False, tint=white):
    a, b, c, d = rect(txt)
    points = [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)]
    uv = [(a, 1 - d), (c, 1 - d), (c, 1 - b), (a, 1 - b)]
    rot = Matrix.Rotation(tilt, 3, "Z")
    if lying:
        rot = Matrix.Rotation(-pi / 2, 3, "X") @ rot
    ob = part(txt.title(), (key, tint), points, [(0, 1, 2, 3)], (x, y, z), rot, uv=uv, lm=0.71)
    ob["cast"] = False


def conduit(path, radius, spec=black, name="Hose", sides=9):
    # Swept continuous profile, including the small radius turns at both ends.
    pts = list(map(Vector, path))
    verts, faces = [], []
    axis = Vector((0, 0, 1))
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if abs(axis.dot(t)) > 0.996:
            axis = Vector((1, 0, 0))
        v = t.cross(axis).normalized()
        axis = v.cross(t).normalized()
        for j in range(sides):
            a = j * 2 * pi / sides
            verts.append(p + radius * (axis * cos(a) + v * sin(a)))
            if i:
                k = (i - 1) * sides
                q = k + (j + 1) % sides
                faces.append((k + j, q, q + sides, k + j + sides))
    part(name, spec, verts, faces)


def batten(x, y, z, live=True, watts=4.8, tint=cold):
    with frame(x, y, z):
        box(metal, 0, 0.074, 0, 1.629, 0.099, 0.324, "Fluorescent tray", 0.024)
        for s in [-1, 1]:
            box(cream, s * 0.763, 0, 0, 0.074, 0.166, 0.296, "End cap", 0.016)
            box(("glow", tint) if live else grey, 0, 0, 0.076 * s, 1.483, 0.06, 0.058, "Tube", 0.019)
        if live:
            light((0, -0.079, 0), watts, 8.4, tint, 1.038, 0.647)


def placard(txt, x, y, z, w, h, key="labels", sides=False):
    depth = 0.391 if sides else 0.147
    box(dark, x, y, z, w + 0.112, h + 0.13, depth, "Sign tray", 0.036)
    for s in [1, -1] if sides else [1]:
        with frame(x, y, z, pi if s < 0 else 0):
            label(txt, 0, 0, depth * 0.5 + 0.005, w, h, key)


def pylon():
    # Narrow steel outriggers, a porcelain cabinet and two faces visible along the road.
    with frame(16.83, 0, 16.47, 1.29):
        box(cement, 0, 0.324, 0, 3.244, 0.648, 1.22, "Footing", 0.054, hit=True)
        for s in [-1, 1]:
            line((s * 0.922, 0.5, 0), (s * 0.922, 8.72, 0), 0.143, rust, 16)
            for y in [1.069, 1.439, 1.79]:
                line((s * 0.922, y, 0), (s * 0.922, y + 0.12, 0), 0.153, red, 16)
            solid((s * 0.922, 3.1, 0), (0.286, 6.2, 0.286))
        for h in [2.21, 5.91, 6.55]:
            box(metal, 0, h, 0, 3.06, 0.18, 0.193, "Rail")
        placard("price", 0, 4.236, 0, 3.04, 3.04, "electric", True)
        with frame(0, 7.856, 0, -0.013):
            placard("rook", 0, 0, 0, 5.943, 2.23, "electric", True)
            for s in [-1, 1]:
                box(chrome, 0, s * 1.182, 0, 6.092, 0.125, 0.396, "Rolled rim", 0.033)
                box(("glow", coral), 0, s * 1.184, 0.199, 5.814, 0.034, 0.02, "Edge light")
                box(red, s * 3.023, 0, 0, 0.133, 2.34, 0.406, "End piece", 0.06)
                light((0, -0.346, s * 0.347), 18.26, 12.34, coral, 1.27)
                light((0, -3.982, s * 0.291), 10.874, 8.967, cold, 0.548)
        with frame(-0.09, 6.251, 0.462, -0.093):
            placard("twenty", 0, 0, 0, 1.027, 1.018, "fault", True)
        # Low striped posts protect the base.
        for s in [-1, 1]:
            bollard(s * 1.64, 1.161)


def bollard(x, z):
    line((x, 0.034, z), (x, 1.02, z), 0.081, yellow, 12, "Bollard")
    for y in [0.71, 0.879]:
        line((x, y, z), (x, y + 0.073, z), 0.085, black, 12)
    line((x, 0, z), (x, 0.17, z), 0.13, metal, 14)
    solid((x, 0.536, z), (0.181, 1.072, 0.181))


def dispenser():
    box(metal, 0, 0.088, 0, 1.155, 0.176, 0.606, "Toe", 0.038)
    box(red, 0, 0.61, 0, 1.082, 1.026, 0.533, "Enamel pump", 0.051, 0.98, True)
    box(cream, 0, 1.45, 0, 1.179, 0.749, 0.604, "Head unit", 0.072, 0.96, True)
    box(dark, 0, 1.449, 0, 1.074, 0.644, 0.638, "Display surround", 0.038)
    box(cream, 0, 1.896, 0, 1.31, 0.166, 0.704, "Crown", 0.048)
    box(red, 0, 1.947, 0, 1.322, 0.089, 0.716, "Band", 0.026)
    for s in [-1, 1]:
        with frame(a=pi if s < 0 else 0):
            label("pump", 0, 0.648, 0.272, 0.909, 0.66)
            label("octane", -0.14, 1.505, 0.323, 0.578, 0.346, "electric", tint=(0.651, 0.812, 0.615))
            label("pay", 0.331, 1.501, 0.325, 0.262, 0.347, "electric")
            for j, spec in enumerate([yellow, blue, red]):
                box(spec, -0.339 + j * 0.188, 1.226, 0.341, 0.147, 0.078, 0.04, "Select", 0.012)
            box(black, 0.324, 1.192, 0.349, 0.268, 0.062, 0.08, "Receipt slot", 0.007)
            box(metal, 0, 0.227, 0.282, 0.853, 0.03, 0.017, "Seam")
            for i in range(7):
                box(black, 0.546, 0.613 + i * 0.052, 0, 0.012, 0.024, 0.279, "Louvre")
    for s in [-1, 1]:
        # Identical sculpted hose loops on both sides with opposite fittings.
        q = [
            (0.539, 1.79),
            (0.691, 1.79),
            (0.781, 1.741),
            (0.818, 1.646),
            (0.846, 1.327),
            (0.868, 0.89),
            (0.88, 0.404),
            (0.856, 0.248),
            (0.783, 0.18),
            (0.705, 0.175),
            (0.638, 0.242),
            (0.616, 0.344),
            (0.646, 0.634),
            (0.687, 0.91),
        ]
        conduit([(s * x, y, 0.083 * s) for x, y in q], 0.028)
        box(black, s * 0.553, 1.138, 0.084 * s, 0.148, 0.435, 0.187, "Cradle", 0.029)
        t = blue if s == 1 else yellow
        beam((s * 0.677, 0.847, 0.087 * s), (s * 0.764, 1.128, 0.087 * s), 0.084, 0.094, t, "Handle", 0.018)
        beam(
            (s * 0.755, 1.101, 0.087 * s),
            (s * 0.573, 1.286, 0.087 * s),
            0.107,
            0.123,
            t,
            "Hose head",
            0.038,
        )
        line((s * 0.641, 1.234, 0.087 * s), (s * 0.783, 1.333, 0.087 * s), 0.026, chrome)
        line((s * 0.778, 1.328, 0.087 * s), (s * 0.903, 1.342, 0.087 * s), 0.026, chrome)


section("Forecourt")
pylon()
with frame(-1.5, 0, 8.4):
    box(metal, 0, 5.422, 0, 21.763, 0.196, 12.28, "Roof deck", 0.036, 0.37)
    box(cream, 0, 5.242, 0, 21.73, 0.246, 12.25, "Soffit", 0.019, 0.48)
    # Deep fascia, hairline stainless lip and an intermittent length of turquoise light.
    for x, z, yaw, w in [
        (0, 6.141, 0, 21.94),
        (0, -6.141, pi, 21.94),
        (10.861, 0, pi / 2, 12.13),
        (-10.861, 0, -pi / 2, 12.13),
    ]:
        with frame(x, 0, z, yaw):
            box(red, 0, 5.195, 0, w, 1.024, 0.201, "Valance", 0.044, 0.68)
            for y, spec in [(4.661, metal), (5.724, cream), (4.83, blue)]:
                box(spec, 0, y, 0.041, w + 0.024, 0.092, 0.207, "Fascia trim", 0.016)
            for i in range(8):
                bright = i not in (1, 6)
                box(
                    ("glow", (0.26, 0.859, 0.949)) if bright else grey,
                    (i - 3.5) * w / 8,
                    4.84,
                    0.153,
                    w / 8 - 0.046,
                    0.041,
                    0.031,
                    "Strip light",
                    0.009,
                )
            for i in range(1, 8):
                box(rust, (i - 4) * w / 8, 5.271, 0.099, 0.038, 0.769, 0.033, "Joint")
            if yaw == 0 or yaw == pi / 2:
                label("wing", w * 0.292, 5.294, 0.136, 1.693, 0.757, "electric", tint=(0.967, 0.841, 0.732))
    for j in range(-5, 6):
        box(grey, j * 1.924, 5.107, 0, 0.043, 0.054, 12.045, "Soffit seam")
    for i, x in enumerate([-5.29, 5.29]):
        with frame(x, 0, 0):
            box(cement, 0, 0.062, 0, 1.5, 0.124, 8.846, "Island", 0.039, 0.82, True)
            box(cream, 0, 2.648, 0, 0.697, 5.161, 0.792, "Column", 0.035, 0.83, True)
            for y, h, spec in [(0.514, 1.0, red), (1.101, 0.098, blue), (4.638, 0.877, red)]:
                box(spec, 0, y, 0, 0.761, h, 0.843, "Cladding", 0.029)
            for s in [-1, 1]:
                bollard(0, s * 4.67)
                box(black, 0, 4.247, s * 0.481, 0.771, 0.849, 0.156, "Number box", 0.033)
                with frame(0, 4.247, s * 0.566, 0 if s > 0 else pi):
                    label("number" if i else "wing", 0, 0, 0, 0.69, 0.688 if i else 0.355, "electric")
                box(blue, 0.376 * s, 2.18, 0, 0.063, 0.761, 0.479, "Service panel", 0.026)
                with frame(0, 0.124, s * 2.513, pi * 0.5):
                    dispenser()
            for x0 in [-0.679, 0.679]:
                box(yellow, x0, 0.127, 0, 0.083, 0.011, 8.47, "Safety paint")
    for x, z, on in [
        (-8.17, 3.31, True),
        (-8.17, -3.34, False),
        (-2.01, 3.34, True),
        (-2.01, -3.34, True),
        (2.01, 3.34, True),
        (2.01, -3.34, False),
        (8.17, 3.34, True),
        (8.17, -3.34, False),
    ]:
        batten(x, 4.98, z, on, 18.43, (0.591, 0.933, 0.971))
    for x in [-8.016, 5.016]:
        light((x, 4.769, 6.46), 14.5, 10.3, coral, 0.365, 0.05)


def panel(x0, x1, z, h=4.56, spec=masonry, y=0):
    box(spec, (x0 + x1) / 2, y + h / 2, z, x1 - x0, h, 0.246, "Wall", lm=0.755, hit=True)


def window(x0, x1, z):
    w = x1 - x0
    panel(x0, x1, z, 0.579)
    panel(x0, x1, z, 1.437, y=3.123)
    box(glass, (x0 + x1) * 0.5, 1.853, z, w, 2.538, 0.015, "Window", hit=True)
    for y in [0.594, 2.587, 3.143]:
        box(dark, (x0 + x1) / 2, y, z, w, 0.084, 0.213, "Transom", 0.009)
    box(metal, (x0 + x1) / 2, 0.512, z, w, 0.098, 0.408, "Sill", 0.007)
    count = round(w / 1.613)
    for j in range(count + 1):
        box(dark, x0 + j * w / count, 1.86, z, 0.073, 2.666, 0.197, "Mullion", 0.008)


def door(x, z, w):
    # The outside leaf stays clear of the threshold.
    with frame(x + w * 0.5, 0, z, 1.865):
        with frame(-w * 0.5, 1.493, 0):
            for h, a in [(0.257, -1.315), (0.128, 1.372), (0.118, -0.283)]:
                box(grey, 0, a, 0, w, h, 0.107, "Door rail", 0.009)
            for s in [-1, 1]:
                box(grey, s * (w - 0.109) * 0.5, 0, 0, 0.104, 2.84, 0.112, "Stile", 0.008)
                line((-0.753, -0.516, s * 0.163), (-0.753, 0.146, s * 0.163), 0.021, chrome)
                for y in [-0.48, 0.107]:
                    line((-0.753, y, 0), (-0.753, y, s * 0.161), 0.018, chrome)
            box(glass, 0, 0, 0, w - 0.159, 2.668, 0.019, "Glass", hit=True)
            label("hours", 0.198, 0.24, 0.015, 0.379, 0.571)
            label("caution", -0.451, -0.283, 0.059, 0.48, 0.12)


section("Storefront")
box(("tile", (0.726, 0.703, 0.66)), -6, -0.069, -9.5, 18, 0.193, 11, "Shop tile", lm=0.946, hit=True)
box(cement, 8.5, -0.074, -9.5, 11, 0.198, 11, "Garage slab", lm=0.78, hit=True)
panel(-15, 14, -15)
with frame(-15, 0, -9.5, pi / 2):
    panel(-5.4, 5.4, 0)
with frame(14, 0, -9.5, pi / 2):
    panel(-5.4, 5.4, 0)
with frame(3, 0, -9.5, pi / 2):
    panel(-5.4, 2.468, 0)
    panel(4.214, 5.4, 0)
    panel(2.468, 4.214, 0, 1.915, y=2.645)
panel(-15, -13.978, -4)
window(-13.978, -5.15, -4)
panel(-5.15, -4.879, -4)
panel(-4.879, -2.847, -4, 1.429, y=3.131)
door(-3.863, -3.94, 1.971)
panel(-2.847, -2.566, -4)
window(-2.566, 1.58, -4)
panel(1.58, 5.119, -4)
panel(11.98, 14, -4)
panel(5.119, 11.98, -4, 0.869, y=3.691)
box(tin, -0.5, 4.729, -9.54, 29.76, 0.357, 11.682, "Flat roof", 0.032, 0.369)
box(cream, -6.017, 3.632, -9.513, 17.98, 0.139, 10.992, "Suspended ceiling", lm=0.663)
for i in range(14):
    box(grey, -14.146 + 1.242 * i, 3.559, -9.5, 0.019, 0.032, 10.86, "Ceiling grid")
for i in range(8):
    box(grey, -6, 3.553, -14.212 + 1.261 * i, 17.927, 0.023, 0.024, "Ceiling grid")
for j in range(3):
    box(grey, -9 + 8 * j, 5.061, -10, 2.56, 1.094, 1.721, "Ventilation", 0.067)
    for i in range(6):
        box(dark, -9 + 8 * j, 4.905 + 0.099 * i, -9.133, 2.2, 0.041, 0.091, "Louvre")
for x in [-14.961, 2.699, 13.81]:
    line((x, 0.147, -3.736), (x, 4.62, -3.736), 0.096, rust, 12, "Downpipe")
    for y in [0.45, 1.26, 2.781]:
        line((x, y, -3.736), (x, y + 0.104, -3.736), 0.117, metal, 12)
box(red, -6, 3.856, -3.832, 18.0, 1.173, 0.388, "Shop fascia", 0.047, 0.917)
box(chrome, -6, 3.289, -3.033, 18.445, 0.13, 2.31, "Shop awning", 0.035, 0.74)
label("stripe", -6.4, 3.877, -3.62, 8.65, 0.843, "electric", tint=(0.88, 0.714, 0.5))
box(blue, -6, 3.226, -1.867, 18.551, 0.209, 0.169, "Awning rail", 0.013)
for x in [-13.0, -7.41, -1.455]:
    batten(x, 3.011, -2.692, x != -7.41, 5.905, (1, 0.724, 0.41))
for s in [-1, 1]:
    line((-6 + s * 2.521, 4.677, -4.142), (-6 + s * 2.521, 7.365, -4.142), 0.067, rust)
    beam((-6 + s * 2.521, 6.76, -4.121), (-6 + s * 2.521, 4.89, -5.8), 0.067, 0.082, rust, "Sign stay")
placard("rook", -6, 6.367, -4.025, 6.994, 2.624, "electric")
light((-6, 5.68, -3.742), 10.541, 8.51, coral, 1.41, 0.08)
placard("open", -1.78, 2.266, -3.814, 1.39, 0.617, "fault")
light((-1.81, 2.18, -3.667), 2.31, 4.18, coral, 0.48)
for x in [-13.41, -10.829]:
    label("pop" if x < -12 else "coffee", x, 1.65, -3.983, 0.951, 1.352, tilt=u(-0.055, 0.055))
# Planks over a cracked section of glass. Screw heads sit proud of the ends.
for j, (a, b) in enumerate([(1.14, 0.933), (1.737, 1.51), (1.44, 2.011), (2.327, 2.111)]):
    beam(
        (-9.746, a, -3.787 + j * 0.064),
        (-6.441, b, -3.787 + j * 0.064),
        0.21,
        0.063,
        wood,
        "Boarded window",
    )
    for x, y in [(-9.67, a), (-6.51, b)]:
        line((x, y, -3.812 + j * 0.064), (x, y, -3.743 + j * 0.064), 0.023, rust, 7)
for x in (-14.643, 2.019):
    bollard(x, -1.789)
box(dark, -3.823, 0.013, -2.875, 2.742, 0.026, 1.643, "Rubber mat", 0.007)
for i in range(18):
    box(black, -3.823, 0.03, -3.604 + i * 0.084, 2.658, 0.015, 0.039, "Rib")
with frame(-11.597, 0.021, -3.218, -0.062):
    box(cream, 0, 0.769, 0, 2.052, 1.538, 0.992, "Ice chest", 0.069, 0.862, True)
    label("ice", 0, 1.308, 0.503, 1.27, 0.357)
    for s in [-1, 1]:
        box(metal, s * 0.478, 0.631, 0.518, 0.805, 0.824, 0.051, "Hatch", 0.023)
        box(dark, s * 0.478, 0.938, 0.568, 0.33, 0.076, 0.061, "Pull", 0.013)

section("Shop")
panel(-14.918, -6.024, -11.59, 3.586)
panel(-4.051, 3, -11.59, 3.586)
panel(-6.024, -4.051, -11.59, 0.979, y=2.607)
placard("exit", -5.02, 2.886, -11.401, 0.849, 0.334, "electric")
for x, z, on in [
    (-12, -6.53, False),
    (-9.51, -9.437, True),
    (-4.292, -6.515, True),
    (-1.076, -9.196, False),
    (-11.183, -13.461, False),
    (1.193, -13.475, True),
]:
    batten(x, 3.358, z, on, 6.433 if z > -12 else 2.503, (0.591, 0.966, 0.858))


def goods(x, y, z, w, h, kind):
    # Solid product backs remain visible from either end of the aisle.
    box(
        [red, blue, dark, grey, red, yellow][kind % 6],
        x,
        y + h / 2,
        z,
        w,
        h,
        w * 0.852,
        "Carton",
        0.006,
        lm=0,
    )
    label("pack" + str(kind), x, y + h / 2, z + w * 0.426 + 0.003, w * 0.961, h * 0.966)


def shelves(length):
    box(dark, 0, 0.123, 0, length, 0.192, 0.881, "Gondola", 0.026)
    box(metal, 0, 0.911, 0, length, 1.429, 0.063, "Back panel")
    solid((0, 0.852, 0), (length, 1.697, 0.868))
    for k in [-1, 1]:
        box(chrome, k * (length / 2 - 0.041), 0.862, 0, 0.081, 1.687, 0.791, "End frame", 0.012)
    for j in range(5):
        y = 0.212 + j * 0.354
        box(cream, 0, y, 0, length, 0.049, 0.838, "Shelf", 0.009, 0.577)
        for a in (0, pi):
            with frame(a=a):
                box(red, 0, y, 0.431, length, 0.068, 0.036, "Shelf lip")
                for k in range(4):
                    x = (k - 1.5) * length / 4
                    box(cream, x, y, 0.452, 0.151, 0.052, 0.008, "Price tag")
                    if r.random() < 0.51:
                        continue
                    kind = r.randint(0, 11)
                    w = u(0.112, 0.166)
                    h = u(0.191, 0.285) if kind > 5 else u(0.142, 0.182)
                    for i in range(r.randint(1, 4)):
                        with frame(
                            x + (i - 1.5) * (w + 0.025), y + 0.026, u(0.194, 0.311), u(-0.169, 0.141)
                        ):
                            goods(0, 0, 0, w, h, kind)


for x in [-11.68, -8.638]:
    with frame(x, 0.027, -7.627, pi / 2):
        shelves(3.782)
with frame(-14.362, 0.03, -8.186, pi / 2):
    # Ranks of coolers, one still running.
    box(grey, 0, 1.264, 0, 5.446, 2.528, 0.912, "Refrigerator", 0.065, 0.678, True)
    for i in range(4):
        with frame((i - 1.5) * 1.322, 0, 0.465):
            box(black, 0, 1.175, 0, 1.252, 1.893, 0.072, "Dark well", 0.026)
            for j in range(5):
                y = 0.29 + j * 0.379
                box(metal, 0, y, 0.14, 1.173, 0.047, 0.289, "Rack")
                for k in range(7):
                    if r.random() < 0.44:
                        continue
                    goods((k - 3) * 0.155, y + 0.029, 0.147, 0.114, 0.266, 6 + (j + i) % 6)
            box(glass, 0, 1.217, 0.298, 1.231, 1.814, 0.018, "Cooler door")
            box(chrome, 0.518, 1.148, 0.347, 0.041, 0.601, 0.058, "Pull", 0.01)
            label("wing", 0, 2.311, 0.013, 1.162, 0.316, "electric" if i < 2 else "labels")
            if i == 1:
                box(("glow", cold), 0, 2.08, 0.183, 1.127, 0.052, 0.062, "Cabinet light")
                light((0, 2.015, 0.176), 1.82, 3.07, cold, 0.423)
            for s in [-1, 1]:
                box(grey, 0.611 * s, 1.163, 0.307, 0.054, 1.988, 0.059, "Refrigerator seal")

# Counter opens behind the till onto the back room.
with frame(-0.874, 0.026, -8.269, -pi / 2):
    box(blue, 0, 0.488, 0, 4.083, 0.976, 0.884, "Checkout", 0.038, 0.872, True)
    box(cream, 0, 1.015, 0, 4.206, 0.116, 1.016, "Counter", 0.026, 0.92)
    box(dark, 0, 0.122, 0.451, 4.039, 0.173, 0.053, "Kick plate")
    label("lotto", 0.349, 0.589, 0.449, 1.001, 0.504)
    with frame(0.457, 1.075, 0.084, -0.174):
        box(black, 0, 0.093, 0, 0.561, 0.186, 0.492, "Cash drawer", 0.033)
        box(grey, 0, 0.318, 0, 0.118, 0.297, 0.101, "Stand")
        box(dark, 0, 0.556, 0, 0.634, 0.441, 0.117, "Terminal", 0.028)
        label("till", 0, 0.553, 0.061, 0.577, 0.372, "electric", tint=(0.773, 0.932, 0.874))
        box(black, 0.432, 0.128, 0.032, 0.185, 0.157, 0.249, "Card reader", 0.024)
        label("pay", 0.431, 0.211, 0.036, 0.154, 0.21, "electric", lying=True)
    for i in range(6):
        label(
            "paper",
            -0.743 + i * 0.026,
            1.075 + i * 0.007,
            0.066,
            0.431,
            0.531,
            tilt=u(-0.39, 0.316),
            lying=True,
        )
    for x in [1.401, 1.571, 1.769]:
        goods(x, 1.079, 0.19, 0.127, 0.197, 3)
label("coffee", 1.347, 1.795, -11.451, 1.163, 1.622, tilt=0.041)
label("pop", -1.039, 1.798, -11.448, 1.048, 1.507, tilt=-0.035)


def carton(x, y, z, w, h, d, yaw):
    with frame(x, y, z, yaw):
        kraft = ("enamel", (0.981, 0.652, 0.374))
        box(kraft, 0, h / 2, 0, w, h, d, "Delivery", 0.011, 0.47, True)
        box(("enamel", (0.663, 0.461, 0.267)), 0, h + 0.004, 0, 0.116, 0.011, d, "Tape")
        label("parcel", 0, h * 0.621, d * 0.5 + 0.006, w * 0.444, h * 0.383)


for i in range(4):
    for j in range(1 + i % 3):
        carton(-13.53 + i * 1.089, 0.027 + 0.712 * j, -12.299, 0.914, 0.709, 0.893, u(-0.214, 0.13))
    carton(-7.149 + i * 1.21, 0.027, -14.164, 0.764, 0.913, 0.894, u(-0.312, 0.099))
with frame(-10.96, 0.03, -14.223):
    shelves(4.22)
for i in range(19):
    label(
        "paper",
        u(-10.122, -2.031),
        u(0.036, 0.047),
        u(-10.835, -4.637),
        0.268,
        0.35,
        tilt=u(-pi, pi),
        lying=True,
    )
for x, z in [
    (-5.367, -7.329),
    (-5.782, -6.853),
    (-1.239, -2.095),
    (-5.578, 1.12),
    (5.362, -1.491),
    (6.433, -2.188),
]:
    with frame(x, 0.026 if z < -4 else 0.003, z, u(-pi, pi)):
        line(
            (-0.114, 0.051, 0),
            (0.114, 0.051, 0),
            0.049,
            r.choice([red, yellow, blue, chrome]),
            9,
            "Discarded can",
        )

section("Service")
box(
    ("shutter", (0.857, 0.894, 1.013)),
    8.55,
    3.389,
    -3.976,
    6.784,
    1.029,
    0.063,
    "Roller door",
    0.014,
    0.91,
    True,
)
for j in range(9):
    box(rust, 8.55, 2.896 + j * 0.104, -3.938, 6.741, 0.026, 0.035, "Rib")
for x in [5.143, 11.943]:
    box(metal, x, 1.884, -3.978, 0.196, 3.768, 0.347, "Track", 0.022)
    bollard(x, -3.527)
    box(yellow, x, 1.095, -3.795, 0.147, 1.84, 0.048, "Safety strip")
    for j in range(6):
        box(
            black,
            x,
            0.389 + j * 0.294,
            -3.762,
            0.148,
            0.117,
            0.023,
            "Stripe",
            rot=Matrix.Rotation(0.211, 3, "Z"),
        )
placard("repair", 8.54, 4.206, -3.807, 4.776, 0.887)
batten(7.515, 4.416, -8.97, False)
batten(10.796, 4.402, -12.936, True, 8.66, (0.931, 0.582, 0.223))
# One warm light above the roller shutter, cool spill at the till.
for x in (5.386, 11.792):
    box(metal, x, 3.875, -3.633, 0.531, 0.174, 0.413, "Bulkhead", 0.036)
    if x > 6:
        box(("glow", gold), x, 3.756, -3.579, 0.401, 0.112, 0.274, "Safety light", 0.031)
        light((x, 3.633, -3.511), 7.571, 7.838, gold, 0.938, 0.481)
for y in (1.134, 1.516):
    box(blue, 11.45, y, -14.827, 3.771, 0.081, 0.081, "Pipe")
batten(1.372, 3.368, -7.631, True, 2.761, (0.951, 0.673, 0.308))
box(black, 8.55, 2.882, -3.916, 6.818, 0.111, 0.182, "Handle rail", 0.015)
# Chain hoist, an empty two-post lift and trays of spares.
for i in [-1, 1]:
    with frame(8.49 + 1.789 * i, 0, -9.456):
        box(blue, 0, 1.992, 0, 0.384, 3.984, 0.54, "Lift column", 0.035, 0.644, True)
        box(metal, 0, 0.079, 0, 0.637, 0.157, 0.847, "Baseplate", 0.021)
        box(yellow, -0.191 * i, 1.031, 0, 0.209, 1.451, 0.564, "Lift collar", 0.018)
        label("caution", 0, 1.99, 0.274, 0.274, 0.125)
        for s in [-1, 1]:
            beam((0, 0.427, s * 0.192), (-0.923 * i, 0.427, s * 1.281), 0.159, 0.184, yellow, "Lift arm")
            line((-0.923 * i, 0.428, s * 1.281), (-0.923 * i, 0.636, s * 1.281), 0.142, black, 16)
        solid((-0.457 * i, 0.28, 0), (1.206, 0.56, 2.81))
box(metal, 8.49, 4.12, -9.456, 3.967, 0.29, 0.38, "Lift rail")
box(dark, 8.73, 0.553, -14.058, 5.21, 1.067, 1.308, "Workbench", 0.027, 0.86, True)
box(wood, 8.73, 1.118, -14.058, 5.497, 0.107, 1.417, "Bench", 0.014)
for j in range(14):
    x = 6.424 + j * 0.34
    h = u(0.132, 0.501)
    line((x, 1.166, -14.058), (x, 1.166 + h, -14.058), 0.102, r.choice([red, blue, rust]), 12)
for x in [6.263, 8.071, 10.543]:
    label("oil", x, 1.948, -14.864, 1.519, 0.821, tilt=u(-0.235, 0.239))
box(red, 12.498, 0.748, -11.021, 1.666, 1.424, 0.787, "Tool cabinet", 0.034, 0.623, True)
for j in range(7):
    box(dark, 12.498, 0.27 + j * 0.173, -10.621, 1.583, 0.154, 0.037, "Drawer", 0.012)
    box(chrome, 12.498, 0.307 + j * 0.173, -10.558, 1.289, 0.045, 0.057, "Pull", 0.009)
for i in range(2):
    with frame(12.579, 0.034, -8.314 + i * 1.16):
        for j in range(3 + i):
            line((0, 0.257 * j, 0), (0, 0.257 * j + 0.249, 0), 0.453, black, 24, "Tyre")
            line((0, 0.257 * j + 0.064, 0), (0, 0.257 * j + 0.197, 0), 0.468, dark, 24, "Tread")
        line(
            (0, 0.257 * (3 + i) - 0.015, 0),
            (0, 0.257 * (3 + i), 0),
            0.246,
            ("enamel", (0.017, 0.016, 0.023)),
            24,
        )
        solid((0, 0.429, 0), (0.858, 0.883, 0.858))
for j in range(4):
    carton(4.037, 0.026 + j // 2 * 0.72, -6.136 - (j % 2) * 0.913, 0.893, 0.719, 0.753, u(-0.115, 0.115))

section("Yard")


def drum(x, z):
    with frame(x, 0, z, u(-0.509, 0.509)):
        line((0, 0.021, 0), (0, 0.979, 0), 0.337, r.choice([blue, rust, red]), 18, "Oil drum")
        for y in [0.042, 0.317, 0.697, 0.966]:
            line((0, y - 0.017, 0), (0, y + 0.015, 0), 0.352, rust, 18)
        line((0.192, 0.97, 0.084), (0.192, 1.015, 0.084), 0.056, metal, 8)
        solid((0, 0.509, 0), (0.608, 1.0, 0.608))


for x, z in [(12.638, -2.614), (13.411, -2.771), (13.351, -1.891), (15.343, -9.41), (-16.611, -5.701)]:
    drum(x, z)
with frame(14.86, 0, 0.102, -0.667):
    box(cream, 0, 0.717, 0, 1.233, 1.425, 0.773, "Compressor", 0.087, 0.737, True)
    label("air", 0, 1.11, 0.398, 1.071, 0.45)
    for j in range(7):
        box(dark, 0, 0.247 + j * 0.07, 0.396, 0.832, 0.028, 0.027, "Vent")
    line((-0.482, 1.389, 0), (-0.482, 2.873, 0), 0.048, red)
    box(("glow", (0.978, 0.714, 0.485)), -0.482, 2.873, 0, 0.72, 0.176, 0.291, "Top light", 0.042)
    light((-0.49, 2.726, 0.149), 4.114, 5.767, gold, 0.812, 0.563)
    for j in range(4):
        ring((0.168, 0.688, 0.47 + j * 0.029), 0.41 - 0.035 * j, 0.031, 0.035, black, 24)
for x, z in [(-16.742, -9.0), (16.447, -13.241)]:
    with frame(x, 0, z, -0.174):
        box(("enamel", (0.186, 0.442, 0.333)), 0, 0.697, 0, 3.011, 1.359, 1.681, "Skip", 0.105, 0.591, True)
        for s in [-1, 1]:
            box(dark, s * 0.798, 1.44, 0, 1.54, 0.163, 1.798, "Bin lid", 0.034)
        for j in range(7):
            box(rust, -1.337 + j * 0.443, 0.726, 0.861, 0.075, 1.184, 0.085, "Rib")
        label("caution", 0, 0.822, 0.924, 0.694, 0.291)
for j in range(7):
    with frame(-16.176, 0.011 + j * 0.172, -12.66, u(-0.263, 0.263)):
        for x in [-0.593, 0, 0.593]:
            box(wood, x, 0.069, 0, 0.142, 0.137, 1.272, "Pallet")
        for i in range(6):
            box(wood, 0, 0.151, -0.521 + i * 0.208, 1.489, 0.037, 0.174, "Slat")
solid((-16.183, 0.634, -12.66), (1.514, 1.279, 1.493))

# Rusting outdoor distribution panel and conduits on the shop corner.
box(metal, 2.241, 1.808, -3.783, 0.832, 1.106, 0.293, "Panel", 0.043)
label("caution", 2.241, 1.762, -3.632, 0.469, 0.19)
for x in [2.194, 2.396]:
    line((x, 0.01, -3.714), (x, 1.501, -3.714), 0.032, rust)
for i in range(9):
    box(dark, 2.24, 2.024 + i * 0.033, -3.64, 0.574, 0.016, 0.039, "Slot")
section("Ute")


# Bent sheet-metal shell, flared wheel openings and a glazed two-seat cab.
def truck():
    faded = ("enamel", (0.334, 0.701, 0.624))
    line((0, 0.436, -2.21), (0, 0.436, 2.143), 0.137, rust)
    box(black, 0, 0.625, -0.033, 1.525, 0.373, 4.692, "Chassis", 0.084)
    box(faded, 0, 0.996, 0.019, 1.94, 0.464, 4.916, "Body", 0.109, 0.627)
    box(faded, 0, 1.206, 1.682, 1.878, 0.214, 1.52, "Bonnet", 0.074)
    box(dark, 0, 1.218, -1.511, 1.656, 0.062, 1.511, "Tray liner", 0.014)
    box(faded, 0, 1.289, -2.401, 1.884, 0.218, 0.153, "Tailgate", 0.041)
    # Roof profile, windshield and rear screen.
    box(faded, 0, 1.962, -0.127, 1.819, 0.142, 1.291, "Roof", 0.069)
    for s in [-1, 1]:
        box(faded, s * 0.886, 1.258, -1.584, 0.149, 0.266, 1.631, "Tray wall", 0.048)
        beam((s * 0.916, 1.24, 0.984), (s * 0.814, 1.95, 0.416), 0.094, 0.114, faded, "Pillar")
        beam((s * 0.92, 1.17, -0.754), (s * 0.837, 1.944, -0.706), 0.163, 0.147, faded, "Pillar")
        box(faded, s * 0.934, 0.756, 0.106, 0.084, 0.652, 1.484, "Door", 0.038)
        box(metal, s * 0.996, 1.091, -0.436, 0.053, 0.064, 0.264, "Door handle", 0.019)
        box(black, s * 1.094, 1.374, 0.706, 0.271, 0.181, 0.168, "Mirror", 0.042)
        beam((s * 0.878, 1.286, 0.673), (s * 1.102, 1.364, 0.683), 0.049, 0.049, dark)
        box(black, s * 0.462, 1.391, -0.437, 0.611, 0.676, 0.259, "Seat", 0.081)
        box(dark, s * 0.462, 1.774, -0.456, 0.367, 0.236, 0.179, "Headrest", 0.047)
        if s == 1:
            part(
                "Side window",
                glass,
                [
                    (0.928, 1.231, -0.658),
                    (0.928, 1.231, 0.946),
                    (0.816, 1.897, 0.427),
                    (0.816, 1.897, -0.658),
                ],
                [(0, 1, 2, 3)],
            )["cast"] = False
        for z in [-1.556, 1.612]:
            with frame(s * 0.962, 0.419, z, s * pi / 2):
                line((0, 0, -0.224), (0, 0, 0.108), 0.418, black, 32, "Tyre")
                for rad, t, spec in [
                    (0.371, 0.119, dark),
                    (0.346, 0.129, black),
                    (0.269, 0.14, metal),
                    (0.216, 0.15, dark),
                    (0.083, 0.176, chrome),
                ]:
                    line((0, 0, 0.098), (0, 0, t), rad, spec, 24)
                for j in range(7):
                    a = j * 2 * pi / 7
                    beam(
                        (0, 0, 0.158),
                        (0.236 * cos(a), 0.236 * sin(a), 0.158),
                        0.052,
                        0.032,
                        rust,
                        "Spoke",
                        0,
                    )
                conduit(
                    [(0.479 * cos(j * pi / 18), 0.478 * sin(j * pi / 18), 0.027) for j in range(19)],
                    0.079,
                    faded,
                    "Arch",
                )
    part(
        "Windscreen",
        glass,
        [(-0.916, 1.248, 0.971), (0.916, 1.248, 0.971), (0.819, 1.91, 0.413), (-0.819, 1.91, 0.413)],
        [(0, 1, 2, 3)],
    )["cast"] = False
    box(glass, 0, 1.578, -0.701, 1.574, 0.694, 0.022, "Rear screen")
    ring((0.49, 1.418, 0.426), 0.204, 0.028, 0.044, black, 24)
    for s in [-1, 1]:
        box(dark, 0, 0.584, 2.437 * s, 1.991, 0.243, 0.182, "Bumper", 0.045)
        with frame(0, 0, 2.451 * s, 0 if s == 1 else pi):
            label("plate", 0, 0.623, 0.086, 0.526, 0.153)
            for k in [-1, 1]:
                box(chrome if s > 0 else red, k * 0.717, 1.012, 0.019, 0.393, 0.232, 0.114, "Lamp", 0.034)
                box(yellow if s > 0 else cream, k * 0.872, 1.027, 0.086, 0.071, 0.172, 0.028, "Lens", 0.01)
    box(dark, 0, 0.974, 2.479, 0.984, 0.343, 0.089, "Grille", 0.026)
    for i in range(5):
        box(metal, 0, 0.853 + 0.057 * i, 2.535, 0.922, 0.029, 0.031, "Vent")
    solid((0, 0.734, 0), (2.071, 1.511, 5.044))


with frame(-15.841, 0.017, 9.373, 0.659):
    truck()
save("Rook.blend", 36, (-1, -1.2, 2.71))
