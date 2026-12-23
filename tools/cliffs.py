"""Sculpt the headland as a solid, so the point can hang out over the water and the cave can
run in beneath it. Writes the mesh, its collision and the maps the shaders need.
"""

import sys
from math import ceil

import numpy as np
from PIL import Image
from scipy import ndimage

import coast as c

CELL = 0.55
LOW, HIGH = -17.0, 10.5
X0, X1, Z0, Z1 = -92.0, 92.0, c.JOIN, 360.0
rng = np.random.default_rng(1871)


def noise(shape, size):
    """Smooth value noise, `size` cells to a lump on each axis."""
    size = [size] * len(shape) if np.isscalar(size) else size
    small = [max(2, ceil(n / s) + 3) for n, s in zip(shape, size)]
    grid = rng.standard_normal(small)
    at = np.meshgrid(*[np.arange(n) / s + 1 for n, s in zip(shape, size)], indexing="ij", sparse=False)
    return ndimage.map_coordinates(grid, at, order=3, mode="nearest").astype(np.float32)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def blocks(gx, y, gz, size, drop):
    """Jointed rock breaks into blocks. Each stands out or in by its own amount."""
    from scipy.spatial import cKDTree

    pad = np.array(size)
    lo, hi = np.array([X0, LOW, Z0]) - pad, np.array([X1, HIGH, Z1]) + pad
    n = np.ceil((hi - lo) / pad).astype(int)
    cell = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing="ij"), axis=-1).reshape(-1, 3)
    # Alternate courses are staggered like masonry.
    seeds = cell + rng.uniform(0.12, 0.88, cell.shape)
    seeds[:, 0] += 0.5 * (cell[:, 1] % 2)
    out = rng.uniform(-1, 1, len(seeds)).astype(np.float32)
    gone = rng.random(len(seeds)) < drop
    out[gone] -= 1.6
    pts = np.stack(np.broadcast_arrays(gx[:, None, :], y[None, :, None] + (gx * 0.045 + gz * 0.02)[:, None, :], gz[:, None, :]), axis=-1)
    _, near = cKDTree(seeds).query(((pts.reshape(-1, 3) - lo) / pad).astype(np.float32), workers=2)
    return out[near].reshape(pts.shape[:3])


def solid():
    """Negative inside rock."""
    nx, ny, nz = (int(round((b - a) / CELL)) + 1 for a, b in ((X0, X1), (LOW, HIGH), (Z0, Z1)))
    x = X0 + np.arange(nx) * CELL
    y = LOW + np.arange(ny) * CELL
    z = Z0 + np.arange(nz) * CELL
    gx, gz = np.meshgrid(x, z, indexing="ij")
    land = c.inside(gx, gz)
    top = c.ground(gx, gz)
    # The turf rolls over the lip.
    # The stairs down to the cove need a level edge to land on.
    landing = np.exp(-(((gx + 29.2) / 2.4) ** 2 + ((gz - 292.6) / 2.6) ** 2) ** 2)
    top = top - 1.1 * (1 - landing) * np.exp(-np.clip(land, 0, 20) / 1.1)
    # How far the foot of the cliff is cut back beneath its top. Most at the point.
    tip = np.exp(-(((gx - 11) / 30) ** 2 + ((gz - 343) / 17) ** 2) ** 1.7)
    cove = np.exp(-(((gx + 33) / 15) ** 2 + ((gz - 279) / 22) ** 2) ** 2)
    Y = y[None, :, None]
    shape = (nx, ny, nz)
    # Bedded rock: thin courses that stand proud or weather back, dipping gently to the east.
    dip = (gx * 0.045 + gz * 0.02)[:, None, :]
    bed = Y + dip
    courses = np.interp(bed.ravel(), np.arange(-40, 40, 0.62), rng.uniform(-1, 1, 130)[: len(np.arange(-40, 40, 0.62))]).reshape(
        bed.shape
    )
    lumps = noise(shape, (15, 13, 15)) * 1.15 + noise(shape, (6, 7, 6)) * 0.42 + noise(shape, (2.7, 2.2, 2.7)) * 0.16
    # Vertical joints split the face into buttresses and gullies.
    ribs = noise((nx, nz), 9)[:, None, :] * 0.95 + np.abs(noise((nx, nz), 4.4))[:, None, :] * 0.7
    big = blocks(gx, y, gz, (5.2, 2.1, 5.2), 0.08)
    small = blocks(gx, y, gz, (2.6, 0.9, 2.6), 0.03)
    face = lumps * 0.72 + courses * 0.62 + ribs * 0.8 + big * 0.46 + small * 0.2
    under = (c.step(2.9, -2.0, Y) * 0.7 + c.step(-1.0, -9.0, Y) * 0.3) * (tip * 13.5)[:, None, :] - (1 - tip - cove).clip(0, 1)[:, None, :] * c.step(3, -13, Y) * 3.0
    under = under + cove[:, None, :] * c.step(3, -9, Y) * 0.5
    wall = -(land[:, None, :] - under) + face * c.step(5.0, 2.2, Y - 0)
    # Close to the turf the edge follows the drawn line.
    f = smax(wall, Y - top[:, None, :], 0.55)
    # Stacks standing off the point.
    for sx, sz, r, h in c.STACKS:
        d = np.hypot(gx - sx, gz - sz)[:, None, :]
        s = d - (r - (Y - c.SEA) * r * 0.045) + face * 0.75
        f = smin(f, smax(s, Y - h, 1.2), 0.5)
    # The cave: a chain of rounded voids.
    void = np.full(shape, 50.0, np.float32)
    for a, b in zip(c.CAVE, c.CAVE[1:]):
        ax, az, ay, ar = a
        bx, bz, by, br = b
        dx, dy, dz = bx - ax, by - ay, bz - az
        n = dx * dx + dy * dy + dz * dz
        px, py, pz = gx[:, None, :] - ax, Y - ay, gz[:, None, :] - az
        t = np.clip((px * dx + py * dy + pz * dz) / n, 0, 1)
        d = np.sqrt((px - t * dx) ** 2 + ((py - t * dy) * 1.12) ** 2 + (pz - t * dz) ** 2) - (ar + t * (br - ar))
        void = smin(void, d, 1.5)
    f = smax(f, -(void + lumps * 0.5 + courses * 0.25 + big * 0.55 + small * 0.28), 0.45)
    # Fallen rock and the wave-cut platform along the foot.
    away, run = c.along(c.LEDGE, gx, gz)
    # It comes up out of the shingle over the first few metres.
    walk = c.WALK - 0.42 * (1 - c.step(0, 4.5, run))
    walk = walk[:, None, :]
    shelf = np.maximum(away[:, None, :] - 1.9, Y - walk) - np.clip(noise((nx, nz), 5), -0.4, 1.4)[:, None, :] * 0.5
    f = smin(f, shelf, 0.35)
    # Headroom along that walk, clear of rock, with a flat floor.
    clear = np.maximum(away[:, None, :] - 1.15, np.maximum(walk + 0.02 - Y, Y - walk - 2.7))
    f = np.maximum(f, -clear)
    # The cove floor.
    sand = c.beach(gx, gz)
    cove_mask = c.step(-24, -30, gx) * c.step(256, 262, gz) * (1 - c.step(299, 305, gz))
    f = smin(f, (Y - sand[:, None, :]) * 0.9 + (1 - cove_mask[:, None, :]) * 9, 0.6)
    # Boulders at the cliff foot in the cove.
    for _ in range(26):
        bz = rng.uniform(259, 303)
        edge = -29.5 - 5 * abs(bz - 281) / 22 + rng.uniform(-3.5, 0.5)
        r = rng.uniform(0.35, 1.25)
        if abs(bz - 287) < 5.5 or abs(bz - 268) < 4.5 or abs(bz - 299) < 3:
            continue
        d = np.sqrt((gx - edge)[:, None, :] ** 2 + ((Y - c.beach(edge, bz) - r * 0.2) * 1.3) ** 2 + (gz - bz)[:, None, :] ** 2)
        f = smin(f, d - r + lumps * 0.2, 0.15)
    # The road needs to sit proud of the grass.
    return f.astype(np.float32), (x, y, z), land, top


def build():
    from skimage.measure import marching_cubes

    f, (x, y, z), land, top = solid()
    verts, faces, _, _ = marching_cubes(f, 0.0, spacing=(CELL,) * 3)
    verts += [X0, LOW, Z0]
    # Drop loose crumbs, the closed bottom and everything well under water or out of reach.
    keep = verts[faces].max(axis=1)
    ok = (keep[:, 1] > c.SEA - 1.0) & (np.abs(verts[faces][:, :, 0]).max(axis=1) < 90)
    faces = faces[ok]
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    n = len(verts)
    e = np.concatenate((faces[:, [0, 1]], faces[:, [1, 2]]))
    _, part = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), directed=False)
    size = np.bincount(part[faces[:, 0]], minlength=part.max() + 1)
    faces = faces[size[part[faces[:, 0]]] > 90]
    used, inverse = np.unique(faces, return_inverse=True)
    return verts[used], inverse.reshape(-1, 3), f, (x, y, z), land, top


if __name__ == "__main__":
    v, t, f, axes, land, top = build()
    print(len(v), len(t), v.min(axis=0), v.max(axis=0))
    np.savez_compressed("tools/cache/headland_raw.npz", v=v, t=t)
