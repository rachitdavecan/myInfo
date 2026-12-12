"""Lyric timing for the best-of-takes mix (songs/mix/build_best_mix.py).
Each line was timed in its source take by transcription, then shifted by that piece's offset in the mix."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lyrics_timeline import SECTIONS

L = {name: ls for name, _, ls in SECTIONS}
OFF = {"p1": 0.0, "p2": 4.296, "p3": 6.293, "p4": 0.303, "p5": 11.193, "p6": 0.973, "p7": 8.573}
PLAN = [  # (piece, section, line, start in source take, end in source take)
    ("p1", "intro", 0, 2.0, 19.5),
    ("p1", "verse1", 0, 20.0, 23.5), ("p1", "verse1", 1, 23.5, 27.0), ("p1", "verse1", 2, 27.0, 31.2),
    ("p1", "verse1", 3, 31.2, 35.4), ("p1", "verse1", 4, 35.4, 40.7), ("p1", "verse1", 5, 40.7, 45.9),
    ("p2", "verse1", 6, 42.0, 44.86), ("p2", "verse1", 7, 44.86, 49.6),
    ("p3", "rap1", 0, 48.16, 50.2), ("p3", "rap1", 1, 50.2, 53.0), ("p3", "rap1", 2, 53.0, 55.0), ("p3", "rap1", 3, 55.0, 57.4),
    ("p3", "rap1", 4, 57.4, 59.8), ("p3", "rap1", 5, 59.8, 62.0), ("p3", "rap1", 6, 62.0, 64.28), ("p3", "rap1", 7, 64.28, 66.76),
    ("p4", "verse2", 0, 72.75, 75.0), ("p4", "verse2", 1, 75.0, 77.0), ("p4", "verse2", 2, 77.0, 80.0), ("p4", "verse2", 3, 80.0, 82.0),
    ("p4", "verse2", 4, 82.0, 84.5), ("p4", "verse2", 5, 84.5, 87.0), ("p4", "verse2", 6, 87.0, 89.7), ("p4", "verse2", 7, 89.7, 92.12),
    ("p5", "rap2", 0, 81.5, 83.8), ("p5", "rap2", 1, 83.8, 86.2), ("p5", "rap2", 2, 86.2, 88.4), ("p5", "rap2", 3, 88.4, 91.0),
    ("p5", "rap2", 4, 91.0, 93.1), ("p5", "rap2", 5, 93.1, 95.32),
    ("p6", "rap2", 6, 105.54, 107.68), ("p6", "rap2", 7, 107.68, 110.5),
    ("p6", "bridge", 0, 112.0, 117.0), ("p6", "bridge", 1, 117.0, 120.5),
    ("p6", "chorus", 0, 126.0, 129.0), ("p6", "chorus", 1, 129.0, 131.0), ("p6", "chorus", 2, 131.0, 134.0),
    ("p6", "chorus", 3, 134.0, 137.0), ("p6", "chorus", 4, 137.0, 146.7), ("p6", "chorus", 5, 146.7, 152.0),
    ("p7", "chorus", 0, 145.0, 149.1), ("p7", "chorus", 1, 149.1, 153.6), ("p7", "chorus", 2, 153.6, 159.0),
    ("p7", "chorus", 4, 159.0, 166.1), ("p7", "chorus", 5, 166.1, 172.6),
    ("p7", "outro", 0, 173.1, 178.1), ("p7", "outro", 1, 178.1, 184.5), ("p7", "intro", 0, 186.0, 189.6),
]
dur = 198.6
if "--short" in sys.argv:  # Instagram edit: take 3 joins at its outro (see build_best_mix.py --short)
    OFF["p7"] = 153.173 - 172.471
    PLAN = [x for x in PLAN if not (x[0] == "p7" and x[1] == "chorus")]
    dur = 170.7
lines = [{"text": L[s][i][0], "script": L[s][i][1], "meaning": L[s][i][2],
          "start": round(a + OFF[p], 3), "end": round(b + OFF[p], 3), "section": s} for p, s, i, a, b in PLAN]
for x, y in zip(lines, lines[1:]):
    assert x["end"] <= y["start"] + 1e-6, (x, y)
here = os.path.dirname(os.path.abspath(__file__))
T = json.load(open(os.path.join(here, "take3_timing.json")))
T.update(duration=dur, frames=int(round(dur * 24)), lines=lines,
         sections=[{"name": "mix", "pal": "verse", "start": 0.0, "end": dur}])
json.dump(T, open(os.path.join(here, "mix_short_timing.json" if "--short" in sys.argv else "mix_timing.json"), "w"), ensure_ascii=False)
print(len(lines), "lines, last ends", lines[-1]["end"])
