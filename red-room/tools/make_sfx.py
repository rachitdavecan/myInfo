"""Generates the game's sound effects as 16-bit mono .wav files.
Run: python3 tools/make_sfx.py   (writes to game/assets/sfx/)"""
import math, os, random, struct, wave

RATE = 22050
OUT = os.path.join(os.path.dirname(__file__), "..", "game", "assets", "sfx")
os.makedirs(OUT, exist_ok=True)
random.seed(3)


def write(name, samples):
    peak = max(1e-6, max(abs(s) for s in samples))
    gain = 0.9 / peak
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, s * gain)) * 32767)) for s in samples))


def lowpass(x, a):
    y, out = 0.0, []
    for s in x:
        y += a * (s - y); out.append(y)
    return out


def noise(n):
    return [random.uniform(-1, 1) for _ in range(n)]


def env(n, attack, decay_pow):
    return [min(1.0, i / max(1, attack)) * (1 - i / n) ** decay_pow for i in range(n)]


def shot(length, cutoff, thump_hz, decay):
    n = int(RATE * length)
    nz = lowpass(noise(n), cutoff)
    e = env(n, 20, decay)
    return [(nz[i] + 0.8 * math.sin(2 * math.pi * thump_hz * i / RATE * (1 - i / n * 0.6))) * e[i] for i in range(n)]


write("pistol", shot(0.22, 0.35, 140, 4))
write("rifle", shot(0.16, 0.45, 110, 5))
write("shotgun", shot(0.45, 0.25, 70, 3))
write("smg", shot(0.12, 0.5, 130, 6))
write("sniper", shot(0.9, 0.3, 60, 2.2))

n = int(RATE * 1.3)
nz = lowpass(noise(n), 0.08)
e = env(n, 30, 2.5)
write("explosion", [(nz[i] * 1.5 + 0.9 * math.sin(2 * math.pi * 45 * i / RATE)) * e[i] for i in range(n)])

n = int(RATE * 1.0)
nz = lowpass(noise(n), 0.12)
write("jet", [nz[i] * (0.8 + 0.2 * math.sin(2 * math.pi * 9 * i / RATE)) for i in range(n)])

def tone(freqs, seg):
    out = []
    for f in freqs:
        m = int(RATE * seg)
        for i in range(m):
            out.append(math.sin(2 * math.pi * f * i / RATE) * (1 - i / m) ** 1.5 * 0.8
                       + 0.2 * math.copysign(1, math.sin(2 * math.pi * f * i / RATE)) * (1 - i / m))
    return out

write("pickup", tone([660, 990], 0.08))
write("win", tone([523, 659, 784, 1046], 0.16))
write("empty", [s * e for s, e in zip(lowpass(noise(int(RATE * 0.05)), 0.6), env(int(RATE * 0.05), 5, 6))])
r = [0.0] * int(RATE * 0.5)
for start in (0.0, 0.3):
    k = int(start * RATE)
    click = lowpass(noise(int(RATE * 0.06)), 0.5)
    ce = env(len(click), 5, 5)
    for i, c in enumerate(click):
        r[k + i] += c * ce[i]
write("reload", r)
n = int(RATE * 0.5)
write("death", [math.sin(2 * math.pi * (300 - 220 * i / n) * i / RATE) * (1 - i / n) for i in range(n)])
print("sfx written to", os.path.normpath(OUT))
