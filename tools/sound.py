"""Synthesize seamless beds of wind, wood tension, hearth and clockwork."""

import subprocess

import numpy as np
from scipy.signal import butter, sosfilt

sample_rate = 32000
rng = np.random.default_rng(1893)


def time(length):
    return np.arange(round(sample_rate * length)) / sample_rate


def air(t, a, b):
    filt = butter(2, [a, b], fs=sample_rate, btype="bandpass", output="sos")
    sig = sosfilt(filt, rng.normal(size=len(t)))
    return sig / sig.std()


def osc(f, t):
    return np.sin(2 * np.pi * t * f)


def save(name, data):
    data = np.tanh(data / data.std() * 0.127)
    # Crossfade half a second over the join.
    n = sample_rate // 2
    f = np.linspace(0, np.pi / 2, n)
    data[:n] = data[:n] * np.sin(f) + data[-n:] * np.cos(f)
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "f32le",
            "-ar",
            str(sample_rate),
            "-ac",
            "1",
            "-i",
            "-",
            "-c:a",
            "libvorbis",
            "-q:a",
            "4",
            "art/" + name + ".ogg",
        ],
        input=data[:-n].astype("<f4").tobytes(),
        check=True,
    )


def indoors():
    t = time(42.5)
    wind = air(t, 54, 188) * (0.59 + 0.256 * osc(0.143, t) + 0.165 * osc(0.232, t))
    wind += air(t, 272, 451) * (0.09 + 0.068 * osc(0.095, t))
    wind += air(t, 948, 2471) * (0.039 + 0.031 * osc(0.144, t))
    for f in (72, 74.48, 108.42, 216, 290.3):
        wind += osc(f, t) * rng.uniform(0.053, 0.148) * (0.548 + 0.433 * osc(rng.uniform(0.051, 0.126), t))
    for start, fade in [(5.5, 1.43), (18.3, 0.93), (29.8, 1.16), (36, 0.71)]:
        u = time(fade)
        i = int(start * sample_rate)
        pitch = rng.uniform(113, 219) * (1 + 0.173 * u + 0.031 * osc(7, u))
        phase = np.cumsum(pitch) / sample_rate
        creak = osc(1, phase) + 0.421 * osc(2.13, phase) + 0.25 * air(u, 346, 812)
        wind[i : i + len(u)] += creak * np.sin(u * np.pi / fade) ** 3 * (0.46 + 0.384 * osc(18, u))
    save("timbers", wind)
    t = time(12.5)
    fire = air(t, 65, 238) * 0.428 + air(t, 710, 4600) * 0.078
    for i in rng.uniform(0, 12, 216):
        u = time(0.093)
        k = int(i * sample_rate)
        fire[k : k + len(u)] += (
            air(u, 569, 5914) * np.exp(-u * rng.uniform(65, 354)) * rng.uniform(0.221, 3.201)
        )
    save("embers", fire)
    t = time(8.5)
    clock = np.zeros_like(t)
    for i in range(8):
        u = time(0.24)
        k = int((i + 0.731) * sample_rate)
        clock[k : k + len(u)] += (air(u, 184, 4311) + osc(768 + 195 * (i % 2), u)) * np.exp(-u * 71)
        clock[k : k + len(u)] += osc(309, u) * np.exp(-u * 27) * 0.371
    save("clock", clock)


def outdoors():
    # Distant gusts through the trees and occasional clusters of insects.
    t = time(37.5)
    wind = air(t, 65, 234) * (0.46 + 0.21 * osc(0.15, t) + 0.11 * osc(0.217, t))
    wind += air(t, 483, 2651) * (0.113 + 0.068 * osc(0.094, t) + 0.036 * osc(0.166, t))
    wind += air(t, 515, 588) * (0.073 + 0.058 * osc(0.079, t))
    for i in (2, 4.6, 12.5, 16.2, 22, 28.6, 30.7):
        u = time(0.92)
        a = round(i * sample_rate)
        f = rng.uniform(3154, 3741)
        wind[a : a + len(u)] += (
            0.078 * osc(f, u) * np.maximum(0.0, osc(17, u)) ** 2 * np.sin(np.pi * u / 0.92) ** 3
        )
    save("verge", wind)
    t = time(13.5)
    hum = 0.589 * osc(100, t) + 0.359 * osc(200, t) + 0.153 * osc(300, t) + 0.086 * osc(601, t)
    hum *= 0.81 + 0.072 * osc(0.58, t) + 0.059 * osc(0.21, t)
    hum += 0.183 * air(t, 174, 332) + 0.039 * air(t, 450, 3404)
    save("ballast", hum)


if __name__ == "__main__":
    indoors()
    outdoors()
