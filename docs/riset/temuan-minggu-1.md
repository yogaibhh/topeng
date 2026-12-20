# Temuan minggu 1: seberapa bocor mesin deteksi data pribadi Indonesia?

## Pembaruan (putaran 2, 20 Desember 2026): koreksi dan temuan baru

Putaran 2 menambah dua set uji: IndoPII-Bench (480 dokumen, CC BY-SA 4.0, data tidak di-commit ke repo) dan dataset v0.1 (600 dokumen dengan kasus tepi: nama "bin/binti", nama huruf kecil atau kapital semua, alamat parsial, plat huruf kecil, telepon rumah, NIK salah ketik 15 digit). Aturan skor juga diperbaiki: deteksi yang mengenai data pribadi yang belum punya `EntityType` (tanggal lahir, email, rekening, dll., kolom `entitas_lain`) tidak lagi dihitung salah deteksi. Angka salah deteksi di bawah karena itu berbeda dari putaran 1.

**Dok. bocor** (dokumen dengan minimal satu entitas lolos):

| Konfigurasi | 20 kalimat | v0 | v0.1 | IndoPII-Bench |
| --- | --- | --- | --- | --- |
| IndoPII Mini (aturan+model) | 4/17 | 62/541 | 151/526 | 87/390 |
| Redakta PDP 278M | 6/17 | 242/541 | 242/526 | 135/390 |
| Topeng: kawalLM + IndoPII Mini | 3/17 | 53/541 | 147/526 | 87/390 |
| Topeng: + rapikan kapital | 3/17 | 33/541 | 139/526 | 87/390 |
| Topeng: kawalLM + IndoPII Mini + Redakta, penengah lama | 1/17 | 31/541 | 32/526 | 45/390 |
| **Topeng: kawalLM + IndoPII Mini + Redakta, penengah baru** | **1/17** | **19/541** | **21/526** | **34/390** |

**Salah deteksi (span) dan kecepatan, gabungan tiga mesin dibanding dua:** IndoPII-Bench 88 → 172, v0.1 11 → 26; sekitar 6–8 → 33–44 ms per dokumen di CPU laptop.

**Penengah baru (`topeng.merge`).** Penengah lama membuang utuh span yang kalah. Di gabungan tiga mesin itu membuat HP, NPWP, dan JKN lebih sering bocor daripada IndoPII Mini saja, karena Redakta sering memotong nomor. Contohnya NPWP `0027449487296000` dibaca sebagai `REKENING '00'` + `NIK '27449487296000'`; NIK menang karena prioritasnya tertinggi, lalu "00" tersisa. Penengah baru mengelompokkan span yang tumpang-tindih. Ia memilih span terbaik yang menutup seluruh kelompok, atau memperlebar span terbaik kalau tidak ada yang menutup penuh. Hasil konfigurasi dua mesin tidak berubah.

1. **Koreksi: `rapikan_kapital` tidak menggeneralisasi.** Penurunan −38% di v0 hanya terjadi di pengacau buatan kita sendiri, sesuai kekhawatiran di bagian batasan putaran 1. Di v0.1 efeknya −5%; di IndoPII-Bench nol. Praproses ini tetap ada di `topeng.praproses` karena tidak merugikan, tapi bukan temuan yang layak diklaim.
2. **Temuan yang menggeneralisasi: dua model NER yang dirangkai saling menutup kelemahan.** Menambah Redakta ke kawalLM + IndoPII Mini, dengan penengah baru, menurunkan dokumen bocor di keempat set, termasuk dari 87 ke 34 (−61%) di IndoPII-Bench, set yang bukan buatan kita. Redakta lebih kuat di nama dalam kasus tepi v0.1 (794/829 lawan 677/829 untuk IndoPII Mini); IndoPII Mini lebih kuat di alamat, plat, dan JKN.
3. **Harganya nyata:** salah deteksi sekitar dua kali lipat dan latensi sekitar lima kali lipat. Untuk gerbang yang tujuannya mencegah bocor, ini pertukaran yang masuk akal, tapi harus jadi pilihan kebijakan ("teliti" lawan "cepat"), bukan bawaan diam-diam.
4. **Catatan bias tetap berlaku:** IndoPII-Bench dibuat dan dinilai dengan bantuan LLM oleh pembuat IndoPII Mini, bukan anotasi manusia. Belum ada set yang dicek manusia.

Bagian di bawah ini adalah laporan putaran 1, dibiarkan apa adanya.

---

20 Desember 2026. Semua data sintetis. Angka lengkap ada di [4-mesin-20-kalimat.md](4-mesin-20-kalimat.md) (dengan rincian per kalimat) dan [mesin-dataset-v0.md](mesin-dataset-v0.md). Skripnya `bench/kalimat_sulit/run.py`.

## Cara mengukur

- **Tertangkap:** semua huruf dan angka sebuah entitas tertutup oleh deteksi, apa pun labelnya. Kalau NIK hanya tertutup separuh, sisanya tetap bocor, jadi dihitung lolos.
- **Dok. bocor:** dokumen yang masih memuat minimal satu entitas lolos. Ini angka utama, sesuai rencana proyek.
- **Salah deteksi:** span yang tidak menyentuh entitas berlabel.
- **Dua set uji:**
  - 20 kalimat sulit yang ditulis tangan (`bench/kalimat_sulit/kalimat.jsonl`).
  - Dataset v0: 600 dokumen dari generator, 1.941 entitas, belum dicek manusia.

## Hasil utama

| Mesin | 20 kalimat: dok. bocor | Dataset v0: dok. bocor | Dataset v0: recall | Dataset v0: salah deteksi | ms/dok |
| --- | --- | --- | --- | --- | --- |
| kawalLM 0.4.0 | 17/17 | 541/541 | 47% | 15 | 0,1 |
| IndoPII Mini (aturan saja) | 15/17 | 499/541 | 48% | 15 | 0,3 |
| IndoPII Mini (aturan+model) | 4/17 | 62/541 | 97% | 26 | 9 |
| Redakta PDP 278M (ONNX int8) | 6/17 | 242/541 | 84% | 102 | 31 |
| Presidio bawaan (en) | 10/17 | 434/541 | 63% | 3.085 | 35 |
| **Topeng: kawalLM + IndoPII Mini** | **3/17** | **53/541** | **97%** | **9** | 9 |
| **Topeng + rapikan kapital** | **3/17** | **33/541** | **98%** | **9** | 9 |

## Yang terlihat

1. **Tidak ada mesin tunggal yang cukup.**
   - kawalLM menangkap nomor dengan sangat baik (NIK, HP, JKN, dan NIP 100% di dataset v0). Tapi kawalLM tidak dirancang untuk nama dan alamat, jadi setiap dokumen yang memuat nama bocor.
   - Model NER kuat di nama, tapi melewatkan sebagian nomor:
     - Redakta tidak punya label plat dan BPJS/JKN, sehingga plat 0/92 dan JKN 49/97.
     - IndoPII Mini melewatkan satu nomor telepon rumah (021-…).
2. **Merangkai keduanya adalah hasil terbaik di kedua set.** Gabungan Topeng menurunkan dokumen bocor dari 62 (IndoPII Mini saja) ke 53, dan salah deteksi dari 26 ke 9. Penengah `topeng.merge` memilih span nomor dari kawalLM di atas tebakan model. Ini mendukung arah proyek: merangkai, bukan menulis ulang.
3. **Sisa kebocoran gabungan di dataset v0 semuanya nama (54 dari 54).** Sebagian besar ada di dokumen dengan pengacau kapitalisasi acak ("RInI pErMANa"): 29 dari 54.
4. **Praproses `rapikan_kapital` menurunkan dokumen bocor dari 53 ke 33 (−38%) tanpa salah deteksi baru.**
   - Cara kerjanya: kata yang kapitalisasinya tak beraturan dirapikan menjadi "Rini Permana" sebelum masuk model. Kata yang huruf kecil semua atau kapital semua tidak disentuh.
   - Panjang teks tetap sama, jadi posisi span berlaku untuk teks asli.
   - Sudah masuk pustaka sebagai `topeng.praproses`.
5. **Presidio bawaan tidak cocok untuk teks Indonesia.** Presidio menandai banyak kata biasa: 3.085 salah deteksi, dan semua kalimat bersih ikut tersentuh. Recall-nya untuk alamat 0% dan plat 2%. Presidio hanya layak sebagai batas bawah, seperti di rencana.
6. **Kasus yang lolos dari semua mesin di 20 kalimat:**
   - NIK salah ketik 15 digit (`357801010199002`). Tidak dikenali sebagai NIK, padahal masih membuka identitas.
   - Nama kapital semua dengan "bin" (`SUPRIYADI bin KARTO`).
   - Nama satu kata setelah "ibu" (`Marlina`). Ini lolos dari gabungan Topeng dan dari IndoPII Mini; kawalLM juga melewatkannya.
7. **Jebakan kode transaksi 16 digit yang strukturnya valid sebagai NIK tidak ditandai oleh kawalLM, IndoPII Mini, maupun Redakta.** Itu benar untuk kalimat ini. Tapi artinya juga, kalau NIK asli ditulis dalam konteks "kode", mesin bisa saja melewatkannya. Ini perlu diuji terpisah.

## Batasan, dibaca sebelum mengutip angka

- **Dataset v0 dibuat oleh generator proyek ini sendiri dan belum dicek manusia.** Pengacau kapitalisasi acak juga buatan proyek ini, jadi perbaikan `rapikan_kapital` bisa terlalu cocok dengan pengacau sendiri. Di teks WA nyata, nama lebih sering huruf kecil semua atau kapital semua daripada acak per huruf. Angka −38% harus diuji ulang di IndoPII-Bench dan di set yang dicek manusia sebelum diklaim.
- **IndoPII Mini dilatih dengan data sintetis buatan LLM, mirip gaya dataset v0.** Recall 97%-nya di sini kemungkinan lebih tinggi daripada di teks nyata. Kartu modelnya sendiri melaporkan F1 turun ke 0,737 di teks nyata.
- **20 kalimat sulit ditulis oleh pihak yang sama yang menulis skrip uji**, sebelum hasil dilihat. Jumlahnya terlalu kecil untuk angka yang bisa digeneralisasi.
- **Label emas 20 kalimat belum mencakup tempat dan tanggal lahir.** Di `surat-03`, IndoPII Mini dan Redakta menandai "Medan 14-07-1988" dan itu terhitung salah deteksi, padahal tanggal lahir termasuk data pribadi. Yang perlu diperbaiki label emasnya, bukan modelnya.
- **Salah deteksi Presidio dihitung per span**, termasuk tanggal dan lokasi umum. Sebagian mungkin tidak berbahaya, tapi tetap merusak teks untuk agen.
- **Waktu diukur di CPU laptop** (ms per dokumen, setelah pemanasan) dan hanya kasar.

## Langkah berikutnya

- Jalankan semua mesin di IndoPII-Bench, supaya tidak dituduh memilih data yang menguntungkan.
- Perbaiki generator untuk kasus tepi yang belum ada di v0:
  - alamat parsial dan huruf kecil
  - plat huruf kecil tanpa spasi
  - telepon rumah
  - nama dengan "bin"/"binti"
  - NIK salah ketik
  - nama yang diulang
  - pengecoh di tengah paragraf
- Tambah label tempat dan tanggal lahir.
- Cek manusia 150 dokumen (minggu 5).
- Bandingkan `rapikan_kapital` dengan alternatif yang tidak bergantung pada pengacau sendiri, misalnya menjalankan model dua kali di teks asli dan versi huruf kecil.
