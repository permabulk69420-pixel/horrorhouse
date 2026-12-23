"""Signwriter's sheets for Suncrest. Only the small green signs load at the crossroads."""

from math import cos, pi, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Atlas in 128 px units. Leave a gutter on each tile for filtering.
TILES = {
    "suncrest": (0, 0, 16, 3),
    "fresh": (0, 3, 8, 2),
    "cinema": (8, 3, 8, 2),
    "chemist": (0, 5, 8, 2),
    "ion": (8, 5, 8, 2),
    "sale": (0, 7, 3, 5),
    "film": (3, 7, 3, 5),
    "juice": (6, 7, 3, 5),
    "hours": (9, 7, 3, 5),
    "badge": (12, 7, 4, 4),
    "entry": (0, 12, 4, 1),
    "trolley": (4, 12, 4, 1),
    "loading": (8, 12, 4, 1),
    "roof": (12, 11, 4, 1),
    "plates": (12, 12, 4, 1),
    "shut": (0, 13, 4, 3),
    "ten": (4, 13, 3, 3),
    "bay1": (7, 13, 3, 3),
    "bay2": (10, 13, 3, 3),
    "bay3": (13, 13, 3, 3),
}
DARK, CREAM, AQUA = "#09242e", "#ffefd1", "#61e4cb"
RUST, CORAL, GOLD = "#8d2825", "#fa6951", "#ffbf4c"


def rect(name):
    x, y, w, h = TILES[name]
    return ((x + 0.045) / 16, (y + 0.045) / 16, (x + w - 0.045) / 16, (y + h - 0.045) / 16)


def print_tile(name, w, h, rng):
    backgrounds = {
        "fresh": "#165342",
        "cinema": "#861f31",
        "ion": "#222451",
        "chemist": "#e6ebdd",
        "sale": CORAL,
        "juice": "#319495",
        "film": "#061726",
        "shut": CREAM,
        "shops": "#105647",
        "east_home": "#105647",
        "ten": CREAM,
        "bay1": RUST,
        "bay2": "#146069",
        "bay3": "#2f4180",
    }
    tile = Image.new("RGB", (w, h), backgrounds.get(name, DARK))
    pen = ImageDraw.Draw(tile)

    def word(s, x, y, width, height, ink=CREAM, face="SansCondensed-Bold"):
        f = ImageFont.truetype("DejaVu" + face + ".ttf", 156)
        a, b, c, d = f.getbbox(s)
        mask = Image.new("L", (c - a, d - b))
        ImageDraw.Draw(mask).text((-a, -b), s, font=f, fill=255)
        mask = mask.resize((round(width * w), round(height * h)), Image.Resampling.LANCZOS)
        x, y = round(x * w), round(y * h)
        tile.paste(ink, (x, y, x + mask.width, y + mask.height), mask)

    def sun(x, y, r):
        # Stripes cut through a setting sun above the water.
        for i, col in enumerate([GOLD, "#ff913b", CORAL, "#ec424c", AQUA, "#2797ad"]):
            top, bottom = [-1, -0.48, -0.19, 0.08, 0.34, 0.6, 0.87][i : i + 2]
            for dy in range(round(top * r), round((bottom - 0.06) * r)):
                dx = round((r * r - dy * dy) ** 0.5)
                pen.line((x - dx, y + dy, x + dx, y + dy), col)

    if name in ("shops", "east_home"):
        shops = name == "shops"
        pen.rounded_rectangle((12, 12, w - 12, h - 12), radius=14, outline=CREAM, width=7)
        word("Suncrest" if shops else "Morrow", 0.10, 0.15, 0.8, 0.31)
        word("400 m" if shops else "Estate", 0.42 if shops else 0.10, 0.61, 0.49, 0.19)
        arrow = [(466, 179), (407, 132), (407, 158), (344, 158), (344, 196), (407, 196), (407, 225)]
        pen.polygon([(w - x if shops else x, y) for x, y in arrow], CREAM)
    elif name == "suncrest":
        sun(219, 196, 171)
        word("Suncrest", 0.204, 0.089, 0.75, 0.57, CREAM, "Sans-BoldOblique")
        word("S H O P P I N G    C E N T R E", 0.243, 0.76, 0.665, 0.138, AQUA)
    elif name == "badge":
        sun(w // 2, h // 2, 231)
    elif name == "fresh":
        pen.ellipse((53, 82, 199, 223), GOLD)
        pen.polygon([(112, 83), (143, 29), (204, 28), (164, 75)], AQUA)
        word("Vale Fresh", 0.23, 0.2, 0.71, 0.6, CREAM, "SerifCondensed-Bold")
    elif name == "chemist":
        pen.rectangle((44, 91, 223, 159), "#00756a")
        pen.rectangle((100, 35, 168, 215), "#00756a")
        word("CHEMIST", 0.26, 0.24, 0.68, 0.52, DARK)
    elif name == "cinema":
        for y in (25, 230):
            for x in range(39, 1005, 32):
                pen.ellipse((x - 6, y - 6, x + 6, y + 6), GOLD)
        word("PALACE", 0.06, 0.24, 0.69, 0.52, CREAM, "SerifCondensed-Bold")
        word("6", 0.79, 0.195, 0.15, 0.61, GOLD, "Sans-BoldOblique")
    elif name == "ion":
        pen.polygon([(106, 27), (220, 27), (134, 109), (200, 109), (46, 229), (93, 142), (35, 142)], GOLD)
        word("ION", 0.23, 0.18, 0.30, 0.64, AQUA, "Sans-BoldOblique")
        word("ELECTRICS", 0.56, 0.32, 0.39, 0.36)
    elif name == "sale":
        for i in range(9):
            pen.arc((-430, -30 - i * 35, 860, 1200 - i * 35), 65, 166, GOLD, 13)
        word("MID YEAR", 0.13, 0.08, 0.74, 0.065, DARK)
        word("SALE", 0.08, 0.19, 0.84, 0.195)
        word("50%", 0.07, 0.42, 0.86, 0.21, DARK)
        word("OFF", 0.19, 0.67, 0.62, 0.095, DARK)
        word("THIS WEEKEND ONLY", 0.13, 0.90, 0.74, 0.038, DARK)
    elif name == "film":
        for _ in range(152):
            x, y = rng.integers(w), rng.integers(h)
            pen.ellipse((x, y, x + 2, y + 2), CREAM)
        pen.ellipse((42, 118, 342, 418), CORAL)
        for x in range(-20, w, 14):
            y = rng.integers(235, 347)
            pen.polygon([(x - 60, 482), (x, y), (x + 60, 482)], DARK)
        word("P A L A C E   6", 0.19, 0.06, 0.62, 0.036, GOLD)
        word("NIGHTFALL", 0.06, 0.65, 0.88, 0.11, CREAM, "SerifCondensed-Bold")
        word("NO ONE LEAVES", 0.21, 0.81, 0.58, 0.034, CORAL)
        word("THURSDAY   •   8 PM", 0.18, 0.92, 0.64, 0.022)
    elif name == "juice":
        for i in range(17):
            x, y = rng.integers(w), rng.integers(220, h - 45)
            r = rng.integers(50, 125)
            pen.ellipse((x - r, y - r, x + r, y + r), GOLD, CREAM, 10)
            for j in range(9):
                a = 2 * pi * j / 9
                pen.line((x, y, x + r * cos(a), y + r * sin(a)), CREAM, 6)
        word("fresh", 0.09, 0.055, 0.8, 0.117, CREAM, "Serif-BoldItalic")
        word("SQUEEZED", 0.12, 0.20, 0.76, 0.054, DARK)
        pen.rectangle((0, 532, w, h), DARK)
        word("FOOD COURT   /   LEVEL 1", 0.08, 0.874, 0.84, 0.044)
    elif name == "hours":
        sun(192, 110, 82)
        word("SUNCREST", 0.10, 0.32, 0.8, 0.075)
        for i, s in enumerate(
            ["TRADING HOURS", "MON – WED    9 – 5", "THURSDAY    9 – 9", "FRI – SAT    9 – 5", "SUNDAY    10 – 4"]
        ):
            word(s, 0.11, 0.50 + 0.075 * i, 0.78, 0.041, AQUA if i == 0 else CREAM)
        word("MAIN ENTRY", 0.22, 0.91, 0.56, 0.034, GOLD)
    elif name == "shut":
        pen.rectangle((16, 16, w - 16, h - 16), outline=RUST, width=9)
        word("CENTRE CLOSED", 0.09, 0.12, 0.82, 0.21, RUST)
        word("UNTIL FURTHER NOTICE", 0.11, 0.43, 0.78, 0.082, DARK)
        word("DO NOT ENTER", 0.16, 0.68, 0.68, 0.14, DARK)
    elif name == "plates":
        for i, plate in enumerate(("MDH 419", "RJQ 528", "SHT 130", "UDA 078", "JAE 593", "LZK 314")):
            x, y = i % 3 / 3, i // 3 * 0.5
            pen.rectangle((x * w + 3, y * h + 3, x * w + 168, y * h + 61), GOLD if i % 2 else CREAM)
            word(plate, x + 0.022, y + 0.108, 0.29, 0.284, DARK, "SansMono-Bold")
    elif name == "ten":
        pen.ellipse((22, 22, 362, 362), outline="#c32619", width=36)
        word("10", 0.25, 0.34, 0.50, 0.32, DARK)
    elif name.startswith("bay"):
        word("P", 0.08, 0.10, 0.24, 0.24)
        word(name[-1], 0.37, 0.12, 0.49, 0.64)
        word("S U N C R E S T", 0.1, 0.84, 0.8, 0.068)
    else:
        copy = {"entry": "MAIN ENTRY", "trolley": "TROLLEY RETURN", "loading": "GOODS IN", "roof": "ROOF ACCESS"}
        word(copy[name], 0.083, 0.27, 0.834, 0.46, GOLD if name in ("roof", "loading") else CREAM)

    a = np.asarray(tile, dtype=float)
    if name in ("suncrest", "badge", "cinema", "ion"):
        for radius in (6, 21):
            a += np.maximum(np.asarray(tile.filter(ImageFilter.GaussianBlur(radius)), float) - 58, 0) * 0.25
    a *= 1 + rng.normal(0, 0.055, (h, w, 1))
    for _ in range(w * h // 365):
        x, y = rng.integers(w), rng.integers(h)
        a[y : y + rng.integers(1, 9), x : x + rng.integers(1, 5)] *= rng.uniform(0.26, 0.77)
    return Image.fromarray(np.uint8(np.clip(a, 0, 255)))


if __name__ == "__main__":
    rng = np.random.default_rng(8027)
    for filename, size, tiles in [
        ("shops", 512, {"shops": (0, 0, 4, 2), "east_home": (0, 2, 4, 2)}),
        ("suncrest", 2048, TILES),
    ]:
        sheet = Image.new("RGB", (size, size), DARK)
        for name, (x, y, w, h) in tiles.items():
            sheet.paste(print_tile(name, w * 128, h * 128, rng), (128 * x, 128 * y))
        sheet.save(Path("art") / (filename + ".jpg"), quality=96, subsampling=0)
