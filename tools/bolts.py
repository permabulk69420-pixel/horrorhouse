"""Four lightning bolts side by side, white cores with a blue glow, for the sky shader.
Run from the repository root: python3 tools/bolts.py"""
import random, numpy as np
from PIL import Image, ImageDraw, ImageFilter
W, H, N = 256, 512, 4
rng = random.Random(1888)
core = Image.new("L", (W * N, H), 0)
glow = Image.new("L", (W * N, H), 0)
dc, dg = ImageDraw.Draw(core), ImageDraw.Draw(glow)

def branch(x, y, angle, length, width, depth, tile=0):
    pts = [(x, y)]
    steps = int(length / 9)
    for _ in range(steps):
        angle += rng.gauss(0, .45)
        angle = max(-1.1, min(1.1, angle * .85))
        seg = rng.uniform(5, 13)
        x = min(max(x + seg * np.sin(angle), W * tile + 24), W * tile + W - 24)
        y += seg * np.cos(angle)
        pts.append((x, y))
        if depth < 2 and rng.random() < .07:
            branch(x, y, angle + rng.choice((-1, 1)) * rng.uniform(.5, 1.), length * rng.uniform(.2, .45), width * .55, depth + 1, tile)
        if y > H - 4:
            break
    for a, b in zip(pts, pts[1:]):
        dc.line((a, b), fill=255, width=max(1, int(round(width))))
        dg.line((a, b), fill=255, width=max(2, int(round(width * 4))))

for i in range(N):
    branch(W * i + W / 2 + rng.uniform(-30, 30), 0, rng.uniform(-.2, .2), H * 1.4, 3.2, 0, i)
soft = np.asarray(glow.filter(ImageFilter.GaussianBlur(9)), np.float32) / 255
sharp = np.asarray(core.filter(ImageFilter.GaussianBlur(.8)), np.float32) / 255
alpha = np.clip(sharp + soft * .55, 0, 1)
rgb = np.stack([.75 + .25 * sharp, .82 + .18 * sharp, np.ones_like(sharp)], -1)
img = np.concatenate([rgb, alpha[..., None]], -1)
Image.fromarray((img * 255).astype(np.uint8)).save("vr/weather/bolts.png")
print("ok")
