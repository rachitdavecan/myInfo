#!/usr/bin/env bash
# Join the six realistic story renders (chunks2/), upscale to 1080p, add take 3 audio and the lyric overlay.
# usage: [PY=python-with-pillow-raqm] bash video/blender/finalize2.sh
#
# Timeline (24 fps): s1_kailash, s2_neelkantha, s3_ganga, s4_kamadahan, s5_ganesha (720 frames each)
# then s6_tandava (960 frames) = 4560 frames = 190 s, the length of take 3.
# Sub-chunks are named <story>_SSSS_EEEE.mp4; this checks every story is covered with no gap or overlap.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
OUT=../final/Om_Namah_Shivaya_Shiva_Stories_3D_1080p.mp4
AUDIO=../../songs/Om_Namah_Shivaya_Sanskrit_English_Rap_take3.mp3
mkdir -p ../final build
: > build/list2.txt

for spec in s1_kailash:720 s2_neelkantha:720 s3_ganga:720 s4_kamadahan:720 s5_ganesha:720 s6_tandava:960; do
  story=${spec%%:*}; total=${spec##*:}; next=1
  for f in $(ls chunks2/${story}_*.mp4 2>/dev/null | sort); do
    b=$(basename "$f" .mp4); s=$((10#$(echo "$b" | awk -F_ '{print $(NF-1)}'))); e=$((10#$(echo "$b" | awk -F_ '{print $NF}')))
    [ "$s" -eq "$next" ] || { echo "GAP/OVERLAP in $story: expected frame $next, got $b"; exit 1; }
    n=$(ffprobe -v error -count_packets -select_streams v -show_entries stream=nb_read_packets -of csv=p=0 "$f")
    [ "$n" -eq $((e - s + 1)) ] || { echo "BAD FRAME COUNT $b: $n"; exit 1; }
    echo "file '$(pwd)/$f'" >> build/list2.txt
    next=$((e + 1))
  done
  [ "$next" -eq $((total + 1)) ] || { echo "INCOMPLETE $story: covered up to $((next - 1)) of $total"; exit 1; }
  echo "ok $story"
done

"$PY" make_overlay.py take3_timing.json ../fonts build/overlay

ffmpeg -y -loglevel error -f concat -safe 0 -i build/list2.txt -f concat -safe 0 -i build/overlay/overlay.txt -i "$AUDIO" \
  -filter_complex "[0:v]setpts=N/24/TB,scale=1920:1080:flags=lanczos,unsharp=5:5:0.5[bg];[1:v]format=rgba,fps=24[o];[bg][o]overlay=0:0:eof_action=pass,format=yuv420p[v]" \
  -map "[v]" -map 2:a -c:v libx264 -preset slow -crf 19 -maxrate 3600k -bufsize 7200k -r 24 \
  -c:a aac -b:a 256k -shortest -movflags +faststart "$OUT"
frames=$(ffprobe -v error -count_packets -select_streams v -show_entries stream=nb_read_packets -of csv=p=0 "$OUT")
echo "DONE $OUT ($frames frames, expect 4560) $(du -h "$OUT" | cut -f1)"
