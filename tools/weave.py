"""Draw three worn wool patterns. The narrow runner has its own aspect ratio."""

from math import cos, pi, sin

import numpy as np
from PIL import Image, ImageDraw


def weave(name, w, h, palette, runner=False):
    field, border, ochre, cream, rust, sage = palette
    canvas = Image.new("RGB", (w, h), field)
    d = ImageDraw.Draw(canvas)

    def bloom(x, y, r, p, q, n=6, stretch=1):
        for i in range(n):
            a = i * 2 * pi / n
            d.polygon(
                [
                    (x + cos(a + t) * r * k, y + sin(a + t) * r * k * stretch)
                    for k, t in [
                        (0, 0),
                        (0.47, -2.49 / n),
                        (0.82, -1.63 / n),
                        (1, 0),
                        (0.82, 1.63 / n),
                        (0.47, 2.49 / n),
                    ]
                ],
                p,
            )
            d.line((x, y, x + cos(a) * r * 0.85, y + sin(a) * r * 0.85 * stretch), q, max(1, int(r * 0.04)))
        r *= 0.19
        d.ellipse((x - r, y - r, x + r, y + r), q)

    # Alternating vases and small repeating blooms around the perimeter.
    for margin, width, c in [
        (0, 11, border),
        (11, 3, cream),
        (14, 5, ochre),
        (19, 63, border),
        (82, 3, ochre),
        (85, 4, field),
        (89, 3, cream),
    ]:
        d.rectangle((margin, margin, w - margin - 1, h - margin - 1), outline=c, width=width)
    for s in (51, -51):
        for j in range(51, h - 22, 51):
            bloom(s % w, j, 22, ochre if j % 2 else rust, cream, 8)
        for j in range(102, w - 75, 51):
            bloom(j, s % h, 22, ochre if j % 2 else rust, cream, 8)

    def diamond(x, y, r, stretch):
        for f, c in [
            (1, border),
            (0.946, ochre),
            (0.91, rust),
            (0.79, cream),
            (0.76, border),
            (0.52, sage),
            (0.45, field),
        ]:
            d.polygon(
                [
                    (x + u * r * f, y + v * r * f * stretch)
                    for u, v in [
                        (0, 1),
                        (-0.28, 0.77),
                        (-0.52, 0.77),
                        (-0.52, 0.56),
                        (-1, 0),
                        (-0.52, -0.56),
                        (-0.52, -0.77),
                        (-0.28, -0.77),
                        (0, -1),
                        (0.28, -0.77),
                        (0.52, -0.77),
                        (0.52, -0.56),
                        (1, 0),
                        (0.52, 0.56),
                        (0.52, 0.77),
                        (0.28, 0.77),
                    ]
                ],
                c,
            )
        for i in range(12):
            a = i * pi / 6
            bloom(x + 0.58 * r * cos(a), y + 0.58 * r * sin(a) * stretch, 0.058 * r, cream, ochre)
        bloom(x, y, 0.35 * r, ochre, rust, 12, stretch)
        bloom(x, y, 0.21 * r, rust, cream, 8)

    for j in range(128, h - 102, 64):
        for i in range(128 + 32 * (j // 64 % 2), w - 115, 64):
            bloom(i, j, 26, sage, field, 4)
            bloom(i, j, 14, rust if j % 128 else ochre, cream, 7)
    if runner:
        for k in range(5):
            diamond(w / 2, 288 + k * 368, 143, 1.18)
    else:
        for s in (-1, 1):
            for t in (-1, 1):
                x, y = w / 2 + s * 293, h / 2 + t * 293
                for r, c in [(116, border), (103, ochre), (97, field), (80, border)]:
                    d.ellipse((x - r, y - r, x + r, y + r), c)
                bloom(x, y, 78, ochre, field, 12)
                bloom(x, y, 55, rust, cream, 8)
        diamond(w / 2, h / 2, 385, 1)
    rng = np.random.default_rng(w + h)
    y, x = np.ogrid[:h, :w]
    nap = 0.96 + 0.065 * np.cos(x * 2.71) + 0.067 * np.sin(y * 1.83) + rng.normal(0, 0.157, (h, w))
    nap += 0.079 * np.sin(y * 0.018) * np.cos(x * 0.023) + 0.07 * np.sin(y * 0.061 + x * 0.031)
    pixels = np.asarray(canvas) * nap[:, :, None]
    Image.fromarray(np.clip(pixels, 0, 255).astype("uint8")).save("art/" + name + ".jpg", quality=94)


weave("runner", 512, 2048, ["#813127", "#281e20", "#c18a4b", "#f0d8a1", "#b8512e", "#5b6553"], True)
weave("indigo", 1024, 1024, ["#274765", "#1E2B37", "#c1a889", "#efdabd", "#975557", "#637886"])
weave("myrtle", 1024, 1024, ["#36554f", "#212927", "#a8743f", "#e2c492", "#98362b", "#808258"])
