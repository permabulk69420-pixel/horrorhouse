"""Shop stock for Rook Fuel: cans, bottles, jars, canisters and boxes with printed labels.
Each item stands on y = 0 of the current frame with its label facing +Z."""

from math import cos, pi, sin

from blendkit import block, decal, frame, lathe, part, smooth
from brands import rect

tin = ("steel", (0.9, 0.92, 0.95))
cartons = [("enamel", c) for c in [(1.446, 0.193, 0.128), (0.09, 0.668, 0.694), (0.127, 0.155, 0.156),
                                   (0.409, 0.439, 0.431), (1.446, 0.193, 0.128), (1.76, 1.085, 0.196)]]
# Cola, orange, lime, lemon, raspberry and water, matching the pack colours loosely.
drinks = [("enamel", c) for c in [(0.2, 0.075, 0.045), (1.55, 0.52, 0.08), (0.36, 0.88, 0.3),
                                  (1.35, 1.15, 0.32), (1.15, 0.13, 0.11), (0.6, 0.8, 0.92)]]
lids = [("enamel", c) for c in [(1.4, 0.18, 0.12), (0.9, 0.92, 0.88), (0.1, 0.3, 0.75), (0.2, 0.5, 0.2),
                                (1.6, 1.0, 0.2), (0.9, 0.92, 0.88)]]


def band(name, kind, r, y0, y1, sides=12, crop=(0.0, 1.0)):
    """Labelled cylinder wall. The label is projected from the front, so it reads undistorted."""
    a, b, c, d = rect(f"pack{kind}")
    v0, v1 = 1 - d + (d - b) * crop[0], 1 - d + (d - b) * crop[1]
    verts, uvs = [], []
    for v, y in ((v0, y0), (v1, y1)):
        for j in range(sides):
            t = 2 * pi * j / sides
            verts.append((r * sin(t), y, r * cos(t)))
            uvs.append((a + (c - a) * (0.5 + 0.5 * sin(t)), v))
    faces = [(j, (j + 1) % sides, sides + (j + 1) % sides, sides + j) for j in range(sides)]
    return smooth(part(name, ("labels", (1.0, 1.0, 1.0)), verts, faces, uv=uvs))


def can(kind, sides=10):
    r, h = 0.033, 0.122
    band("Can", kind % 6, r, 0.0, h - 0.012, sides)
    lathe("Can top", tin, (0, h - 0.012, 0), (0, h, 0), [(0, r), (1, r * 0.86)], sides, caps=(False, True))


def bottle(kind, s=1.0, sides=8):
    w = 0.8 + 0.2 * s
    shape = [(0, 0.031), (0.018, 0.035), (0.15, 0.035), (0.2, 0.022), (0.236, 0.0135)]
    lathe("Bottle", drinks[kind % 6], (0, 0, 0), (0, 0.236 * s, 0), [(y / 0.236, r * w) for y, r in shape], sides, caps=(False, False))
    lathe("Bottle cap", lids[kind % 6], (0, 0.236 * s, 0), (0, 0.236 * s + 0.024, 0), [(0, 0.0158 * w), (1, 0.0158 * w)], sides, caps=(False, True))
    band("Bottle label", kind, 0.0357 * w, 0.06 * s, 0.135 * s, sides, (0.28, 0.72))


def jar(kind, w, h):
    r, h = w * 0.34, h * 0.82
    lathe("Jar", ("enamel", (0.75, 0.08, 0.12)), (0, 0, 0), (0, h * 0.9, 0),
          [(0, r), (0.82, r), (0.94, r * 0.84), (1, r * 0.84)], 10, caps=(False, False))
    lathe("Jar lid", lids[kind % 6], (0, h * 0.9, 0), (0, h, 0), [(0, r * 0.88), (1, r * 0.88)], 10, caps=(False, True))
    band("Jar label", kind, r + 0.0006, h * 0.2, h * 0.68, 10, (0.15, 0.85))


def canister(kind, w, h):
    r = w * 0.38
    band("Canister", kind, r, 0.0, h - 0.014, 10)
    lathe("Canister lid", lids[kind % 6], (0, h - 0.014, 0), (0, h, 0), [(0, r * 1.02), (1, r * 1.02)], 10, caps=(False, True))


def box(kind, w, h):
    block("Carton", cartons[kind % 6], (0, h / 2, 0), (w, h, w * 0.852), 0.006)
    decal(rect(f"pack{kind}"), 0, h / 2, w * 0.426 + 0.003, w * 0.961, h * 0.966, name=f"Pack{kind}")


def item(kind, w, h):
    """Shelf stock by product: drinks are bottles, the rest by what the label sells."""
    if kind > 5:
        bottle(kind, h / 0.266)
    elif kind < 2:
        can(kind)
    elif kind == 3:
        box(kind, w, h)
    elif kind == 4:
        jar(kind, w, h)
    else:
        canister(kind, w, h)


def cooler(kind, rack):
    """One cooler slot behind the glass. Bottles two deep on the low racks, cans higher up."""
    if rack < 2:
        for z in (-0.06, 0.06):
            with frame(0, 0, z):
                bottle(6 + kind % 6, 1.0 if rack == 0 else 0.78, 6 if z < 0 else 8)
    else:
        for x in (-0.036, 0.036):
            with frame(x, 0, 0.06):
                can(kind, 8)
