# Sawah terasering saat matahari terbit (dibuat dari kode)

Video 10 detik, 1080x1920, 30fps, dengan suara angin, air, dan burung. Tanpa foto, stok video, atau generator video AI.

- `sawah-matahari-terbit.mp4`: hasil jadi
- `scene.py`: model 3D di Blender/Cycles. Mode `warna` untuk gambar, mode `data` untuk jarak, air, dan tanaman
- `frag.glsl`: angin di padi, riak air, awan, kabut lembah, berkas cahaya, burung, ACES
- `suara.py`: suara sintetis
- `render.js`, `build.sh`: render frame dan gabung jadi MP4

## Yang gampang diubah
- `scene.py`: tinggi petak `ST`, porsi padi lebat dan petak berair (`st>.60`, `st>.16`), posisi gubuk `gx,gy`
- `frag.glsl`: kuat angin `am`, tebal kabut `.020`, berkas cahaya `.15`, terang keseluruhan `col*.58`
