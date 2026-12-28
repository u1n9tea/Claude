#!/usr/bin/env bash
# Render ulang video dari nol. Butuh: Python 3.13, Node + Playwright (Chromium), FFmpeg.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build/fr
cp scene.py frag.glsl render.js build/
cd build
[ -d v ] || python3 -m venv v
v/bin/pip -q install bpy==5.3.1 numpy
# Lapisan 3D: hutan, peta jarak, tanaman depan
v/bin/python scene.py far 1 24 "$PWD/far.png"
v/bin/python scene.py far 1 4 "$PWD/fard.png" d
v/bin/python scene.py near 1 40 "$PWD/near.png"
# 300 frame, dibagi 3 proses
pids=()
for i in 0 1 2; do node render.js fr 1 30 10 $i 300 3 & pids+=($!); done
for p in "${pids[@]}"; do wait "$p"; done
ffmpeg -v error -y -framerate 30 -i fr/%04d.jpg \
  -f lavfi -i "anoisesrc=c=brown:a=0.9:r=48000:d=10:s=1" \
  -f lavfi -i "anoisesrc=c=pink:a=0.35:r=48000:d=10:s=2" \
  -f lavfi -i "anoisesrc=c=pink:a=0.35:r=48000:d=10:s=3" \
  -filter_complex "[1]highpass=f=50,lowpass=f=900,aformat=channel_layouts=stereo[b];[2][3]join=inputs=2:channel_layout=stereo,highpass=f=500,lowpass=f=6500,volume=0.45[p];[b][p]amix=inputs=2:normalize=0,loudnorm=I=-20:TP=-2,afade=t=in:d=0.6,afade=t=out:st=9.2:d=0.8[a]" \
  -map 0:v -map "[a]" -c:v libx264 -preset medium -crf 17 -pix_fmt yuv420p \
  -c:a aac -b:a 160k -ar 48000 -t 10 -movflags +faststart ../air-terjun-claude.mp4
