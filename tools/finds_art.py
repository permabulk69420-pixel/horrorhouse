"""Printed labels, gauze, brass and leather for the finds and the belt, in one 1K atlas.

Run python3 tools/finds_art.py at the project root. tools/finds.py maps the models to it.
Writes color.jpg, mr.png (roughness in green, metal in blue) and normal.png.
"""

from functools import lru_cache
from pathlib import Path

import numpy as np

SIZE = 1024
OUT = Path("vr/props/finds")
# x, y, width, height in pixels.
tiles = dict(
    beans=(0, 0, 560, 192),
    peaches=(0, 192, 560, 192),
    broth=(0, 384, 560, 192),
    lid=(560, 0, 192, 192),
    rounds_front=(752, 0, 272, 176),
    rounds_side=(752, 176, 112, 176),
    tray=(864, 176, 160, 112),
    shells_front=(560, 192, 192, 160),
    shells_side=(560, 352, 128, 160),
    kraft=(864, 288, 64, 64),
    brass=(928, 288, 96, 64),
    lead=(688, 352, 64, 64),
    hull=(752, 352, 128, 96),
    steel=(880, 352, 144, 96),
    primer=(688, 416, 64, 64),
    gauze=(0, 576, 320, 160),
    wrapper=(320, 576, 320, 128),
    spiral=(640, 512, 128, 128),
    leather=(0, 736, 512, 288),
    dark=(512, 736, 128, 128),
    pouch=(640, 640, 256, 192),
    holster=(640, 832, 384, 192),
    edge=(512, 864, 128, 160),
)


def rect(name, inset=2.0):
    x, y, w, h = tiles[name]
    return ((x + inset) / SIZE, (y + inset) / SIZE, (x + w - inset) / SIZE, (y + h - inset) / SIZE)


@lru_cache(None)
def font(name, size):
    import subprocess

    from PIL import ImageFont

    path = subprocess.check_output(["fc-match", "-f", "%{file}", name], text=True)
    return ImageFont.truetype(path, size)


def smooth_noise(rng, h, w, cell):
    from scipy.ndimage import zoom

    g = rng.normal(size=(int(h / cell) + 3, int(w / cell) + 3))
    return zoom(g, cell, order=3)[:h, :w]


def paint():
    from PIL import Image, ImageDraw
    from scipy.ndimage import gaussian_filter

    rng = np.random.default_rng(1897)
    color = Image.new("RGB", (SIZE, SIZE), "#30261d")
    rough = np.full((SIZE, SIZE), 0.7, np.float32)
    metal = np.zeros((SIZE, SIZE), np.float32)
    height = np.zeros((SIZE, SIZE), np.float32)
    grime = np.zeros((SIZE, SIZE), np.float32)

    def area(name):
        x, y, w, h = tiles[name]
        return slice(y, y + h), slice(x, x + w)

    def panel(name, bg):
        x, y, w, h = tiles[name]
        im = Image.new("RGB", (w * 2, h * 2), bg)
        return im, ImageDraw.Draw(im), w * 2, h * 2

    def put(name, im, r, m=0.0, dirt=0.12):
        x, y, w, h = tiles[name]
        color.paste(im.resize((w, h), Image.LANCZOS), (x, y))
        rough[area(name)], metal[area(name)], grime[area(name)] = r, m, dirt

    def text(d, at, s, name, size, fill, anchor="mm", spacing=0):
        f = font(name, size)
        if spacing:
            total = sum(d.textlength(c, f) for c in s) + spacing * (len(s) - 1)
            x = at[0] - total / 2
            for c in s:
                d.text((x, at[1]), c, fill, f, "lm")
                x += d.textlength(c, f) + spacing
        else:
            d.text(at, s, fill, f, anchor)

    # Tin labels wrap once round the can. The name sits front and back.
    for name, bg, band, ink, big, small, line in [
        ("beans", "#1f5a4c", "#e9d9ae", "#1f3a33", "BEANS", "HOLLIN'S", "IN TOMATO SAUCE"),
        ("peaches", "#c9762b", "#f6e6bf", "#7a3512", "PEACHES", "GOLDEN VALE", "HALVES IN SYRUP"),
        ("broth", "#7d2323", "#eadcb9", "#5a1717", "BROTH", "MUTTON & BARLEY", "NET 15 OZ"),
    ]:
        im, d, w, h = panel(name, bg)
        d.rectangle([0, 0, w, 26], fill=band)
        d.rectangle([0, h - 26, w, h], fill=band)
        d.rectangle([0, 32, w, 36], fill=band)
        d.rectangle([0, h - 36, w, h - 32], fill=band)
        for k in range(2):
            cx = w * (0.25 + 0.5 * k)
            d.ellipse([cx - 178, 54, cx + 178, h - 54], fill=band, outline=ink, width=5)
            d.ellipse([cx - 164, 66, cx + 164, h - 66], outline=ink, width=2)
            text(d, (cx, h * 0.33), small, "Playfair Display:bold", 40 if len(small) < 9 else (34 if len(small) < 12 else 29), ink)
            text(d, (cx, h * 0.53), big, "Archivo Black", 66 if len(big) < 7 else 58, ink)
            text(d, (cx, h * 0.72), line, "Caladea:bold", 27, ink)
            x = w * (0.5 * k)
            for j in range(3):
                y = 90 + j * 90
                text(d, (x + (0 if k else 34), y), "★", "DejaVu Sans", 40, band)
        put(name, im, 0.42)
    # Lid: pressed rings and a seam.
    im, d, w, h = panel("lid", "#a7aaa8")
    put("lid", im, 0.34, 0.9, 0.2)
    y, x = np.mgrid[-1:1:192j, -1:1:192j]
    r = np.hypot(x, y)
    height[area("lid")] = 1.6 * np.exp(-(((r - 0.86) / 0.05) ** 2)) + 0.9 * np.exp(-(((r - 0.62) / 0.03) ** 2)) + 0.6 * np.exp(-(((r - 0.5) / 0.03) ** 2))

    # Cartridge boxes: buff and black for the pistol, red and cream for the shotgun.
    im, d, w, h = panel("rounds_front", "#d8c390")
    d.rectangle([0, 0, w, 84], fill="#22262b")
    text(d, (w / 2, 42), "KITE 9mm", "Archivo Black", 58, "#e8d6a4")
    text(d, (w / 2, 150), "10", "Archivo Black", 118, "#22262b")
    text(d, (w / 2, 236), "PISTOL CARTRIDGES", "Carlito:bold", 38, "#22262b")
    d.rectangle([0, h - 84, w, h - 76], fill="#8c2f22")
    text(d, (w / 2, h - 40), "HARROW & SONS", "Playfair Display:bold", 40, "#8c2f22")
    put("rounds_front", im, 0.72, dirt=0.2)
    im, d, w, h = panel("rounds_side", "#d8c390")
    d.rectangle([0, 0, w, 84], fill="#22262b")
    d.rectangle([0, h - 84, w, h - 76], fill="#8c2f22")
    text(d, (w / 2, 180), "9mm", "Archivo Black", 60, "#22262b")
    put("rounds_side", im, 0.72, dirt=0.2)
    im, d, w, h = panel("shells_front", "#a02a1f")
    d.rectangle([0, h * 0.62, w, h], fill="#ead9b0")
    text(d, (w / 2, 58), "JACKAL", "Archivo Black", 66, "#f1e2ba")
    text(d, (w / 2, 138), "12 GAUGE", "Archivo Black", 52, "#f1e2ba")
    text(d, (w / 2, 232), "5 SHELLS", "Archivo Black", 50, "#7c1d15")
    text(d, (w / 2, 286), "HARROW & SONS", "Playfair Display:bold", 32, "#7c1d15")
    put("shells_front", im, 0.62, dirt=0.2)
    im, d, w, h = panel("shells_side", "#a02a1f")
    d.rectangle([0, h * 0.62, w, h], fill="#ead9b0")
    text(d, (w / 2, 96), "12", "Archivo Black", 104, "#f1e2ba")
    text(d, (w / 2, 252), "GAUGE", "Archivo Black", 44, "#7c1d15")
    put("shells_side", im, 0.62, dirt=0.2)
    for name, bg, r, m, dirt in [
        ("tray", "#3a3d3f", 0.6, 0.0, 0.1),
        ("kraft", "#9c8358", 0.85, 0.0, 0.25),
        ("brass", "#c79a48", 0.3, 0.95, 0.18),
        ("lead", "#b06a3c", 0.36, 0.9, 0.12),
        ("hull", "#a3211a", 0.45, 0.0, 0.1),
        ("steel", "#33363a", 0.42, 0.85, 0.25),
        ("dark", "#1c140e", 0.85, 0.0, 0.2),
        ("edge", "#5d3d24", 0.62, 0.0, 0.3),
    ]:
        put(name, panel(name, bg)[0], r, m, dirt)
    # Ribs along the shell's plastic, and the struck primer in its head.
    x = np.arange(128) / 128
    height[area("hull")] = 0.5 * np.sin(x * 2 * np.pi * 24)[None, :]
    im, d, w, h = panel("primer", "#c79a48")
    d.ellipse([w * 0.3, h * 0.3, w * 0.7, h * 0.7], fill="#d9c08a", outline="#6d5220", width=5)
    d.ellipse([3, 3, w - 3, h - 3], outline="#8a6a2c", width=5)
    put("primer", im, 0.3, 0.95)

    # Gauze: an open weave with a few loose threads.
    x, y, w, h = tiles["gauze"]
    yy, xx = np.mgrid[:h, :w]
    weave = 0.5 + 0.25 * np.sin(xx * 2 * np.pi / 5) + 0.25 * np.sin(yy * 2 * np.pi / 5)
    folds = np.exp(-(((yy % 53) - 3) / 2.2) ** 2)
    shade = 0.86 + 0.14 * weave - 0.22 * folds + 0.02 * smooth_noise(rng, h, w, 16)
    color.paste(Image.fromarray(np.uint8(np.clip(shade[..., None] * [226, 217, 196], 0, 255))), (x, y))
    rough[area("gauze")], grime[area("gauze")] = 0.95, 0.1
    height[area("gauze")] = 0.8 * weave - 1.4 * folds
    x, y, w, h = tiles["spiral"]
    yy, xx = np.mgrid[-1 : 1 : h * 1j, -1 : 1 : w * 1j]
    r, a = np.hypot(xx, yy), np.arctan2(yy, xx)
    turn = 0.5 + 0.5 * np.cos((r * 9 + a / (2 * np.pi)) * 2 * np.pi)
    shade = 0.62 + 0.38 * turn
    shade[r < 0.1] = 0.35
    color.paste(Image.fromarray(np.uint8(np.clip(shade[..., None] * [226, 217, 196], 0, 255))), (x, y))
    rough[area("spiral")] = 0.95
    height[area("spiral")] = 1.2 * turn
    im, d, w, h = panel("wrapper", "#cfd8d2")
    d.rectangle([0, 0, w, 22], fill="#2f6b57")
    d.rectangle([0, h - 22, w, h], fill="#2f6b57")
    for k in range(2):
        cx = w * (0.25 + 0.5 * k)
        text(d, (cx, h * 0.38), "GAUZE", "Archivo Black", 66, "#2f6b57")
        text(d, (cx, h * 0.68), "STERILE BANDAGE", "Carlito:bold", 34, "#2b3a35")
    put("wrapper", im, 0.8, dirt=0.15)

    # Leather: pebbled grain, darker creases, worn pale edges and a saddle stitch.
    def hide(name, base, stitched):
        x, y, w, h = tiles[name]
        cells = sum(smooth_noise(rng, h, w, c) * k for c, k in ((4, 0.55), (8, 0.35), (32, 0.5)))
        grain = smooth_noise(rng, h, w, 3)
        tone = 1 + 0.07 * cells + 0.05 * grain
        if stitched:
            yy, xx = np.mgrid[:h, :w]
            border = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
            tone *= 1 + 0.4 * np.exp(-border / 4.0)
            tone *= 1 - 0.28 * np.exp(-(((border - 12) / 2.0) ** 2))
        img = np.clip(tone[..., None] * np.array(base), 0, 255)
        relief = 0.5 * grain + 0.35 * cells
        if stitched:
            along = np.where(np.minimum(xx, w - 1 - xx) < np.minimum(yy, h - 1 - yy), yy, xx)
            thread = (np.abs(border - 12) < 1.6) & (along % 11 < 7)
            img[thread] = [196, 170, 120]
            relief -= 2.0 * np.exp(-(((border - 12) / 2.4) ** 2))
            relief[thread] += 2.6
        color.paste(Image.fromarray(np.uint8(img)), (x, y))
        rough[area(name)] = 0.58 + 0.05 * np.clip(cells, -2, 2)
        height[area(name)] = relief
        grime[area(name)] = 0.12

    hide("leather", (92, 58, 33), False)
    hide("pouch", (98, 61, 34), True)
    hide("holster", (86, 53, 30), True)

    # Handling: soft stains over everything, stronger on card and paper.
    c = np.asarray(color, np.float32)
    stain = np.clip(smooth_noise(rng, SIZE, SIZE, 64) * 0.5 + smooth_noise(rng, SIZE, SIZE, 16) * 0.35, 0, 2.5)
    speck = (smooth_noise(rng, SIZE, SIZE, 4) > 2.3).astype(np.float32)
    c *= 1 - (grime * (stain + 0.8 * speck))[..., None] * np.array([0.75, 0.85, 1.0])
    Image.fromarray(np.uint8(np.clip(c, 0, 255))).save(OUT / "color.jpg", quality=93)
    mr = np.zeros((SIZE, SIZE, 3), np.uint8)
    mr[..., 1] = np.uint8(np.clip(rough + 0.18 * grime * stain, 0, 1) * 255)
    mr[..., 2] = np.uint8(metal * 255)
    Image.fromarray(mr).save(OUT / "mr.png")
    z = gaussian_filter(height, 0.5)
    dy, dx = np.gradient(z)
    n = np.dstack((-dx * 0.55, dy * 0.55, np.ones_like(z)))
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(np.uint8(np.rint((n * 0.5 + 0.5) * 255))).save(OUT / "normal.png")


if __name__ == "__main__":
    paint()
