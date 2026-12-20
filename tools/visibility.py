"""Bake room visibility from the same wall spans, decks and mesh data as the estate.

The casting volumes stop at door jambs and window sills. Uncertain views stay
visible. The table is embedded in estate.scn by pack.gd, including mesh groups.
"""

import ctypes
import json
import math
import struct
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

CACHE = Path("tools/cache")
# y slices are tighter at typical head heights. Include space either side of
# the boundary for both eyes, head motion and the near clip plane.
LEVELS = [-1.4, .64, 1.32, 2.07, 3.45, 4.83, 5.67, 7.4]
X0, Z0, NX, NZ, STEP = -51, -60, 116, 124, .75
PAD = .21
# A second, single-storey grid covers the view back across the wall from the
# road. Its samples follow the seven house levels in the same packed table.
ROAD = dict(x0=-174, z0=33, nx=105, nz=56, step=2, bottom=-1.4, top=3.45)


def head_cells():
    y, z, x = np.mgrid[:len(LEVELS)-1, :NZ, :NX]
    x, z = X0 + x*STEP, Z0 + z*STEP
    floor = np.array(LEVELS)
    lo = np.stack([x, floor[y], z], axis=-1) - PAD
    hi = np.stack([x + STEP, floor[y+1], z + STEP], axis=-1) + PAD
    return np.concatenate([lo, hi], axis=-1).reshape(-1, 6).astype('f')


def surfaces(file):
    def header():
        size = file.read(4)
        if size:
            return json.loads(file.read(struct.unpack("<I", size)[0]))

    meta = header()
    yield meta
    while h := header():
        zone, material, count, indices, lod = h
        pts = np.fromfile(file, "<f4", count * 3).reshape(-1, 3)
        file.seek(count * 11 * 4, 1)  # normals, two UV sets, vertex colours
        ids = np.fromfile(file, "<i4", indices + lod).reshape(-1, 3)
        if material == "oak_bark" and zone.startswith("Oak"):
            # Godot simplifies the foreground trunks after the light bake.
            # All levels share this convex bound, including the new chords.
            box = np.r_[pts.min(0)-.01, pts.max(0)+.01]
            yield zone, material, indices//3, box.reshape(1, 6)
            continue
        if zone in meta["hinges"]:
            # Include every possible rotation around the upright hinge.
            # The collision shape and hinge continue to exist while culled.
            (x, _, z), _ = meta["hinges"][zone]
            r = np.linalg.norm(pts[:, [0, 2]] - [x, z], axis=1).max() + .02
            sweep = [x-r, pts[:, 1].min()-.02, z-r, x+r, pts[:, 1].max()+.02, z+r]
            yield (zone, material, indices // 3, np.array([sweep], dtype='f'))
            continue
        # Bound both triangle lists, including any long chords from coarser LODs.
        triangles = pts[ids]
        pad = .06 if material == "twig" else .012
        boxes = np.column_stack((triangles.min(1) - pad, triangles.max(1) + pad))
        yield (zone, material, indices // 3, boxes)


def maximal_rectangles(rects):
    """Union neighbouring blocker spans without bridging any opening."""
    u, v = (np.unique(np.array(rects)[:, [j, j+2]]) for j in [0, 1])
    solid = np.zeros((len(u)-1, len(v)-1), dtype=bool)
    for x0, y0, x1, y1 in rects:
        i, j = u.searchsorted([x0, x1])
        k, l = v.searchsorted([y0, y1])
        solid[i:j, k:l] = True
    for k in range(len(v)-1):
        span = np.ones(len(u)-1, dtype=bool)
        for l in range(k+1, len(v)):
            span &= solid[:, l-1]
            if not span.any():
                break
            edges = np.flatnonzero(np.diff(span, prepend=False, append=False))
            for i, j in edges.reshape(-1, 2):
                if k and solid[i:j, k-1].all():
                    continue
                if l < len(v)-1 and solid[i:j, l].all():
                    continue
                yield u[i], v[k], u[j], v[l]


def blockers(bodies):
    # Only structural spans from house.wall and house.deck. Leave the
    # diagonal tower faces and the stepped collision proxies at their corners
    # out of the occluder set. A conservative overdraw is safe there.
    planes = defaultdict(list)
    # The gallery ceiling spans the central stair void. The floor does not.
    planes[1, 7.0].append((-2.1, -4.8, 2.1, 5.4))
    for zone, shapes in bodies.items():
        if zone.startswith("Door_") or zone in ("Stair", "Porch"):
            continue
        for (x, y, z), (w, h, d), yaw, pitch in shapes:
            if pitch or abs(math.sin(2*yaw)) > 1e-6:
                continue
            if ((zone in ("BarnWalls","Workshop") and d == .24)
                    or (zone.startswith("Boundary") and d == .46)):
                # Only masonry and siding, excluding glass, posts and the gates.
                axis = 0 if abs(math.sin(yaw)) > .5 else 2
                at, u = (x, z) if axis == 0 else (z, x)
                rect = (u-w/2, y-h/2, u+w/2, y+h/2)
                planes[axis, round(at, 4)].append(np.round(rect, 4))
            elif zone == "BarnLoft" and h == .194:
                planes[1, y].append((x-w/2, z-d/2, x+w/2, z+d/2))
            elif d == .2 and round(h, 4) in (3.4, .797, .597, .986, .71):
                axis = 0 if abs(math.sin(yaw)) > .5 else 2
                at, u = (x, z) if axis == 0 else (z, x)
                rect = (u-w/2, y-h/2, u+w/2, y+h/2)
                spans = planes[axis, round(at, 5)]
                spans.append(np.round(rect, 5))
                # The slab edge closes the band between successive walls.
                if abs(y + h/2 - 3.4) < .001:
                    spans.append(np.round((u-w/2, 3.4, u+w/2, 3.6), 5))
            elif h == .2 and abs(y - 3.5) < .001 and d > .3 and w > 1.:
                deck = np.round([x-w/2, z-d/2, x+w/2, z+d/2], 5)
                planes[1, 3.5].append(deck)
                planes[1, 7.0].append(deck)
    # At a T or L junction the adjoining wall has 20 cm thickness.
    # Close only that overlap so corners are solid at oblique angles.
    for (axis, at), spans in planes.items():
        if axis == 1:
            continue
        for (across, other), panels in planes.items():
            if across != 2-axis:
                continue
            for x0, y0, x1, y1 in list(panels):
                if x0 <= at <= x1 and x1 - x0 > .20:
                    spans.append((other-.093, y0, other+.093, y1))
    result = []
    for (axis, at), spans in planes.items():
        order = [(2, 1), (0, 2), (0, 1)][axis]
        for u0, v0, u1, v1 in maximal_rectangles(spans):
            box = np.full(6, at, dtype='f')
            a, b = order
            box[[a, b, a+3, b+3]] = [u0+.003, v0+.003, u1-.003, v1-.003]
            result.append(box)
    return np.array(result, 'f')


def outdoor_cells():
    # The open grounds need fewer distinct views than the rooms. Combine
    # adjacent outdoor cells by bounding their union, including all padding.
    # Map the conservative result back to the regular grid used by the player.
    full = head_cells()
    x, z = full[:, 0], full[:, 2]
    house = (x > -17) & (x < 26) & (z > -26) & (z < 21)
    barn = (x > -42) & (x < -20) & (z > -44) & (z < -20)
    ids = np.arange(len(full))
    y, j, i = np.unravel_index(ids, (len(LEVELS)-1, NZ, NX))
    coarse = (np.minimum(y, 3)*NZ + j//2*2)*NX + i//2*2
    _, mapping = np.unique(np.where(house | barn, ids, coarse), return_inverse=True)
    bounds = np.empty((mapping.max()+1, 6), dtype='f')
    bounds[mapping] = full
    np.minimum.at(bounds[:, :3], mapping, full[:, :3])
    np.maximum.at(bounds[:, 3:], mapping, full[:, 3:])
    z,x = np.mgrid[:ROAD["nz"], :ROAD["nx"]]
    step = ROAD["step"]
    x,z = ROAD["x0"]+x*step, ROAD["z0"]+z*step
    low = np.full_like(x, ROAD["bottom"], dtype=float)
    high = np.full_like(x, ROAD["top"], dtype=float)
    lane = np.stack([x-PAD, low-PAD, z-PAD, x+step+PAD, high+PAD, z+step+PAD],axis=-1)
    lane = lane.reshape(-1,6).astype("f")
    return np.vstack([bounds,lane]), np.r_[mapping, np.arange(len(lane))+len(bounds)]


def bake():
    with (CACHE / "estate.bin").open("rb") as file:
        it = surfaces(file)
        panels = blockers(next(it)["bodies"])
        parts = list(it)
    cells, mapping = outdoor_cells()
    boxes = np.concatenate([p[3] for p in parts])
    offsets = np.cumsum([0] + [len(p[3]) for p in parts], dtype=np.int32)
    flags = np.empty((len(parts), len(cells)), dtype=np.uint8)
    fn = ctypes.CDLL(str(CACHE / "visibility.so")).visibility
    fn.restype = None

    def ptr(a):
        return ctypes.c_void_p(a.ctypes.data)

    fn(ptr(panels), len(panels), ptr(cells), len(cells), ptr(boxes), ptr(offsets), len(parts), ptr(flags))
    # Small ground details disappear into the low mist long before the tree
    # crowns. Keep the building silhouettes, gates and windows at all ranges.
    # Use the nearest edges of both bounds, including the stereo padding.
    for i, (zone, mat, _, boxes) in enumerate(parts):
        if zone.startswith("Oak") and mat in ("soil", "paint", "oak"):
            reach = 38.
        elif zone in ("BarnCart", "BarnCourt", "BarnStores", "BarnLoft", "BarnFrame", "KitchenGarden"):
            reach = 58.
        elif mat in ("porcelain", "gilt", "crystal", "hide", "cloth", "rug", "runner", "portraits"):
            reach = 37.
        elif zone.startswith("Boundary") and mat in ("soil", "paint"):
            reach = 48.
        else:
            continue
        gap = np.maximum(boxes[:, :3].min(0) - cells[:, 3:], cells[:, :3] - boxes[:, 3:].max(0))
        flags[i, (np.maximum(gap, 0)**2).sum(1) > reach**2] = 0
    print(len(panels), "solid wall and floor rectangles,", len(cells), "view cells")
    return parts, flags[:, mapping].copy()


def group(parts, flags):
    """Keep draw batches intact. Group materials with similar sightlines to
    limit the number of scene nodes and visibility changes on the headset.
    """
    rooms = defaultdict(list)
    for i, row in enumerate(flags):
        zone, _, tris, _ = parts[i]
        rooms[zone].append(([i], row, tris + 1500))
    indices = [-1] * len(parts)
    masks = []
    for zone, items in rooms.items():
        limit = 1 if zone in ("Drive", "Briars") or zone.startswith(("Door_", "Wardrobe_")) else 4
        while len(items) > limit:
            def cost(pair):
                (_, a, wa), (_, b, wb) = (items[i] for i in pair)
                return wa * np.count_nonzero(b > a) + wb * np.count_nonzero(a > b)

            i, j = min(combinations(range(len(items)), 2), key=cost)
            b, fb, wb = items.pop(j)
            a, fa, wa = items[i]
            items[i] = (a+b, fa | fb, wa+wb)
        for ids, mask, _ in items:
            for i in ids:
                indices[i] = len(masks)
            masks.append(mask)
    data = np.packbits(np.stack(masks, axis=1), axis=1, bitorder="little")
    meta = dict(groups=indices, x0=X0, z0=Z0, nx=NX, nz=NZ, step=STEP, heights=LEVELS,
                stride=data.shape[1], size=len(masks), road=ROAD)
    with (CACHE / "visibility.bin").open("wb") as f:
        header = json.dumps(meta).encode()
        f.write(struct.pack("<I", len(header)))
        f.write(header)
        data.tofile(f)
    print(len(masks), "mesh groups,", data.nbytes, "visibility bytes")


if __name__ == "__main__":
    group(*bake())
