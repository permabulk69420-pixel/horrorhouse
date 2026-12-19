"""Original printed artwork, displays and phosphor lettering in one 2K atlas."""

from functools import lru_cache
import numpy as np

# Atlas rectangles, in 128-pixel units. Shared with the Blender UV mapper.
tiles = dict(
    rook=(0, 0, 8, 3),
    price=(8, 0, 4, 4),
    open=(12, 0, 4, 2),
    wing=(12, 2, 4, 2),
    stripe=(0, 3, 8, 1),
    octane=(0, 4, 3, 2),
    pay=(3, 4, 2, 2),
    pump=(5, 4, 3, 2),
    fuel=(8, 4, 4, 2),
    home=(12, 4, 4, 2),
    coffee=(0, 6, 3, 4),
    pop=(3, 6, 3, 4),
    hours=(6, 6, 2, 3),
    repair=(8, 6, 5, 2),
    closed=(8, 8, 5, 2),
    ice=(13, 6, 3, 2),
    air=(13, 8, 3, 2),
    caution=(6, 9, 2, 1),
    paper=(0, 10, 2, 3),
    parcel=(2, 10, 3, 2),
    lotto=(5, 10, 3, 2),
    till=(8, 10, 3, 2),
    exit=(11, 10, 3, 2),
    plate=(0, 13, 3, 1),
    number=(14, 10, 2, 2),
    oil=(0, 14, 3, 2),
    noentry=(3, 14, 3, 2),
    twenty=(6, 14, 2, 2),
)
for i in range(12):
    tiles[f"pack{i}"] = (i % 6 * 2 + 4, 12 + i // 6 * 2, 2, 2) if i < 6 else (8 + (i - 6), 14, 1, 2)
# Dispenser price strip, grade buttons and safety decal. Painted last so the
# other tiles keep their grain.
tiles["grades"] = (14, 14, 2, 2)
grade_parts = dict(ppu=(0, 0, 1, 0.17), b91=(0.02, 0.19, 0.32, 0.4), b95=(0.35, 0.19, 0.65, 0.4))
grade_parts.update(bdsl=(0.68, 0.19, 0.98, 0.4), safety=(0, 0.43, 1, 1))


def part_rect(key):
    """UV rectangle of one region inside the grades tile, inset by two pixels."""
    x, y = 14 * 128, 14 * 128
    a, b, c, d = grade_parts[key]
    return ((x + a * 256 + 2) / 2048, (y + b * 256 + 2) / 2048, (x + c * 256 - 2) / 2048, (y + d * 256 - 2) / 2048)


def rect(name):
    x, y, w, h = tiles[name]
    return (
        (128 * x + 5) / 2048,
        (y * 128 + 5) / 2048,
        ((x + w) * 128 - 5) / 2048,
        ((y + h) * 128 - 5) / 2048,
    )


red, cream, teal, ink, yellow = "#b22e20", "#fff1cb", "#137877", "#112229", "#ffb83d"
aqua, salmon = "#44ffff", "#ff3022"


@lru_cache(None)
def font(size, style="bold"):
    family = dict(
        bold="DejaVuSansCondensed-Bold",
        thin="DejaVuSansCondensed",
        mono="DejaVuSansMono-Bold",
        serif="DejaVuSerifCondensed-Bold",
    )[style]
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/" + family + ".ttf", size)


def paint():
    global ImageFont
    from PIL import Image, ImageFont, ImageDraw, ImageFilter

    sheet = Image.new("RGB", (2048, 2048), "#221d1b")
    rng = np.random.default_rng(971)
    for name, (x, y, w, h) in tiles.items():
        w *= 128
        h *= 128
        bg = dict(
            rook="#110f18",
            price="#0c181e",
            open="#0e1116",
            wing=red,
            stripe=cream,
            pump=red,
            octane="#aac1ac",
            pay="#15242b",
            fuel="#105647",
            home="#115048",
            coffee="#702419",
            pop="#20797a",
            hours=ink,
            repair=cream,
            closed=cream,
            ice="#b7e1da",
            air=red,
            caution=yellow,
            paper="#d4c4a5",
            parcel="#b49571",
            lotto=yellow,
            till="#102e32",
            exit=teal,
            plate=yellow,
            number=red,
            oil=ink,
            noentry=cream,
            twenty="#141c29",
        ).get(name, ink)
        tex = Image.new("RGB", (w, h), bg)
        d = ImageDraw.Draw(tex)
        neon = name in ("rook", "open", "twenty")

        def word(s, xx, yy, ww, hh, color, style="bold", outline=0):
            f = font(186, style)
            a, b, c, e = f.getbbox(s)
            mask = Image.new("L", (c - a + 24, e - b + 24))
            dd = ImageDraw.Draw(mask)
            dd.text(
                (12 - a, 12 - b),
                s,
                255 if not outline else 0,
                font=f,
                stroke_width=outline,
                stroke_fill=255,
            )
            mask = mask.crop(mask.getbbox()).resize((int(ww * w), int(hh * h)), Image.Resampling.LANCZOS)
            tex.paste(
                color, (int(xx * w), int(yy * h), int(xx * w) + mask.width, int(yy * h) + mask.height), mask
            )

        def box(x1, y1, x2, y2, c):
            d.rectangle((w * x1, h * y1, w * x2, h * y2), fill=c)

        def frame(c, width=4, pad=12):
            d.rounded_rectangle((pad, pad, w - pad, h - pad), radius=12, outline=c, width=width)

        def bird(x, y, width, height, col, line=0):
            # Split tail, swept wings and the beak above the horizon.
            path = [
                (0, 0.08),
                (0.39, 0.29),
                (0.51, 0.48),
                (0.55, 0.26),
                (0.99, 0),
                (0.86, 0.38),
                (0.77, 0.49),
                (0.91, 0.46),
                (0.98, 0.53),
                (0.74, 0.59),
                (0.53, 0.8),
                (0.18, 1),
                (0.33, 0.72),
                (0.18, 0.58),
                (0.37, 0.59),
                (0.111, 0.416),
            ]
            pts = [((x + a * width) * w, (y + b * height) * h) for a, b in path]
            if line:
                d.line(pts + [pts[0]], fill=col, width=line, joint="curve")
            else:
                d.polygon(pts, fill=col)

        if name == "rook":
            bird(0.049, 0.134, 0.288, 0.652, salmon, 9)
            word("ROOK", 0.365, 0.173, 0.582, 0.459, salmon, outline=7)
            word("F U E L", 0.528, 0.739, 0.27, 0.142, aqua, "thin")
            for a, b in [(0.364, 0.503), (0.821, 0.95)]:
                box(a, 0.796, b, 0.815, aqua)
        elif name == "price":
            frame("#566565", 5)
            for j, (txt, value, c) in enumerate(
                [("UNLEADED  91", "179.9", "#ffbb62"), ("DIESEL", "164.9", "#5feadf")]
            ):
                o = j * 0.447
                word(txt, 0.09, 0.076 + o, 0.71, 0.083, "#f4e7d3")
                word(value, 0.089, 0.204 + o, 0.821, 0.227, c, "mono")
            for k in range(18, 510, 6):
                d.line((28, k, 486, k), fill="#132429", width=1)
        elif name in ("open", "twenty"):
            frame(aqua, 6, 24)
            word("OPEN" if name == "open" else "24", 0.141, 0.263, 0.718, 0.475, salmon, outline=8)
        elif name == "wing":
            bird(0.062, 0.15, 0.36, 0.724, cream)
            word("ROOK", 0.461, 0.296, 0.479, 0.41, cream)
        elif name == "stripe":
            box(0, 0.052, 1, 0.142, red)
            box(0, 0.859, 1, 0.937, teal)
            word("R O O K    •    F U E L    &    F O O D", 0.043, 0.274, 0.91, 0.46, ink)
        elif name == "octane":
            frame(ink, 9)
            for k, (unit, val) in enumerate([("$", "68.42"), ("L", "38.027")]):
                word(unit, 0.097, 0.15 + 0.406 * k, 0.092, 0.242, ink)
                word(val, 0.29, 0.149 + 0.406 * k, 0.619, 0.248, ink, "mono")
        elif name == "pay":
            frame("#b9b7a2")
            box(0.12, 0.12, 0.88, 0.44, "#94c9be")
            word("INSERT CARD", 0.2, 0.212, 0.6, 0.105, ink, "mono")
            for j in range(4):
                for k in range(3):
                    box(
                        0.142 + k * 0.184, 0.51 + j * 0.109, 0.285 + k * 0.184, 0.588 + j * 0.109, "#c0b6a4"
                    )
                box(0.717, 0.51 + j * 0.109, 0.86, 0.588 + j * 0.109, [red, yellow, teal, teal][j])
        elif name == "pump":
            bird(0.082, 0.097, 0.389, 0.477, cream)
            word("ROOK", 0.483, 0.228, 0.429, 0.244, cream)
            box(0, 0.648, 1, 0.676, cream)
            box(0, 0.715, 1, 1, ink)
            word("91    95    DIESEL", 0.099, 0.783, 0.798, 0.137, yellow)
        elif name in ("fuel", "home"):
            frame(cream, 7)
            word("Petrol" if name == "fuel" else "Morrow", 0.116, 0.157, 0.764, 0.308, cream)
            word("400 m" if name == "fuel" else "Estate", 0.105, 0.62, 0.485, 0.177, cream)
            d.polygon(
                [
                    ((810 - u if name == "home" else u), v)
                    for u, v in [
                        (466, 179),
                        (407, 132),
                        (407, 158),
                        (344, 158),
                        (344, 196),
                        (407, 196),
                        (407, 225),
                    ]
                ],
                fill=cream,
            )
        elif name == "coffee":
            frame(yellow)
            word("FRESH", 0.117, 0.081, 0.763, 0.096, cream, "serif")
            word("COFFEE", 0.084, 0.205, 0.832, 0.118, yellow, "serif")
            d.ellipse((236, 217, 334, 332), outline=cream, width=18)
            d.polygon([(66, 224), (282, 224), (235, 372), (122, 372)], cream)
            d.ellipse((66, 189, 282, 259), fill="#391716", outline=cream, width=14)
            word("$2.50", 0.192, 0.802, 0.615, 0.124, cream)
        elif name == "pop":
            for i in range(68):
                cx, cy = rng.integers(0, 384), rng.integers(0, 512)
                r = rng.integers(3, 58)
                d.ellipse((cx - r, cy - r, cx + r, cy + r), outline="#72cbac", width=3)
            d.ellipse((54, 101, 336, 391), fill=yellow)
            word("TIDE", 0.105, 0.354, 0.796, 0.222, ink)
            word("COLD  AS  ICE", 0.129, 0.838, 0.756, 0.091, cream)
        elif name == "hours":
            frame(cream)
            word("STORE", 0.13, 0.09, 0.74, 0.16, cream)
            for i in range(7):
                word(
                    f"{['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN'][i]}  06-23",
                    0.16,
                    0.31 + i * 0.089,
                    0.68,
                    0.049,
                    cream,
                    "mono",
                )
        elif name == "paper":
            word("The Courier", 0.066, 0.065, 0.87, 0.068, ink, "serif")
            box(0.061, 0.166, 0.935, 0.172, ink)
            word("ROADS CUT OFF", 0.063, 0.198, 0.875, 0.097, ink)
            for i in range(4):
                for j in range(36):
                    box(
                        0.066 + i * 0.222, 0.324 + j * 0.017, 0.251 + i * 0.222, 0.33 + j * 0.017, "#58473a"
                    )
        elif name == "parcel":
            box(0.097, 0.134, 0.65, 0.892, "#d8c699")
            for j in range(31):
                box(0.151 + j * 0.013, 0.221, 0.155 + j * 0.013, 0.579 if j % 4 else 0.624, ink)
            word("041 26801", 0.17, 0.702, 0.389, 0.06, ink, "mono")
            word("↑↑", 0.708, 0.35, 0.207, 0.278, ink)
        elif name == "till":
            word("ROOK  /  04", 0.09, 0.076, 0.63, 0.09, aqua, "mono")
            for j in range(6):
                box(0.083, 0.236 + j * 0.076, 0.807 if j % 2 else 0.705, 0.25 + j * 0.076, cream)
            word("TOTAL    $19.25", 0.076, 0.774, 0.803, 0.102, yellow, "mono")
        elif name == "grades":

            def centred(s, cx, top, hh, color, style="bold"):
                # Natural proportions for the narrow lettering in this tile.
                ww = len(s) * hh * 0.74
                word(s, cx - ww / 2, top, ww, hh, color, style)

            # Unit prices in three small LCD windows.
            for i, value in enumerate(["179.9", "189.9", "164.9"]):
                o = i * 0.333
                box(o + 0.012, 0.014, o + 0.321, 0.156, "#aac1ac")
                centred(value, o + 0.167, 0.048, 0.072, ink, "mono")
            # Printed button caps.
            for key, fill, ink_c, txt in [
                ("b91", yellow, ink, "91"),
                ("b95", "#2b86b5", cream, "95"),
                ("bdsl", red, cream, "DSL"),
            ]:
                a, b, c, e = grade_parts[key]
                d.rounded_rectangle((a * w, b * h, c * w, e * h), radius=10, fill=fill)
                centred(txt, (a + c) / 2, b + 0.05, e - b - 0.1, ink_c)
            # Forecourt safety sticker with three prohibition signs.
            box(0, 0.43, 1, 1, cream)
            d.rectangle((3, 0.43 * h + 3, w - 4, h - 4), outline=red, width=5)
            for i, (top, bottom) in enumerate([("NO", "SMOKING"), ("ENGINE", "OFF"), ("NO", "PHONES")]):
                cx, cy, r = (0.18 + i * 0.32) * w, 0.62 * h, 0.115 * w
                if i == 0:
                    d.rectangle((cx - r * 0.7, cy - r * 0.12, cx + r * 0.45, cy + r * 0.12), fill=ink)
                    d.rectangle((cx + r * 0.45, cy - r * 0.12, cx + r * 0.68, cy + r * 0.12), fill="#e07a2a")
                elif i == 1:
                    d.rounded_rectangle((cx - r * 0.72, cy - r * 0.05, cx + r * 0.72, cy + r * 0.32), radius=4, fill=ink)
                    roof = [(-0.42, -0.05), (-0.25, -0.38), (0.3, -0.38), (0.48, -0.05)]
                    d.polygon([(cx + a * r, cy + b * r) for a, b in roof], fill=ink)
                    for s in (-1, 1):
                        x0 = cx + s * r * 0.42
                        d.ellipse((x0 - r * 0.17, cy + r * 0.2, x0 + r * 0.17, cy + r * 0.54), fill=ink)
                else:
                    d.rounded_rectangle((cx - r * 0.3, cy - r * 0.6, cx + r * 0.3, cy + r * 0.6), radius=5, fill=ink)
                    d.rectangle((cx - r * 0.2, cy - r * 0.42, cx + r * 0.2, cy + r * 0.2), fill=cream)
                d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=red, width=7)
                d.line((cx - r * 0.7, cy - r * 0.7, cx + r * 0.7, cy + r * 0.7), fill=red, width=7)
                centred(top, cx / w, 0.8, 0.055, ink)
                centred(bottom, cx / w, 0.885, 0.055, ink)
        elif name.startswith("pack"):
            j = int(name[4:])
            c = [red, teal, "#313968", "#57913e", "#b23359", "#e28527"][j % 6]
            box(0, 0, 1, 1, c)
            d.ellipse((0.044 * w, 0.193 * h, 0.986 * w, 0.791 * h), fill=cream)
            word(["POP", "TIDE", "SALT", "LEAF", "JAM", "OATS"][j % 6], 0.112, 0.392, 0.771, 0.166, c)
            word("ORIGINAL", 0.135, 0.841, 0.735, 0.053, cream)
            box(0, 0.063, 1, 0.087, cream)
        else:
            title, c = dict(
                repair=("AUTO  REPAIR", red),
                closed=("ROAD CLOSED", ink),
                ice=("ICE", teal),
                air=("AIR", cream),
                caution=("CAUTION", ink),
                lotto=("LOTTO", red),
                exit=("EXIT", cream),
                plate=("VLX  849", ink),
                number=("03", cream),
                oil=("5W-30", yellow),
                noentry=("NO ENTRY", red),
            )[name]
            frame(c, 6)
            word(title, 0.088, 0.235, 0.824, 0.522, c)
        arr = np.asarray(tex, dtype=float)
        if neon:
            lit = Image.fromarray(np.uint8(np.clip(arr - 25, 0, 255)))
            for r, strength in [(3, 1.53), (12, 1.42), (37, 0.96)]:
                arr += np.asarray(lit.filter(ImageFilter.GaussianBlur(r))) * strength
            arr += (np.max(np.asarray(lit), axis=2) > 140)[:, :, None] * 92
        noise = rng.normal(size=(h, w))
        arr *= (1 + noise * 0.094)[:, :, None]
        if not neon:
            for i in range(w * h // 357):
                u, v = rng.integers(0, w), rng.integers(0, h)
                arr[v : v + rng.integers(1, 6), u : u + rng.integers(1, 4)] *= rng.uniform(0.2, 0.7)
        sheet.paste(Image.fromarray(np.uint8(np.clip(arr, 0, 255))), (128 * x, 128 * y))
    sheet.save("art/brands.jpg", quality=96, subsampling=0)


if __name__ == "__main__":
    paint()
