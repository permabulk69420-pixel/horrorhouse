"""Bake coverage and tyre wear into the ground material. No overlay polygons."""

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SIZE = 1536
SCALE = SIZE / 108
rng = np.random.default_rng(1859)


def noise(n):
    grid = rng.standard_normal((n, n)).astype(np.float32)
    return np.asarray(Image.fromarray(grid).resize((SIZE, SIZE), Image.Resampling.BICUBIC))


def draw():
    gravel, ruts = (Image.new("L", (SIZE, SIZE)) for _ in range(2))

    def path(width, points, wheels=False):
        pts = np.array([points[0], *points, points[-1]], float)
        curve = []
        for a, b, c, d in zip(pts, pts[1:], pts[2:], pts[3:]):
            for t in np.arange(0, 1, 0.032):
                curve.append(
                    b
                    + 0.5 * t * ((c - a) + t * ((2 * a - 5 * b + 4 * c - d) + t * (3 * b - a - 3 * c + d)))
                )

        def mark(img, track, w):
            xy = [tuple(p) for p in np.rint((track + [62.4, 66.6]) * SCALE).astype(int)]
            ImageDraw.Draw(img).line(xy, 255, int(w * SCALE), joint="curve")

        mark(gravel, np.array(curve), width)
        if wheels:
            tangent = np.gradient(curve, axis=0)
            normal = tangent[:, ::-1] * [1, -1] / np.linalg.norm(tangent, axis=1)[:, None]
            for s in [-1, 1]:
                mark(ruts, curve + s * 0.773 * normal, 0.249)

    path(
        3.46,
        [
            (0, 26.7),
            (-6, 28.1),
            (-16, 26.3),
            (-23, 22.7),
            (-27.6, 15.5),
            (-29.7, 6),
            (-29.6, -4),
            (-32.8, -16),
            (-33, -24),
            (-33, -27),
        ],
        True,
    )
    path(5.52, [(-33, -21.6), (-33, -25.5)])
    path(
        2.33,
        [
            (-32, -18.8),
            (-26, -19.8),
            (-19, -23.4),
            (-12, -27.2),
            (-4, -27.9),
            (3, -25.9),
            (10, -26.6),
            (16, -28.8),
        ],
    )
    path(1.77, [(-22.8, -30.43), (-19.16, -30), (-17.73, -26.66), (-19, -23.4)])
    path(1.83, [(0, -13.6), (0, -18.1), (2.2, -21.68), (3, -25.9)])
    path(
        1.94,
        [
            (1.5, -19.9),
            (8, -22.8),
            (15.9, -21.33),
            (19, -24.5),
            (19, -34.1),
            (16.1, -40.1),
            (11.49, -46),
            (12, -58.7),
        ],
    )
    for z in [-25.92, -28.8, -31.66]:
        path(1.36, [(14.4, z), (23.6, z)])

    coverage = np.asarray(gravel.filter(ImageFilter.GaussianBlur(0.324 * SCALE))) / 255.0
    tire = np.asarray(ruts.filter(ImageFilter.GaussianBlur(0.103 * SCALE))) / 255.0
    patch = 0.13 * noise(39) + 0.12 * noise(117) + 0.093 * noise(360) + 0.052 * noise(SIZE)
    edge = np.clip((coverage - 0.18 + patch * 0.69) * 1.64, 0, 1)
    dim = np.clip(tire + patch * 0.44, 0, 1)
    soil = np.clip(0.5 + patch, 0, 1)
    Image.fromarray(np.uint8(np.stack([edge, dim, soil], axis=2) * 255)).save("art/track.jpg", quality=95)


if __name__ == "__main__":
    draw()
