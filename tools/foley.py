"""Short original VR cues. Run python3 tools/foley.py at the project root."""
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

rng = np.random.default_rng(813)
rate = 32000
out = Path("vr/audio")
out.mkdir(exist_ok=True)


def noise(t, lo, hi):
    x = sosfilt(butter(2, [lo, hi], fs=rate, btype="bandpass", output="sos"), rng.normal(size=len(t)))
    return x / x.std()


def save(name, x):
    x[-320:] *= np.linspace(1, 0, 320)
    with wave.open(str(out / (name + ".wav")), "wb") as f:
        f.setparams((1, 2, rate, 0, "NONE", ""))
        f.writeframes(np.round(x * (26200 / abs(x).max())).astype("<i2").tobytes())


def strike(t, f):
    return (np.sin(2*np.pi*t*f) + .4*np.sin(2*np.pi*t*f*2.26)) * np.exp(-t*39)


for n, pitch in enumerate([138, 82]):
    t = np.arange(int(rate*(.84+.25*n)))/rate
    # A pitched bass transient, sharp noise, a cluster of early reflections
    # and a diffuse tail give the cues a sense of distance in the yard.
    thump = np.sin(2*np.pi*(pitch*.63*t + 2.8*(1-np.exp(-54*t)))) * np.exp(-t*(31-13*n))
    snap = noise(t, 1400, 10600) * np.exp(-t*129)
    body = noise(t, 100, 2450-1080*n) * np.exp(-t*(40-17*n))
    dry = np.tanh(1.23*thump + 1.16*body + 1.72*snap)
    tail = np.zeros_like(dry)
    for delay in [.053, .104, .133, .215, .337]:
        k = round(rate*delay)
        tail[k:] += body[:-k] * .25*np.exp(-delay*6)
    tail += noise(t, 110, 1120)*np.exp(-t*(7.7-1.5*n))*.095
    save(["kite", "jackal"][n], dry + tail)
t = np.arange(round(rate*.23))/rate
save("touch", .42*noise(t, 190, 2360)*np.exp(-t*52)+strike(t, 338)+.32*strike(t, 911))
save("land", .9*noise(t, 95, 751)*np.exp(-t*31)+strike(t, 108)+.17*strike(t, 1230))
for i, f in enumerate([346, 548]):
    drag = noise(t, 1100, 6800)*np.sin(np.pi*np.clip(t/.097, 0, 1))**2
    tap = strike(t, f)+.48*strike(t, f*3.6)+.92*noise(t, 470, 5110)*np.exp(-t*78)
    save(["shift", "lock"][i], .21*drag+np.roll(tap, int(rate*.044))+.3*tap)
