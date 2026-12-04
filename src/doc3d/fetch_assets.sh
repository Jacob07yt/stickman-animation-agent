#!/usr/bin/env bash
# Download the 3D assets the reconstruction engine uses into assets/vendor/ (gitignored, fetched at setup).
# Sources and licences: src/doc3d/ASSETS.md
set -euo pipefail
cd "$(dirname "$0")/../.."
DIR=assets/vendor; mkdir -p "$DIR"
BASE=https://raw.githubusercontent.com/mrdoob/three.js/r169/examples
for f in models/gltf/Xbot.glb models/gltf/Soldier.glb \
         textures/equirectangular/venice_sunset_1k.hdr textures/equirectangular/royal_esplanade_1k.hdr \
         textures/equirectangular/quarry_01_1k.hdr textures/equirectangular/blouberg_sunrise_2_1k.hdr \
         textures/equirectangular/moonless_golf_1k.hdr; do
  out="$DIR/$(basename "$f")"
  [ -s "$out" ] || curl -fsSL -m 120 -o "$out" "$BASE/$f"
done
echo "assets ok: $(ls "$DIR" | wc -l) files in $DIR"
