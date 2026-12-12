"""Print designs for the house, drawn at 1024px for the textile maps."""

from math import cos, pi, sin

import numpy as np
from PIL import Image, ImageDraw, ImageFont

rng = np.random.default_rng(15)


def font(size):
    return ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf", size)


def patina(image, amount):
    noise = Image.open("art/paper.jpg").convert("L").resize(image.size)
    cloth = Image.open("art/cloth.jpg").convert("L").resize(image.size)
    v = np.array(noise) * 0.76 + np.array(cloth) * 0.24 + rng.normal(0, 9, noise.size[::-1])
    tex = np.array(image.convert("RGB")) * (1 + (v[:, :, None] - 126) * amount)
    return Image.fromarray(np.clip(tex, 0, 255).astype("uint8"))


def petal(x, y, r, c, count=8):
    for i in range(count):
        a = 2 * pi * i / count
        draw.polygon(
            [
                (x + cos(t) * k * r, y + sin(t) * k * r)
                for t, k in [(a, 0.08), (a - 0.27, 0.61), (a, 0.98), (a + 0.27, 0.61)]
            ],
            c,
        )
    draw.ellipse((x - r * 0.24, y - r * 0.24, x + r * 0.24, y + r * 0.24), c)


im = Image.new("RGB", (1024, 1024), "#b69d7a")
draw = ImageDraw.Draw(im)
for j in range(-1, 10):
    for i in range(-1, 5):
        x, y = 256 * i + 128 * (j % 2), 128 * j
        draw.line([(x - 128, y), (x, y - 128), (x + 128, y), (x, y + 128), (x - 128, y)], "#765540", 3)
        petal(x, y, 44, "#784f32")
        for s in (-1, 1):
            for t in (-1, 1):
                draw.arc(
                    (x - 33 + 39 * s, y - 26 + 33 * t, x + 33 + 39 * s, y + 26 + 33 * t), 0, 327, "#704932", 4
                )
                petal(x + 38 * s, y + 36 * t, 15, "#765540", 5)
            petal(x, y + 74 * s, 32, "#74523a", 4)
            petal(x + 98 * s, y, 20, "#7a5639", 4)
patina(im, 0.008).save("art/damask.jpg", quality=95)
red, blue, gold, rust, bone = "#822620", "#253138", "#d7a55b", "#a95031", "#e8ca92"
im = Image.new("RGB", (1024, 1024), red)
draw = ImageDraw.Draw(im)
for r in range(480, 0, -46):
    for i in range(0, 360, 12):
        petal(512 + r * cos(i * pi / 180), 512 + r * sin(i * pi / 180), 16, rust, 6)
for i in range(11):
    for j in range(11):
        x, y = 132 + i * 76, 132 + j * 76
        petal(x, y, 33, blue, 8)
        petal(x, y, 24, gold if (i + j) % 2 else rust, 4)
        petal(x + 38, y + 38, 14, bone, 6)
for w, c in [
    (372, blue),
    (343, gold),
    (335, blue),
    (275, red),
    (214, rust),
    (196, blue),
    (121, bone),
    (108, red),
]:
    draw.polygon(
        [
            (
                512 + cos(i * pi / 16) * w * (1 if i % 2 == 0 else 0.81),
                512 + sin(i * pi / 16) * w * (1 if i % 2 == 0 else 0.81),
            )
            for i in range(32)
        ],
        c,
    )
petal(512, 512, 96, bone, 12)
for k in range(4):
    draw = ImageDraw.Draw(im)
    for y, c, w in [
        (0, blue, 105),
        (10, rust, 8),
        (24, gold, 3),
        (78, gold, 3),
        (86, red, 12),
        (102, gold, 5),
    ]:
        draw.rectangle((0, y, 1024, y + w), c)
    for x in range(52, 990, 46):
        petal(x, 52, 24, bone if x % 4 else rust, 6)
        petal(x, 93, 6, gold, 4)
    im = im.transpose(Image.Transpose.ROTATE_90)
patina(im, 0.006).save("art/rug.jpg", quality=96)
im = Image.new("RGB", (512, 512), "#ebd9ae")
draw = ImageDraw.Draw(im)
for i in range(60):
    a = i * pi / 30
    draw.line([(256 + r * sin(a), 256 - r * cos(a)) for r in (236, 251)], "black", 3)
    if not i % 5:
        draw.text(
            (256 + 190 * sin(a), 256 - 190 * cos(a)),
            ("XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI")[i // 5],
            font=font(48),
            anchor="mm",
            fill="black",
        )
for a, r in ((0.42, 206), (2.35, 126)):
    draw.line((256, 256, 256 + r * sin(a), 256 - r * cos(a)), "black", 10)
draw.text((256, 325), "MORROW", fill="black", anchor="mm", font=font(26))
patina(im, 0.005).save("art/dial.jpg")
im = Image.new("RGB", (1024, 256), "#20231e")
draw = ImageDraw.Draw(im)
for i in (8, 22):
    draw.rounded_rectangle((i, i, 1023 - i, 255 - i), 32, outline=gold, width=4)
draw.text((512, 110), "M O R R O W   H O U S E", font=font(78), fill=bone, anchor="mm")
draw.text((512, 188), "•    1 8 5 9    •", font=font(36), fill=gold, anchor="mm")
patina(im, 0.007).save("art/sign.jpg", quality=94)
from scipy.ndimage import gaussian_filter

a = rng.normal(size=(1024, 1024))
cloud = np.zeros_like(a)
for i in range(8):
    b = gaussian_filter(a, 2**i, mode="wrap")
    cloud += b / b.std() * 1.25**i
Image.fromarray(np.uint8(np.clip(128 + cloud / cloud.std() * 44, 0, 255))).save("art/cloud.jpg", quality=93)
