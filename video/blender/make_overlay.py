"""Render lyric overlay PNGs (Pillow + raqm for correct Devanagari shaping) and an ffmpeg concat list.

usage: python make_overlay.py take3_timing.json FONTS_DIR OUT_DIR
Writes OUT_DIR/blank.png, OUT_DIR/line_NN.png and OUT_DIR/overlay.txt (concat demuxer with durations),
which finalize.sh lays over the upscaled 1920x1080 video.
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

T = json.load(open(sys.argv[1], encoding="utf-8"))
FONTS, OUT = sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
W, H = 1920, 1080
LAYOUT = ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC


def font(name, size, weight=None):
    f = ImageFont.truetype(os.path.join(FONTS, name), size, layout_engine=LAYOUT)
    if weight:
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
    return f


F_DEV = font("NotoSansDevanagari.ttf", 74, 700)
F_EN = font("Montserrat.ttf", 58, 800)
F_MEAN = font("Montserrat.ttf", 36, 500)


def draw_centered(img, text, f, y, fill, lang=None):
    d = ImageDraw.Draw(img)
    kw = {"language": lang} if (lang and LAYOUT == ImageFont.Layout.RAQM) else {}
    w = d.textlength(text, font=f, **kw)
    x = (W - w) / 2
    # soft dark glow behind the text for legibility on any background
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((x, y), text, font=f, fill=(0, 0, 0, 230), stroke_width=6,
                            stroke_fill=(0, 0, 0, 230), **kw)
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)))
    d.text((x, y), text, font=f, fill=fill, stroke_width=2, stroke_fill=(10, 15, 40, 255), **kw)


Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(os.path.join(OUT, "blank.png"))
entries, t = [], 0.0
for i, ln in enumerate(T["lines"]):
    a, b = ln["start"], ln["end"] - 0.05
    if a > t:
        entries.append(("blank.png", a - t))
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if ln["script"] == "dev":
        draw_centered(img, ln["text"], F_DEV, H - 230, (255, 255, 255, 255), "sa")
        if ln.get("meaning"):
            draw_centered(img, ln["meaning"], F_MEAN, H - 115, (255, 230, 180, 255))
    else:
        draw_centered(img, ln["text"], F_EN, H - 175, (255, 255, 255, 255))
    name = f"line_{i:02d}.png"
    img.save(os.path.join(OUT, name))
    entries.append((name, b - a))
    t = b
entries.append(("blank.png", max(1.0, T["duration"] - t)))
with open(os.path.join(OUT, "overlay.txt"), "w") as fh:
    for name, dur in entries:
        fh.write(f"file '{os.path.abspath(os.path.join(OUT, name))}'\nduration {dur:.3f}\n")
    fh.write(f"file '{os.path.abspath(os.path.join(OUT, entries[-1][0]))}'\n")
print("overlay ready:", len(T["lines"]), "lines, layout", LAYOUT)
