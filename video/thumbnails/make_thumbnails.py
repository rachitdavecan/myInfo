"""YouTube thumbnails (1280x720) from clean Higgsfield frames. Usage: python make_thumbnails.py FRAMES_DIR"""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

SRC = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(HERE, "..", "fonts")
GOLD, WHITE, SAFFRON, ICE = (255, 205, 70), (255, 255, 255), (255, 140, 30), (120, 210, 255)

def font(name, size):
    f = ImageFont.truetype(os.path.join(F, name), size)
    try:
        f.set_variation_by_name("Black" if "Montserrat" in name else "Bold")
    except Exception:
        pass
    return f

def fit(text, name, max_w, size):
    while size > 20:
        f = font(name, size)
        if f.getbbox(text)[2] <= max_w:
            return f
        size -= 4
    return font(name, size)

def text(img, xy, s, name, size, fill, max_w, anchor="la", stroke=6):
    f = fit(s, name, max_w, size)
    # soft drop shadow, then outlined text
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((xy[0] + 5, xy[1] + 7), s, font=f, fill=(0, 0, 0, 220), anchor=anchor,
                            stroke_width=stroke + 4, stroke_fill=(0, 0, 0, 220))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    ImageDraw.Draw(img).text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(15, 10, 5))
    return f.getbbox(s, anchor=anchor)[3] - f.getbbox(s, anchor=anchor)[1]

def shade(img, side):
    """Darken one side (left/right/bottom/top) so text reads on any phone."""
    w, h = img.size
    g = Image.new("L", (w, h), 0)
    px = g.load()
    for y in range(h):
        for x in range(0, w, 4):
            t = {"left": 1 - x / (w * 0.62), "right": (x - w * 0.38) / (w * 0.62),
                 "bottom": (y - h * 0.45) / (h * 0.55), "top": 1 - y / (h * 0.42)}[side]
            v = int(max(0, min(1, t)) ** 1.4 * 200)
            for k in range(4):
                if x + k < w:
                    px[x + k, y] = v
    img.alpha_composite(Image.merge("RGBA", (*[Image.new("L", (w, h), 0)] * 3, g)))

def base(frame):
    im = Image.open(os.path.join(SRC, frame)).convert("RGB").resize((1280, 720), Image.LANCZOS)
    im = ImageEnhance.Contrast(im).enhance(1.12)
    im = ImageEnhance.Color(im).enhance(1.18)
    im = ImageEnhance.Sharpness(im).enhance(1.4)
    return im.convert("RGBA")

def save(im, name):
    im.convert("RGB").save(os.path.join(HERE, name), quality=93)
    print("wrote", name)

M, C, D = "Montserrat.ttf", "Cinzel.ttf", "NotoSansDevanagari.ttf"

# 1. fire-ring close-up
im = base("16_8.png"); shade(im, "bottom")
text(im, (640, 28), "ॐ नमः शिवाय", D, 64, GOLD, 600, "ma", 5)
text(im, (640, 560), "OM NAMAH SHIVAYA", M, 104, WHITE, 1200, "ma")
text(im, (640, 676), "SANSKRIT × ENGLISH RAP", M, 40, GOLD, 900, "ma", 4)
save(im, "thumb_1_om_namah_shivaya.jpg")

# 2. Neelkanth
im = base("06_9.5.png"); shade(im, "left")
text(im, (50, 150), "NEELKANTH", M, 120, ICE, 640)
text(im, (54, 300), "HE DRANK", M, 74, WHITE, 600)
text(im, (54, 390), "THE POISON", M, 74, WHITE, 600)
text(im, (56, 520), "Shiv Panchakshar × Rap", M, 42, GOLD, 600, stroke=4)
save(im, "thumb_2_neelkanth.jpg")

# 3. Tandav
im = base("17_5.png"); shade(im, "top")
text(im, (640, 22), "SHIVA TANDAV", M, 116, SAFFRON, 1200, "ma")
text(im, (640, 150), "हर हर महादेव", D, 60, WHITE, 700, "ma", 5)
save(im, "thumb_3_tandav.jpg")

# 4. Ganesha family
im = base("15_6.png"); shade(im, "bottom")
text(im, (640, 548), "6 STORIES OF MAHADEV", M, 92, GOLD, 1220, "ma")
text(im, (640, 660), "IN ONE SONG", M, 44, WHITE, 900, "ma", 4)
save(im, "thumb_4_six_stories.jpg")

# 5. Kailash sunset with Parvati and Nandi
im = base("19_3.png"); shade(im, "left")
text(im, (36, 200), "HAR HAR", M, 130, GOLD, 450)
text(im, (36, 320), "MAHADEV", M, 130, WHITE, 450)
text(im, (40, 450), "ॐ नमः शिवाय", D, 56, GOLD, 420, stroke=5)
save(im, "thumb_5_har_har_mahadev.jpg")

# 6. Meditation on Kailash
im = base("01_6.png"); shade(im, "bottom")
text(im, (640, 500), "SHIV PANCHAKSHAR", C, 96, GOLD, 1220, "ma")
text(im, (640, 610), "NA · MA · SHI · VA · YA", M, 62, WHITE, 1000, "ma", 5)
save(im, "thumb_6_panchakshar.jpg")
