#!/usr/bin/env bash
# Join the rendered chunks, upscale to 1080p, add take 3 audio and overlay the lyrics.
# usage: [PY=python-with-pillow-raqm] bash video/blender/finalize.sh
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
OUT=../final/Om_Namah_Shivaya_Blender_3D_1080p.mp4
AUDIO=../../songs/Om_Namah_Shivaya_Sanskrit_English_Rap_take3.mp3
mkdir -p ../final build

for n in $(seq -w 0 19); do
  [ -f "chunks/chunk_$n.mp4" ] || { echo "missing chunk_$n.mp4"; exit 1; }
done
ls chunks/chunk_*.mp4 | sort | sed "s#^#file '$(pwd)/#; s#\$#'#" > build/list.txt

"$PY" make_overlay.py take3_timing.json ../fonts build/overlay

ffmpeg -y -f concat -safe 0 -i build/list.txt -f concat -safe 0 -i build/overlay/overlay.txt -i "$AUDIO" \
  -filter_complex "[0:v]scale=1920:1080:flags=lanczos,unsharp=5:5:0.6[bg];[1:v]format=rgba,fps=24[o];[bg][o]overlay=0:0:eof_action=pass,format=yuv420p[v]" \
  -map "[v]" -map 2:a -c:v libx264 -preset slow -crf 18 \
  -c:a aac -b:a 256k -shortest -movflags +faststart "$OUT"
echo "DONE $OUT"
