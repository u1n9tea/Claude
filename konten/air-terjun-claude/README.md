# Air terjun (dibuat dari kode)

Video 10 detik, 1080x1920, 30fps, dengan suara air. Tanpa foto, stok video, atau generator video AI.

- `air-terjun-claude.mp4`: hasil jadi
- `scene.py`: model 3D (tebing, pohon, daun depan, tanah) di Blender/Cycles
- `frag.glsl`: animasi air, kabut, daun, hujan, dan kamera
- `render.js`: merender shader jadi frame lewat Chromium
- `build.sh`: menjalankan semuanya dan menggabungkan jadi MP4

Render ulang: `./build.sh`. Butuh Python 3.13, Node + Playwright (Chromium), dan FFmpeg. File sementara masuk ke `build/`.

## Yang gampang diubah di `frag.glsl`
- Kecepatan air: angka `2.7` di fungsi `water` (lebih besar = lebih lambat)
- Tebal kabut: `hgt` dan `veil`
- Hujan: angka `.42` sebelum bagian `// grade`
- Gerak kamera: `.055*k` (hutan) dan `.12*k` (tanaman depan)

## Versi realistis
- `air-terjun-realistis.mp4`: hasil jadi
- `belah-layar.mp4`: kiri versi awal, kanan versi realistis
- `scene-realistis.py`, `frag-realistis.glsl`, `build-realistis.sh`: kodenya (jalankan `build.sh` dulu)

Tiga efek yang ditambahkan:
1. **Roughness map**: daun, tanah, dan tebing punya bagian basah dan kering (`wetmap`).
2. **Daun tembus cahaya**: cahaya dari belakang, urat daun lebih gelap.
3. **Kabut volume**: kabut 3D di sela pohon (`fog`). Bentuknya diam, yang bergerak lapisan kabut tipis di atasnya.
