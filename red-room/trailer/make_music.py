#!/usr/bin/env python3
"""
Original 30-second trailer track for the Red Room reel (no samples, no
copyrighted material - every sound is synthesized here).

128 BPM, A minor (Am - F - C - G), 16 bars = 30 s, laid out to match the
camera cuts in game/scripts/trailer_director.gd:
  bars 0-1   intro: dark pad, heartbeat kick, riser + snare roll
  bar  2     DROP  (3.75 s): full beat, bass, arp
  bars 10-11 breakdown + riser
  bar  12    DROP 2 (22.5 s): end card section, extra lead
  bar  16    final hit + tail

usage: python3 make_music.py out.wav
"""
import sys
import wave

import numpy as np
from scipy.signal import butter, lfilter

SR = 44100
BPM = 128.0
BEAT = 60.0 / BPM
BAR = 4 * BEAT
BARS = 16
DUR = BARS * BAR + 2.0
N = int(DUR * SR)
rng = np.random.default_rng(5)

L = np.zeros(N)
R = np.zeros(N)
kick_env = np.zeros(N)  # for sidechain pumping


def t_of(n):
    return np.arange(n) / SR


def place(sig, start, gain=1.0, pan=0.0):
    i = int(start * SR)
    if i >= N:
        return
    sig = sig[: N - i]
    L[i:i + len(sig)] += sig * gain * (1 - max(pan, 0))
    R[i:i + len(sig)] += sig * gain * (1 + min(pan, 0))


def lp(x, cutoff, order=2):
    b, a = butter(order, min(cutoff, SR / 2 - 100) / (SR / 2))
    return lfilter(b, a, x)


def hp(x, cutoff, order=2):
    b, a = butter(order, cutoff / (SR / 2), btype="high")
    return lfilter(b, a, x)


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


# ---------------------------------------------------------------- drums

def kick(big=False):
    n = int(0.45 * SR)
    t = t_of(n)
    f = 45 + 110 * np.exp(-t * 28)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.exp(-t * (6 if big else 9))
    s += 0.3 * np.exp(-t * 300) * rng.uniform(-1, 1, n)
    return np.tanh(s * 1.6)


def clap():
    n = int(0.25 * SR)
    t = t_of(n)
    nz = hp(rng.uniform(-1, 1, n), 900)
    env = np.exp(-t * 22)
    for d in (0.0, 0.011, 0.022):
        env += 0.6 * np.exp(-np.maximum(t - d, 0) * 120) * (t >= d)
    return lp(nz, 6000) * env * 0.6


def hat(open_=False):
    n = int((0.22 if open_ else 0.05) * SR)
    t = t_of(n)
    return hp(rng.uniform(-1, 1, n), 7000) * np.exp(-t * (14 if open_ else 80))


def snare():
    n = int(0.18 * SR)
    t = t_of(n)
    return (hp(rng.uniform(-1, 1, n), 1500) * 0.8 + np.sin(2 * np.pi * 190 * t) * 0.5) * np.exp(-t * 25)


def boom(length=2.5):
    n = int(length * SR)
    t = t_of(n)
    f = 30 + 90 * np.exp(-t * 6)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.6)
    s += lp(rng.uniform(-1, 1, n), 900) * np.exp(-t * 3) * 0.6
    return np.tanh(s * 1.4)


def riser(length):
    n = int(length * SR)
    t = t_of(n)
    k = t / length
    nz = rng.uniform(-1, 1, n)
    out = np.zeros(n)
    # sweep a bandpass-ish filter upward in chunks
    chunk = 2048
    for i in range(0, n, chunk):
        c = 400 + 9000 * (k[i] ** 2)
        seg = nz[i:i + chunk]
        out[i:i + chunk] = hp(lp(seg, c * 1.6), c * 0.5)
    tone = np.sin(2 * np.pi * np.cumsum(220 + 660 * k ** 2) / SR) * 0.25
    return (out * 0.8 + tone) * (k ** 1.6)


# ---------------------------------------------------------------- synths

def saw(freq, length, detune=0.0):
    t = t_of(int(length * SR))
    out = np.zeros_like(t)
    for d in (-detune, 0.0, detune):
        out += 2 * ((t * freq * (1 + d)) % 1.0) - 1
    return out / 3


def pluck(freq, length, cutoff=3500):
    s = saw(freq, length, 0.006)
    t = t_of(len(s))
    return lp(s, cutoff) * np.exp(-t * 7)


def pad(freqs, length, cutoff=1200):
    s = sum(saw(f, length, 0.01) for f in freqs) / len(freqs)
    t = t_of(len(s))
    env = np.minimum(1, t / 0.4) * np.minimum(1, (length - t) / 0.3).clip(0)
    return lp(s, cutoff) * env


CHORDS = [  # root midi, chord tones
    (45, [57, 60, 64]),   # Am
    (41, [53, 57, 60]),   # F
    (48, [55, 60, 64]),   # C
    (43, [55, 59, 62]),   # G
]
ARP = [0, 2, 1, 2, 0, 2, 1, 3]  # index into chord tones (+octave for 3)

# ---------------------------------------------------------------- arrangement
for bar in range(BARS):
    b0 = bar * BAR
    root, tones = CHORDS[bar % 4]
    full = (2 <= bar <= 9) or (12 <= bar <= 15)
    intro = bar < 2
    breakdown = bar in (10, 11)

    # pad every bar (darker in intro / breakdown)
    place(pad([midi(m) for m in tones], BAR, 700 if (intro or breakdown) else 1500), b0, 0.22)

    for beat in range(4):
        bt = b0 + beat * BEAT
        if full or (intro and beat % 2 == 0) or (bar == 1 and beat >= 2):
            k = kick()
            place(k, bt, 0.9 if full else 0.6)
            i = int(bt * SR)
            kick_env[i:i + int(0.25 * SR)] = np.maximum(
                kick_env[i:i + int(0.25 * SR)], np.exp(-t_of(min(int(0.25 * SR), N - i)) * 14))
        if full and beat in (1, 3):
            place(clap(), bt, 0.55)
        if full:
            place(hat(True), bt + BEAT / 2, 0.16, pan=0.3)
            for s16 in range(4):
                place(hat(), bt + s16 * BEAT / 4, 0.09 if s16 % 2 else 0.05, pan=-0.3)

    # bass: offbeat 8ths, rolling 16ths in drop 2
    if full:
        steps = 16 if bar >= 12 else 8
        for s in range(steps):
            if steps == 8 and s % 2 == 0 and s != 0:
                continue
            st = b0 + s * BAR / steps
            ln = BAR / steps * 0.9
            b = lp(saw(midi(root), ln, 0.004), 600 + (400 if bar >= 12 else 0))
            b *= np.minimum(1, t_of(len(b)) / 0.005)
            place(np.tanh(b * 2.0), st, 0.38)
        # arp
        for s in range(8):
            idx = ARP[s]
            m = tones[idx % 3] + (12 if idx == 3 else 0) + 12
            place(pluck(midi(m), BEAT / 2 * 0.95, 2800 if bar < 12 else 4200), b0 + s * BEAT / 2, 0.16,
                  pan=0.25 if s % 2 else -0.25)
    if breakdown:
        for s in range(8):
            idx = ARP[s]
            m = tones[idx % 3] + 12
            place(pluck(midi(m), BEAT / 2 * 0.95, 1200 + 1500 * (bar - 10 + s / 8)), b0 + s * BAR / 8, 0.14)
    # lead melody in drop 2
    if bar >= 12:
        melody = [(0, 76, 1.0), (1.5, 74, 0.5), (2, 72, 1.0), (3, 71, 1.0)]
        if bar % 2:
            melody = [(0, 72, 0.75), (0.75, 74, 0.75), (1.5, 76, 1.5), (3, 79, 1.0)]
        for (off, m, ln) in melody:
            s = lp(saw(midi(m), ln * BEAT, 0.008), 3800)
            env = np.minimum(1, t_of(len(s)) / 0.01) * np.exp(-t_of(len(s)) * 2.5)
            place(s * env, b0 + off * BEAT, 0.13)

# heartbeat-ish intro riser + snare roll into each drop
place(riser(2 * BAR), 0.0, 0.35)
place(riser(2 * BAR), 10 * BAR, 0.35)
for (start, length) in ((1 * BAR, BAR), (11 * BAR, BAR)):
    hits = 16
    for i in range(hits * 2):
        frac = i / (hits * 2)
        when = start + length * (1 - (1 - frac) ** 1.6)
        place(snare(), when, 0.15 + 0.35 * frac)
for t_hit in (2 * BAR, 12 * BAR, 16 * BAR):
    place(boom(), t_hit, 0.9)
    place(kick(True), t_hit, 1.0)

# ---------------------------------------------------------------- mix
pump = 1 - 0.55 * kick_env
L = L * pump + 0.0
R = R * pump + 0.0
mix = np.stack([L, R], 1)
mix = hp(mix.T, 25).T
mix = np.tanh(mix * 1.3)
fade = int(1.5 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
mix /= np.max(np.abs(mix)) * 1.05

out = sys.argv[1] if len(sys.argv) > 1 else "music.wav"
with wave.open(out, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes())
print("wrote", out, f"{DUR:.1f}s")
