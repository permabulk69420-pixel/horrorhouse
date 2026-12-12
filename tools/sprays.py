"""Draw tapered winter twigs and clusters of the last copper leaves for distant detail."""

import math
import random

from PIL import Image, ImageDraw

rng = random.Random(1961)
U = rng.uniform
im = Image.new("RGBA", (2048, 2048))
for k in range(4):
    tile = Image.new("RGBA", (1024, 1024))
    d = ImageDraw.Draw(tile)

    def branch(x, y, a, L, width, depth, k=k, d=d):
        for j in range(7):
            a += U(-0.314, 0.314)
            X = x + math.sin(a) * L / 7
            Y = y - math.cos(a) * L / 7
            if X < 24 or Y < 27 or X > 1000 or Y > 1023:
                return
            d.line((x, y, X, Y), (76, 56, 41, 255), max(3, round(width * (1 - 0.102 * j))))
            x, y = X, Y
            if depth and j in (1, 2, 4, 5, 6):
                branch(
                    x,
                    y,
                    a + (-1 if j % 2 else 1) * U(0.432, 1.07),
                    L * U(0.392, 0.671),
                    width * 0.67,
                    depth - 1,
                )
            elif not depth and U(0, 1) < [0.016, 0.112, 0.267, 0.42][k]:
                t = U(-2.81, 2.81)
                c, s = math.cos(t), math.sin(t)
                r = U(19, 53)
                shape = [
                    (x + r * (c * u + s * v), y + r * (s * u - c * v))
                    for u, v in [
                        (0, 0),
                        (0.351, 0.23),
                        (0.423, 0.139),
                        (0.502, 0.33),
                        (0.556, 0.231),
                        (0.79, 0.257),
                        (1, 0),
                        (0.734, -0.228),
                        (0.646, -0.124),
                        (0.338, -0.324),
                    ]
                ]
                d.polygon(
                    shape,
                    rng.choice([(179, 99, 42), (139, 69, 29), (211, 142, 55), (98, 54, 23), (119, 82, 45)]),
                )
                # Contrast between the two curled lobes survives the first mip levels.
                d.line((x, y, x + c * r * 0.8, y + s * r * 0.8), (77, 45, 23), max(1, round(0.046 * r)))

    branch(512, 1023, U(-0.092, 0.099), 727, 23, 3)
    im.paste(tile, (k % 2 * 1024, k // 2 * 1024))
im.resize((1024, 1024), Image.Resampling.LANCZOS).save("art/twig.png")
