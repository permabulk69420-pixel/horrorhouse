"""Make the sounds of the headland from CC0 recordings: surf, swell against the cliffs, the cave,
gulls, a fall into the sea, and the two things that still run up there. See notices/sounds.txt.
"""

import subprocess
import tempfile
from pathlib import Path
from urllib.parse import quote

import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 44100
SITE = "https://opengameart.org/sites/default/files/"
CACHE = Path("tools/cache/sounds")
OUT = Path("vr/audio/sea")
rng = np.random.default_rng(1871)


def fetch(name):
    file = CACHE / name.replace(" ", "_")
    if not file.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        subprocess.run(["curl", "-fsSL", "--retry", "3", SITE + quote(name), "-o", str(file)], check=True)
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(file), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
        check=True, capture_output=True,
    ).stdout
    return np.frombuffer(raw, np.float32).astype(float)


def speed(x, k):
    return signal.resample_poly(x, 1000, int(round(1000 * k)))


def band(x, lo=None, hi=None, order=2):
    if lo:
        x = signal.sosfilt(signal.butter(order, lo, "high", fs=SR, output="sos"), x)
    if hi:
        x = signal.sosfilt(signal.butter(order, hi, "low", fs=SR, output="sos"), x)
    return x


def ease(x, a, b):
    x = x.copy()
    n, m = int(a * SR), int(b * SR)
    x[:n] *= np.sin(np.linspace(0, np.pi / 2, n)) ** 2
    x[-m:] *= np.cos(np.linspace(0, np.pi / 2, m)) ** 2
    return x


def lay(bed, x, at, gain=1.0):
    """Add x at `at` seconds, wrapping round the end so that the loop has no seam."""
    i = np.arange(len(x)) + int(at * SR)
    np.add.at(bed, i % len(bed), x * gain)


def room(x, seconds, bright, wet, loop=False):
    n = int(seconds * SR)
    tail = rng.standard_normal(n) * np.exp(-6.9 * np.arange(n) / n)
    tail = band(tail, 90, bright)
    tail /= np.sqrt((tail**2).sum())
    if loop:
        k = len(x)
        t = np.zeros(k)
        t[:n] = tail[:k]
        return x + wet * np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(t), k)
    y = wet * signal.fftconvolve(x, tail)
    y[: len(x)] += x
    return y


def loop_noise(seconds, lo, hi):
    """Noise whose end meets its beginning."""
    n = int(seconds * SR)
    f = np.fft.rfftfreq(n, 1 / SR)
    amp = 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 3)
    return np.fft.irfft(amp * np.exp(2j * np.pi * rng.random(len(f))), n) * np.sqrt(n)


def save(name, x, level, quality=4):
    """Level is the loudness in dBFS of the busiest half second, with peaks held under -1."""
    w = int(0.4 * SR)
    power = np.convolve(x**2, np.ones(w) / w, "same").max()
    x = x * 10 ** (level / 20) / np.sqrt(power)
    top = 0.89
    x = np.where(np.abs(x) > 0.6, np.sign(x) * (0.6 + (top - 0.6) * np.tanh((np.abs(x) - 0.6) / (top - 0.6))), x)
    with tempfile.NamedTemporaryFile(suffix=".wav") as f:
        wavfile.write(f.name, SR, np.int16(x * 32767))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f.name, "-c:a", "libvorbis", "-q:a", str(quality), str(OUT / name)], check=True)
    print(name, round(len(x) / SR, 1), "s peak", round(float(np.abs(x).max()), 2))


waves = [fetch(f"wave_0{i}_cc0-18363__jasinski__alkaibeach.flac") for i in (1, 2, 3, 4)]
waves = [w / np.abs(w).max() for w in waves]
river = fetch("VistulaShort_0.mp3")

# Shingle surf. Each wave breaks, then drags the stones back down.
length = 46.0
surf = loop_noise(length, 260, 2200) * 0.030
t = 0.0
while t < length - 3:
    k = rng.uniform(0.62, 0.9)
    w = ease(speed(waves[rng.integers(4)], k), 1.1, 1.7)
    loud = rng.uniform(0.55, 1.0)
    lay(surf, band(w, 90), t, loud)
    drag = rng.standard_normal(int(2.6 * SR)) * np.abs(band(rng.standard_normal(int(2.6 * SR)), None, 60, 1)) ** 0.5
    drag = band(drag, 1400, 6500) * np.sin(np.linspace(0, np.pi, len(drag))) ** 1.5
    lay(surf, drag, t + len(w) / SR - 1.4, 0.16 * loud)
    t += rng.uniform(2.7, 4.9)
save("surf.ogg", surf, -17)

# The deep sound of the open sea against the foot of the cliffs.
length = 44.0
n = int(length * SR)
flow = band(speed(river[20 * SR : 60 * SR], 0.5)[: n + 4 * SR], 40, 900)
flow[:4 * SR] = flow[: 4 * SR] * np.linspace(0, 1, 4 * SR) + flow[n : n + 4 * SR] * np.linspace(1, 0, 4 * SR)
flow = flow[:n] / flow[:n].std()
time = np.arange(n) / n * 2 * np.pi
heave = 0.62 + 0.26 * np.sin(5 * time) + 0.17 * np.sin(8 * time + 1.1) + 0.1 * np.sin(13 * time + 2.3)
swell = flow * 0.35 * heave + loop_noise(length, 34, 170) * 1.1 * heave**1.5 + loop_noise(length, 250, 1100) * 0.18 * heave**2
swell /= swell.std()
for at in (3.0, 11.4, 17.9, 26.8, 35.2):
    boom = band(speed(waves[int(at) % 4], 0.42), 30, 420)
    lay(swell, ease(boom / np.abs(boom).max(), 0.5, 1.6), at, 2.6)
save("swell.ogg", swell, -18)

# Inside the cave: slop, suck and drips, with the rock ringing round them.
length = 38.0
cave = loop_noise(length, 60, 260) * 0.05
t = 0.5
while t < length - 1:
    w = band(speed(waves[rng.integers(4)], rng.uniform(0.7, 1.0)), 60, 1500)
    lay(cave, ease(w / np.abs(w).max(), 0.7, 1.1), t, rng.uniform(0.3, 0.7))
    t += rng.uniform(3.2, 5.2)
for i in range(34):
    m = int(0.09 * SR)
    s = np.arange(m) / SR
    f = rng.uniform(700, 1900)
    drip = np.sin(2 * np.pi * f * s * (1 + 2.6 * s)) * np.exp(-s * rng.uniform(45, 90))
    lay(cave, drip, rng.uniform(0, length), rng.uniform(0.08, 0.3))
save("cave.ogg", room(cave, 2.8, 2600, 1.5, True), -19)

for i, name in enumerate(["Seagull Ambient 1", "Seagull Big Ambient 2", "Seagull Ambient 5", "Seagull Big Hit 2", "Seagull Ambient 3"]):
    g = fetch(name + ".wav")
    save(f"gull_{i + 1}.ogg", room(band(ease(g, 0.01, 0.05), 350, 6500), 1.6, 3500, 0.35), -18)

splash = fetch("cannon_miss_0.ogg")
sink = band(rng.standard_normal(int(2.4 * SR)), 50, 420) * np.exp(-np.arange(int(2.4 * SR)) / SR * 1.9)
y = np.zeros(int(2.8 * SR))
y[: len(splash)] += splash / np.abs(splash).max()
y[int(0.25 * SR) : int(0.25 * SR) + len(sink)] += sink / np.abs(sink).max() * 0.9
save("splash.ogg", y, -12)

# The fog signal: compressed air through two big trumpets a fourth apart, and the coast answering.
n = int(4.6 * SR)
s = np.arange(n) / SR
blast = np.zeros(n)
for f0, gain in ((98.0, 1.0), (130.8, 0.8)):
    drift = f0 * (1 - 0.035 * np.exp(-s * 3.2)) * (1 - 0.05 * np.clip((s - 4.05) / 0.5, 0, 1))
    phase = 2 * np.pi * np.cumsum(drift) / SR + 0.02 * np.sin(2 * np.pi * 5.3 * s)
    for k in range(1, 26):
        horn = 1 / (1 + ((k * f0 - 310) / 260) ** 2) + 0.35 / (1 + ((k * f0 - 860) / 330) ** 2)
        blast += gain * horn * np.sin(k * phase + k * k * 0.35) / k**0.25
air = band(rng.standard_normal(n), 220, 2200) * 0.5
gate = np.clip(s / 0.13, 0, 1) ** 1.5 * np.clip((4.55 - s) / 0.32, 0, 1)
blast = (blast / blast.std() + air) * gate * (1 + 0.05 * band(rng.standard_normal(n), None, 9, 1) / 0.01 * 0.02)
echo = np.zeros(n + int(6 * SR))
for delay, gain, dull in ((0, 1, 5000), (0.62, 0.2, 900), (1.45, 0.13, 600), (2.6, 0.07, 420)):
    d = int(delay * SR)
    echo[d : d + n] += band(blast, None, dull) * gain
save("foghorn.ogg", ease(room(echo, 3.0, 800, 0.45), 0.01, 2.0), -11)

# The clockwork and rollers that carry the lens round, one turn of the drive.
length = 6.0
turn = loop_noise(length, 70, 240) * 0.05 + loop_noise(length, 900, 1700) * 0.006
for i in range(24):
    m = int(0.05 * SR)
    s = np.arange(m) / SR
    tick = np.exp(-s * 160) * np.sin(2 * np.pi * (1350 if i % 2 else 1040) * s) + 0.5 * np.exp(-s * 60) * np.sin(2 * np.pi * 210 * s)
    lay(turn, tick, i * 0.25, 0.5 if i % 2 else 0.8)
save("lamp_drive.ogg", room(turn, 0.7, 2200, 0.7, True), -24)
