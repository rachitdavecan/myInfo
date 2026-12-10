#!/usr/bin/env bash
# Render one chunk of the Blender "Om Namah Shivaya" video and push it to the shared branch.
# usage: [SCENE=build_fight.py NAME=fight] bash video/blender/render_chunk.sh CHUNK_ID START_FRAME END_FRAME
# Safe to re-run: frames already rendered are skipped, and an existing chunk file is pushed as-is.
set -euo pipefail
CHUNK=$1
START=$2
END=$3
BRANCH=claude/dreamy-franklin-xvbmb3
REPO=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
WORK=${WORK:-$HOME/blender_work}
SCENE=${SCENE:-build_scene.py}
NAME=${NAME:-chunk}
OUT=$REPO/video/blender/chunks/${NAME}_${CHUNK}.mp4
VER=4.5.17
mkdir -p "$WORK" "$REPO/video/blender/chunks"
cd "$WORK"

if [ ! -f "$OUT" ]; then
  if [ ! -x "blender-$VER-linux-x64/blender" ]; then
    echo "[chunk $CHUNK] downloading Blender $VER"
    curl -sSL --retry 5 -o b.tar.xz "https://download.blender.org/release/Blender4.5/blender-$VER-linux-x64.tar.xz"
    tar -xf b.tar.xz && rm -f b.tar.xz
  fi
  LIBS="libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libgl1"
  apt-get install -y -q $LIBS >/dev/null 2>&1 || { apt-get update -q >/dev/null 2>&1 && apt-get install -y -q $LIBS >/dev/null 2>&1; } || true
  B="$WORK/blender-$VER-linux-x64/blender"

  echo "[chunk $CHUNK] building scene"
  "$B" -b -P "$REPO/video/blender/$SCENE" -- "$REPO/video/blender/take3_timing.json" "$WORK/scene.blend" \
       --res 1280x720 --samples 16 2>&1 | grep -E "SCENE SAVED|Error|Traceback" || true

  echo "[chunk $CHUNK] rendering frames $START-$END"
  mkdir -p "$WORK/frames"
  "$B" -b "$WORK/scene.blend" -o "$WORK/frames/f_####" -F PNG \
       --python-expr "import bpy; r=bpy.context.scene.render; r.use_overwrite=False; r.use_placeholder=True" \
       -s "$START" -e "$END" -a 2>&1 | grep -E "^Saved|Error" | awk -v c="$CHUNK" 'NR%20==0{print "[chunk " c "] " $0; fflush()}'

  n=$(ls "$WORK"/frames/f_*.png | wc -l)
  echo "[chunk $CHUNK] $n frames on disk, encoding"
  ffmpeg -y -loglevel error -framerate 24 -start_number "$START" -i "$WORK/frames/f_%04d.png" \
         -frames:v $((END - START + 1)) -c:v libx264 -preset slow -crf 14 -pix_fmt yuv420p "$OUT"
fi

cd "$REPO"
git add "video/blender/chunks/${NAME}_${CHUNK}.mp4"
git commit -q -m "Add Blender render ${NAME} ${CHUNK} (frames ${START}-${END})" || true
for i in 1 2 3 4 5 6 7 8 9 10; do
  if git pull -q --rebase origin "$BRANCH" && git push -q origin "HEAD:$BRANCH"; then
    echo "[chunk $CHUNK] PUSHED"; exit 0
  fi
  sleep $((i * 7))
done
echo "[chunk $CHUNK] PUSH FAILED"; exit 1
