"""Suncrest shopping centre. Metres from the main entrance, facing out along +Z.
The car park opens west onto the east road. The shell is solid up to its flat roof.
"""

from math import atan2, cos, hypot, pi, sin
from random import Random

import geo as g
from carpark import abandoned
from geo import box, collision, lamp, local, rod
from grounds import tuft
from pack import write
from roads import FLOOR, fence
from suncrest_art import rect
from woodland import oak

g.materials["suncrest"] = (1, (1.14, 1.14, 1.14), 0.04)
rng = Random(7129)
u = rng.uniform
ROOF = 10.5
chalk = (1.28, 1.25, 1.13)
concrete = (1.65, 1.59, 1.48)
coal = (0.105, 0.14, 0.15)
sea = (0.093, 0.43, 0.46)
coral = (1.48, 0.34, 0.2)
yellow = (1.74, 1.20, 0.21)
steel = (0.77, 0.85, 0.96)
glass = (0.102, 0.211, 0.25)
rubber = (0.045, 0.051, 0.055)
gold = (1.0, 0.55, 0.226)
ice = (0.446, 0.872, 1.0)


def panel(x, y, z, w, h, d, tint, solid=False, density=0, skip=""):
    box("enamel", x, y, z, w, h, d, tint, solid, skip, density)


def sheet(mat, x, y, z, w, h, tint, density=0.44):
    g.plane(mat, (x, y, z), (w, 0, 0), (0, h, 0), tint, density=density)


def print_sign(key, x, y, z, w, h, material="suncrest", brightness=1.0):
    a, b, c, d = rect(key)
    g.plane(
        material,
        (x, y, z),
        (w, 0, 0),
        (0, h, 0),
        (brightness,) * 3,
        ((a, d), (c, d), (c, b), (a, b)),
        density=0.39,
    )


def lightbox(key, x, y, z, w, h, on=True, brightness=0.95):
    panel(x, y, z, w + 0.19, h + 0.19, 0.24, coal, density=0.25)
    print_sign(key, x, y, z + 0.124, w, h, "electric" if on else "suncrest", brightness)


def strip(x, y, z, width, colour, power, reach):
    panel(x, y, z, width + 0.14, 0.12, 0.33, coal)
    box("glow", x, y - 0.063, z, width, 0.046, 0.224, colour)
    lamp((x, y - 0.21, z), power, reach, colour, 0.21, 0.69, 0.54)


def bollard(x, z):
    rod("enamel", (x, 0, z), (x, 0.94, z), 0.094, yellow, sides=9, caps="end")
    for y in (0.68, 0.815):
        rod("enamel", (x, y, z), (x, y + 0.063, z), 0.096, coal, sides=9, caps=False)
    collision((x, 0.47, z), (0.195, 0.94, 0.195))


def window(x, y, z, w, h, tint=glass):
    # Deep blue spandrels behind a dusty outer pane.
    sheet("enamel", x, y, z, w, h, tint, 0.26)
    with local(casts=False):
        g.picture("pane", x, y, z + 0.024, w, h)


def arcade(side):
    """Two tenants under a common verandah on each side of the atrium."""
    with local(32 * side, name="NorthShops" if side < 0 else "SouthShops"):
        sheet("blockwork", 0, 5.25, 0, 40, 10.5, concrete, 0.34)
        panel(0, 10.23, 0.37, 40, 0.58, 0.85, sea, density=0.3)
        panel(0, 9.83, 0.43, 40, 0.14, 0.86, coral)
        box("slab", 0, 4.29, 2.22, 40, 0.32, 4.6, concrete, True, density=0.41)
        panel(0, 4.46, 4.58, 40, 0.83, 0.29, sea, density=0.43)
        panel(0, 4.84, 4.75, 40, 0.14, 0.11, chalk)
        panel(0, 4.14, 4.75, 40, 0.17, 0.11, coral)
        # Ground floor roller shutters and clerestory.
        for i in range(8):
            x = -17.5 + 5 * i
            sheet("shutter", x, 1.63, 0.12, 4.91, 3.26, (0.74, 0.81, 0.86), 0.68)
            panel(x, 0.12, 0.21, 4.96, 0.14, 0.13, coal)
            panel(x, 3.26, 0.23, 4.98, 0.23, 0.29, sea)
            window(x, 3.74, 0.1, 4.92, 0.78)
            window(x, 8.61, 0.09, 4.88, 1.36)
            for dx in (-0.84, 0.84):
                panel(x + dx, 8.61, 0.146, 0.08, 1.36, 0.11, steel)
            if i in (0, 3, 6):
                strip(x, 4.04, 2.67, 1.94, ice if i == 3 else gold, 12, 10)
            if i in (1, 4, 5, 7):
                key = ("film" if side > 0 else "juice") if i % 2 else "sale"
                panel(x, 1.81, 0.26, 1.58, 2.61, 0.15, coal)
                print_sign(key, x, 1.81, 0.342, 1.47, 2.47)
        for j in range(9):
            x = -20 + j * 5
            panel(x, 2.08, 0.18, 0.23, 4.16, 0.56, steel, True, 0.35)
            if j % 2:
                panel(x, 7.11, 0.16, 0.29, 5.36, 0.43, chalk, density=0.23)
            else:
                box("slab", x, 2.05, 4, 0.49, 4.1, 0.49, concrete, True, density=0.54)
                panel(x, 0.44, 4, 0.53, 0.84, 0.53, sea)
                panel(x, 0.93, 4, 0.54, 0.11, 0.54, coral)
                g.beam("enamel", (x, 3.13, 4), (x, 4.12, 2.95), 0.18, 0.18, sea)
                # Fluted precast pilasters continue above the soffit.
                box("slab", x, 7.29, 0.27, 0.82, 5.73, 0.73, concrete, density=0.34)
                for dx in (-0.18, 0, 0.18):
                    panel(x + dx, 7.3, 0.643, 0.044, 5.55, 0.028, steel)
        names = ["fresh", "chemist"] if side < 0 else ["ion", "cinema"]
        for x, name in zip((-10, 10), names):
            y = 6.35
            lightbox(name, x, y, 0.85, 10.4, 2.6, name != "chemist", 0.85 if name != "chemist" else 1.3)
            if name != "chemist":
                lamp((x, y - 0.42, 1.55), 12, 8, gold if name == "cinema" else ice, 0.58, 0)


def vault():
    """A shallow barrel roof. Each rib carries the rolled edge and a lower chord."""

    def arc(i, z, drop=0):
        a = (i - 8) * 0.105
        return 11.05 * sin(a), 7.98 - 11.05 * (1 - cos(a)) - drop, z

    for i in range(16):
        a, b, c, d = arc(i, 2.26), arc(i, 9.4), arc(i + 1, 9.4), arc(i + 1, 2.26)
        g.face("zinc", (a, b, c, d), sea, density=0.34)
        g.face("enamel", (d, c, b, a), (0.61, 0.79, 0.77), density=0.43)
        if i % 2 == 0:
            rod("enamel", arc(i, 2.2, 0.08), arc(i, 9.48, 0.08), 0.082, chalk, sides=6)
    for z in (2.55, 5.96, 9.4):
        for i in range(16):
            g.beam("enamel", arc(i, z), arc(i + 1, z), 0.19, 0.23, coral if z == 9.4 else chalk)
            rod("enamel", arc(i, z, 0.61), arc(i + 1, z, 0.61), 0.063, chalk, sides=6)
            rod("enamel", arc(i, z, 0.6 * (i % 2)), arc(i + 1, z, 0.6 * (1 - i % 2)), 0.045, chalk, sides=5)
            if z == 9.4:
                rod("glow", arc(i, z + 0.13), arc(i + 1, z + 0.13), 0.033, gold, sides=5, caps=False)
    for s in (-1, 1):
        for z in (5.96, 9.4):
            x = s * 8.2
            rod("enamel", (x, 0, z), (x, 4.4, z), 0.199, sea, sides=12)
            collision((x, 2.2, z), (0.4, 4.4, 0.4))
            rod("enamel", (x, 0, z), (x, 0.77, z), 0.295, steel, sides=12)
            rod("enamel", (x, 3.21, z), (s * 6, 5.63, z), 0.106, chalk, sides=8)
        strip(s * 4, 6.39, 6, 2.1, ice, 47, 14)
    strip(0, 7.14, 8.89, 3.1, gold, 43, 14)


def atrium():
    with local(name="Atrium"):
        box("zinc", 0, 7.54, 1.05, 24, 15.08, 2.3, sea, True, skip="uf", density=0.26)
        # Closed sliding doors. The future interior can load across this threshold.
        collision((0, 1.63, 2.35), (20, 3.26, 0.32))
        sheet("shutter", 0, 1.68, 2.21, 20, 3.36, steel, 0.84)
        for i in range(10):
            x = (i - 4.5) * 2
            with local(casts=False):
                g.picture("pane", x, 1.62, 2.45, 2, 3.16)
            for y in (0.25, 1.16, 2.98):
                panel(x, y, 2.46, 2, 0.11 if y == 1.16 else 0.24, 0.074, sea if y == 1.16 else steel)
            for y in (4.45, 7.11, 9.7):
                window(x, y, 2.22, 2, 2.65, (0.12, 0.31, 0.35) if i % 3 else glass)
        for x in range(-10, 11, 2):
            panel(x, 5.46, 2.35, 0.095, 10.92, 0.32, steel, density=0.38)
        for y in (3.15, 5.8, 8.44, 10.98):
            panel(0, y, 2.33, 20, 0.17, 0.34, sea)
        for s in (-1, 1):
            panel(s * 3, 1.56, 2.48, 0.083, 3.12, 0.086, steel)
            x = s * 11
            box("slab", x, 7.8, 1.58, 2, 15.6, 3.19, concrete, True, skip="u", density=0.42)
            for dx in (-0.50, 0, 0.50):
                panel(x + dx, 8.46, 3.21, 0.25, 14.1, 0.26, sea if dx else coral, density=0.25)
            panel(x, 15.65, 1.58, 2.24, 0.23, 3.46, sea)
            panel(x, 0.64, 1.58, 2.09, 1.29, 3.33, sea, True)
            for d in (-1, 1):
                xx = s * 3 + d * 0.195
                rod("enamel", (xx, 0.93, 2.59), (xx, 1.53, 2.59), 0.029, yellow, sides=7)
                for y in (1, 1.46):
                    rod("enamel", (xx, y, 2.48), (xx, y, 2.59), 0.024, steel, sides=6)
            for xx in (1, 3, 5, 7):
                bollard(s * xx, 7.98)
            print_sign("hours", s * 7, 1.88, 2.514, 1.08, 1.8)
            print_sign("shut", s * 3.52, 1.98, 2.516, 0.84, 0.63)
            lightbox("entry", s * 3, 3.64, 2.65, 3.38, 0.77, brightness=0.75)
            lamp((s * 3, 3.42, 3.19), 4.6, 5, ice, 0.25, 0.24)
            # Floodlights spread a little warmth over the fins.
            lamp((s * 10, 10.2, 4.41), 28, 10, gold, 0.48, 0.48)
        # The right-hand doors have been boarded up in a hurry.
        for y, lift, z in [(0.67, 0.37, 2.68), (1.62, -0.63, 2.68), (0.38, 2.21, 2.76)]:
            g.beam("barnwood", (1.81, y, z), (4.23, y + lift, z), 0.071, 0.223, (1.43, 1.22, 0.88))
            for t in (0.068, 0.89):
                box("steel", 1.81 + t * 2.42, y + t * lift, z + 0.04, 0.044, 0.044, 0.023, coal)
        panel(0, 13, 2.35, 20.3, 4.14, 1.25, coal, density=0.32)
        for y in (10.92, 15.09):
            panel(0, y, 2.52, 20.6, 0.19, 1.26, coral)
        lightbox("suncrest", 0, 13, 3.05, 19.62, 3.66)
        vault()


def service_door(x):
    panel(x, 1.22, 0.18, 1.44, 2.44, 0.36, coal, True)
    panel(x, 1.17, 0.38, 1.26, 2.34, 0.08, sea, density=0.57)
    panel(x, 0.22, 0.43, 1.19, 0.38, 0.04, steel)
    panel(x, 1.15, 0.46, 1.19, 0.08, 0.09, chalk)
    print_sign("shut", x, 1.78, 0.44, 0.52, 0.39)
    panel(x, 2.81, 0.31, 0.64, 0.23, 0.49, coal)
    box("glow", x, 2.73, 0.48, 0.5, 0.13, 0.26, gold)
    lamp((x, 2.62, 0.71), 7, 6, gold, 0.13, 0.57)


def shell_wall(length):
    sheet("blockwork", 0, 2.25, 0, length, 4.5, concrete, 0.38)
    sheet("zinc", 0, 7.5, 0, length, 6, chalk, 0.29)
    for y, h, col in ((0.36, 0.72, sea), (4.47, 0.21, sea), (9.38, 0.16, coral), (9.87, 0.73, sea)):
        panel(0, y, 0.045, length, h, 0.13, col, density=0.28)
    n = length // 8
    for j in range(n + 1):
        x = -length / 2 + j * 8
        box("slab", x, 5.25, 0.12, 0.43, 10.5, 0.37, concrete, True, skip="ub", density=0.28)
        if j % 2:
            rod("enamel", (x + 0.31, 0.06, 0.24), (x + 0.31, 10.58, 0.24), 0.089, steel, sides=7)
            for y in (1, 4, 7):
                panel(x + 0.31, y, 0.24, 0.24, 0.064, 0.24, coal)


def skip_bin(x, z, yaw):
    with local(x, 0, z, yaw):
        panel(0, 0.73, 0, 2.05, 1.1, 1.13, sea, True, 0.56)
        for dx in (-0.87, 0.87):
            for dz in (-0.42, 0.42):
                rod("enamel", (dx - 0.05, 0.12, dz), (dx + 0.05, 0.12, dz), 0.121, coal, sides=9)
        for dx in (-0.56, 0, 0.56):
            panel(dx, 0.72, 0, 0.075, 1.08, 1.21, sea)
        panel(0, 1.33, 0, 2.16, 0.14, 1.26, coal)
        for dx in (-0.75, -0.25, 0.25, 0.75):
            panel(dx, 1.4, 0, 0.09, 0.09, 1.16, coal)


def loading_yard():
    with local(0, 0, -56, pi, name="Loading"):
        shell_wall(104)
        for s in (-1, 1):
            service_door(36 * s)
            skip_bin(s * 26, 1.53, s * 0.13)
            skip_bin(s * 29, 1.41, -s * 0.06)
            for y in (2.98, 3.66, 4.34):
                panel(44 * s, y, 0.23, 4.48, 0.54, 0.3, coal)
                for dy in (-0.16, 0, 0.16):
                    panel(44 * s, y + dy, 0.43, 4.58, 0.055, 0.24, steel)
        box("zinc", 0, 6, 2.3, 26.9, 0.29, 4.69, steel, True, density=0.31)
        panel(0, 6, 4.68, 27, 0.52, 0.19, sea)
        lightbox("loading", 0, 7.59, 0.36, 6.1, 1.5, False)
        for i, x in enumerate((-8, 0, 8)):
            panel(x, 2.47, 0.25, 5.02, 4.94, 0.42, coal, True)
            sheet("shutter", x, 2.32, 0.47, 4.58, 4.64, steel, 0.52)
            panel(x, 0.23, 0.53, 4.62, 0.41, 0.16, rubber)
            print_sign(f"bay{i + 1}", x, 4.06, 0.495, 0.89, 0.89)
            for s in (-1, 1):
                bollard(x + s * 2.65, 1.13)
                paint(x + s * 2.75, 5.3, 0.14, 7.7, yellow)
                g.beam("enamel", (x + s * 3, 4.42, 0.15), (x + s * 3, 5.93, 3.85), 0.13, 0.16, sea)
            if i != 1:
                strip(x, 5.77, 3.51, 2, gold, 26, 12)
        for i in range(4):
            with local(15.3 + i * 1.56, 0, u(1.24, 1.86), u(-0.13, 0.13)):
                n = (3, 6, 5, 2)[i]
                collision((0, n * 0.081, 0), (1.25, n * 0.162, 1.16))
                for j in range(n):
                    with local(0, j * 0.162, 0, u(-0.07, 0.07)):
                        for dx in (-0.53, 0, 0.53):
                            box("barnwood", dx, 0.06, 0, 0.125, 0.12, 1.1, chalk, density=0)
                        for k in range(6):
                            box("barnwood", 0, 0.14, k * 0.198 - 0.495, 1.23, 0.04, 0.151, chalk, density=0)


def stairs():
    """Three flights up the south wall. Pitch one smooth collider beneath each run."""
    with local(53.62, 0, -10, name="FireStair"):
        lightbox("roof", 0, 3.3, -0.34, 2.17, 0.98, False, 1.44)
        for s in (-1, 1):
            panel(s * 1.19, 1.93, -0.48, 0.13, 3.86, 0.15, sea, True)
        for i in range(3):
            rise = ROOF / 3
            run = 6.0
            landing = 2.2
            span = hypot(run, rise)
            pitch = atan2(rise, run)
            with local(0, rise * i, -(run + landing) * i):
                for j in range(20):
                    y = (j + 0.5) * rise / 20
                    z = -(j + 0.5) * run / 20
                    panel(0, y - 0.042, z, 2.45, 0.084, 0.32, steel, density=0.27)
                    panel(0, y - 0.068, z + 0.154, 2.45, 0.125, 0.043, yellow if j in (0, 19) else coal)
                collision((0, rise / 2 - 0.1 * cos(pitch), -run / 2 - 0.1 * sin(pitch)), (2.45, 0.2, span), pitch)
                dz = -run - landing / 2
                panel(0, rise - 0.12, dz, 2.45, 0.24, landing, steel, True, 0.39)
                for s in (-1, 1):
                    x = s * 1.19
                    g.beam("enamel", (x, -0.14, 0), (x, rise - 0.14, -run), 0.11, 0.31, sea)
                    collision((x, rise / 2 + 0.51, -run / 2), (0.09, 1.5, span + 0.22), pitch)
                    for j in range(6):
                        panel(x, rise * j / 5 + 0.49, -run * j / 5, 0.07, 1.17, 0.07, coal)
                    for h in (0.48, 1.06):
                        rod("enamel", (x, h, 0), (x, h + rise, -run), 0.041, yellow, sides=7)
                    for d in (-run, -run - landing):
                        high = (i + 1) * rise
                        panel(x, rise - high / 2, d, 0.14, high, 0.14, sea, True, 0.22)
                    if s == 1 or i != 2:
                        collision((x, rise + 0.5, dz), (0.08, 1.1, landing))
                        for h in (0.48, 1.06):
                            panel(x, rise + h, dz, 0.082, 0.078, landing, yellow)
                        panel(x, rise + 0.52, -run - landing, 0.078, 1.1, 0.076, coal)
                if i == 2:
                    panel(-1.43, rise - 0.12, dz, 0.55, 0.24, landing, steel, True)
                    for h in (0.48, 1.06):
                        panel(-0.22, rise + h, -run - landing, 2.91, 0.084, 0.084, yellow)
                    collision((-0.22, rise + 0.54, -run - landing), (2.91, 1.1, 0.09))
                lamp((0, rise + 1.11, dz), 3.9, 5, gold, 0.14, 0)


def rooftop():
    with local(y=ROOF, name="Roof"):
        collision((0, -ROOF / 2, -28), (104, ROOF, 56))
        # Concrete roof with coping and one opening for the exterior stair.
        g.plane("slab", (0, 0, -28), (104, 0, 0), (0, 0, -56), steel, density=0.25)
        for x, z, w, d in [
            (0, -55.87, 104, 0.26),
            (0, -0.13, 104, 0.26),
            (-51.87, -28, 0.26, 56),
            (51.87, -16.2, 0.26, 32.4),
            (51.87, -45.3, 0.26, 21.4),
        ]:
            box("slab", x, 0.56, z, w, 1.12, d, concrete, True, skip="u", density=0.24)
            panel(x, 1.14, z, w + 0.15, 0.1, d + 0.15, sea)
        # Back of the high sign and plant housings. Leave a clear, flat camp-sized area.
        panel(0, 2.29, -0.19, 24, 4.58, 0.24, sea, True, 0.29)
        for x in range(-11, 12, 2):
            g.beam("enamel", (x, 0, -2.54), (x, 3.72, -0.24), 0.12, 0.12, steel)
            collision((x, 1.85, -1.4), (0.14, 3.7, 2.3))
        for x, z in [(-32, -32), (-22, -32), (24, -43), (34, -43)]:
            box("zinc", x, 1.03, z, 7.6, 2.06, 4.24, chalk, True, skip="u", density=0.36)
            for s in (-1, 1):
                for i in range(7):
                    panel(x, 0.46 + i * 0.18, z + s * 2.14, 7.13, 0.102, 0.12, coal)
                rod("enamel", (x + 1.88 * s, 2.05, z), (x + 1.88 * s, 2.18, z), 1.54, coal, sides=14)
                for i in range(7):
                    panel(x + 1.88 * s, 2.2, z + (i - 3) * 0.37, 2.92, 0.035, 0.052, steel)
        box("zinc", -7, 1.81, -46, 11, 3.62, 6, chalk, True, density=0.39)
        panel(-7, 3.66, -46, 11.54, 0.22, 6.54, sea)
        with local(-7, 0, -43):
            service_door(2)
        for x in (-44, 44):
            rod("enamel", (x, 0, -52), (x, 6.22, -52), 0.117, steel, 0.046, 8)
            collision((x, 3.1, -52), (0.2, 6.2, 0.2))
            for j in range(6):
                panel(x, 4.4 + j * 0.29, -52, 2.5 - 0.23 * j, 0.055, 0.062, steel)
            box("glow", x, 6.29, -52, 0.16, 0.18, 0.16, (1.0, 0.06, 0.013))
            lamp((x, 6.37, -52), 1, 2, (1.0, 0.04, 0.01), 0.12, 0.64)


def centre():
    for side in (-1, 1):
        arcade(side)
        with local(52 * side, 0, -28, side * pi / 2, "North" if side < 0 else "South"):
            shell_wall(56)
            service_door(16)
            lightbox("fresh" if side < 0 else "cinema", 16, 7.12, 0.53, 12, 3, side == -1, 0.83)
            lightbox("badge", -16, 7.1, 0.49, 3.7, 3.7)
            strip(-16, 5.02, 0.55, 1.3, ice, 16, 13)
            for x in (-8, 8):
                sheet("shutter", x, 1.78, 0.21, 4.67, 3.56, steel)
                panel(x, 3.67, 0.22, 5.1, 0.32, 0.49, sea)
    atrium()
    loading_yard()
    stairs()
    rooftop()


def surface(mat, x, z, width, depth, tint, y, density):
    s = g.materials[mat][0]
    uv = [
        ((x + dx * width) / s, (z + dz * depth) / s)
        for dx, dz in [(-0.5, 0.5), (0.5, 0.5), (0.5, -0.5), (-0.5, -0.5)]
    ]
    g.plane(mat, (x, y, z), (width, 0, 0), (0, 0, -depth), tint, uv, density)


def paint(x, z, w, d, colour=chalk):
    with local(casts=False):
        surface("enamel", x, z, w, d, colour, 0.014, 0)


def arrow(x, z, angle):
    with local(x, 0, z, angle):
        paint(0, 0.35, 0.23, 2.4)
        for s in (-1, 1):
            with local(s * 0.358, 0, -0.86, s * 0.62):
                paint(0, 0, 0.22, 1.34)


def site():
    with local(name="Asphalt"):
        collision((0, -0.28, 0), (168, 0.56, 168))
        # Main access and the loading loop share a single flat walking surface.
        for x, z, w, d in [
            (0, 42, 138, 64),
            (0, -64.5, 138, 17),
            (-60.5, -23, 17, 66),
            (60.5, -23, 17, 66),
            (0, 79, 8, 10),
        ]:
            surface("bitumen", x, z, w, d, g.white, 0, 0.32)
        surface("slab", 0, 5, 104, 10, chalk, 0, 0.54)
        for s in (-1, 1):
            paint(s * 3.75, 79, 0.125, 10)
            paint(s * 28, 10.13, 47, 0.15, yellow)
            for i in range(3):
                arrow(s * (12 + 18 * i), 13.25, -s * pi / 2)
            arrow(s * 60, -14, 0)
            for j in range(14):
                paint(s * 5.04, 18 + 4 * j, 0.092, 2.15)
        for z in (9.53, 10.63, 11.73, 12.83, 13.93, 15.03, 16.13):
            paint(0, z, 5.99, 0.54)
        for z in (25, 43, 61):
            arrow(-2.76, z, 0)
            arrow(2.76, z, pi)
        for z in range(18, 84, 5):
            paint(0, z, 0.136, 2.41)
    # Edge fence, deep verge and uneven treeline enclose the playable ground.
    for s in (-1, 1):
        with local(name=f"Verge{s}"):
            surface("soil", s * 76.5, 0.5, 15, 147, g.white, 0, 0)
            surface("soil", s * 44, 79, 80, 10, g.white, 0, 0)
            surface("soil", s * 42, -78.5, 84, 11, g.white, 0, 0)
            fence((s * 68.7, -72.7), (s * 68.7, 73.7), True)
            fence((0, -72.7), (s * 68.7, -72.7))
            fence((s * 68.7, 73.7), (s * 10, 73.7), True)
            fence((s * 10, 73.7), (s * 7.083, 84), True)
            for i in range(26):
                oak(s * u(72, 83), -76 + i * 6 + u(-3, 3), u(12, 26))
            for i in range(14):
                oak(s * (2 + 6 * i), u(-83, -75), u(14, 24))
                oak(s * u(21, 83), u(76, 84), u(12, 22))
            for i in range(105):
                tuft(s * u(67.97, 70.8), u(-72, 73), u(0.25, 0.89))


def pole(x, z, row, on):
    with local(x, 0, z):
        box("slab", 0, 0.42, 0, 0.59, 0.84, 0.59, concrete, True, density=0.36)
        rod("enamel", (0, 0.8, 0), (0, 8.34, 0), 0.145, coal, 0.081, 8)
        collision((0, 4.52, 0), (0.24, 7.46, 0.24))
        panel(0, 8.32, 0, 0.165, 0.185, 3.8, coal)
        for sign in (-1, 1):
            with local(yaw=pi if sign == 1 else 0):
                if row:
                    panel(0, 2.7, 0.14, 1.04, 1.04, 0.076, sea)
                    print_sign(f"bay{row}", 0, 2.7, 0.188, 0.99, 0.99)
                g.beam("enamel", (0, 7.52, 0), (0, 8.36, 1.41), 0.074, 0.085, coal)
                panel(0, 8.33, 1.86, 0.99, 0.23, 1.23, coal)
                if on:
                    box("glow", 0, 8.21, 1.86, 0.85, 0.042, 1.11, gold)
                    lamp((0, 8.13, 1.86), 81, 19, gold, 0.55, 1.76, 0.79)


def island(x, z, row):
    with local(x, 0, z):
        box("slab", 0, 0.14, 0, 2.6, 0.28, 10.65, concrete, True, skip="u", density=0.34)
        surface("soil", 0, 0, 2.26, 10.27, g.white, 0.289, 0.33)
        for j in range(38):
            with local(y=0.29):
                tuft(u(-1.11, 1.11), u(-5.11, 5.11), u(0.26, 0.69))
        oak(0, -2.51, u(6.8, 10.8))
        pole(0, 2.69, row, row != 2 or x < 0)


def parking():
    for side in (-1, 1):
        with local(name=f"Parking{side}"):
            for row, z in enumerate((22, 40, 58), 1):
                # Eighteen 2.8 m bays across, with one pair given to a tree and lights.
                island(side * 29.8, z, row)
                for i in range(19):
                    x = side * (6 + i * 2.8)
                    paint(x, z, 0.105, 10.86)
                    if i not in (8, 18) and (row, i) not in ((1, 4), (3, 12)):
                        for d in (-1, 1):
                            box(
                                "slab",
                                x + side * 1.4,
                                0.066,
                                z + 0.4 * d,
                                1.59,
                                0.132,
                                0.21,
                                concrete,
                                skip="u",
                                density=0,
                            )
                paint(side * 31.2, z, 50.4, 0.102)
                pole(side * 57.56, z, row, row != 1)
                if row < 3:
                    for x in (17, 43):
                        arrow(x * side, z + 9, side * pi / 2 if row == 2 else -side * pi / 2)
            pole(side * 67.2, -37, 0, True)
            pole(side * 48.6, -71.42, 0, True)
            for i in range(14):
                x = side * (9 + i * 4.18)
                bollard(x, 9.49)
            for x in (15, 35, 47):
                with local(side * x, 0, 7.02):
                    box("slab", 0, 0.37, 0, 5.21, 0.74, 1.69, concrete, True, density=0.44)
                    surface("soil", 0, 0, 4.92, 1.42, g.white, 0.75, 0.47)
                    for j in range(42):
                        with local(y=0.745):
                            tuft(u(-2.38, 2.38), u(-0.67, 0.67), u(0.33, 1.18))


def directory():
    with local(8.48, 0, 70.41, -0.19, name="Directory"):
        box("slab", 0, 0.46, 0, 6.83, 0.92, 2.37, concrete, True, density=0.55)
        for s in (-1, 1):
            panel(s * 2.85, 6.58, 0, 0.48, 13.16, 0.84, sea, True, 0.34)
            panel(s * 2.85, 6.58, 0.433, 0.161, 13.16, 0.049, coral)
        panel(0, 6.32, 0, 5.65, 8.66, 0.52, coal, True, 0.23)
        panel(0, 11.72, 0, 6.64, 2.31, 0.76, coal, True, 0.38)
        for yaw in (0, pi):
            with local(yaw=yaw):
                for i, key in enumerate(("ion", "chemist", "cinema", "fresh")):
                    lightbox(key, 0, 3.65 + 1.79 * i, 0.397, 5.02, 1.31, i != 1, 0.86)
                lightbox("suncrest", 0, 11.72, 0.52, 6.39, 1.33)
                lightbox("badge", 0, 14.06, 0, 2.69, 2.69)
                lamp((0, 4.72, 0.95), 15, 11, ice, 0.39, 0)
        for x in (-3.58, 3.58):
            bollard(x, 1.6)
        for i in range(47):
            tuft(u(-3.85, 3.85), u(-1.6, -1.16), u(0.1, 0.65))
    with local(-5.61, 0, 77.83, name="Speed"):
        panel(0, 1.24, 0, 0.1, 2.48, 0.1, steel, True)
        panel(0, 2.02, 0, 1.05, 1.05, 0.13, coal)
        print_sign("ten", 0, 2.02, 0.071, 1, 1)


if __name__ == "__main__":
    with local(420, FLOOR, 54, -pi / 2):
        site()
        centre()
        parking()
        directory()
        abandoned()
    write(district="suncrest", size=2048, density_scale=22)
