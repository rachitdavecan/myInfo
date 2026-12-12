"""Splice the best parts of the four takes into one song.

Each splice is (take, src_in, src_out). Consecutive pieces are joined with a short equal-power
crossfade placed in a gap between sung words; the in/out points of each pair were chosen from
beat-tracked positions (all takes are 103.4 BPM in E) so the groove continues across the cut.
Usage: python build_best_mix.py OUT.wav [--short]
--short: Instagram edit under 3 minutes (chorus once, straight into the outro).
"""
import subprocess, sys
import numpy as np

SR = 44100
SONG = "/home/user/myInfo/songs/Om_Namah_Shivaya_Sanskrit_English_Rap_take{}.mp3"
# (take, start, end, crossfade into next piece in seconds)
PIECES = [
    (2,   0.000,  46.020, 0.08),  # intro + verse 1 to "Nandishwara ... Maheshwaraya" (cut in the stop both takes share)
    (4,  41.724,  50.117, 0.08),  # "Mandara pushpa ... Tasmai Makaraya Namah Shivaya"
    (1,  48.120,  66.760, 0.06),  # English rap 1, all eight lines
    (2,  72.750,  92.120, 0.10),  # verse 2 (Shi + Va stanzas)
    (1,  81.230,  95.320, 0.08),  # English rap 2
    (2, 105.540, 152.200, 0.30),  # "Five sacred letters ... Every breath", music break, Om Namah Shivaya / Har Har Mahadev, chorus
    (3, 144.600, 190.030, 0.00),  # chorus again + outro to the end
]

if "--short" in sys.argv:
    # cut in the stop before take 3's outro; 152.137 and 172.408 are matching beats
    PIECES = PIECES[:5] + [(2, 105.540, 152.200, 0.25), (3, 172.471, 190.030, 0.00)]

def load(take):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SONG.format(take), "-ac", "2", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2)

audio = {t: load(t) for t in sorted({p[0] for p in PIECES})}

def rms(x):
    return float(np.sqrt(np.mean(x ** 2)) + 1e-9)

# one gain per take so every take sits at take 2's overall level (clamped to +-3 dB)
ref = rms(audio[2])
out = np.zeros((0, 2), np.float32)
prev_fade = 0.0
for take, a, b, fade in PIECES:
    pre = prev_fade / 2  # start this piece half a crossfade early, end it half a crossfade late
    post = fade / 2
    seg = audio[take][int((a - pre) * SR):int((b + post) * SR)].copy()
    g = np.clip(ref / rms(audio[take]), 10 ** (-3 / 20), 10 ** (3 / 20))
    seg *= g
    n = int(prev_fade * SR)
    if n and len(out):
        t = np.linspace(0, np.pi / 2, n, dtype=np.float32)[:, None]
        out[-n:] = out[-n:] * np.cos(t) + seg[:n] * np.sin(t)
        seg = seg[n:]
    out = np.concatenate([out, seg])
    prev_fade = fade
    print(f"take{take} {a:7.2f}-{b:7.2f}  gain {20*np.log10(g):+.1f} dB  ends at {len(out)/SR:7.2f}s")

peak = np.abs(out).max()
if peak > 0.98:
    out *= 0.98 / peak
out[-int(1.5 * SR):] *= np.linspace(1, 0, int(1.5 * SR), dtype=np.float32)[:, None]
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", sys.argv[1]],
               input=out.astype(np.float32).tobytes(), check=True)
print("total", round(len(out) / SR, 2), "s")
