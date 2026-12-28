#!/usr/bin/env bash
# Render ulang dari nol. Butuh: Python 3.13, Node + Playwright (Chromium), FFmpeg.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build/fr
cp scene.py frag.glsl render.js suara.py build/
cd build
[ -d v ] || python3 -m venv v
v/bin/pip -q install bpy==5.3.1 numpy
PY=v/bin/python
$PY scene.py amb refl .6 32 "$PWD/RA.png"
$PY scene.py fire1 refl .6 32 "$PWD/RF.png"
$PY scene.py amb direct 1 48 "$PWD/A.png"
$PY scene.py fire1 direct 1 40 "$PWD/F1.png"
$PY scene.py fire2 direct 1 40 "$PWD/F2.png"
$PY suara.py
pids=()
for i in 0 1 2; do node render.js fr 1 30 10 $i 300 3 & pids+=($!); done
for p in "${pids[@]}"; do wait "$p"; done
ffmpeg -v error -y -framerate 30 -i fr/%04d.jpg -i suara.wav -c:v libx264 -preset medium -crf 19 -pix_fmt yuv420p \
  -c:a aac -b:a 160k -t 10 -movflags +faststart ../api-unggun-danau.mp4
