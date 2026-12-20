# Mesin deteksi di dataset v0.1 (600 dokumen)

Hasil otomatis dari `bench/kalimat_sulit/run.py`. Data: `bench/data/v0.1/dokumen.jsonl` (600 dokumen sintetis, belum dicek manusia).
Tertangkap = semua huruf/angka entitas tertutup deteksi (label apa pun).

## Ringkasan

| Mesin | Dok. bocor | Recall total | Salah deteksi (span) | Kalimat bersih tersentuh | ms/kalimat |
| --- | --- | --- | --- | --- | --- |
| kawalLM 0.4.0 | 526/526 | 868/2005 (43%) | 26 | 4/74 | 0.1 |
| IndoPII Mini (aturan saja) | 501/526 | 921/2005 (46%) | 118 | 4/74 | 0.3 |
| IndoPII Mini (aturan+model) | 151/526 | 1838/2005 (92%) | 161 | 4/74 | 9.3 |
| Redakta PDP 278M (ONNX int8) | 242/526 | 1697/2005 (85%) | 199 | 12/74 | 30.8 |
| Presidio bawaan (en) | 425/526 | 1299/2005 (65%) | 3025 | 74/74 | 38.2 |
| topeng: kawalLM + IndoPII Mini | 147/526 | 1843/2005 (92%) | 11 | 0/74 | 9.6 |
| topeng: kawalLM + IndoPII Mini + rapikan kapital | 139/526 | 1851/2005 (92%) | 10 | 0/74 | 9.6 |

## Recall per jenis

| Mesin | ALAMAT | HP | JKN | NAMA | NIK | NIP | NPWP | PLAT |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| kawalLM 0.4.0 | 0/238 | 278/280 | 101/101 | 0/829 | 205/226 | 141/141 | 82/94 | 61/96 |
| IndoPII Mini (aturan saja) | 0/238 | 241/280 | 95/101 | 83/829 | 192/226 | 129/141 | 87/94 | 94/96 |
| IndoPII Mini (aturan+model) | 232/238 | 280/280 | 100/101 | 677/829 | 223/226 | 139/141 | 91/94 | 96/96 |
| Redakta PDP 278M (ONNX int8) | 138/238 | 264/280 | 51/101 | 794/829 | 225/226 | 136/141 | 89/94 | 0/96 |
| Presidio bawaan (en) | 0/238 | 277/280 | 79/101 | 609/829 | 199/226 | 47/141 | 73/94 | 15/96 |
| topeng: kawalLM + IndoPII Mini | 232/238 | 280/280 | 101/101 | 677/829 | 224/226 | 141/141 | 92/94 | 96/96 |
| topeng: kawalLM + IndoPII Mini + rapikan kapital | 232/238 | 280/280 | 101/101 | 685/829 | 224/226 | 141/141 | 92/94 | 96/96 |

## Catatan interpretasi

- **Dataset v0.1 jauh lebih menantang daripada v0:** dokumen bocor pada `topeng: kawalLM + IndoPII Mini` naik dari 53/541 (9,8%) di v0 menjadi **147/526 (27,9%)** di v0.1 (recall turun dari 97% ke 92%), dengan 0/74 kalimat bersih tersentuh dan 11 salah deteksi.
- **Efek `rapikan_kapital` menyusut signifikan:** setelah kapitalisasi nama dibuat realistis (dominan huruf kecil semua dan kapital semua, hanya ~10% acak per huruf), `rapikan_kapital` hanya menurunkan dokumen bocor dari 147 ke 139 (−5,4%), bukan lagi −38% seperti di v0.
- **Kelemahan spesifik yang terungkap:**
  - `kawalLM 0.4.0` melewatkan tepat 21/226 NIK (seluruh 21 NIK `"rusak": true` 15 digit) dan 35/96 `PLAT` (didominasi 32 plat huruf kecil tanpa spasi).
  - `IndoPII Mini` melewatkan 152/829 `NAMA` (didominasi nama `bin`/`binti` dan kapitalisasi kecil/kapital penuh) serta 6/238 `ALAMAT` (alamat parsial/huruf kecil). Sebaliknya, `Redakta PDP 278M` menangkap **794/829 (95,8%)** `NAMA`.
- **Pengaruh `entitas_lain` pada "Salah deteksi":** `v0.1` memuat 120 span `TEMPAT_LAHIR` (60) dan `TGL_LAHIR` (60) di kolom `entitas_lain`. Karena `bench/kalimat_sulit/run.py` hanya menilai kolom `entitas`, deteksi benar IndoPII Mini (161) dan Redakta (199) terhadap tempat/tanggal lahir ikut terhitung sebagai salah deteksi.


