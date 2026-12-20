"""Floor map for footsteps: what each 25 cm cell of the estate is floored with.

Writes art/footing.png, 432 x 432 over the same 108 m square as art/track.jpg.
R holds the ground floor and the grounds, G the upper floor and B the gravel coverage
of the paths outside, copied from the ground mask. Classes are 0 unknown, 64 boards,
128 tile or stone, 192 rug and 255 straw. make.py writes it after laying out the house;
`python3 tools/footing.py` lays the house out again and writes it on its own.
"""

import json
import sys

import numpy as np
from PIL import Image

import geo as g

SIZE = 432
SPAN = 108.0
OFFSET = (62.4, 66.6)  # the same mapping as the ground mask in tools/paths.py
CLASSES = {
    "floor": 64,
    "oak": 64,
    "barnwood": 64,
    "tile": 128,
    "stone": 128,
    "brick": 128,
    "slab": 128,
    "fieldstone": 128,
    "rug": 192,
    "runner": 192,
    "straw": 255,
}
# Floor heights: the grounds and ground floor, then the upper floor.
LEVELS = [(-0.75, 0.45), (3.3, 4.0)]


def write_footing():
    top = np.full((2, SIZE, SIZE), -np.inf, np.float32)
    kind = np.zeros((2, SIZE, SIZE), np.uint8)
    centres = (np.arange(SIZE) + 0.5) * SPAN / SIZE
    for mats in g.zones.values():
        for mat, faces in mats.items():
            value = CLASSES.get(mat)
            if not value:
                continue
            for points, normals, _, _, _, _ in faces:
                if normals[0][1] < 0.85:
                    continue
                y = sum(p[1] for p in points) / len(points)
                level = next((i for i, (lo, hi) in enumerate(LEVELS) if lo <= y <= hi), None)
                if level is None:
                    continue
                xz = np.array([(p[0] + OFFSET[0], p[2] + OFFSET[1]) for p in points])
                for tri in ([0, 1, 2], [0, 2, 3])[: len(points) - 2]:
                    a, b, c = xz[tri]
                    lo, hi = np.minimum(np.minimum(a, b), c), np.maximum(np.maximum(a, b), c)
                    i0, i1 = np.searchsorted(centres, [lo[0], hi[0]])
                    j0, j1 = np.searchsorted(centres, [lo[1], hi[1]])
                    if i1 <= i0 or j1 <= j0:
                        continue
                    px, pz = np.meshgrid(centres[i0:i1], centres[j0:j1])
                    d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
                    if abs(d) < 1e-9:
                        continue
                    u = ((b[1] - c[1]) * (px - c[0]) + (c[0] - b[0]) * (pz - c[1])) / d
                    v = ((c[1] - a[1]) * (px - c[0]) + (a[0] - c[0]) * (pz - c[1])) / d
                    inside = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
                    # The highest face wins, so a rug covers the boards beneath it.
                    region = top[level, j0:j1, i0:i1]
                    over = inside & (y >= region)
                    region[over] = y
                    kind[level, j0:j1, i0:i1][over] = value
    gravel = Image.open("art/track.jpg").convert("RGB").resize((SIZE, SIZE), Image.Resampling.BILINEAR)
    out = np.dstack([kind[0], kind[1], np.asarray(gravel)[:, :, 0]])
    Image.fromarray(out.astype(np.uint8)).save("art/footing.png")
    print("footing", {v: int((kind == v).sum()) for v in sorted(set(CLASSES.values()))})


if __name__ == "__main__":
    sys.path.insert(0, "tools")
    from craft import chandelier
    from details import details
    from grounds import grounds
    from house import porch, roof, stair, structure
    import rooms
    from wings import wings

    g.library = json.load(open("tools/cache/props.json"))
    structure()
    stair()
    porch()
    roof()
    for room in ("hall", "parlour", "library", "dining", "kitchen", "blue_room", "bath", "nursery"):
        getattr(rooms, room)()
    wings()
    chandelier(0, 4.72, 1.56, 2.28)
    chandelier(9, 2.303, 4.46, 1.097)
    grounds()
    details()
    write_footing()
