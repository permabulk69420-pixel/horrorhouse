"""Draw a scaled plan from the collision volumes recorded by the offline bake."""

import json
import struct
from math import degrees
from pathlib import Path

with open("tools/cache/estate.bin", "rb") as f:
    data = json.loads(f.read(struct.unpack("<I", f.read(4))[0]))

lines = []
emit = lines.append
paper = "#111a23"
ink = "#edddbd"
brass = "#e1aa65"
glass = "#94c6d6"
furniture = "#486170"
emit('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1080" width="1600" height="1080">')
emit("<title>Morrow House floor plans with furniture and open doorways</title>")
emit(f'<rect width="1600" height="1080" fill="{paper}"/>')
emit(
    '<g fill="none" stroke="#7f735d"><rect x="20" y="20" width="1560" height="1040"/><rect x="26" y="26" width="1548" height="1028"/></g>'
)


def label(x, y, title, size=17, color=ink, tracking=0, serif=False):
    family = "Liberation Serif" if serif else "DejaVu Sans"
    emit(
        f'<text x="{x}" y="{y}" text-anchor="middle" font-family="{family}" font-size="{size}" fill="{color}" letter-spacing="{tracking}">{title}</text>'
    )


def rect(x, z, w, d, col, angle=0, border="none", width=0):
    x, z, w, d, angle = [round(n, 4) for n in [x, z, w, d, angle]]
    emit(
        f'<rect transform="translate({x} {z}) rotate({angle})" x="{-w / 2}" y="{-d / 2}" width="{w}" height="{d}" fill="{col}" stroke="{border}" stroke-width="{width}"/>'
    )


label(800, 93, "MORROW HOUSE", 50, ink, 9, True)
for x in (303, 1297):
    rect(x, 77, 397, 1, "#7f735d")
    rect(x, 77, 9, 9, brass, 45)
rect(800, 584, 1, 786, "#364650")
scale = 25
for up, cx in enumerate((409, 1191)):
    label(cx, 165, ["GROUND FLOOR", "UPPER FLOOR"][up], 20, brass, 5)
    emit(f'<g transform="translate({cx} 591) scale({scale})">')
    # Draw the collision footprints at a slice just above the floor.
    for layer in ["slab", "fixture", "wall", "window", "door"]:
        for key, shapes in data["bodies"].items():
            if key.startswith(("Oak", "Drive", "Boundary", "Beyond")):
                continue
            for (x, y, z), (w, h, d), angle, pitch in shapes:
                if pitch:
                    continue
                floor = up * 3.6
                if abs(y + h / 2 - floor) < 0.005 and h > 0.19:
                    kind = "slab"
                    col, edge, width = "#1e303d", "none", 0
                elif y - h / 2 >= floor - 0.06 and y - h / 2 < floor + 1.0 and h >= 0.059:
                    if key.startswith("Door"):
                        kind = "door"
                        col, edge, width = brass, brass, 0.048
                    elif d == 0.07 and h == 2.0:
                        kind = "window"
                        col, edge, width = glass, "none", 0
                    elif d == 0.2 and h in (3.4, 0.797):
                        kind = "wall"
                        col, edge, width = ink, "none", 0
                        if h < 1:
                            col = "#436878"
                    else:
                        kind = "fixture"
                        col, edge, width = furniture, "#7f96a0", 0.022
                else:
                    continue
                if kind == layer:
                    rect(x, z, w, d, col, -degrees(angle), edge, width)
    for i in range(24):
        rect(0, -4.8 + (i + 0.5) * 8.1 / 24, 3.12, 8.1 / 24, "#354856", 0, "#9a937d", 0.027)
    emit(
        f'<path d="M0,1.62 V-3.1 M-.3,-2.63 L0,-3.1 L.3,-2.63" fill="none" stroke="{brass}" stroke-width=".079"/>'
    )
    if not up:
        for i in range(4):
            rect(0, -14.88 - i * 0.32, 3.4, 0.32, "#293c46", 0, "#9a937d", 0.026)
            rect(0, 12.66 + i * 0.32, 3.89, 0.32, "#293c46", 0, "#9a937d", 0.026)
    emit("</g>")
    for x, z, title in [
        (-9, -2.2, ["Library", "Bath"][up]),
        (9, -2.2, ["Kitchen", "Study"][up]),
        (-9, 1.55, ["Parlour", "Blue room"][up]),
        (9, 8.4, ["Dining room", "Nursery"][up]),
        (-4.6, -11.18, ["Garden walk", "Long gallery"][up]),
        (0, 6.52, ["Entry hall", "Gallery"][up]),
    ]:
        X, Y = cx + x * scale, 591 + z * scale
        rect(X, Y, len(title) * 9 + 31, 26, paper)
        label(X, Y + 6, title, 16)
    if not up:
        label(cx, 869, "Porch", 16)
        label(cx, 969, "D R I V E", 13, brass, 2)
    else:
        label(cx, 949, "5 m", 14, ink)
        for i in range(5):
            rect(cx - 50 + 25 * i, 921, 25, 5, brass if i % 2 == 0 else ink)
for i, (color, title) in enumerate(
    [(ink, "Walls"), (glass, "Windows"), (brass, "Doors"), (furniture, "Furnishings and rails")]
):
    x = [426, 602, 781, 1027][i]
    rect(x - len(title) * 4.3 - 25, 1011, 24, 7, color)
    label(x, 1017, title, 16)
emit("</svg>")
Path("docs/plan.svg").write_text("\n".join(lines) + "\n")
