# Bedah Video AI Affiliate (gaya outfit check, Threads)

Sumber: 2 video referensi (kaos hitam piping putih & longsleeve "Expand Your Imagination"). Video yang nyanyi tidak ditiru.

## Temuan dari file video
- **Bukan satu video panjang.** Cut tiap 1–1,5 detik.
  - Video kaos: 8 klip, cut di detik 1.0 · 2.5 · 4.3 · 6.0 · 7.1 · 8.2 · 10.2
  - Video longsleeve: 10 klip, cut di detik 1.3 · 2.5 · 3.6 · 4.8 · 6.1 · 7.1 · 8.2 · 9.8 · 13.0
- Tiap cut: pose & zoom lompat, posisi poster bergeser → tiap potongan hasil generate terpisah.
- Shot belakang di video longsleeve **pakai tas selempang**, shot depan **tanpa tas** → shot belakang di-generate dari gambar lain.
- Tanda AI: teks poster rusak ("SNOOP DOGGNIS SIGGF", "EXTRAVHSLLE"), isi poster beda antar video.
- Resolusi 576×1024, 30fps. Tanpa ngomong / lip-sync.

## Cara bikin
1. Generate 1 foto dasar (karakter + kamar + produk). Untuk shot belakang, generate foto kedua dari belakang.
2. Image-to-video: 1 klip per gerakan (5 detik, 1 aksi per prompt).
3. Ambil 1–1,5 detik terbaik dari tiap klip (buang bagian yang rusak).
4. Susun di editor, cut tepat di beat sound. Variasi zoom antar klip boleh.

## Prompt foto dasar

**Kaos**
```
Amateur smartphone front camera photo, vertical 9:16. Young Asian woman around 20, short sleek chin-length bob, dark brown hair, center part, light natural makeup, soft pink lips. Black oversized crew-neck t-shirt with thin white piping along the top of each sleeve, light grey wide pants, thin gold bracelet, black nylon crossbody bag on left hip with a small grey plush doll keychain. Standing in a small bedroom corner, waist-up, centered. White wall with taped posters: Wolf of Wall Street, yellow Snoop Dogg poster, grey vintage poster, Billie Eilish poster on the right. Warm yellow ceiling light, slightly underexposed. Realistic skin texture, no beauty filter, casual TikTok selfie look.
```

**Longsleeve**
```
Amateur smartphone front camera photo, vertical 9:16. Young Asian woman around 20, short sleek chin-length bob, dark brown hair with soft side bangs, light natural makeup. Black long-sleeve crew-neck t-shirt with small blue chest print "Expand Your Imagination" with a blue star, thin gold necklace with small heart pendant, black smartwatch, olive green pants. Standing in a small bedroom corner, waist-up, centered, arms relaxed. White wall with taped posters: Wolf of Wall Street, yellow Snoop Dogg poster, grey vintage poster, Billie Eilish poster, Taylor Swift poster on the right edge. Warm yellow ceiling light, slightly underexposed. Realistic skin texture, no beauty filter, casual TikTok selfie look.
```

Foto belakang: ganti deskripsi jadi `seen from behind, showing the back print of the shirt` (print belakang: large blue bandana-pattern square with a white heart and text "Expand Your Imagination").

## Prompt per klip
Awalan untuk setiap klip:
```
Handheld smartphone front camera video, vertical, slight natural shake, warm yellow indoor light, amateur TikTok style, no talking, realistic.
```

**Kaos (8 klip)**
1. She fixes her hair with both hands on the sides of her head.
2. She lifts both hands to the top of her head, adjusts her hair, then drops her arms.
3. She sways gently with eyes closed, then turns her face slightly to the side.
4. She turns her body slightly and does a peace sign with a small smile.
5. She stands relaxed, tilts her head and glances shyly to the side.
6. She leans close to the camera and makes a finger heart, smiling.
7. She stands back, touches her hair with one hand, soft smile.
8. She tilts her head playing with her hair, looks away shyly, opens both palms beside her body, then puts both hands on her cheeks.

**Longsleeve (10 klip)**
1. She fixes her bangs with both hands on top of her head.
2. She brushes her hair near her face with both hands.
3. She flips her hair while glancing to the side.
4. She stands straight facing the camera with a small smile.
5. *(dari foto belakang)* She stands with her back to the camera showing the print on her shirt, then starts turning around.
6. She leans in and does a peace sign.
7. She puts her hands on her hips, relaxed.
8. She stands relaxed, smiles at the camera.
9. She places one hand on her chest and tilts her head, leaning slightly.
10. She opens both palms, rests her chin on her hands, then puts both hands on her cheeks, leans in with a finger heart, ends with eyes closed smiling.

## Negative prompt
```
cinematic, smooth camera movement, studio lighting, plastic skin, beauty filter, perfect symmetry, model pose, dance choreography, talking, lip sync, distorted hands, extra fingers, warped text
```
