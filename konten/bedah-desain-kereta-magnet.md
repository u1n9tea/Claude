# Bedah Desain: "Cara Kerja Kereta Magnet" (@faktakeseharian)

Sumber: https://www.facebook.com/share/v/19xDVM1tjF/ (2:38, 720×1280, 30 fps, ±49 shot).
Warna, posisi, dan ritme diukur dari frame video. Bagian bertanda *(perkiraan)* dinilai dengan mata.

## Inti gaya
Diorama 3D: model sederhana + material dan cahaya realistis. Bentuknya tidak detail; kesan mahal datang dari pantulan, blur, kabut, dan warna yang dikunci.

## Warna
| Peran | Hex | Dipakai untuk |
|---|---|---|
| Netral gelap | `#141F28` `#1D1E1E` `#343D47` | jalur, rangka baja, bayangan |
| Netral hangat | `#888675` `#ADAC9D` | dinding, kaca, kabut |
| Putih objek | `#D6D5CB` | mobil/kereta (bukan putih murni) |
| Lantai adegan | `#652A25` `#71412E` | lantai merah, meja kayu |
| Highlight teks | `#FADE91` | kata aktif dan angka |

Warna kode, dipakai konsisten *(hex perkiraan)*:
- Merah `#E0193F` = kutub N / tolak
- Biru `#1B7FD0` = kutub S · biru tua `#1F3FA8` = strip objek utama
- Cyan `#7FE0DC` = gaya, dingin, tepi jalur
- Oranye `#F08736` = panas
- Kuning `#D9A02E` = ukuran, arah, crane

Aturan: latar kusam, warna jenuh hanya pada hal yang sedang dijelaskan.

## Teks (kanvas 720×1280; kalikan 1,5 untuk 1080×1920)
- Font: mirip **Bricolage Grotesque ExtraBold** *(perkiraan)*, satu keluarga untuk semua teks.
- Subtitle: ±40 px, satu baris, 2–3 kata, rata tengah, pusat di y ≈ 885 (69%). Putih, garis/bayangan gelap tipis, tanpa kotak.
- Highlight karaoke: kata yang sedang diucapkan jadi `#FADE91`. Ganti langsung, tanpa efek pop.
- Label angka: di y ≈ 14–17%. Baris kecil putih KAPITAL ("CELAH"), di bawahnya nilai besar kuning ("10 cm").
- Watermark: kiri atas, y ≈ 5,5%, kecil, putih transparan.
- Teks juga hidup di dalam 3D: pelat "M - 01", "TEST BAY 01", "01 / 05" di crane.

## Komposisi
- Objek utama di y ≈ 35–60%, subtitle tepat di bawahnya, 30% bawah dibiarkan kosong (lantai/air).
- Garis jalur diagonal mengarahkan mata ke objek.
- Tiga lapis: depan (meja/pagar) · objek · latar blur.
- Satu gagasan per shot.

## Cahaya & material *(perkiraan)*
- Cahaya lembut, sedikit redup; hitam tidak pekat, highlight tidak pecah.
- Lantai semi-mengilap dengan pantulan kabur.
- Bodi putih seperti plastik cat: tepi membulat, highlight halus.
- Emissive hanya di lampu, garis cyan, dan efek gaya + bloom tipis.
- Depth of field kuat di close-up, kabut tipis di shot luas.
- Suasana: hangar hijau-abu (uji coba) → stasiun/laut mendung (ngebut) → senja oranye (klimaks) → peta malam (data).

## Gerak
- Rata-rata 3,2 detik per shot, potongan langsung.
- Kamera tidak pernah diam: orbit pelan atau dorong maju dalam satu shot.
- Urutan ukuran: luas → sedang → close-up → diagram atas.
- Kecepatan ditunjukkan lewat garis cahaya memanjang + motion blur latar.
- Hal tak terlihat dibuat terlihat: garis medan, riak di bawah mobil, panah, garis ukur.
- Objek berubah di tempat (ban hilang, hidung memanjang), jadi penonton tidak kehilangan jejak.

## Ditiru vs diganti
- **Tiru:** sistem warna, hierarki teks, komposisi, cahaya, ritme kamera.
- **Ganti:** mobil/kereta, hangar, nama label, watermark, dan naskah. Pakai objek khas dan warna strip sendiri.

## Prompt gaya (untuk gambar/video AI)
```
Stylized 3D diorama render, vertical 9:16. [OBJECT] with simplified rounded geometry, off-white glossy painted body with one [ACCENT] stripe, centered slightly above the middle of the frame. Industrial test hangar with grey-green glass panels, dark steel columns and a yellow overhead crane. Semi-gloss floor with soft blurred reflections. Soft diffused light, muted warm-grey palette, saturated color only on the key part, thin cyan glowing edge lines, subtle bloom, light haze, shallow depth of field, filmic tone mapping. Empty lower third for subtitles. No text.
```
Teks dan angka ditambahkan di editor, bukan di prompt.

## Setelan awal kalau dibuat di Three.js / Blender
- Tone mapping ACES Filmic / AgX, exposure sedikit di bawah normal.
- Lantai: roughness 0,25–0,4 + noise prosedural di roughness map + pantulan planar.
- Bodi: roughness ±0,3, clearcoat, bevel di semua tepi, rim fresnel tipis.
- AO, satu cahaya directional lembut + area light, kabut tipis, bloom hanya untuk emissive.
- Lensa 35–50 mm, DoF aktif di close-up.
