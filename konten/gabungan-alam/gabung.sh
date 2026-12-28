#!/usr/bin/env bash
# Gabungkan tiga latar jadi satu video 28 detik, transisi 1 detik.
# Versi di folder ini dibuat dari frame asli; skrip ini memakai MP4 jadi, hasilnya hampir sama.
set -euo pipefail
cd "$(dirname "$0")/.."
ffmpeg -v error -y -i sawah-matahari-terbit/sawah-matahari-terbit.mp4 -i air-terjun-claude/air-terjun-realistis.mp4 -i api-unggun-danau/api-unggun-danau.mp4 \
  -filter_complex "[0:v]settb=1/30[v0];[1:v]settb=1/30[v1];[2:v]settb=1/30[v2];[v0][v1]xfade=transition=fade:duration=1:offset=9[x];[x][v2]xfade=transition=fade:duration=1:offset=18,fade=t=in:d=0.4,fade=t=out:st=27.3:d=0.7[v];[0:a]loudnorm=I=-20:TP=-2,aresample=48000[a0];[1:a]loudnorm=I=-21:TP=-2,aresample=48000,adelay=9000:all=1[a1];[2:a]loudnorm=I=-20:TP=-2,aresample=48000,adelay=18000:all=1[a2];[a0][a1][a2]amix=inputs=3:normalize=0:duration=longest,alimiter=limit=0.85[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -c:a aac -b:a 160k -t 28 -movflags +faststart "${1:-gabungan-alam/gabungan-alam.mp4}"
