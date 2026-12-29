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
- Subtitle: ±40 px, satu baris, 1–4 kata, rata tengah, pusat di y ≈ 885 (69%). Putih, garis/bayangan gelap tipis, tanpa kotak.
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
- Kamera hampir selalu bergerak: orbit pelan atau dorong maju dalam satu shot.
- Urutan ukuran: luas → sedang → close-up → diagram atas.
- Kecepatan ditunjukkan lewat garis cahaya memanjang + motion blur latar.
- Hal tak terlihat dibuat terlihat: garis medan, riak di bawah mobil, panah, garis ukur.
- Objek berubah di tempat (ban hilang, hidung memanjang), jadi penonton tidak kehilangan jejak.

## Desain aset
**Resep bentuk:** siluet mudah dikenali + sudut membulat + 3–5 detail pilihan. Terasa seperti mainan die-cast yang rapi, bukan low-poly kotak dan bukan replika.

| Aset | Bentuk dasar | Detail yang menjual |
|---|---|---|
| Mobil | bodi sabun membulat, kabin hitam mengilap | lampu LED strip, pelat "M - 01", strip biru, velg 10 palang, spion |
| Kereta | tabung persegi membulat + hidung peluru | strip biru dan jendela berderet, sambungan gerbong gelap, panel atap, siluet penumpang |
| Magnet | balok bersudut bulat dalam bingkai hitam | huruf N/S besar, muka menyala tipis |
| Koil | kawat sejajar berbentuk lintasan oval | klem kecil, pipa tembaga, rangka hitam berlubang |
| Ruang roda | kotak gelap terbuka | dua pintu lipat, lampu strip, ban sederhana |
| Sirip rem | panel datar di atap | tepi kuning, dua piston hidrolik |
| Hangar | kolom baja + dinding panel kaca | crane kuning, kipas, rak, tiang kuning-hitam |
| Kota | balok polos bertekstur jendela | satu menara ikonik, bianglala, gunung; semua berkabut |
| Peta | relief gelap | titik lampu kota, garis rute menyala |

Aturan detail:
- Detail penuh hanya di objek utama. Latar cukup balok + tekstur + blur.
- Setiap aset punya **satu aksen** (biru, kuning, atau cyan).
- Bagian yang akan bergerak dibuat sebagai objek terpisah sejak awal: roda, pintu, sirip, magnet, hidung.
- Material cukup 6: cat putih mengilap, plastik hitam, kaca gelap, logam sikat, karet, emissive.
- Aset dipakai ulang: hangar, jalur, dan kereta muncul di banyak shot dengan sudut berbeda.

## Gaya animasi
Mekanis dan jelas: tiap gerakan menunjukkan satu sebab-akibat, dan terjadi tepat saat katanya diucapkan. Animasi halus 30 fps penuh, bukan gaya patah-patah.

| Gerakan | Contoh | Durasi ± | Cara |
|---|---|---|---|
| Angkat | mobil mulai melayang | 0,3–0,5 dtk | naik cepat, lalu melayang pelan; riak muncul di bawah |
| Gagal | mobil terbalik | 0,7 dtk | miring pelan → banting cepat → debu + lampu merah |
| Lepas | ban dibuang | 0,75 dtk | bergeser keluar → mengecil → hilang |
| Tukar | koil panas ke dingin | 1,5 dtk | yang baru meluncur masuk, yang lama jatuh keluar frame |
| Sambung | gerbong | 1,5 dtk | meluncur dari samping sampai rapat |
| Morph | hidung memanjang | 1–1,5 dtk | ditarik ke depan, lalu garis ukur + angka muncul |
| Buka | sirip rem | < 0,5 dtk | berputar di engsel, berurutan sepanjang atap |
| Angka | 106 → 150 km/jam | 1,3 dtk | fade in, menghitung naik, berhenti di angka target |

Pola tiap shot:
1. Tahan sebentar supaya objek terbaca.
2. Satu aksi utama, dipaskan ke kata kunci.
3. Efek pendukung (riak, percikan, garis angin, label).
4. Kamera tetap bergerak pelan sampai potongan berikutnya.

Easing *(perkiraan)*: cepat di awal, melambat di akhir. Hanya adegan gagal yang justru makin cepat dan berhenti mendadak.

Analogi visual: benda pembanding muncul sebentar (ombak + papan selancar, burung raja udang untuk hidung kereta), lalu hilang.

## Prompt aset (gambar)
```
Single 3D asset, [OBJECT], stylized die-cast toy realism, simplified silhouette with smooth rounded bevels, off-white glossy paint, black glossy glass, one [ACCENT] stripe, 3-5 small mechanical details, clean panel lines, three-quarter view, neutral grey studio background, soft diffused light, soft contact shadow, no text, no logo.
```

## Prompt animasi (image-to-video, satu aksi per klip)
```
Smooth mechanical 3D animation, slow camera orbit. The [OBJECT] stays still for a moment, then [ONE ACTION], fast start and gentle stop. Geometry stays rigid and consistent, no morphing except the described part, shallow depth of field, no text, no cuts.
```
Untuk hasil sekonsisten video ini, 3D asli (Three.js/Blender) lebih cocok daripada video AI, karena aset yang sama harus tampil di puluhan shot.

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
