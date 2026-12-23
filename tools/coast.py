"""The lie of the land at Morrow Head: the lane from the crossroads, the headland, its cliffs,
the cove and the cave under the point. Heights are metres above the crossroads road.

Everything placed out there asks this file where the ground is.
"""

from math import hypot

import numpy as np

SEA = -12.5
JOIN = 200.0  # the crossroads area ends and the headland begins here
# The top edge of the cliffs, west side first.
EDGE = np.array(
    [
        (-82, 190), (-72, 205), (-66, 224), (-61, 240), (-51, 256), (-38, 261), (-28.5, 270),
        (-27, 284), (-30, 293), (-38, 301), (-39, 309), (-33, 316.5), (-22, 321), (-10, 328),
        (2, 337), (13, 342), (25, 339.5), (35, 331), (43, 317), (49, 301), (51, 284), (56, 266),
        (59, 246), (64, 226), (72, 206), (84, 190),
    ],
    float,
)
LANE = [(130, 0), (148, 1.5), (168, 9.5), (188, 10.5), (206, 3.5), (222, -2.5), (236, -2), (252, 0)]
GATE = (-2.0, 238.0)
YARD = (0.0, 252.0)
LIGHT = (13.0, 322.0)
COTTAGE = (-12.5, 275.0)
ENGINE = (31.5, 297.0)
OIL = (19.0, 303.5)
PRIVY = (-19.5, 262.5)
MAST = (33.0, 318.0)
GRAVES = (43.0, 279.0)
SHED = (-36.5, 287.0)
JETTY = ((-45.0, 274.0), (-76.0, 274.0))
DECK = -11.0
# The walk round the foot of the cliff from the beach into the cave.
LEDGE = [
    (-42.5, 298), (-45.5, 304), (-45.5, 311), (-39, 319.5), (-28, 325), (-17, 328), (-8, 330.5),
    (-1.5, 331), (1.5, 326), (3, 318), (5.5, 311), (9, 307.5), (13, 306.2),
]
WALK = -11.25  # its height
CAVE = [(10, 345, -8.2, 7.4), (9, 334, -8.4, 7.2), (9.5, 325, -8.9, 6.3), (12.5, 315, -8.0, 8.2), (13, 308, -9.0, 5.4)]
STACKS = [(41, 349, 4.2, -1.5), (47.5, 344, 2.4, -7.5), (-10, 351, 2.7, -8.6), (-58, 318, 3.0, -7.0), (30, 356, 2.0, -9.8)]
# Level ground under the buildings: x, z, half width, half depth, blend.
PADS = [
    (*COTTAGE, 9.5, 7.0, 5.0),
    (*ENGINE, 7.6, 6.0, 4.0),
    (*OIL, 2.8, 2.8, 2.5),
    (*PRIVY, 1.8, 1.8, 2.0),
    (*LIGHT, 8.5, 8.5, 6.0),
    (*YARD, 8.0, 7.0, 6.0),
]


def step(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _spline(knots):
    from scipy.interpolate import PchipInterpolator

    t, v = zip(*knots)
    return PchipInterpolator(t, v)


_lane = _spline(LANE)
_rise = _spline([(100, 0), (134, 0), (160, 0.75), (185, 2.1), (205, 3.0), (238, 3.9), (262, 4.5), (300, 5.2), (345, 5.9), (400, 6)])


def lane(z):
    """The middle of the road at z."""
    return _lane(np.clip(z, 130, 252))


def _swell(x, z):
    """Long soft undulation, the same everywhere it is asked for."""
    return (
        np.sin(x * 0.083 + 1.3) * np.sin(z * 0.071 + 0.4) * 0.55
        + np.sin(x * 0.19 - z * 0.11) * 0.17
        + np.sin(x * 0.37 + z * 0.29 + 2.0) * 0.06
    )


def _raw(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    h = _rise(z) + 0.9 * np.exp(-((x - LIGHT[0]) ** 2 + (z - LIGHT[1]) ** 2) / 420)
    away = np.abs(x - lane(z))
    loose = step(4.4, 13, away) * step(131, 150, z)
    # Banks either side of the lane, fading out as the trees do.
    bank = step(7.5, 24, away) * step(134, 158, z) * (1 - step(186, 222, z))
    h = h + loose * _swell(x, z) + bank * (1.7 + 0.9 * np.sin(z * 0.09 + np.sign(x) * 1.1))
    return h


_pad_heights = [float(_raw(p[0], p[1])) for p in PADS]


def ground(x, z):
    """Height of the grass, ignoring the cliffs."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    h = _raw(x, z)
    for (px, pz, w, d, soft), level in zip(PADS, _pad_heights):
        out = np.hypot(np.maximum(np.abs(x - px) - w, 0), np.maximum(np.abs(z - pz) - d, 0))
        k = 1 - step(0, soft, out)
        h = h * (1 - k) + level * k
    return h


def level(place):
    """The floor level of one of the buildings."""
    return _pad_heights[[p[:2] for p in PADS].index(place)]


def beach(x, z):
    """Shingle in the cove: steeper at the top, then running out under the water."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    out = np.maximum(0, -29.5 - x)
    return -10.75 - out * 0.062 - np.maximum(0, out - 14) * 0.055 + 0.07 * np.sin(z * 0.6 + x * 0.21) * step(0, 6, out)


def inside(x, z):
    """Signed distance to the top edge of the cliffs, positive on the land."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    best = np.full(np.broadcast(x, z).shape, 1e9)
    ring = np.vstack((EDGE, [(84, 100), (-82, 100)]))
    odd = np.zeros(best.shape, bool)
    for (ax, az), (bx, bz) in zip(ring, np.roll(ring, -1, axis=0)):
        dx, dz = bx - ax, bz - az
        t = np.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1)
        best = np.minimum(best, np.hypot(x - ax - t * dx, z - az - t * dz))
        cross = (az > z) != (bz > z)
        with np.errstate(divide="ignore", invalid="ignore"):
            odd ^= cross & (x < (bx - ax) * (z - az) / (bz - az if bz != az else 1e-9) + ax)
    return np.where(odd, best, -best)


def along(path, x, z):
    """Distance to a polyline on the ground, and how far along it that is."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    best = np.full(np.broadcast(x, z).shape, 1e9)
    where = np.zeros(best.shape)
    run = 0.0
    for (ax, az), (bx, bz) in zip(path, path[1:]):
        dx, dz = bx - ax, bz - az
        n = hypot(dx, dz)
        t = np.clip(((x - ax) * dx + (z - az) * dz) / (n * n), 0, 1)
        d = np.hypot(x - ax - t * dx, z - az - t * dz)
        where = np.where(d < best, run + t * n, where)
        best = np.minimum(best, d)
        run += n
    return best, where
