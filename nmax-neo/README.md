# NMAX Neo malam hari

Adegan 3D three.js 9:16: motor skuter NMAX Neo di jalan kota basah.

- `index.html`, `main.js`: adegan interaktif. Jalankan dengan `python3 -m http.server` di folder ini, lalu buka `http://localhost:8000`. Perlu internet karena three.js dimuat dari CDN.
- `motor-neo.glb`: model motor (bodi, roda depan, dan roda belakang terpisah).
- `motor-neo.js`: salinan model dalam base64, dipakai otomatis kalau `.glb` tidak bisa dimuat.
- `nmax-neo-diam.jpg`, `nmax-neo-jalan.mp4`: hasil render.
- `alat/buat_neo.py`: membuat `motor-neo.glb` dari model NMAX Turbo. Pakai: `python3 buat_neo.py sumber.glb hasil.glb` (perlu `pip install bpy`).

Teknik: procedural instancing, PBR clearcoat, planar reflection, bloom, motion blur 8 sampel (hanya di video), color grading dengan ACES, kabut volumetrik, partikel cipratan air.
