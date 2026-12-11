#!/usr/bin/env bash
# Assemble the Higgsfield version: each 5 s clip from shots.json is slowed (motion-interpolated) to fill its
# slot on the song timeline, joined in order, then the lyric overlay and take 3 audio are added.
# usage: bash video/higgsfield/assemble.sh CLIPDIR
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
CLIPS=$(cd "$1" && pwd)
B=$HERE/../blender
OUT=$HERE/../final/Om_Namah_Shivaya_Shiva_Stories_AI_1080p.mp4
AUDIO=$HERE/../../songs/Om_Namah_Shivaya_Sanskrit_English_Rap_take3.mp3
W=$CLIPS/slow; mkdir -p "$W" "$HERE/../final"
: > "$W/list.txt"

python3 -c "
import json; S=json.load(open('$HERE/shots.json'))
for s in S['shots']: print(s['id'], s['end']-s['start'])" | while read -r id dur; do
  src=$CLIPS/$id.mp4
  [ -f "$src" ] || { echo "missing $src"; exit 1; }
  dst=$W/$id.mp4
  if [ ! -f "$dst" ]; then
    d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$src")
    f=$(python3 -c "print($dur/$d)")
    # interpolate to 2x+ frames, stretch to the slot length, output exactly dur*24 frames at 1920x1080
    ffmpeg -nostdin -y -loglevel error -i "$src" -an -vf "scale=1920:1080:flags=lanczos,setsar=1,minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,setpts=$f*PTS,fps=24" \
      -frames:v $((dur * 24)) -c:v libx264 -preset medium -crf 15 -pix_fmt yuv420p "$dst"
    echo "slowed $id x$f"
  fi
  echo "file '$dst'" >> "$W/list.txt"
done

cd "$B"
[ -f build/overlay/overlay.txt ] || python3 make_overlay.py take3_timing.json ../fonts build/overlay
ffmpeg -y -loglevel error -f concat -safe 0 -i "$W/list.txt" -f concat -safe 0 -i build/overlay/overlay.txt -i "$AUDIO" \
  -filter_complex "[0:v]setpts=N/24/TB,fade=in:0:24,fade=out:st=188.5:d=1.5[bg];[1:v]format=rgba,fps=24[o];[bg][o]overlay=0:0:eof_action=pass,format=yuv420p[v]" \
  -map "[v]" -map 2:a -c:v libx264 -preset slow -crf 20 -maxrate 4000k -bufsize 8000k -r 24 \
  -c:a aac -b:a 256k -shortest -movflags +faststart "$OUT"
frames=$(ffprobe -v error -count_packets -select_streams v -show_entries stream=nb_read_packets -of csv=p=0 "$OUT")
echo "DONE $OUT ($frames frames, expect 4560) $(du -h "$OUT" | cut -f1)"
