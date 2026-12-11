#!/usr/bin/env bash
# One-time asset setup for the realistic Shiva stories (safe to re-run).
#   - Blender 4.5 LTS (if not present) into $WORK
#   - MPFB (MakeHuman for Blender) extension + MakeHuman CC0 system assets (skins, hair, eyes)
#   - CMU motion-capture library (BVH, free for all uses)
#   - Poly Haven CC0 HDRIs and PBR textures
# usage: WORK=$HOME/blender_work bash video/blender/setup_assets.sh
set -euo pipefail
WORK=${WORK:-$HOME/blender_work}
ASSETS=${ASSETS:-$WORK/assets}
mkdir -p "$WORK" "$ASSETS"
BV=4.5.17
BDIR="$WORK/blender-$BV-linux-x64"
if [ ! -x "$BDIR/blender" ]; then
  echo "[setup] downloading Blender $BV"
  curl -sL "https://download.blender.org/release/Blender4.5/blender-$BV-linux-x64.tar.xz" | tar -xJ -C "$WORK"
fi
B="$BDIR/blender"

EXT=$HOME/.config/blender/4.5/extensions/user_default/mpfb
if [ ! -d "$EXT" ]; then
  echo "[setup] installing MPFB"
  curl -sL -o "$ASSETS/mpfb.zip" "https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip"
  echo "c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad  $ASSETS/mpfb.zip" | sha256sum -c -
  "$B" -b --factory-startup --command extension install-file -r user_default -e "$ASSETS/mpfb.zip" >/dev/null 2>&1
fi
UDATA=$HOME/.config/blender/4.5/extensions/.user/user_default/mpfb/data
if [ ! -d "$UDATA/skins/young_asian_male" ]; then
  echo "[setup] MakeHuman system assets"
  curl -sL -o "$ASSETS/mhsys.zip" https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip
  mkdir -p "$UDATA" && unzip -q -o "$ASSETS/mhsys.zip" -d "$UDATA" && rm -f "$ASSETS/mhsys.zip"
fi
if [ ! -d "$ASSETS/cmu" ]; then
  echo "[setup] CMU mocap"
  curl -sL -o "$ASSETS/cmu.zip" https://archive.org/download/cmu-ecstasy-motion-bvh-poser-friendly-2012/CMU_EcstasyMotion_BVH-Poser-friendly-2012.zip
  mkdir -p "$ASSETS/cmu_x" && unzip -q -o "$ASSETS/cmu.zip" -d "$ASSETS/cmu_x"
  mv "$ASSETS/cmu_x/CMU_EcstasyMotion_BVH" "$ASSETS/cmu" && rm -rf "$ASSETS/cmu_x" "$ASSETS/cmu.zip"
fi
# Poly Haven: HDRIs and textures used by the stories
mkdir -p "$ASSETS/ph"
for h in snowy_hillside approaching_storm snow_field_puresky qwantani_dusk_2_puresky winter_sky horn-koppe_snow \
         kloofendal_48d_partly_cloudy_puresky qwantani_night_puresky; do
  [ -f "$ASSETS/ph/$h.hdr" ] || curl -sfL -o "$ASSETS/ph/$h.hdr" "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/${h}_2k.hdr" || echo "[setup] missing hdri $h"
done
for t in snow_02 rock_face_03 castle_brick_02_white aerial_rocks_02 sandstone_blocks_08; do
  [ -f "$ASSETS/ph/$t/.done" ] && continue
  mkdir -p "$ASSETS/ph/$t"
  curl -s "https://api.polyhaven.com/files/$t" | python3 -c "
import sys, json
d = json.load(sys.stdin)
for k in ('Diffuse', 'nor_gl', 'Rough', 'Displacement', 'AO'):
    if k in d and '2k' in d[k]:
        f = d[k]['2k'].get('jpg') or d[k]['2k'].get('png')
        print(k, f['url'])
" | while read -r k u; do curl -sfL -o "$ASSETS/ph/$t/$k.${u##*.}" "$u" || true; done
  touch "$ASSETS/ph/$t/.done"
done
# Poly Haven models (.blend with textures)
for m in rock_face_01 mountainside boulder_01 namaqualand_cliff_01; do
  [ -f "$ASSETS/ph/models/$m/.done" ] && continue
  mkdir -p "$ASSETS/ph/models/$m"
  curl -s "https://api.polyhaven.com/files/$m" | python3 -c "
import sys, json
b = json.load(sys.stdin)['blend']['2k']['blend']
print(b['url'], '$m.blend')
for rel, v in b.get('include', {}).items():
    print(v['url'], rel)
" | while read -r u rel; do mkdir -p "$ASSETS/ph/models/$m/$(dirname "$rel")"; curl -sfL -o "$ASSETS/ph/models/$m/$rel" "$u" || true; done
  touch "$ASSETS/ph/models/$m/.done"
done
echo "[setup] done: BLENDER=$B ASSETS=$ASSETS"
