"""Build take2_timing.json: lyric lines placed by hand from a faster-whisper transcription of take 2.
Take 2 skips three rap1 lines and repeats the outro, so lines are listed explicitly instead of via TIMINGS."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lyrics_timeline import SECTIONS

L = {name: ls for name, _, ls in SECTIONS}
PLAN = [  # (section, line index, start, end)
    ("intro", 0, 2.0, 19.5),
    ("verse1", 0, 20.0, 23.5), ("verse1", 1, 23.5, 27.0), ("verse1", 2, 27.0, 31.2), ("verse1", 3, 31.2, 35.4),
    ("verse1", 4, 35.4, 40.7), ("verse1", 5, 40.7, 45.2), ("verse1", 6, 45.2, 50.1), ("verse1", 7, 50.1, 59.0),
    ("rap1", 0, 59.5, 62.0), ("rap1", 4, 62.0, 65.0), ("rap1", 5, 65.0, 68.0), ("rap1", 6, 68.0, 70.5), ("rap1", 7, 70.5, 73.0),
    ("verse2", 0, 73.0, 75.0), ("verse2", 1, 75.0, 77.0), ("verse2", 2, 77.0, 80.0), ("verse2", 3, 80.0, 82.0),
    ("verse2", 4, 82.0, 84.5), ("verse2", 5, 84.5, 87.0), ("verse2", 6, 87.0, 90.0), ("verse2", 7, 90.0, 92.0),
    ("rap2", 0, 92.0, 94.0), ("rap2", 1, 94.0, 96.0), ("rap2", 2, 96.0, 98.5), ("rap2", 3, 98.5, 101.0),
    ("rap2", 4, 101.0, 103.0), ("rap2", 5, 103.0, 106.0), ("rap2", 6, 106.0, 108.0), ("rap2", 7, 108.0, 111.0),
    ("bridge", 0, 112.0, 117.0), ("bridge", 1, 117.0, 120.5),
    ("chorus", 0, 126.0, 129.0), ("chorus", 1, 129.0, 131.0), ("chorus", 2, 131.0, 134.0), ("chorus", 3, 134.0, 137.0),
    ("chorus", 4, 137.0, 146.7), ("chorus", 5, 146.7, 151.9),
    ("outro", 0, 155.3, 162.1), ("outro", 0, 163.5, 167.8), ("outro", 1, 167.8, 172.2),
    ("outro", 0, 172.2, 176.8), ("outro", 1, 176.8, 180.8), ("outro", 0, 181.8, 183.8),
]
SEC = [("intro", "intro", 0.0), ("verse1", "verse", 20.0), ("rap1", "rap", 59.5), ("verse2", "verse", 73.0),
       ("rap2", "rap", 92.0), ("bridge", "bridge", 111.5), ("chorus", "chorus", 125.5), ("outro", "outro", 154.5)]
dur = 190.0
sections = [{"name": n, "pal": p, "start": s, "end": SEC[i + 1][2] if i + 1 < len(SEC) else dur} for i, (n, p, s) in enumerate(SEC)]
lines = [{"text": L[s][i][0], "script": L[s][i][1], "meaning": L[s][i][2], "start": a, "end": b, "section": s} for s, i, a, b in PLAN]
here = os.path.dirname(os.path.abspath(__file__))
T = json.load(open(os.path.join(here, "take3_timing.json")))
T.update(sections=sections, lines=lines)  # beats/loud/bass kept only for format compatibility; the overlay ignores them
json.dump(T, open(os.path.join(here, "take2_timing.json"), "w"), ensure_ascii=False)
print(len(lines), "lines")
