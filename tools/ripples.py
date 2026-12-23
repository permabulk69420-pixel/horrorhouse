"""Draw the tiling ripples for the sea from a wind-driven spectrum: slopes and height."""

import numpy as np
from PIL import Image

N = 512
rng = np.random.default_rng(1871)
k = np.fft.fftfreq(N) * N
kx, kz = np.meshgrid(k, k)
size = np.hypot(kx, kz)
size[0, 0] = 1
along = (kx * 0.45 + kz * 0.89) / size
power = np.exp(-((5.0 / size) ** 2)) / size**3.4 * (0.25 + along**2) * np.exp(-((size / 120) ** 2))
power[0, 0] = 0
wave = np.sqrt(power) * np.exp(2j * np.pi * rng.random((N, N)))
h = np.fft.ifft2(wave).real
h = h / h.std()
# Pointed crests and broad troughs, like real chop.
h = h + 0.16 * (h * h - 1)
sx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
sz = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
s = 2.6 * max(sx.std(), sz.std())
out = np.dstack((0.5 - sx / s * 0.5, 0.5 - sz / s * 0.5, 0.5 + h * 0.17))
Image.fromarray(np.uint8(np.clip(np.rint(out * 255), 0, 255))).save("art/ripple.png")
