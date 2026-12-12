"""Bake lighting, pack lightmap charts, then write Godot mesh buffers."""

import ctypes
import json
import os
import struct
import time
from math import ceil

import geo as g
import numpy as np
from geo import add, length, mul, sub
from PIL import Image

SIZE = 4096
DENSITY = int(os.getenv("DENSITY", 24))
quality = int(os.getenv("QUALITY", 10))
start = time.time()


def log(*s):
    print(round(time.time() - start, 2), *s, flush=True)


def sample(pts, norms):
    p, q, _, r = pts
    u, v = sub(q, p), sub(r, p)
    w, h = length(u), length(v)
    return w, h


def distant_bark(segments):
    """Join alternate samples of each sweep without disturbing tips, forks or UV seams.
    Faces are ordered along the bough, then around the cross section.
    """
    out = []
    base = 0
    index = 0
    for start, (sides, rows, steps, cap) in segments.items():
        assert start == index

        def corner(i, j):
            end = i == rows
            right = j == sides
            a = base + 4 * ((i - end) * sides + j - right)
            return a + (3 - right if end else right)

        jumps = max(3, (sides + 1) // 2)
        angles = [round(j * sides / jumps) for j in range(jumps + 1)]
        for i in range(0, rows, steps):
            for j, k in zip(angles, angles[1:]):
                a, b = corner(i, j), corner(i, k)
                c, d = corner(i + steps, k), corner(i + steps, j)
                out.extend((a, c, b, a, d, c))
        base += rows * sides * 4
        index += rows * sides
        if cap:
            for j, k in zip(angles, angles[1:]):
                out.extend((base, base + 3 * (k - 1) + 2, base + 3 * j + 1))
            base += 3 * sides
            index += sides
    return index, np.array(out, np.int32)


def moving_light(calc):
    """Sample the house bake from six directions on a half-metre grid.

    Four horizontal tiles hold the mean and the three signed gradients. Stack
    XZ slices vertically for filtering in the Compatibility renderer.
    """
    y, z, x = np.mgrid[-2:16, -56:72, -56:56]
    points = np.column_stack((x.ravel(), y.ravel(), z.ravel())).astype(np.float32) * 0.5
    axes = np.eye(3, dtype=np.float32)
    dirs = np.vstack((axes, -axes))
    samples = np.empty((6, len(points), 6), dtype=np.float32)
    samples[:, :, :3] = points
    samples[:, :, 3:] = dirs[:, None, :]
    field = calc(samples.reshape(-1, 6)).reshape(6, 18 * 128, 112, 3)
    tiles = [field.mean(axis=0) * 96]
    for i in range(3):
        tiles.append(128 + (field[i] - field[i + 3]) * 64)
    atlas = np.clip(np.rint(np.concatenate(tiles, axis=1)), 0, 255).astype(np.uint8)
    Image.fromarray(atlas).save("vr/room_light.png")
    log("moving light", len(points), "probes")


def write(probes_only=False):
    charts = []
    tris = []
    surfaces = []
    samples = []
    references = []
    count = 0
    for z, mats in g.zones.items():
        for mat, faces in mats.items():
            verts = []
            indices = []
            details = g.near_only.get((z, mat))
            distant = []
            for index, (points, norms, uv, tint, casts, density) in enumerate(faces):
                if casts:
                    tris.append(points[:3])
                    if len(points) == 4:
                        tris.append((points[0], points[2], points[3]))
                base = len(verts)
                # Godot uses clockwise front faces
                indices.extend([base, base + 2, base + 1])
                if len(points) == 4:
                    indices.extend([base, base + 3, base + 2])
                if details and index not in details:
                    distant.extend(indices[-(6 if len(points) == 4 else 3) :])
                use = False
                if len(points) == 4 and density and mat not in ("glow", "glass", "pane", "twig"):
                    w, h = sample(points, norms)
                    if w * h > 0.128 and min(w, h) > 0.095:
                        a, b = (max(2, ceil(k * DENSITY * density)) for k in (w, h))
                        charts.append((a + 4, b + 4, points, norms[0], count))
                        use = True
                center = mul(tuple(map(sum, zip(*points))), 1 / len(points))
                for p, n, tex in zip(points, norms, uv):
                    verts.append((*p, *n, *tex, 0.0, 0.0, *tint, 1.0 if use else 0.0))
                    if not use and mat not in ("glow", "glass", "pane", "twig"):
                        samples.append((*add(p, mul(sub(center, p), 0.016)), *n))
                        references.append(count)
                    count += 1
            surfaces.append(
                [
                    z,
                    mat,
                    np.array(verts, np.float32),
                    np.array(indices, np.int32),
                    np.array(distant, np.int32),
                ]
            )
    log("vertices", count, "shadow tris", len(tris), "lamps", len(g.lamps))
    data = np.concatenate([s[2] for s in surfaces])
    for s in surfaces:
        s[2] = len(s[2])
    tri = np.array(tris, np.float32)
    lights = np.array(g.lamps, np.float32)
    bake = ctypes.CDLL("tools/cache/bake.so").illuminate
    bake.restype = None

    def calc(v):
        out = np.empty((len(v), 3), np.float32)
        ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p)
        bake(len(tri), ptr(tri), len(lights), ptr(lights), len(v), ptr(v), ptr(out), quality)
        return out

    moving_light(calc)
    if probes_only:
        return

    # Share lighting on smooth seams, including the UV wrap of swept branches.
    # Full vertex welding follows after shading so material boundaries remain sharp.
    # Small props store irradiance directly in COLOR. Larger faces use UV2.
    base_tint = data[:, 10:14].copy()
    data[references, 10:13] *= calc(np.array(samples, np.float32))
    log("vertex lighting", len(samples))
    del samples, references
    pixels = np.zeros((SIZE, SIZE, 6), np.float32)
    x = y = row = 0
    for w, h, points, n, i in sorted(charts, key=lambda c: -c[1]):
        if x + w > SIZE:
            y += row
            row = x = 0
        row = max(row, h)
        assert y + h <= SIZE, ("lightmap full", w, h)
        data[i : i + 4, 8:10] = (
            np.array([[x + 2, y + 2], [x + w - 2, y + 2], [x + w - 2, y + h - 2], [x + 2, y + h - 2]]) / SIZE
        )
        p, q, _, r = np.asarray(points)
        us = np.clip((np.arange(w) - 1.5) / (w - 4), 0.001, 0.999)
        vs = np.clip((np.arange(h) - 1.5) / (h - 4), 0.001, 0.999)
        region = pixels[y : y + h, x : x + w]
        region[:, :, :3] = p + (q - p) * us[None, :, None] + (r - p) * vs[:, None, None]
        region[:, :, 3:] = n
        x += w
    log("lightmap occupied rows", y + row, "charts", len(charts))
    atlas = np.zeros((SIZE, SIZE, 3), np.uint8)
    rgb = calc(pixels[: y + row].reshape(-1, 6)).reshape(y + row, SIZE, 3)
    atlas[: y + row] = np.clip(np.rint(rgb * 76), 0, 255)
    Image.fromarray(atlas).save("art/light.png", compress_level=2)
    log("baked")
    with open("tools/cache/estate.bin", "wb") as file:

        def meta(obj):
            raw = json.dumps(obj).encode("utf8")
            file.write(struct.pack("<I", len(raw)))
            file.write(raw)

        meta(dict(bodies=g.bodies, hinges=g.hinges, materials=g.materials, halos=g.halos))
        i = 0
        for zone, mat, n, ids, lod in surfaces:
            v = data[i : i + n]
            if mat == "bark" and zone in g.sweeps:
                handled, lod = distant_bark(g.sweeps[zone])
                assert handled == len(g.zones[zone][mat])
                assert min(lod) >= 0 and max(lod) < n
            # Preserve sharp normals, colour changes and separate lightmap islands.
            if mat in (
                "bark",
                "gilt",
                "crystal",
                "porcelain",
                "hide",
                "steel",
                "iron",
                "oak",
                "ivory",
                "paint",
                "cloth",
            ):
                # Position, normal, both UV sets, lightmap flag. Vertices that
                # coincide on a smooth profile have the same base tint.
                key = np.concatenate([np.round(v[:, :10], 5), base_tint[i : i + n]], axis=1)
                key[key == 0] = 0
                _, first, inverse = np.unique(key.view("V56").ravel(), return_index=True, return_inverse=True)
                if len(first) < len(v) * 0.97:
                    colors = np.zeros((len(first), 3), np.float32)
                    np.add.at(colors, inverse, v[:, 10:13])
                    v = v[first]
                    v[:, 10:13] = colors / np.bincount(inverse)[:, None]
                    ids = inverse[ids].astype(np.int32)
                    lod = inverse[lod].astype(np.int32)
            meta([zone, mat, len(v), len(ids), len(lod)])
            v[:, 10:13] /= 3
            for a, b in ((0, 3), (3, 6), (6, 8), (8, 10), (10, 14)):
                file.write(v[:, a:b].copy().tobytes())
            file.write(ids.tobytes())
            file.write(lod.tobytes())
            i += n
    log(len(surfaces), "surfaces", sum(len(s[3]) for s in surfaces) // 3, "triangles")
