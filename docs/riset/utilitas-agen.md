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
| `orang_unik` | 10 | 10/10 (100%) | 7/10 (70%) | 7/10 (70%) | +0% |
| `ringkasan_tanpa_nama` | 9 | 9/9 (100%) | 9/9 (100%) | 9/9 (100%) | +0% |
| `kontrol` | 8 | 8/8 (100%) | 8/8 (100%) | 8/8 (100%) | +0% |
| **Total** | **50** | **50/50 (100%)** | **24/50 (48%)** | **47/50 (94%)** | **+46%** |

## Klien LLM lain & perkiraan biaya API berbayar

- **Ollama lokal:** tidak terpasang / tidak berjalan di laptop ini (`ollama` tidak ditemukan), sehingga hanya `OracleKlien` yang dijalankan. Kelas `OllamaKlien` sudah siap pakai di `bench/agen/klien.py`.
- **Perkiraan beban 50 tugas × 3 mode (150 panggilan):** 315,107 karakter input (~90,031 token input pada rasio ~3,5 kar/token) + ~9,000 token output (~60 token/jawaban).
  - Kelas kecil/cepat (mis. Claude Haiku / GPT-4o-mini / Gemini Flash): perkiraan **~USD $0.0338** (ilustratif; cek tarif resmi penyedia sebelum berjalan).
  - Kelas menengah (mis. Claude Sonnet / GPT-4o): perkiraan **~USD $0.4051** (ilustratif; cek tarif resmi penyedia sebelum berjalan).
- Tidak ada panggilan API berbayar yang dijalankan; `PaidAPIKlien` dinonaktifkan secara bawaan.

## Contoh satu tugas di tiga mode (`tugas-01`)

- **Jenis:** `agregat_nik`
- **Pertanyaan:** Berapa pelapor (berdasarkan NIK) perempuan berumur 60 tahun ke atas pada dokumen-dokumen berikut?
- **Jawaban benar:** `2` (dihitung dari label emas + `parse_nik`, acuan `2026-12-20`)
- **Dokumen contoh yang ditampilkan:** 2 dokumen pertama dari 8 dokumen (`surat-093`, `surat-113`)

### Mode `asli` — Jawaban Oracle: `2` (BENAR)

- `[surat-093]` Nomor: 440/104/Dinkes/IX/2026 Perihal: Rekomendasi Aktivasi Kepesertaan JKN  Berdasarkan hasil verifikasi data sosial bulan berjalan terhadap 312 usulan warga, bersama ini direkomendasikan pengaktifan kepesertaan JKN bagi Dian Pratama (NIK 7204075004554557, nomor kartu JKN 0007385506729) yang bertempat tinggal di Jl. Kutilang Raya No. 31, RT 004/RW 007, Desa Taman Rahayu, Kec. Baolan, Kabupaten Toli-Toli, Sulawesi Tengah. Nomor VA pembayaran 3201030420264772 telah diterima. Pejabat pemeriksa: Bambang Maulana, NIP 199404272015061033.
- `[surat-113]` Nomor: 900/274/BPKAD/VIII/2026 Perihal: Konfirmasi Data Penerima Honorarium  Dalam rangka tertib administrasi keuangan daerah semester II, mohon verifikasi kesesuaian NPWP 32122502​04905964 dan NIK 5108045605551019 atas nama narasumber Fitri. Apabila terdapat perbedaan data identitas, harap melapor ke Subbagian Keuangan atau menghubungi nomor koordinasi +6281692862810.

### Mode `kotak` — Jawaban Oracle: `TIDAK_DIKETAHUI` (SALAH)

- `[surat-093]` Nomor: 440/104/Dinkes/IX/2026 Perihal: Rekomendasi Aktivasi Kepesertaan JKN  Berdasarkan hasil verifikasi data sosial bulan berjalan terhadap 312 usulan warga, bersama ini direkomendasikan pengaktifan kepesertaan JKN bagi WARGA_1 (NIK NIK_1, nomor kartu JKN JKN_1) yang bertempat tinggal di ALAMAT_1. Nomor VA pembayaran 3201030420264772 telah diterima. Pejabat pemeriksa: WARGA_2, NIP NIP_1.
- `[surat-113]` Nomor: 900/274/BPKAD/VIII/2026 Perihal: Konfirmasi Data Penerima Honorarium  Dalam rangka tertib administrasi keuangan daerah semester II, mohon verifikasi kesesuaian NPWP NPWP_1 dan NIK NIK_2 atas nama narasumber WARGA_3. Apabila terdapat perbedaan data identitas, harap melapor ke Subbagian Keuangan atau menghubungi nomor koordinasi HP_1.

### Mode `berguna` — Jawaban Oracle: `2` (BENAR)

- `[surat-093]` Nomor: 440/104/Dinkes/IX/2026 Perihal: Rekomendasi Aktivasi Kepesertaan JKN  Berdasarkan hasil verifikasi data sosial bulan berjalan terhadap 312 usulan warga, bersama ini direkomendasikan pengaktifan kepesertaan JKN bagi Citra Safitri (NIK 7204104607491682, nomor kartu JKN JKN_1) yang bertempat tinggal di ALAMAT_1. Nomor VA pembayaran 3201030420264772 telah diterima. Pejabat pemeriksa: Yusuf Purnomo, NIP NIP_1.
- `[surat-113]` Nomor: 900/274/BPKAD/VIII/2026 Perihal: Konfirmasi Data Penerima Honorarium  Dalam rangka tertib administrasi keuangan daerah semester II, mohon verifikasi kesesuaian NPWP NPWP_1 dan NIK 5108084612539381 atas nama narasumber Murni. Apabila terdapat perbedaan data identitas, harap melapor ke Subbagian Keuangan atau menghubungi nomor koordinasi HP_1.

## Temuan audit penyamaran & keterbatasan

- **Kebocoran nilai asli pada teks tersamar (50 tugas × 2 mode):** 0 kasus.
- **Uji `kembalikan()` ke teks asli:** mode `kotak` berbeda kapitalisasi saja pada 13 dokumen (0 perbedaan substantif); mode `berguna` berbeda pada 14 dokumen (1 perbedaan substantif).
  - **Bug nyata pada `topeng.pseudonym.kembalikan()` / `samaran_nama()` (tidak diubah di branch ini):**
    - `tugas-50` (`berguna`, `surat-045`): nama samaran 1 kata bertabrakan dengan kata non-PII pada teks lain dalam sesi yang sama — `...tan Sipil, Jl. Ahmad Dahlan Kompleks Pemda Blok A. Untuk kep...` berubah menjadi `...tan Sipil, Jl. Yudi Dahlan Kompleks Pemda Blok A. Untuk kepe...` saat `kembalikan()`.
  - **Normalisasi kapitalisasi di `PetaSesi`:** bila nama yang sama muncul dua kali dengan kapitalisasi berbeda dalam satu sesi (mis. `Satria Prakoso` dan `satria prakoso` pada `surat-115`), `PetaSesi._ke_asli` hanya menyimpan bentuk pertama, sehingga `kembalikan()` memulihkan teks yang identik secara *case-insensitive* tetapi berbeda huruf besar/kecil pada kemunculan kedua.
- **Coreference nama lengkap vs panggilan 1 kata (`orang_unik`):** 3 dari 10 tugas `orang_unik` memuat dokumen dengan sebutan lengkap diikuti panggilan 1 kata (mis. `Astuti Indriani` lalu `Astuti`). Karena `PetaSesi` membuat kunci terpisah untuk string berbeda, baik mode `kotak` (`WARGA_1` vs `WARGA_2`) maupun `berguna` (dua nama palsu terpisah) kehilangan tautan identitas tersebut dan menghitung berlebih (+1 orang).
- **Gender nama ayah pada pola `binti` (`topeng.pseudonym.berguna.samaran_nama`):** kata sesudah `binti` diambil dari daftar nama belakang perempuan alih-alih nama laki-laki.
- **`OracleKlien` adalah batas atas terprogram, bukan LLM nyata:** akurasi LLM nyata kemungkinan lebih rendah dari Oracle karena LLM dapat salah menghitung umur dari digit DDMMYY atau gagal menjumlahkan banyak dokumen. Evaluasi dengan LLM lokal/berbayar tetap diperlukan.
- **Evaluasi memakai label emas:** mengukur efek penyamaran murni; pada pemakaian nyata, galat detektor juga akan memengaruhi utilitas.
