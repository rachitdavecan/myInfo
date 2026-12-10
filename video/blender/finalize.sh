#!/usr/bin/env bash
# Join the rendered chunks, splice in the Tripurantaka fight over the drop, upscale to 1080p,
# add take 3 audio and overlay the lyrics.
# usage: [PY=python-with-pillow-raqm] bash video/blender/finalize.sh
#
# Timeline (24 fps): chunk_00..chunk_12 cover frames 1-2964, but the fight replaces 2881-3475
# (drop, 120.0-144.8 s): chunk_12 is cut after frame 2880, fight_0..fight_3 follow,
# chunk_15 resumes at frame 3476, then chunk_16..chunk_19. chunk_13/14 are not needed.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
OUT=../final/Om_Namah_Shivaya_Blender_3D_1080p.mp4
AUDIO=../../songs/Om_Namah_Shivaya_Sanskrit_English_Rap_take3.mp3
mkdir -p ../final build
ENC="-c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p -r 24"

need="00 01 02 03 04 05 06 07 08 09 10 11 12 15 16 17 18 19"
for n in $need; do [ -f "chunks/chunk_$n.mp4" ] || { echo "missing chunk_$n.mp4"; exit 1; }; done
for n in 0 1 2 3; do [ -f "chunks/fight_$n.mp4" ] || { echo "missing fight_$n.mp4"; exit 1; }; done
[ -f chunks/fix_5b.mp4 ] || { echo "missing fix_5b.mp4"; exit 1; }

# chunk_12 = frames 2737-2964 -> keep the first 144 (2737-2880)
ffmpeg -y -loglevel error -i chunks/chunk_12.mp4 -vf "select='lt(n,144)',setpts=N/24/TB" $ENC build/c12_cut.mp4
# chunk_15 = frames 3421-3648 -> drop the first 55 (3421-3475)
ffmpeg -y -loglevel error -i chunks/chunk_15.mp4 -vf "select='gte(n,55)',setpts=N/24/TB" $ENC build/c15_cut.mp4

{
  for n in 00 01 02 03 04 05 06 07 08 09 10 11; do
    echo "file '$(pwd)/chunks/chunk_$n.mp4'"
    # chunk_05 was pushed with only frames 1141-1294; fix_5b holds 1295-1368
    if [ "$n" = 05 ]; then echo "file '$(pwd)/chunks/fix_5b.mp4'"; fi
  done
  echo "file '$(pwd)/build/c12_cut.mp4'"
  for n in 0 1 2 3; do echo "file '$(pwd)/chunks/fight_$n.mp4'"; done
  echo "file '$(pwd)/build/c15_cut.mp4'"
  for n in 16 17 18 19; do echo "file '$(pwd)/chunks/chunk_$n.mp4'"; done
} > build/list.txt

"$PY" make_overlay.py take3_timing.json ../fonts build/overlay

ffmpeg -y -f concat -safe 0 -i build/list.txt -f concat -safe 0 -i build/overlay/overlay.txt -i "$AUDIO" \
  -filter_complex "[0:v]setpts=N/24/TB,scale=1920:1080:flags=lanczos,unsharp=5:5:0.6[bg];[1:v]format=rgba,fps=24[o];[bg][o]overlay=0:0:eof_action=pass,format=yuv420p[v]" \
  -map "[v]" -map 2:a -c:v libx264 -preset slow -crf 19 -maxrate 3600k -bufsize 7200k -r 24 \
  -c:a aac -b:a 256k -shortest -movflags +faststart "$OUT"
frames=$(ffprobe -v error -count_packets -select_streams v -show_entries stream=nb_read_packets -of csv=p=0 "$OUT")
echo "DONE $OUT ($frames frames, expect 4560)"
