#!/usr/bin/env bash
# Render frame ranges of the realistic Shiva stories and push each finished sub-chunk to the branch.
# usage: bash video/blender/render_story.sh JOB [JOB ...]      JOB = story:start:end   e.g. s1_kailash:1:456
# env:   WORK (default ~/blender_work), ASSETS (default $WORK/assets), SAMPLES (22), SUB (sub-chunk size, 114)
# Safe to re-run: sub-chunks already on the branch are skipped, rendered frames on disk are reused.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(git -C "$HERE" rev-parse --show-toplevel)
BRANCH=claude/dreamy-franklin-xvbmb3
export WORK=${WORK:-$HOME/blender_work}
export ASSETS=${ASSETS:-$WORK/assets}
export SAMPLES=${SAMPLES:-22}
SUB=${SUB:-114}
OUTDIR=$REPO/video/blender/chunks2
mkdir -p "$WORK" "$OUTDIR"

LIBS="libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libgl1 unzip"
apt-get install -y -q $LIBS >/dev/null 2>&1 || { apt-get update -q >/dev/null 2>&1 && apt-get install -y -q $LIBS >/dev/null 2>&1; } || true
bash "$HERE/setup_assets.sh"
B="$WORK/blender-4.5.17-linux-x64/blender"

push() {
  if [ -n "${NOPUSH:-}" ]; then echo "[render] (NOPUSH) $1"; return 0; fi
  cd "$REPO"
  git add "video/blender/chunks2/$1"
  git commit -q -m "Add story render $1" || true
  for i in 1 2 3 4 5 6 7 8 9 10; do
    if git pull -q --rebase origin "$BRANCH" && git push -q origin "HEAD:$BRANCH"; then echo "[render] PUSHED $1"; return 0; fi
    sleep $((i * 7))
  done
  echo "[render] PUSH FAILED $1"; return 1
}

for job in "$@"; do
  IFS=: read -r story start end <<< "$job"
  blend="$WORK/$story.blend"
  if [ ! -f "$blend" ]; then
    echo "[render] building $story"
    "$B" -b --python "$HERE/stories/$story.py" -- "$blend" 2>&1 | grep -E "SAVED|Error|Traceback" || true
    [ -f "$blend" ] || { echo "[render] BUILD FAILED $story"; exit 1; }
  fi
  s=$start
  while [ "$s" -le "$end" ]; do
    e=$(( s + SUB - 1 )); [ "$e" -gt "$end" ] && e=$end
    name=$(printf "%s_%04d_%04d.mp4" "$story" "$s" "$e")
    git -C "$REPO" pull -q --rebase origin "$BRANCH" || true
    if [ -f "$OUTDIR/$name" ]; then echo "[render] skip $name (exists)"; s=$(( e + 1 )); continue; fi
    fdir="$WORK/frames/$story"; mkdir -p "$fdir"
    echo "[render] $story frames $s-$e"
    "$B" -b "$blend" -o "$fdir/f_####" -F PNG \
         --python-expr "import bpy; r=bpy.context.scene.render; r.use_overwrite=False; r.use_placeholder=True" \
         -s "$s" -e "$e" -a 2>&1 | grep -E "^Saved|Error" | awk 'NR%10==0{print "[render] " $0; fflush()}'
    # placeholders from an interrupted run are 0-byte: re-render those frames
    for f in $(seq "$s" "$e"); do
      p=$(printf "%s/f_%04d.png" "$fdir" "$f")
      if [ ! -s "$p" ]; then rm -f "$p"; "$B" -b "$blend" -o "$fdir/f_####" -F PNG -f "$f" >/dev/null 2>&1; fi
    done
    ffmpeg -y -loglevel error -framerate 24 -start_number "$s" -i "$fdir/f_%04d.png" -frames:v $(( e - s + 1 )) \
           -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p "$OUTDIR/$name"
    push "$name"
    s=$(( e + 1 ))
  done
done
echo "[render] ALL DONE $*"
