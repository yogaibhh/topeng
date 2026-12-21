# Uji utilitas agen: teks asli vs samaran kotak vs samaran berguna

20 Desember 2026. Evaluasi dijalankan dengan `bench/run_agent.py` pada 50 tugas (`bench/tasks/tugas_v0.jsonl`) di atas `bench/data/v0.1/dokumen.jsonl`. Penyamaran memakai label emas dan `topeng.pseudonym.terapkan` (satu `PetaSesi` per tugas, acuan tanggal `2026-12-20`) agar yang diukur murni efek mode penyamaran, terpisah dari galat detektor.

- **Mode `asli`:** teks sintetis tanpa penyamaran.
- **Mode `kotak`:** seluruh entitas diganti penanda kotak (`NIK_1`, `WARGA_1`, `ALAMAT_1`, dst.).
- **Mode `berguna`:** `NIK` dan `NAMA` memakai `Mode.BERGUNA` (mempertahankan kabupaten, kelompok umur, dan jenis kelamin pada NIK; mempertahankan jenis kelamin dan jumlah kata pada nama); entitas lain memakai `Mode.KOTAK`.

## Hasil: OracleKlien (batas atas terprogram)

| Jenis tugas | Jumlah | Asli | Samaran kotak | Samaran berguna | Selisih (berguna − kotak) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `agregat_nik` | 15 | 15/15 (100%) | 0/15 (0%) | 15/15 (100%) | +100% |
| `kelompok_kabupaten` | 8 | 8/8 (100%) | 0/8 (0%) | 8/8 (100%) | +100% |
| `orang_unik` | 10 | 10/10 (100%) | 7/10 (70%) | 10/10 (100%) | +30% |
| `ringkasan_tanpa_nama` | 9 | 9/9 (100%) | 9/9 (100%) | 9/9 (100%) | +0% |
| `kontrol` | 8 | 8/8 (100%) | 8/8 (100%) | 8/8 (100%) | +0% |
| **Total** | **50** | **50/50 (100%)** | **24/50 (48%)** | **50/50 (100%)** | **+52%** |

## Hasil: Gemini (gemini-3.5-flash-lite)

| Jenis tugas | Jumlah | Asli | Samaran kotak | Samaran berguna | Selisih (berguna − kotak) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `agregat_nik` | 15 | 11/15 (73%) | 0/15 (0%) | 12/15 (80%) | +80% |
| `kelompok_kabupaten` | 8 | 7/8 (88%) | 0/8 (0%) | 5/8 (62%) | +62% |
| `orang_unik` | 10 | 8/10 (80%) | 7/10 (70%) | 9/10 (90%) | +20% |
| `ringkasan_tanpa_nama` | 9 | 9/9 (100%) | 9/9 (100%) | 8/9 (89%) | -11% |
| `kontrol` | 8 | 8/8 (100%) | 8/8 (100%) | 8/8 (100%) | +0% |
| **Total** | **50** | **43/50 (86%)** | **24/50 (48%)** | **42/50 (84%)** | **+36%** |

## Klien LLM lain & perkiraan biaya API berbayar

- **Ollama lokal:** tidak terpasang / tidak berjalan di laptop ini (`ollama` tidak ditemukan). Kelas `OllamaKlien` sudah siap pakai di `bench/agen/klien.py`.
- **Perkiraan beban 50 tugas × 3 mode (150 panggilan):** 314,940 karakter input (~89,983 token input pada rasio ~3,5 kar/token) + ~9,000 token output (~60 token/jawaban).
  - Kelas kecil/cepat (mis. Claude Haiku / GPT-4o-mini / Gemini Flash): perkiraan **~USD $0.0337** (ilustratif; cek tarif resmi penyedia sebelum berjalan).
  - Kelas menengah (mis. Claude Sonnet / GPT-4o): perkiraan **~USD $0.4049** (ilustratif; cek tarif resmi penyedia sebelum berjalan).
- **LLM sungguhan yang dijalankan:** Gemini (gemini-3.5-flash-lite). Prompt-nya diberi `petunjuk_llm()` (struktur NIK, tanggal acuan, nama kabupaten/kota untuk kode yang muncul, format jawaban), sama di ketiga mode.
- `PaidAPIKlien` tetap dinonaktifkan; Gemini hanya dipanggil kalau `--gemini-model` diisi.

## Contoh satu tugas di tiga mode (`tugas-01`)

- **Jenis:** `agregat_nik`
- **Pertanyaan:** Berapa pelapor (berdasarkan NIK) perempuan berumur 60 tahun ke atas pada dokumen-dokumen berikut?
- **Jawaban benar:** `2` (dihitung dari label emas + `parse_nik`, acuan `2026-12-20`)
- **Dokumen contoh yang ditampilkan:** 2 dokumen pertama dari 8 dokumen (`surat-093`, `surat-113`)

### Mode `asli`

- **Jawaban OracleKlien (batas atas terprogram):** `2` (BENAR)
- **Jawaban Gemini (gemini-3.5-flash-lite):** `Untuk menghitung jumlah pelapor perempuan berumur 60 tahun ke atas berdasarkan tanggal acuan 2026-12-20: 1. **Dian Pratama** ([surat-093]) - NIK: '7204075004554557' - Jenis kelamin: Perempuan (tanggal lahir 50, yaitu 10 + 40) - Tanggal lahir: 10 April 1955 - Umur pada 2026-12-20: 71 tahun (memenuhi ` (BENAR)

- `[surat-093]` Nomor: 440/104/Dinkes/IX/2026 Perihal: Rekomendasi Aktivasi Kepesertaan JKN  Berdasarkan hasil verifikasi data sosial bulan berjalan terhadap 312 usulan warga, bersama ini direkomendasikan pengaktifan kepesertaan JKN bagi Dian Pratama (NIK 7204075004554557, nomor kartu JKN 0007385506729) yang bertempat tinggal di Jl. Kutilang Raya No. 31, RT 004/RW 007, Desa Taman Rahayu, Kec. Baolan, Kabupaten Toli-Toli, Sulawesi Tengah. Nomor VA pembayaran 3201030420264772 telah diterima. Pejabat pemeriksa: Bambang Maulana, NIP 199404272015061033.
- `[surat-113]` Nomor: 900/274/BPKAD/VIII/2026 Perihal: Konfirmasi Data Penerima Honorarium  Dalam rangka tertib administrasi keuangan daerah semester II, mohon verifikasi kesesuaian NPWP 32122502​04905964 dan NIK 5108045605551019 atas nama narasumber Fitri. Apabila terdapat perbedaan data identitas, harap melapor ke Subbagian Keuangan atau menghubungi nomor koordinasi +6281692862810.

### Mode `kotak`

- **Jawaban OracleKlien (batas atas terprogram):** `TIDAK_DIKETAHUI` (SALAH)
- **Jawaban Gemini (gemini-3.5-flash-lite):** `Untuk menghitung jumlah pelapor (berdasarkan NIK) perempuan yang berumur 60 tahun ke atas pada tanggal acuan 2026-12-20, kita analisis NIK yang valid sebagai berikut: - NIK yang bukan NIK (nomor rekening, VA, NPWP, nomor referensi) diabaikan. - Format tanggal lahir dalam NIK: DDMMYY (untuk perempuan` (SALAH)

- `[surat-093]` Nomor: 440/104/Dinkes/IX/2026 Perihal: Rekomendasi Aktivasi Kepesertaan JKN  Berdasarkan hasil verifikasi data sosial bulan berjalan terhadap 312 usulan warga, bersama ini direkomendasikan pengaktifan kepesertaan JKN bagi WARGA_1 (NIK NIK_1, nomor kartu JKN JKN_1) yang bertempat tinggal di ALAMAT_1. Nomor VA pembayaran 3201030420264772 telah diterima. Pejabat pemeriksa: WARGA_2, NIP NIP_1.
- `[surat-113]` Nomor: 900/274/BPKAD/VIII/2026 Perihal: Konfirmasi Data Penerima Honorarium  Dalam rangka tertib administrasi keuangan daerah semester II, mohon verifikasi kesesuaian NPWP NPWP_1 dan NIK NIK_2 atas nama narasumber WARGA_3. Apabila terdapat perbedaan data identitas, harap melapor ke Subbagian Keuangan atau menghubungi nomor koordinasi HP_1.

### Mode `berguna`

- **Jawaban OracleKlien (batas atas terprogram):** `2` (BENAR)
- **Jawaban Gemini (gemini-3.5-flash-lite):** `Untuk menentukan jumlah perempuan berumur 60 tahun ke atas pada tanggal acuan **2026-12-20**, kita analisis NIK yang valid dari dokumen-dokumen yang ada: 1. **Citra Safitri**: NIK '7204104607491682' - Tanggal lahir: DD = 46 - 40 = 06, MM = 07, YY = 49 (1949). - Tanggal lahir lengkap: 06-07-1949. - U` (BENAR)

- `[surat-093]` Nomor: 440/104/Dinkes/IX/2026 Perihal: Rekomendasi Aktivasi Kepesertaan JKN  Berdasarkan hasil verifikasi data sosial bulan berjalan terhadap 312 usulan warga, bersama ini direkomendasikan pengaktifan kepesertaan JKN bagi Citra Safitri (NIK 7204104607491682, nomor kartu JKN JKN_1) yang bertempat tinggal di ALAMAT_1. Nomor VA pembayaran 3201030420264772 telah diterima. Pejabat pemeriksa: Yusuf Purnomo, NIP NIP_1.
- `[surat-113]` Nomor: 900/274/BPKAD/VIII/2026 Perihal: Konfirmasi Data Penerima Honorarium  Dalam rangka tertib administrasi keuangan daerah semester II, mohon verifikasi kesesuaian NPWP NPWP_1 dan NIK 5108084612539381 atas nama narasumber Nadia. Apabila terdapat perbedaan data identitas, harap melapor ke Subbagian Keuangan atau menghubungi nomor koordinasi HP_1.

## Temuan audit penyamaran & keterbatasan

- **Kebocoran nilai asli pada teks tersamar (50 tugas × 2 mode):** 0 kasus.
- **Uji `kembalikan()` ke teks asli:** mode `kotak` berbeda kapitalisasi saja pada 13 dokumen (0 perbedaan substantif); mode `berguna` berbeda pada 0 dokumen (0 perbedaan substantif).
  - **Kapitalisasi di samaran kotak:** bila nama yang sama muncul dengan kapitalisasi berbeda dalam satu sesi (mis. `Satria Prakoso` dan `satria prakoso` pada `surat-115`), keduanya mendapat label yang sama (`WARGA_1`) supaya agen tahu itu satu orang; akibatnya `kembalikan()` memulihkan kemunculan kedua dengan kapitalisasi kemunculan pertama. Samaran berguna untuk nama mengikuti kapitalisasi tiap kemunculan dan dikembalikan persis (diperbaiki di `topeng.pseudonym`).
- **Coreference nama lengkap vs panggilan 1 kata (`orang_unik`):** pada `Mode.KOTAK`, nama lengkap dan panggilan 1 kata (mis. `Galih Miftah Wibowo` lalu `Galih`) tetap mendapat label terpisah (`WARGA_1` vs `WARGA_2`) agar `kembalikan()` tetap akurat. Pada `Mode.BERGUNA`, `PetaSesi` dan `_PembuatBerguna` kini menautkan panggilan 1 kata ke nama lengkap secara dua arah apabila rujukannya tunggal dan tidak ambigu, sekaligus menghindari bentrok nama depan palsu antar-orang berbeda — sambil mempertahankan `kembalikan()` yang persis.
- **Diperbaiki setelah putaran pertama uji ini:** (1) samaran nama 1 kata bertabrakan dengan teks biasa (`Jl. Ahmad Dahlan` menjadi `Jl. Yudi Dahlan` saat `kembalikan()`); samaran baru kini tidak memakai kata dari teks biasa sesi, dan samaran lama yang belakangan muncul di teks biasa ditandai `bentrok` dengan peringatan. (2) Kata sesudah `bin`/`binti` kini diambil dari nama laki-laki.
- **`OracleKlien` adalah batas atas terprogram, bukan LLM nyata:** akurasi LLM nyata kemungkinan lebih rendah dari Oracle karena LLM dapat salah menghitung umur dari digit DDMMYY atau gagal menjumlahkan banyak dokumen. Evaluasi dengan LLM lokal/berbayar tetap diperlukan.
- **Evaluasi memakai label emas:** mengukur efek penyamaran murni; pada pemakaian nyata, galat detektor juga akan memengaruhi utilitas.
