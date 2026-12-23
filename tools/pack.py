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
# These carry their own light, or make it up in their shaders.
UNLIT = ("glow", "glass", "pane", "twig", "electric", "fault", "sea")


def log(*s):
    print(round(time.time() - start, 2), *s, flush=True)


def sample(pts, norms):
    p, q, _, r = pts
    u, v = sub(q, p), sub(r, p)
    w, h = length(u), length(v)
    return w, h


class Field(ctypes.Structure):
    """Coarse overcast irradiance for light reflected around rooms. See bake.cpp."""

    _fields_ = [
        ("e", ctypes.c_void_p),
        ("ok", ctypes.c_void_p),
        ("x", ctypes.c_float),
        ("y", ctypes.c_float),
        ("z", ctypes.c_float),
        ("step", ctypes.c_float),
        ("nx", ctypes.c_int),
        ("ny", ctypes.c_int),
        ("nz", ctypes.c_int),
    ]


def probe_grid(district):
    """Sample points 0.5 m apart indoors and 1 m along the road, Y slowest and X fastest."""
    if district == "approach":
        y, z, x = np.mgrid[-1:7, 28:206, -74:50] * 2
    elif district == "headland":
        y, z, x = np.mgrid[-15:13, 200:350, -80:62] * 2
    elif district == "cutting":
        y, z, x = np.mgrid[-1:3, 50:230, -356:-70] * 2
    elif district == "east":
        y, z, x = np.mgrid[-1:3, 24:96, 48:336] * 2
    elif district == "suncrest":
        # Two-metre spacing includes the full height of the shopping centre.
        y, z, x = np.mgrid[-2:16:2, -30:138:2, 336:504:2] * 2
    elif district == "station":
        y, z, x = np.mgrid[-2:16, 270:430, -896:-704]
    else:
        y, z, x = np.mgrid[-2:16, -120:66, -102:74]
    points = np.column_stack((x.ravel(), y.ravel(), z.ravel())).astype(np.float32) * 0.5
    return points, x.shape


def probe_tiles(field, shape):
    """Four horizontal tiles hold the mean and the three signed gradients. Stack
    XZ slices vertically for filtering in the Compatibility renderer."""
    field = field.reshape(6, -1, shape[2], 3)
    tiles = [field.mean(axis=0) * 96]
    for i in range(3):
        tiles.append(128 + (field[i] - field[i + 3]) * 64)
    atlas = np.clip(np.rint(np.concatenate(tiles, axis=1)), 0, 255).astype(np.uint8)
    return atlas


def moving_light(calc, district):
    """Light for things that move: six directions at each grid point, night and day.

    The same grid first gathers the overcast sky twice, the second time with its own
    reflections, to give the day bake the light that bounces in from windows.
    """
    points, shape = probe_grid(district)
    axes = np.eye(3, dtype=np.float32)
    dirs = np.vstack((axes, -axes))
    samples = np.empty((6, len(points), 6), dtype=np.float32)
    samples[:, :, :3] = points
    samples[:, :, 3:] = dirs[:, None, :]
    samples = samples.reshape(-1, 6)
    ny, nz, nx = shape
    inside = np.empty(len(samples), np.float32)
    keep = []

    def field(day):
        e = np.ascontiguousarray((day * day).reshape(6, -1, 3).transpose(1, 0, 2), np.float32)
        keep[:] = [e, ok]
        f = Field(e.ctypes.data, ok.ctypes.data, *points[0], points[1, 0] - points[0, 0], nx, ny, nz)
        keep.append(f)
        return f

    _, day = calc(samples, quality=4, lamps=False, inside=inside)
    # Inside a wall most rays meet the back of a surface.
    ok = (inside.reshape(6, -1).mean(axis=0) < 0.2).astype(np.uint8)
    _, day = calc(samples, quality=4, lamps=False, field=field(day))
    reflected = field(day)
    night, day = calc(samples, field=reflected)
    name = "room" if district == "estate" else district
    night_tiles = probe_tiles(night, shape)
    day_tiles = probe_tiles(day, shape)
    if district in ("east", "suncrest"):
        # Two times of day in one sampler. The section owns this texture.
        Image.fromarray(np.vstack((night_tiles, day_tiles))).save(f"vr/{name}_light.png")
    else:
        Image.fromarray(night_tiles).save(f"vr/{name}_light.png")
        Image.fromarray(day_tiles).save(f"vr/{name}_day.png")
    log("moving light", len(points), "probes,", int(ok.sum()), "open")
    return keep


def shelter(roofs, district):
    """Height of the first roof above each 25 cm cell, for the rain. 0 is open sky,
    otherwise (height + 4) * 8. The rectangle goes beside it in a JSON file."""
    pts = np.array(roofs, np.float32)
    low = pts[:, :, [0, 2]].reshape(-1, 2).min(axis=0) - 1
    high = pts[:, :, [0, 2]].reshape(-1, 2).max(axis=0) + 1
    step = max(0.25, float((high - low).max()) / 2048)
    nx, nz = (int(ceil(k)) for k in (high - low) / step)
    height = np.empty((nz, nx), np.float32)
    lib = ctypes.CDLL("tools/cache/bake.so")
    lib.shelter(
        len(pts), pts.ctypes.data_as(ctypes.c_void_p), nx, nz, ctypes.c_float(low[0]), ctypes.c_float(low[1]),
        ctypes.c_float(step), height.ctypes.data_as(ctypes.c_void_p),
    )
    # The headland runs from the beach to the lantern, more than the usual code can hold.
    base, scale = (18, 4) if district == "headland" else (4, 8)
    code = np.where(height < -100, 0, np.clip(np.rint((height + base) * scale), 1, 255)).astype(np.uint8)
    name = "room" if district == "estate" else district
    Image.fromarray(code).save(f"vr/{name}_shelter.png")
    with open(f"vr/{name}_shelter.json", "w") as file:
        json.dump(dict(x=float(low[0]), z=float(low[1]), step=step, width=nx, depth=nz, base=base, scale=scale), file)
    log("shelter", nx, "x", nz, "cells of", step, "m")


def write(probes_only=False, district="estate", size=SIZE, density_scale=DENSITY):
    lightmap = "light" if district == "estate" else district+"_light"
    charts = []
    tris = []
    roofs = []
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
                    # Rain falls through the trees.
                    if mat not in ("twig", "bark", "oak_bark"):
                        roofs.append(tris[-1])
                        if len(points) == 4:
                            roofs.append(tris[-2])
                base = len(verts)
                # Godot uses clockwise front faces
                indices.extend([base, base + 2, base + 1])
                if len(points) == 4:
                    indices.extend([base, base + 3, base + 2])
                if details and index not in details:
                    distant.extend(indices[-(6 if len(points) == 4 else 3) :])
                use = False
                if density == g.PLAN:
                    # Lit by the map laid over the ground, filled in below.
                    for p, n, tex in zip(points, norms, uv):
                        verts.append((*p, *n, *tex, p[0], p[2], *tint, 2.0, *tint))
                        count += 1
                    continue
                if len(points) == 4 and density and mat not in UNLIT:
                    w, h = sample(points, norms)
                    if w * h > 0.128 and min(w, h) > 0.095:
                        a, b = (max(2, ceil(k * density_scale * density)) for k in (w, h))
                        charts.append((a + 4, b + 4, points, norms[0], count))
                        use = True
                center = mul(tuple(map(sum, zip(*points))), 1 / len(points))
                for p, n, tex in zip(points, norms, uv):
                    verts.append((*p, *n, *tex, 0.0, 0.0, *tint, 1.0 if use else 0.0, *tint))
                    if not use and mat not in UNLIT:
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
    # Lamps that also burn by day come first.
    order = [i for i in range(len(g.lamps)) if i not in g.night_only] + sorted(g.night_only)
    lights = np.array([g.lamps[i] for i in order], np.float32).reshape(-1, 12)
    nday = len(g.lamps) - len(g.night_only)
    lib = ctypes.CDLL("tools/cache/bake.so")
    lib.illuminate.restype = None
    ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p) if a is not None else None
    lib.prepare(len(tri), ptr(tri))

    def calc(v, quality=quality, lamps=True, field=None, inside=None):
        """Night and day light at each sample, as square roots."""
        out = np.empty((len(v), 3), np.float32)
        day = np.empty((len(v), 3), np.float32)
        lib.illuminate(
            len(lights) if lamps else 0, ptr(lights), nday if lamps else 0, len(v), ptr(v), ptr(out), ptr(day),
            ptr(inside), quality, ctypes.byref(field) if field is not None else None, int(lamps),
        )
        return out, day

    shelter(roofs, district)
    del roofs
    keep = moving_light(calc, district)
    reflected = keep[-1]
    if probes_only:
        return

    # Share lighting on smooth seams, including the UV wrap of swept branches.
    # Full vertex welding follows after shading so material boundaries remain sharp.
    # Small props store irradiance directly in COLOR. Larger faces use UV2.
    base_tint = data[:, 10:14].copy()
    night, day = calc(np.array(samples, np.float32), field=reflected)
    data[references, 10:13] *= night
    data[references, 14:17] *= day
    del night, day
    log("vertex lighting", len(samples))
    del samples, references
    pixels = np.zeros((size, size, 6), np.float32)
    x = y = row = 0
    if g.plan:
        # The ground map goes in the corner. Its faces carry world x, z until now.
        h, w = g.plan["points"].shape[:2]
        pixels[:h, :w, :3], pixels[:h, :w, 3:] = g.plan["points"], g.plan["normals"]
        flat = data[:, 13] > 1.5
        for k, (corner, across) in enumerate(((g.plan["x"], w), (g.plan["z"], h))):
            data[flat, 8 + k] = np.clip((data[flat, 8 + k] - corner) / g.plan["step"], 0.5, across - 0.5) / size
        data[flat, 13] = 1.0
        y = h + 2
    for w, h, points, n, i in sorted(charts, key=lambda c: -c[1]):
        if x + w > size:
            y += row
            row = x = 0
        row = max(row, h)
        assert y + h <= size, ("lightmap full", w, h)
        data[i : i + 4, 8:10] = (
            np.array([[x + 2, y + 2], [x + w - 2, y + 2], [x + w - 2, y + h - 2], [x + 2, y + h - 2]]) / size
        )
        p, q, _, r = np.asarray(points)
        us = np.clip((np.arange(w) - 1.5) / (w - 4), 0.001, 0.999)
        vs = np.clip((np.arange(h) - 1.5) / (h - 4), 0.001, 0.999)
        region = pixels[y : y + h, x : x + w]
        region[:, :, :3] = p + (q - p) * us[None, :, None] + (r - p) * vs[:, None, None]
        region[:, :, 3:] = n
        x += w
    log("lightmap occupied rows", y + row, "charts", len(charts))
    atlas = np.zeros((size, size, 3), np.uint8)
    rgb, day = calc(pixels[: y + row].reshape(-1, 6), field=reflected)
    atlas[: y + row] = np.clip(np.rint(rgb.reshape(y + row, size, 3) * 76), 0, 255)
    Image.fromarray(atlas).save(f"art/{lightmap}.png", compress_level=2)
    del rgb
    # Overcast light is soft. Half the resolution is enough. Each chart keeps two
    # texels of margin, so a 2x2 average never mixes neighbouring charts where sampled.
    rows = (y + row + 1) // 2 * 2
    full = np.zeros((rows, size, 3), np.float32)
    full[: y + row] = day.reshape(y + row, size, 3)
    del day
    half = np.zeros((size // 2, size // 2, 3), np.uint8)
    half[: rows // 2] = np.clip(np.rint(full.reshape(rows // 2, 2, size // 2, 2, 3).mean(axis=(1, 3)) * 76), 0, 255)
    Image.fromarray(half).save(f"art/{lightmap}_day.png", compress_level=2)
    del full
    log("baked")
    with open(f"tools/cache/{district}.bin", "wb") as file:

        def meta(obj):
            raw = json.dumps(obj).encode("utf8")
            file.write(struct.pack("<I", len(raw)))
            file.write(raw)

        meta(dict(bodies=g.bodies, collider=g.collider, hinges=g.hinges, swings=g.swings, materials=g.materials, halos=g.halos))
        i = 0
        for zone, mat, n, ids, lod in surfaces:
            v = data[i : i + n]
            # Preserve sharp normals, colour changes and separate lightmap islands.
            if mat in (
                "bark",
                "oak_bark",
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
                "headland",
            ):
                # Position, normal, both UV sets, lightmap flag. Vertices that
                # coincide on a smooth profile have the same base tint.
                key = np.concatenate([np.round(v[:, :10], 5), base_tint[i : i + n]], axis=1)
                key[key == 0] = 0
                _, first, inverse = np.unique(key.view("V56").ravel(), return_index=True, return_inverse=True)
                if len(first) < len(v) * 0.97:
                    colors = np.zeros((len(first), 6), np.float32)
                    np.add.at(colors, inverse, v[:, [10, 11, 12, 14, 15, 16]])
                    v = v[first]
                    colors /= np.bincount(inverse)[:, None]
                    v[:, 10:13] = colors[:, :3]
                    v[:, 14:17] = colors[:, 3:]
                    ids = inverse[ids].astype(np.int32)
                    lod = inverse[lod].astype(np.int32)
            meta([zone, mat, len(v), len(ids), len(lod)])
            v[:, 10:13] /= 3
            # Vertex-lit details keep their day light in UV2, which only lightmapped faces
            # use: three bytes in one float, exact in 32 bits. vr/daylight.gdshaderinc unpacks it.
            lit = v[:, 13] < 0.5
            day = np.clip(np.rint(v[lit, 14:17] / 3 * 255), 0, 255)
            v[lit, 8] = day[:, 0] + day[:, 1] * 256 + day[:, 2] * 65536
            v[lit, 9] = 0
            for a, b in ((0, 3), (3, 6), (6, 8), (8, 10), (10, 14)):
                file.write(v[:, a:b].copy().tobytes())
            file.write(ids.tobytes())
            file.write(lod.tobytes())
            i += n
    log(len(surfaces), "surfaces", sum(len(s[3]) for s in surfaces) // 3, "triangles")
