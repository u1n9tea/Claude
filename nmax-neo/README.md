# NMAX Neo 3D

- `index.html`, `main.js`: penampil motor di siang hari, dengan pilihan sudut dan warna. Jalankan `python3 -m http.server` di folder ini, lalu buka `http://localhost:8000`. Perlu internet karena three.js dimuat dari CDN.
- `malam.html`, `malam.js`: adegan kota malam 9:16 (ditunda sampai bentuk motornya pas).
- `motor-neo.glb`: model motor (bodi, roda depan, dan roda belakang terpisah). `motor-neo.js` adalah salinan base64, dipakai kalau `.glb` tidak bisa dimuat.
- `alat/buat_neo.py`: membangun model dari nol mengikuti garis panel foto. Pakai: `python3 buat_neo.py hasil.glb` (perlu `pip install bpy numpy scipy shapely`).
