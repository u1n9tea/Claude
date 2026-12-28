# Api unggun di tepi danau (dibuat dari kode)

Video 10 detik, 1080x1920, 30fps, dengan suara api, jangkrik, dan riak air. Tanpa foto, stok video, atau generator video AI.

- `api-unggun-danau.mp4`: hasil jadi
- `scene.py`: model 3D di Blender/Cycles, dirender per lapisan cahaya (bulan, api posisi 1, api posisi 2, pantulan)
- `frag.glsl`: api, bara, air, pantulan, caustic, kabut, langit, bloom, ACES
- `suara.py`: suara sintetis
- `render.js`, `build.sh`: render frame dan gabung jadi MP4

## Checklist realistic 3D
| Teknik | Di mana |
|---|---|
| Procedural noise | batu, tanah, kayu, kanvas, gunung |
| Normal mapping | versi bump di material |
| Roughness map | bagian basah dan kering di material |
| AO | otomatis dari Cycles |
| Soft directional | cahaya bulan |
| Subsurface scattering | versi sederhana (tembus cahaya) di kanvas tenda, rumput, cemara |
| Planar reflection | kamera cermin di bawah permukaan air |
| Water caustic | dasar danau dan batu di tepi air |
| Fresnel rim light | cahaya bulan dari belakang, pantulan air |
| Volumetric fog | kabut tipis di atas danau |
| Emissive bloom | api, bara, tenda |
| ACES filmic | tahap akhir di `frag.glsl` |

## Yang gampang diubah di `frag.glsl`
- Terang api: `KF` (cahaya ke sekitar) dan baris `.85+2.5*tmp*tmp` (nyalanya)
- Tinggi api: `ht=1.18`
- Kuat pantulan air: `F=mix(F,1.,.33)`
