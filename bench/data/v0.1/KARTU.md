# Kartu Dataset — Topeng Benchmark v0.1

## Ringkasan

- **Berkas:** `bench/data/v0.1/dokumen.jsonl`
- **Versi:** `v0.1` (sintetis penuh, **belum dicek manusia**; perluasan kasus tepi dari temuan evaluasi v0)
- **Jumlah dokumen:** 600 dokumen (150 per genre; 74 dokumen bersih tanpa data pribadi / 12,3%)
- **Jumlah entitas utama (`entitas`):** 2.005 span pada 8 jenis `EntityType`
- **Jumlah entitas tambahan (`entitas_lain`):** 120 span (`TEMPAT_LAHIR`: 60, `TGL_LAHIR`: 60)
- **Lisensi dataset:** [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)
- **Kode generator:** Apache-2.0 (`bench/generator/`); data kode wilayah acuan berlisensi MIT (`src/topeng/formats/data/SUMBER.md`).

## Cara Pembuatan

Dibangkitkan secara deterministik dari nol (tanpa data asli warga atau kantor) dengan perintah:

```sh
python -m bench.generator.dokumen --n-per-genre 150 --seed 2027 --out bench/data/v0.1/dokumen.jsonl
```

Dataset `v0.1` memperluas `v0` (yang dipertahankan utuh di `bench/data/v0/`) dengan 160 template (40 per genre, termasuk 4 template bersih tanpa slot per genre) dan 8 tambahan kasus tepi berdasarkan temuan minggu 1:

1. **Alamat parsial dan huruf kecil** (gang/RT/RW/kelurahan, terutama di genre `wa`): 78 parsial, 53 huruf kecil.
2. **Plat nomor huruf kecil tanpa spasi** (mis. `d4521abc`): 32 span.
3. **Telepon rumah** (`021-7654321`, `(022) 2501234`, berlabel `HP`): 82 span.
4. **Nama berpola `bin`/`binti` serta kapitalisasi realistis:** 113 nama `bin`/`binti`; pengacau kapitalisasi nama didominasi huruf kecil semua (63) dan kapital semua (68), sedangkan kapital acak per huruf diturunkan (16).
5. **NIK salah ketik 15 digit** (1 digit hilang, tetap berlabel `NIK` dengan penanda `"rusak": true`): 21 span.
6. **Pengulangan nama orang yang sama dalam satu dokumen:** 78 dokumen.
7. **Pengecoh 16 digit di tengah paragraf** (bukan hanya awal/akhir, tanpa label): 50 dari 115 dokumen berpengecoh.
8. **Label baru `TEMPAT_LAHIR` dan `TGL_LAHIR`** di kolom terpisah `entitas_lain` (konsisten dengan kode wilayah dan tanggal lahir NIK pada dokumen yang sama): masing-masing 60 span.

## Skema JSONL

Setiap baris memuat:
- `id`, `genre`, `teks`, `entitas` (`start`, `end`, `type`, `nilai`, opsional `"rusak": true` untuk NIK 15 digit),
- `entitas_lain` (`start`, `end`, `type` in `{"TEMPAT_LAHIR", "TGL_LAHIR"}`, `nilai`),
- `pengacau` (daftar nama pengacau yang benar-benar mengubah dokumen).

Seluruh indeks `start` (inklusif) dan `end` (eksklusif) mengikuti `topeng.types.Span` sehingga `teks[start:end] == nilai` berlaku untuk semua item di `entitas` maupun `entitas_lain`, tanpa tumpang-tindih.

## Statistik Dataset v0.1 (seed 2027)

### Jumlah dokumen per genre

| Genre | Total dokumen | Dokumen bersih (`entitas == []`) | Total span `entitas` |
| --- | ---: | ---: | ---: |
| `wa` | 150 | 19 | 401 |
| `pengaduan` | 150 | 17 | 429 |
| `surat` | 150 | 15 | 583 |
| `notulen` | 150 | 23 | 592 |
| **Total** | **600** | **74 (12,3%)** | **2.005** |

### Jumlah entitas per jenis

| Kolom | Jenis | Jumlah |
| --- | --- | ---: |
| `entitas` | `NAMA` | 829 |
| `entitas` | `HP` (termasuk 82 telepon rumah) | 280 |
| `entitas` | `ALAMAT` (termasuk 78 parsial, 53 huruf kecil) | 238 |
| `entitas` | `NIK` (termasuk 21 `"rusak": true` 15 digit) | 226 |
| `entitas` | `NIP` | 141 |
| `entitas` | `JKN` | 101 |
| `entitas` | `PLAT` (termasuk 32 rapat huruf kecil) | 96 |
| `entitas` | `NPWP` | 94 |
| **Subtotal `entitas`** | | **2.005** |
| `entitas_lain` | `TEMPAT_LAHIR` | 60 |
| `entitas_lain` | `TGL_LAHIR` | 60 |
| **Subtotal `entitas_lain`** | | **120** |

### Pengacau yang diterapkan

| Nama pengacau | Dokumen terdampak |
| --- | ---: |
| `kapital_acak_nama` | 121 |
| `salah_ketik` | 117 |
| `pengecoh_16_digit` (50 di tengah paragraf) | 115 |
| `pisah_nomor` | 76 |
| `panjangkan_huruf` | 69 |
| `karakter_tak_terlihat` | 62 |
| `nik_salah_ketik` | 21 |
| *(tanpa pengacau)* | 265 |

## Batasan

- **Belum dicek manusia:** seluruh label dihasilkan otomatis oleh generator; tinjauan manusia 150 dokumen direncanakan pada tahap evaluasi berikutnya.
- **Evaluasi dengan `run.py`:** `bench/kalimat_sulit/run.py` hanya menilai kolom `entitas`, sehingga deteksi model terhadap `TEMPAT_LAHIR` dan `TGL_LAHIR` di `entitas_lain` ikut tercatat sebagai salah deteksi pada laporan otomatis.
- **Variasi bahasa tetap berbasis template:** meski sudah diperluas ke 160 template dan kasus tepi yang lebih sulit, struktur sintaksis masih kurang beragam dibanding korpus lapangan nyata dan belum mencakup bahasa daerah.
