"""Build Morrow Head: the ground and cliffs, the sea, the lighthouse station and the cove.

Run after tools/lighthouse.py and tools/cove.py have been exported. tools/coast.py says
where everything stands and tools/cliffs.py sculpts the rock.
"""

import ctypes
import hashlib
import json
from functools import lru_cache
from math import atan2, ceil, cos, hypot, pi, sin
from pathlib import Path
from random import Random

import cliffs
import coast as c
import geo as g
import numpy as np
from grounds import tuft
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

FLOOR = -0.6
BOUNDS = (-92.0, 196.0, 184.0, 160.0)  # x, z, width, depth of the painted maps
CACHE = Path("tools/cache")
UP = 0.09  # the floors stand this much above the turf, so that no grass shows through
LENS = 29.4  # height of the middle of the optic above the foot of the tower
r = Random(1871)
u = r.uniform
g.materials.update(
    headland=(1, g.white, 0),
    sea=(1, g.white, 0),
    headsigns=(1, (1.02, 1.02, 1.02), 0.06),
    barnwood=(1.85, (1.37, 1.36, 1.38), 0.088),
    fieldstone=(2.85, (1.29, 1.38, 1.55), 0.113),
    straw=(1.47, (1.26, 1.14, 1.05), 0.013),
    gravel=(2.41, (1.241, 1.317, 1.347), 0.022),
    bitumen=(5.8, (0.974, 1.024, 1.101), 0.147),
    slab=(4.35, (1.092, 1.123, 1.194), 0.12),
    blockwork=(2.92, (1.312, 1.369, 1.447), 0.017),
    zinc=(2.5, (1.22, 1.253, 1.276), 0.18),
    enamel=(1.79, (1.063, 1.057, 1.139), 0.16),
    shutter=(2.4, (0.832, 0.95, 1.091), 0.127),
    shale=(3.51, (1.093, 1.219, 1.356), 0.012),
    labels=(1, (1.011, 1.02, 1.061), 0.083),
    electric=(1, g.white, 0),
    fault=(1, g.white, 0),
)


def height(x, z):
    return float(c.ground(x, z))


# --- the rock ----------------------------------------------------------------------------


def rock():
    """The sculpted mesh, thinned where it is flat. Kept in the cache between runs."""
    key = hashlib.sha1(Path("tools/coast.py").read_bytes() + Path("tools/cliffs.py").read_bytes()).hexdigest()[:12]
    file = CACHE / f"headland_{key}.npz"
    if not file.exists():
        import fast_simplification

        v, t, f, (x, y, z), land, top = cliffs.build()
        level = int(round((c.SEA - cliffs.LOW) / cliffs.CELL))
        slice_ = f[:, level, :]
        v = v.astype(np.float32)
        # The turf is thinned harder than the faces, which need their corners.
        v, t = fast_simplification.simplify(v, t.astype(np.int32), target_count=50000, agg=5)
        roof = f[:, level + 2 :, :].min(axis=1)
        # Depth of the sea bed below the surface.
        solid = f[:, : level + 1, :] < 0
        bed = np.where(solid.any(axis=1), (level - (solid.shape[1] - 1 - solid[:, ::-1, :].argmax(axis=1))) * cliffs.CELL, 6.0)
        np.savez(file, v=v, t=t, waterline=slice_, roof=roof, bed=bed, x=x, z=z)
    return np.load(file)


def corner_normals(v, t, limit=0.62):
    """Shade across gentle bends and keep the hard corners between slabs."""
    p = v[t]
    area = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    flat = area / np.maximum(np.linalg.norm(area, axis=1, keepdims=True), 1e-12)
    out = np.empty((len(t), 3, 3), np.float32)
    order = np.argsort(t.ravel(), kind="stable")
    owner = order // 3
    edges = np.flatnonzero(np.diff(t.ravel()[order], prepend=-1, append=-2))
    for a, b in zip(edges, edges[1:]):
        ids = owner[a:b]
        near = flat[ids] @ flat[ids].T > limit
        n = near.astype(np.float32) @ area[ids]
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        out[ids, order[a:b] % 3] = n
    return out


def drop(tris, step):
    """Height of the ground from above on the grid of the painted maps."""
    lib = ctypes.CDLL("tools/cache/bake.so")
    x0, z0, w, d = BOUNDS
    nx, nz = int(round(w / step)), int(round(d / step))
    h = np.empty((nz, nx), np.float32)
    pts = np.ascontiguousarray(tris.reshape(-1, 3), np.float32)
    lib.shelter(
        len(tris), pts.ctypes.data_as(ctypes.c_void_p), nx, nz, ctypes.c_float(x0), ctypes.c_float(z0),
        ctypes.c_float(step), h.ctypes.data_as(ctypes.c_void_p),
    )
    return h


def terrain():
    data = rock()
    v, t = data["v"].astype(np.float64), data["t"]
    v = v + (0, FLOOR, 0)
    # Marching cubes winds these with the front facing out for geo.face.
    p = v[t]
    n = corner_normals(v, t)
    step = 1 / 6
    h = drop(p, step)
    x0, z0, w, d = BOUNDS
    known = h > -100
    h = np.where(known, h, c.SEA + FLOOR - 1)
    soft = ndimage.gaussian_filter(h, 1.6)
    gz, gx = np.gradient(soft, step)
    nz, nx = h.shape
    normal = np.dstack((-gx, np.ones_like(gx), -gz))
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    X, Z = np.meshgrid(x0 + (np.arange(nx) + 0.5) * step, z0 + (np.arange(nz) + 0.5) * step)
    points = np.dstack((X, h + 0.05, Z))
    g.plan = dict(x=x0, z=z0, step=step, points=points.astype(np.float32), normals=normal.astype(np.float32))

    col = np.clip(((p[:, :, 0] - x0) / step).astype(int), 0, nx - 1)
    row = np.clip(((p[:, :, 2] - z0) / step).astype(int), 0, nz - 1)
    flat = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    flat /= np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-12)
    top = (np.abs(soft[row, col] - p[:, :, 1]) < 0.22).all(axis=1) & (flat[:, 1] > 0.78)
    # The seaward rim keeps its own light, so that the map never bleeds over the edge.
    lip = c.inside(p[:, :, 0].mean(axis=1), p[:, :, 2].mean(axis=1))
    top &= (lip > 1.0) | (lip < -2.5)
    zero = ((0.0, 0.0),) * 3
    for i, (a, b, m) in enumerate(zip(p.tolist(), n.tolist(), p.mean(axis=1).tolist())):
        with g.local(name="Rock_%d_%d" % ((m[0] + 92) // 37, (m[2] - 200) // 32)):
            g.face("headland", [tuple(q) for q in a], g.white, zero, [tuple(q) for q in b], g.PLAN if top[i] else 0)
    g.collider.append(["Rock", np.round(p, 3).reshape(-1).tolist()])
    print("rock", len(t), "on the map", int(top.sum()))


# --- painted maps --------------------------------------------------------------------------


def ways():
    """Paths, trodden earth and bare rock."""
    size = 1024
    x0, z0, w, d = BOUNDS

    def layer():
        return Image.new("L", (size, size))

    def draw(img, path, width):
        pts = np.array([path[0], *path, path[-1]], float)
        curve = []
        for a, b, e, f in zip(pts, pts[1:], pts[2:], pts[3:]):
            for k in np.arange(0, 1, 0.05):
                curve.append(b + 0.5 * k * ((e - a) + k * ((2 * a - 5 * b + 4 * e - f) + k * (3 * b - a - 3 * e + f))))
        xy = [((x - x0) / w * size, (z - z0) / d * size) for x, z in curve]
        ImageDraw.Draw(img).line(xy, 255, max(1, int(width * size / 172)), joint="curve")

    path, earth = layer(), layer()
    lx, lz = c.LIGHT
    kx, kz = c.COTTAGE
    ex, ez = c.ENGINE
    for z in np.arange(196, 246, 1.0):
        draw(earth, [(float(c.lane(z)), z), (float(c.lane(z + 1)), z + 1)], 9.4)
    box = lambda x, z, rad: [(x - rad - x0) / w * size, (z - rad - z0) / d * size, (x + rad - x0) / w * size, (z + rad - z0) / d * size]
    ImageDraw.Draw(path).ellipse(box(*c.YARD, 8.2), fill=255)
    draw(path, [(float(c.lane(240)), 240), c.YARD], 5.4)
    draw(path, [(1, 256), (5, 268), (9, 284), (11.5, 300), (lx - 0.6, lz - 9)], 2.5)
    ring = [(lx + 8.3 * sin(a), lz - 8.3 * cos(a)) for a in np.linspace(0, 2 * pi, 17)]
    draw(path, ring, 1.7)
    draw(path, [(-2, 257), (-6, 264), (kx + 0.2, kz - 6.8), (kx - 0.79, kz - 4.4)], 1.9)
    draw(path, [(9.5, 287), (16, 292), (ex - 8.5, ez), (ex - 5.4, ez)], 2.1)
    draw(path, [(kx - 3, kz - 6), (-23, 268), (-24.5, 279), (-26, 291), (-29.6, 293.2)], 1.5)
    draw(earth, [(kx + 3, kz + 5.4), (-6, 290), (3, 305), (lx - 7, lz - 5)], 1.1)
    draw(earth, [(lx - 3, lz + 8), (8, 333), (5, 335.5)], 1.2)
    draw(earth, [(lx + 7, lz + 4), (26, 329), (32, 320)], 1.0)
    draw(earth, [(ex + 2, ez - 6), (39, 286), (42.5, 283)], 1.1)
    draw(earth, [(-29, 296), (-33, 303), (-31, 312), (-20, 317), (-6, 326), (4, 334)], 0.9)
    rng = np.random.default_rng(12)
    rough = ndimage.gaussian_filter(rng.standard_normal((size, size)), 7) * 17
    fine = ndimage.gaussian_filter(rng.standard_normal((size, size)), 2.2) * 5
    red = np.asarray(path.filter(ImageFilter.GaussianBlur(2.2)), float)
    red = red + (rough + fine) * 26 * (red / 255) * (1 - red / 340)
    green = np.maximum(np.asarray(earth.filter(ImageFilter.GaussianBlur(3)), float), red * 0.9) + rough * 9
    X, Z = np.meshgrid(x0 + (np.arange(size) + 0.5) * w / size, z0 + (np.arange(size) + 0.5) * d / size)
    lip = c.inside(X, Z)
    bare = np.clip((1.5 - lip) / 1.5, 0, 1) * 150 + np.clip(rough * 90 - 105, 0, 200)
    bare *= np.clip((red + 30) < 90, 0.15, 1)
    out = np.dstack((red, green, bare))
    Image.fromarray(np.uint8(np.clip(np.rint(out), 0, 255))).save("art/ways.png")
    # vr/steps.gd listens to what is underfoot, one value a metre. Not compressed, so that it can be read.
    Image.open("art/ways.png").getchannel("R").resize((184, 160), Image.BOX).save("art/footing_coast.png")
    return red


def shore():
    """What the water needs to know about the coast."""
    data = rock()
    x, z, line, roof, bed = (data[k] for k in ("x", "z", "waterline", "roof", "bed"))
    x0, z0, w, d = BOUNDS
    size = 1024
    X = (x0 + (np.arange(size) + 0.5) * w / size - x[0]) / (x[1] - x[0])
    Z = (z0 + (np.arange(size) + 0.5) * d / size - z[0]) / (z[1] - z[0])
    at = np.meshgrid(X, Z, indexing="xy")
    look = lambda a: ndimage.map_coordinates(a.astype(np.float32), at, order=1, mode="nearest")
    wet = look(line) > 0
    dist = ndimage.distance_transform_edt(wet, sampling=(d / size, w / size))
    dry = ndimage.distance_transform_edt(~wet, sampling=(d / size, w / size))
    away = np.where(wet, dist, 0) - np.minimum(dry, 0.0)
    # The beach shelves, the cliffs plunge.
    deep = ndimage.gaussian_filter(np.clip(look(bed), 0, 6), 4)
    deep = np.minimum(deep, away * 1.3 + 0.05)
    # Light still gets in from the side beneath the point, and dies away into the cave.
    under = ndimage.distance_transform_edt(look(roof) <= 0, sampling=(d / size, w / size))
    open_ = ndimage.gaussian_filter(np.exp(-np.maximum(0, under - 3.5) / 6.5), 5)
    out = np.dstack((away / 14, deep / 6, open_))
    Image.fromarray(np.uint8(np.clip(np.rint(out * 255), 0, 255))).save("art/shore.png")
    return x, z, line


def sea():
    x, z, line = shore()
    from scipy.interpolate import RegularGridInterpolator

    look = RegularGridInterpolator((x, z), line, bounds_error=False, fill_value=5.0)
    cell = 2.0
    zero = ((0.0, 0.0),) * 4
    with g.local(casts=False):
        for i in range(-66, 66):
            for j in range(100, 212):
                a, b = i * cell, j * cell
                near = look([(a + p * cell, b + q * cell) for p in (-0.5, 0.25, 0.75, 1.5) for q in (-0.5, 0.25, 0.75, 1.5)])
                # Nothing under the hill. Keep a margin, the waves reach in between the rocks.
                if near.max() < 0 or (b < 236 and c.inside(a + 1, b + 1) > 3):
                    continue
                with g.local(name="Sea_%d_%d" % ((a + 132) // 66, (b - 200) // 56)):
                    y = c.SEA + FLOOR
                    g.face("sea", [(a, y, b + cell), (a + cell, y, b + cell), (a + cell, y, b), (a, y, b)], g.white, zero, (g.Y,) * 4, 0)


# --- the station -----------------------------------------------------------------------------


@lru_cache(None)
def kits():
    out = {}
    for name in ("light", "cove"):
        file = CACHE / f"{name}.json"
        if file.exists():
            out.update(json.loads(file.read_text()))
    return out


def place(key, x=0.0, y=0.0, z=0.0, yaw=0.0, name=None):
    batch = kits().get(key)
    if batch is None:
        print("no kit", key)
        return
    with g.local(x, y, z, yaw, name=name):
        for p, size, angle, pitch in batch["solids"]:
            with g.local(*p, angle):
                g.collision((0, 0, 0), size, pitch)
        for lamp in batch["lamps"]:
            p, power, reach = lamp[:3]
            tone = tuple(lamp[3:6]) if len(lamp) >= 6 else (1, 0.463, 0.181)
            glow = lamp[6] if len(lamp) > 6 else 1.1
            down = lamp[7] if len(lamp) > 7 else 0.2
            g.lamp(p, power, reach, tone, 0.17, glow, down)
        for mat, pts, tint, uv, n, density, casts in batch["faces"]:
            with g.local(casts=casts):
                g.face(mat, pts, tint, uv, n if isinstance(n[0], list) else [n] * len(pts), density)


def lane():
    """The last of the road, up to the gate."""
    paint = (1.241, 1.164, 0.946)
    zone = lambda b: g.local(name="Lane%d" % (b // 21))
    for j in range(20):
        a, b = 200 + j * 2.0, 202 + j * 2.0
        with zone(a):
            for s in range(2):
                pts = []
                for z, d in ((b, -3.0 + 3 * s), (b, 3 * s), (a, 3 * s), (a, -3.0 + 3 * s)):
                    x = float(c.lane(z)) + d
                    pts.append((x, height(x, z) + 0.035, z))
                uv = [(p[0] / 5.8, p[2] / 5.8) for p in pts]
                g.face("bitumen", pts, (0.93, 0.95, 0.98), uv, density=0.45)


def turf(red):
    """Rough grass, thicker away from the paths and along the fences."""
    size = red.shape[0]
    x0, z0, w, d = BOUNDS
    n = 0
    while n < 2300:
        x, z = u(-60, 58), u(201, 340)
        lip = float(c.inside(x, z))
        if lip < 0.9 or red[int((z - z0) / d * size), int((x - x0) / w * size)] > 40 or abs(x - float(c.lane(z))) < 3.5 and z < 246:
            continue
        if any(abs(x - p[0]) < p[2] - 1.5 and abs(z - p[1]) < p[3] - 1.5 for p in c.PADS[:5]):
            continue
        # Closer to the wind the grass is shorter.
        tall = 0.34 + 0.4 * min(1, lip / 14) * (1 - 0.5 * min(1, max(0, z - 280) / 50))
        with g.local(0, height(x, z), 0, name="Turf_%d_%d" % ((x + 92) // 37, (z - 200) // 32), casts=False):
            tuft(x, z, u(0.5, 1.0) * tall)
        n += 1


def station():
    x, z = c.LIGHT
    y = c.level(c.LIGHT)
    for key in ("Tower", "Gallery", "Lantern"):
        place(key, x, y, z, name=key)
    # The optic turns: see vr/beacon.gd. Its zone gets its own pivot.
    g.hinges["Lens"] = (g.world((x, y + LENS, z)), 0)
    place("Lens", x, y + LENS, z, name="Lens")
    for key, at in (("Cottage", c.COTTAGE), ("Engine", c.ENGINE)):
        for part in (key, key + "Roof", key + ("Rooms" if key == "Cottage" else "Room")):
            place(part, at[0], c.level(at) + UP, at[1], name=part)


def stand(key, x, z, yaw=0.0, sink=0.0, zone=None):
    """A piece from the yard on whatever ground is under it."""
    place(key, x, height(x, z) - sink, z, yaw, name=zone or key)


def runs(path, key, zone, sink=0.0, swap=(), swap_key=None, length=3.0):
    """Lay three-metre pieces end to end along a line."""
    n = 0
    for (ax, az), (bx, bz) in zip(path, path[1:]):
        span = hypot(bx - ax, bz - az)
        count = max(1, round(span / length))
        for i in range(count):
            t = (i + 0.5) / count
            x, z = ax + (bx - ax) * t, az + (bz - az) * t
            place(swap_key if n in swap else key, x, height(x, z) - sink, z, atan2(-(bz - az), bx - ax), name=zone + str(n // 5))
            n += 1


def ramp(a, b, width, thick=0.2):
    """A smooth slope for the feet from a to b. The player cannot climb a step."""
    dx, dy, dz = (q - p for p, q in zip(a, b))
    run = hypot(dx, dz)
    span = hypot(run, dy)
    drop = thick / 2
    mid = [(p + q) / 2 for p, q in zip(a, b)]
    lean = -dy / span
    # Half the thickness below the slope, square to it.
    mid[0] += -dx / run * lean * drop * -1 if run else 0
    mid[2] += -dz / run * lean * drop * -1 if run else 0
    mid[1] -= run / span * drop
    with g.local(*mid, atan2(dx, dz)):
        g.collision((0, 0, 0), (width, thick, span), atan2(-dy, run))


def furnish():
    """Morrow House's own furniture, for the keeper's cottage."""
    x, z = c.COTTAGE
    with g.local(x, c.level(c.COTTAGE) + UP, z, name="CottageRooms"):
        for name, px, pz, turn in (
            ("table", 2.6, -1.45, 0),
            ("chair", 1.85, -1.45, pi / 2 + 0.2),
            ("wingback", -4.5, -2.65, -1.2),
            ("ironbed", -4.9, 2.2, pi / 2),
            ("chair", -0.5, 2.45, 0.25),
        ):
            g.model(name, px, 0, pz, turn)
            w, h, d = {"table": (0.7, 0.714, 0.7), "chair": (0.521, 0.842, 0.52), "wingback": (1.04, 0.96, 0.878), "ironbed": (1.2, 0.79, 2.0)}[name]
            with g.local(px, 0, pz, turn):
                g.collision((0, h / 2, 0), (w, h, d))


def yard():
    gx, gz = c.GATE
    for s, leaf, turn in ((-1, "GateLeafL", -1.32), (1, "GateLeafR", 0.62)):
        stand("GatePier", gx + 2.1 * s, gz, 0, 0.06, "Gate")
        # Both hang open, one of them off its latch.
        place(leaf, gx + 1.78 * s, height(gx, gz) + 0.02, gz + 0.02, turn if s < 0 else turn, name="Gate")
    runs([(-58.0, 243.5), (-41, 240.6), (-21, 238.6), (gx - 2.5, gz)], "WallRun", "WestWall", 0.1, (4, 11), "WallGap")
    runs([(gx + 2.5, gz), (20, 238.4), (41, 240.2), (59.0, 243.0)], "WallRun", "EastWall", 0.1, (6, 15), "WallGap")
    stand("StationSign", -7.6, 233.6, pi + 0.24, 0.05, "Gate")
    stand("DangerSign", -27.6, 289.2, pi / 2 + 0.3, 0.05, "CoveTop")
    stand("DangerSign", 3.0, 330.6, pi - 0.15, 0.05, "Lookout")
    stand("FogSign", 24.6, 293.4, -pi / 2, 0.05, "EngineYard")
    # The edge is railed where people used to stand, and the sea has had some of it.
    runs([(-29.0, 296.2), (-36.0, 302.2), (-36.8, 308.6)], "CliffRail", "CoveRail", 0.03, (3,), "CliffRailBroken")
    runs([(-26.2, 288.0), (-25.4, 276.0), (-27.2, 270.4)], "CliffRail", "CoveRail", 0.03, (2,), "CliffRailBroken")
    runs([(-1.0, 333.0), (5.5, 336.6), (13, 339.0), (22.5, 337.2), (30.5, 332.0), (34.0, 327.0)], "CliffRail", "PointRail", 0.03, (4, 9), "CliffRailBroken")
    lx, lz = c.LIGHT
    for a, b in (((1, 256), (5, 268)), ((5, 268), (9, 284)), ((9, 284), (11.5, 300)), ((11.5, 300), (lx - 0.4, lz - 11))):
        dx, dz = b[0] - a[0], b[1] - a[1]
        n = hypot(dx, dz)
        for i in range(int(n / 4)):
            x, z = a[0] + dx * (i * 4 + 2) / n, a[1] + dz * (i * 4 + 2) / n
            for s in (-1, 1):
                if u(0, 1) < 0.86:
                    stand("PathPost", x + s * 1.75 * dz / n + u(-0.05, 0.05), z - s * 1.75 * dx / n, u(-0.4, 0.4), u(0, 0.05), "Posts")
    stand("Bench", 17.0, 335.6, 0.05, 0.02, "Lookout")
    stand("WeatherMast", *c.MAST, 0.4)
    stand("FlagStaff", -3.6, 268.2, 0)
    stand("Graves", *c.GRAVES, -0.5)
    kx, kz = c.COTTAGE
    stand("Privy", *c.PRIVY, pi, 0.02, "CottageYard")
    stand("CoalBunker", kx - 8.0, kz + 2.0, pi / 2, 0.02, "CottageYard")
    stand("WashingLine", kx + 4.0, kz + 9.6, 0.2, 0.03, "CottageYard")
    stand("Barrow", kx + 8.6, kz + 3.0, 2.3, 0.0, "CottageYard")
    ex, ez = c.ENGINE
    stand("Crates", ex - 6.6, ez - 4.4, 0.5, 0.01, "EngineYard")
    for x, z, a in ((ex - 6.4, ez + 3.9, 0.3), (ex - 7.1, ez + 3.5, 1.3), (ex - 6.6, ez + 3.1, 2.2)):
        stand("OilDrum", x, z, a, 0.0, "EngineYard")
    place("OilStore", c.OIL[0], c.level(c.OIL) + UP, c.OIL[1], name="OilStore")
    # Up on to the doorsteps.
    for zone, at, a, b, w in (
        ("Cottage", c.COTTAGE, (-0.79, -6.2), (-0.79, -4.66), 2.2),
        ("Cottage", c.COTTAGE, (4.17, 5.2), (4.17, 3.75), 1.6),
        ("Engine", c.ENGINE, (-6.6, 0.0), (-5.0, 0.0), 3.2),
        ("OilStore", c.OIL, (-2.9, 0.0), (-1.6, 0.0), 1.5),
    ):
        with g.local(at[0], c.level(at), at[1], name=zone):
            ramp((a[0], -0.04, a[1]), (b[0], UP, b[1]), w)


def cove():
    beach = lambda x, z: float(c.beach(x, z))
    place("CliffStairs", -30.5, 0, 292, name="CliffStairs")
    place("Jetty", -45, -11.0, 274, name="Jetty")
    place("BoatShed", c.SHED[0], beach(*c.SHED), c.SHED[1], name="BoatShed")
    place("Wreck", -66, -12.5, 301, name="Wreck")
    place("CaveFittings", 9, -11.25, 307.5, name="CaveFittings")
    place("TideBoard", -43.4, beach(-43.4, 270.4) - 0.03, 270.4, -pi / 2 + 0.5, name="Beach")
    place("Buoy", -45.6, beach(-45.6, 293.4) - 0.12, 293.4, 0.7, name="Beach")
    for x, z, a in ((-47.2, 283.0, 0.5), (-43.4, 262.6, 2.1), (-49.0, 268.8, 1.2)):
        place("Driftwood", x, beach(x, z) - 0.04, z, a, name="Beach")
    # On to the slab at the foot of the stairs from any side.
    for a, b, w in (((-47.2, 266.5), (-45.7, 266.5), 1.5), ((-45.0, 264.6), (-45.0, 265.95), 1.6), ((-45.0, 268.6), (-45.0, 267.05), 1.6)):
        with g.local(name="Beach"):
            ramp((a[0], beach(*a) - 0.04, a[1]), (b[0], -11.815, b[1]), w)
    place("Coil", -41.6, beach(-41.6, 291.6), 291.6, 0.3, name="Beach")


def headland_line():
    from roads import poles

    end = (c.COTTAGE[0] + 9.5, c.COTTAGE[1] - 2.0)
    poles([(float(c.lane(196)) + 6.4, 196), (float(c.lane(222)) + 6.0, 222), (6.5, 246), end], "Head")


def headland():
    # The rock and the sea are given in world heights. The rest stands on the crossroads datum.
    terrain()
    red = ways()
    sea()
    with g.local(y=FLOOR):
        lane()
        turf(red)
        station()
        yard()
        furnish()
        cove()
        headland_line()


if __name__ == "__main__":
    g.library = json.loads((CACHE / "props.json").read_text())
    from pack import write

    headland()
    write(district="headland", size=2048, density_scale=20)
