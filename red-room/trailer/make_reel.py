#!/usr/bin/env python3
"""
Builds the Instagram reel for Red Room.

  1. record gameplay (bots only, cinematic camera, 1080x1920):
       cd game && xvfb-run -a -s "-screen 0 1080x1920x24" godot --rendering-driver opengl3 \
           --resolution 1080x1920 --fixed-fps 30 --write-movie gameplay.avi -- --trailer
  2. python3 make_music.py music.wav
  3. python3 make_reel.py gameplay.avi music.wav red_room_reel.mp4

Text sits in Instagram's safe area (clear of the top bar, the bottom
caption and the right-side buttons). Timings are locked to the music's
bars (128 BPM -> 1.875 s per bar).
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
ANTON = os.path.join(FONTS, "Anton-Regular.ttf")
POPPINS = os.path.join(FONTS, "Poppins-SemiBold.ttf")

GAMEPLAY, MUSIC, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
PREROLL = 6.0          # must match trailer_director.gd
BAR = 60.0 / 128.0 * 4
LENGTH = 16 * BAR + 0.6
DROP1, BREAK, DROP2 = 2 * BAR, 10 * BAR, 12 * BAR


def esc(s):
    return s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def fade_alpha(a, b, fin=0.18, fout=0.18):
    return (f"if(lt(t,{a}),0,if(lt(t,{a + fin}),(t-{a})/{fin},"
            f"if(lt(t,{b - fout}),1,if(lt(t,{b}),({b}-t)/{fout},0))))")


def text(txt, a, b, y, size, font=ANTON, color="white", border=7, bcolor="0x5a0606", box=None, pop=True):
    """drawtext with fade in/out; `pop` makes it grow slightly as it appears."""
    fs = f"{size}*(1+0.18*min(1,max(0,1-(t-{a})/0.15)))" if pop else str(size)
    f = (f"drawtext=fontfile='{font}':text='{esc(txt)}':fontsize='{fs}':fontcolor={color}"
         f":x=(w-text_w)/2:y={y}-text_h/2:borderw={border}:bordercolor={bcolor}"
         f":shadowx=0:shadowy=6:shadowcolor=black@0.45:alpha='{fade_alpha(a, b)}'")
    if box:
        f += f":box=1:boxcolor={box}:boxborderw=26"
    return f


def flash(at, color="white", length=0.12, strength=0.75):
    return (f"drawbox=x=0:y=0:w=iw:h=ih:color={color}@{strength}:t=fill:"
            f"enable='between(t,{at},{at + length})'")


filters = [
    "setpts=PTS-STARTPTS", "scale=1080:1920:flags=lanczos", "fps=30",
    "eq=contrast=1.08:saturation=1.18:brightness=0.01", "vignette=PI/5",
]
# beat flashes on the drops, small red flashes on some bar lines
filters += [flash(DROP1, strength=0.85, length=0.15), flash(DROP2, strength=0.85, length=0.15)]
for bar in (4, 6, 8, 13, 14, 15):
    filters.append(flash(bar * BAR, color="0xff2a1a", length=0.08, strength=0.28))

# intro title
filters += [
    text("RED ROOM", 0.35, DROP1 - 0.05, 470, 200, pop=False),
    text("A JETPACK ARENA SHOOTER", 0.9, DROP1 - 0.05, 610, 48, font=POPPINS, border=4),
]
# feature beats (2 bars each)
features = [
    ("FLY WITH JETPACKS", DROP1),
    ("RIFLES  /  SHOTGUNS  /  GRENADES", DROP1 + 2 * BAR),
    ("SMART AI BOTS", DROP1 + 4 * BAR),
    ("PLAY WITH FRIENDS", DROP1 + 6 * BAR),
    ("ANDROID  +  PC", BREAK),
]
for i, (txt, start) in enumerate(features):
    size = 92 if len(txt) < 20 else 64
    filters.append(text(txt, start + 0.05, start + 2 * BAR - 0.05, 1320, size))
    filters.append(text(f"0{i + 1}", start + 0.05, start + 2 * BAR - 0.05, 1205, 40, font=POPPINS,
                        color="0xff4a3a", border=3, pop=False))

# end card
filters += [
    f"boxblur=10:2:enable='gte(t,{DROP2})'",
    f"eq=brightness=-0.18:contrast=0.9:saturation=1.1:enable='gte(t,{DROP2})'",
    text("RED ROOM", DROP2 + 0.02, LENGTH + 1, 640, 230),
    text("FREE DOWNLOAD", DROP2 + BAR, LENGTH + 1, 880, 96, color="white", box="0xc8241c", border=0),
    text("LINK IN BIO", DROP2 + 2 * BAR, LENGTH + 1, 1060, 72, font=POPPINS, border=4),
    text("Android  -  Windows PC", DROP2 + 2.5 * BAR, LENGTH + 1, 1170, 44, font=POPPINS, border=3,
         color="0xffd9cc", pop=False),
    f"fade=t=out:st={LENGTH - 0.5}:d=0.5",
]
vf = ",".join(filters)

has_audio = bool(subprocess.run(
    ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", GAMEPLAY],
    capture_output=True, text=True).stdout.strip())
if has_audio:
    af = (f"[0:a]asetpts=PTS-STARTPTS,"
          f"highpass=f=120,volume=0.45[g];"
          f"[1:a]atrim=duration={LENGTH},volume=1.0[m];"
          f"[m][g]amix=inputs=2:duration=first:normalize=0,"
          f"loudnorm=I=-14:TP=-1.0:LRA=9,afade=t=out:st={LENGTH - 0.8}:d=0.8[a]")
else:
    af = (f"[1:a]atrim=duration={LENGTH},loudnorm=I=-14:TP=-1.0:LRA=9,"
          f"afade=t=out:st={LENGTH - 0.8}:d=0.8[a]")

cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
       "-ss", str(PREROLL), "-t", str(LENGTH), "-i", GAMEPLAY, "-i", MUSIC,
       "-filter_complex", f"[0:v]{vf}[v];{af}", "-map", "[v]", "-map", "[a]",
       "-c:v", "libx264", "-preset", "medium", "-threads", "3", "-crf", "18", "-profile:v", "high", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", OUT]
subprocess.run(cmd, check=True)
print("wrote", OUT)
