#!/usr/bin/env bash
# Versi realistis + belah layar. Jalankan build.sh dulu (butuh build/fard.png, build/fr, dan suaranya).
set -euo pipefail
cd "$(dirname "$0")"
cp scene-realistis.py frag-realistis.glsl render.js build/
cd build
mkdir -p fr2
v/bin/python scene-realistis.py near 1 40 "$PWD/near2.png"
v/bin/python scene-realistis.py far 1 32 "$PWD/far2.png"
export FRAG=frag-realistis.glsl LAYERS=far2.png,fard.png,near2.png
pids=()
for i in 0 1 2; do node render.js fr2 1 30 10 $i 300 3 & pids+=($!); done
for p in "${pids[@]}"; do wait "$p"; done
ffmpeg -v error -y -framerate 30 -i fr2/%04d.jpg -i ../air-terjun-claude.mp4 -map 0:v -map 1:a \
  -c:v libx264 -preset medium -crf 19 -pix_fmt yuv420p -c:a copy -t 10 -movflags +faststart ../air-terjun-realistis.mp4
ffmpeg -v error -y -framerate 30 -i fr/%04d.jpg -framerate 30 -i fr2/%04d.jpg -i ../air-terjun-claude.mp4 \
  -filter_complex "[1]crop=iw/2:ih:iw/2:0[r];[0][r]overlay=W/2:0,drawbox=x=iw/2-3:y=0:w=6:h=ih:color=white:t=fill[v]" \
  -map "[v]" -map 2:a -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -c:a copy -t 10 -movflags +faststart ../belah-layar.mp4
