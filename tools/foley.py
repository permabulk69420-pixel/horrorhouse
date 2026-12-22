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

# Wardrobe doors: a hinge creak, the catch closing and a locked door rattling on its bolt.
rng = np.random.default_rng(1887)
t = np.arange(round(rate*.62))/rate
# Stick-slip: an uneven pulse train rings the door's wooden resonances.
pulses = np.zeros_like(t)
at = .015
while at < .58:
    rate_now = 95 + 70*at/.58 + 18*np.sin(at*23)
    pulses[int(at*rate)] = rng.uniform(.45, 1.)
    at += rng.uniform(.82, 1.18)/rate_now
tone = np.zeros(round(rate*.06))
ts = np.arange(len(tone))/rate
for f, a in [(640, 1.), (1310, .62), (2270, .38), (3420, .2)]:
    tone += a*np.sin(2*np.pi*f*ts)*np.exp(-ts*70)
creak = np.convolve(pulses, tone)[:len(t)]
creak *= np.sin(np.pi*np.clip(t/.6, 0, 1))**.6
save("creak", creak + .05*noise(t, 300, 3000)*np.exp(-t*9))
t = np.arange(round(rate*.26))/rate
knock = strike(t, 176)+.5*strike(t, 410)+.7*noise(t, 120, 1500)*np.exp(-t*60)
click = np.roll(strike(t, 2380)*.55+.4*noise(t, 2500, 9000)*np.exp(-t*240), int(rate*.012))
save("latch", knock+click)
t = np.arange(round(rate*.3))/rate
rattle = .35*strike(t, 150)+.3*noise(t, 140, 1200)*np.exp(-t*45)
for i, delay in enumerate([0, .041, .087, .119]):
    k = int(rate*delay)
    hit = strike(t, rng.uniform(1700, 2600))*(1-.18*i)+.5*noise(t, 2000, 9000)*np.exp(-t*260)
    rattle[k:] += hit[:len(t)-k]
save("rattle", rattle)

# Reloading: a dry click, a magazine seating, a shell thumbed into the tube, and a bandage.
rng = np.random.default_rng(1912)


def tick(t, at, tones, decay, grit=.4):
    """A small metal contact: a few inharmonic partials and a scratch of noise."""
    x = np.zeros_like(t)
    k = int(rate*at)
    s = t[:len(t)-k]
    hit = sum(a*np.sin(2*np.pi*f*s+i) for i, (f, a) in enumerate(tones))*np.exp(-s*decay)
    x[k:] = hit + grit*noise(s, 1800, 11000)*np.exp(-s*decay*1.6)
    return x


t = np.arange(round(rate*.14))/rate
save("dry", tick(t, .002, [(2840, 1.), (4130, .6), (6020, .3)], 170)+.5*tick(t, .011, [(1460, 1.), (3310, .5)], 120, .2))
t = np.arange(round(rate*.36))/rate
slide = noise(t, 900, 5200)*np.sin(np.pi*np.clip(t/.12, 0, 1))**2*.22
seat = tick(t, .118, [(310, 1.2), (1240, .8), (2650, .5), (4480, .3)], 62, .5)
save("magazine", slide+seat+.45*tick(t, .15, [(1980, 1.), (3760, .5)], 95, .3))
t = np.arange(round(rate*.3))/rate
push = noise(t, 500, 3400)*np.sin(np.pi*np.clip(t/.09, 0, 1))**2*.2
snap = tick(t, .085, [(720, 1.), (1870, .8), (3420, .4)], 78, .45)
save("shell", push+snap+.6*tick(t, .128, [(1130, 1.), (2940, .5)], 110, .3))
t = np.arange(round(rate*1.4))/rate
# Cloth drawn round and round: three soft sweeps with the weave catching.
cloth = np.zeros_like(t)
for at, long in [(0, .42), (.46, .4), (.9, .46)]:
    s = np.clip((t-at)/long, 0, 1)
    cloth += np.sin(np.pi*s)**1.5
catch = np.interp(t, np.arange(0, 1.45, .012), rng.uniform(.45, 1., len(np.arange(0, 1.45, .012))))
save("wrap", noise(t, 700, 6400)*cloth*catch*.5+noise(t, 150, 800)*cloth*.3)

# The zombie: a round or a blade going into it, and its weight hitting the ground.
rng = np.random.default_rng(1913)
for k in range(3):
    t = np.arange(round(rate*.32))/rate
    f = 118-14*k
    slap = noise(t, 700, 5200)*np.exp(-t*95)
    body = np.sin(2*np.pi*(f*t+26*(1-np.exp(-t*34))/34))*np.exp(-t*26)
    # Wet: short bursts of filtered noise that trail off.
    wet = np.zeros_like(t)
    for at in np.sort(rng.uniform(.012, .15, 7)):
        i = int(at*rate)
        s = t[:len(t)-i]
        wet[i:] += rng.uniform(.3, 1.)*np.sin(2*np.pi*(rng.uniform(380, 900)*s+rng.uniform(700, 1900)*s*s))*np.exp(-s*rng.uniform(70, 130))
    save("flesh_%d" % (k+1), slap*.55+body*1.1+wet*.28+noise(t, 180, 1200)*np.exp(-t*30)*.45)
t = np.arange(round(rate*.7))/rate
drop = np.sin(2*np.pi*(52*t+24*(1-np.exp(-t*22))/22))*np.exp(-t*13)
second = np.zeros_like(t)
i = int(.085*rate)
s = t[:len(t)-i]
second[i:] = np.sin(2*np.pi*(64*s+16*(1-np.exp(-s*26))/26))*np.exp(-s*17)*.6
cloth = noise(t, 250, 2600)*np.exp(-t*20)*.4+noise(t, 900, 5200)*np.exp(-np.maximum(t-.1, 0)*11)*np.clip(t/.1, 0, 1)*.07
save("fall", drop*1.2+second+cloth)
