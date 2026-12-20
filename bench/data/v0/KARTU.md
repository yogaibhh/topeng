# Kartu Dataset — `samaran` Benchmark v0

## Ringkasan

- **Berkas:** `bench/data/v0/dokumen.jsonl`
- **Versi:** `v0` (sintetis penuh, **belum dicek manusia**)
- **Jumlah dokumen:** 600 dokumen (150 per genre; 59 dokumen bersih tanpa data pribadi / 9,8%)
- **Jumlah entitas berlabel:** 1.941 span pada 8 jenis `EntityType`
- **Lisensi dataset:** [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)
- **Kode generator:** Apache-2.0 (`bench/generator/`); data kode wilayah acuan berlisensi MIT (`src/samaran/formats/data/SUMBER.md`).

## Cara Pembuatan

Seluruh data dibangkitkan secara deterministik dari nol (tanpa menyalin data warga atau dokumen kantor nyata) dengan perintah:

```sh
python -m bench.generator.dokumen --n-per-genre 150 --seed 2026 --out bench/data/v0/dokumen.jsonl
```

1. **Template 4 genre (`bench/generator/template/{wa,pengaduan,surat,notulen}.txt`):** 30 template per genre (120 template total), masing-masing terdiri atas 27 template berslot dan 3 template bersih (10%) tanpa slot data pribadi. Template hanya memuat slot (`{NAMA}`, `{NAMA_P}`, `{NAMA_L}`, `{NIK}`, `{NPWP}`, `{JKN}`, `{PLAT}`, `{HP}`, `{ALAMAT}`, `{NIP}`); tidak ada nomor identitas yang ditulis manual di template. Genre `surat` dan `notulen` juga menyertakan teks bukan data pribadi (nomor surat dinas, alamat kantor pemerintah, angka statistik) untuk menguji salah deteksi.
2. **Pengisian entitas (`bench/generator/entitas.py` & `samaran.formats.nik`):** setiap slot diisi generator deterministik dengan konsistensi wilayah (kode kecamatan asli Kepmendagri 2025 dari `wilayah.csv` dipakai bersama oleh `NIK` dan `ALAMAT` dalam satu dokumen) dan konsistensi jenis kelamin antara nama, `NIK`, dan `NIP`. Semua kombinasi NIK lengkap, nama, nomor HP, NPWP, JKN, plat, dan nama jalan bersifat sintetis.
3. **Pengacau (`bench/generator/pengacau.py`):** teks diubah sesuai profil kebisingan per genre sambil menggeser seluruh indeks span secara eksak.

## Skema JSONL

Setiap baris pada `dokumen.jsonl` berbentuk objek JSON:

```json
{
  "id": "wa-001",
  "genre": "wa",
  "teks": "...",
  "entitas": [
    {"start": 67, "end": 79, "type": "NAMA", "nilai": "LINA MAULANA"}
  ],
  "pengacau": ["pisah_nomor", "kapital_acak_nama"]
}
```

- `start` (inklusif) dan `end` (eksklusif) mengikuti konvensi `samaran.types.Span`, sehingga selalu berlaku `teks[start:end] == nilai`.
- `type` mengikuti nilai enum `samaran.types.EntityType`.
- Karakter tak terlihat U+200B diserialisasi sebagai `\u200b` pada berkas JSONL agar terlihat saat inspeksi teks mentah, dan terurai menjadi karakter `\u200b` oleh `json.loads`.

## Statistik Dataset v0 (seed 2026)

### Jumlah dokumen per genre

| Genre | Total dokumen | Dokumen bersih (`entitas == []`) | Total span entitas |
| --- | ---: | ---: | ---: |
| `wa` | 150 | 16 | 393 |
| `pengaduan` | 150 | 12 | 398 |
| `surat` | 150 | 8 | 573 |
| `notulen` | 150 | 23 | 577 |
| **Total** | **600** | **59 (9,8%)** | **1.941** |

### Jumlah entitas per jenis

| Jenis (`EntityType`) | Jumlah |
| --- | ---: |
| `NAMA` | 755 |
| `ALAMAT` | 269 |
| `HP` | 245 |
| `NIK` | 225 |
| `NIP` | 157 |
| `NPWP` | 101 |
| `JKN` | 97 |
| `PLAT` | 92 |
| **Total** | **1.941** |

### Pengacau yang diterapkan

| Nama pengacau | Efek pada teks | Dokumen terdampak |
| --- | --- | ---: |
| `salah_ketik` | Tukar/hapus/gandakan huruf pada kata di luar entitas | 118 |
| `kapital_acak_nama` | Mengubah entitas `NAMA` menjadi huruf kecil, kapital semua, atau campuran | 107 |
| `pengecoh_16_digit` | Menambah angka 16 digit bukan NIK (rekening/VA/kode transaksi) tanpa label | 101 |
| `pisah_nomor` | Memisah digit `NIK`/`NPWP`/`JKN`/`NIP`/`HP` rapat dengan spasi, titik, atau `-` | 85 |
| `panjangkan_huruf` | Memanjangkan huruf terakhir kata di luar entitas (mis. `pakkk`) | 84 |
| `karakter_tak_terlihat` | Menyisipkan U+200B di tengah nomor identitas | 57 |
| *(tanpa pengacau)* | Dokumen dibiarkan utuh sebagai pembanding bersih | 291 |

Satu dokumen dapat menerima lebih dari satu pengacau sekaligus.

## Batasan dan Catatan

- **Belum dicek manusia:** `v0` adalah keluaran otomatis generator. Pengecekan manusia terhadap 150 dokumen (25%) dan perbaikan batas span direncanakan pada tahap `v0.1`.
- **Variasi kerangka terbatas:** seluruh 600 dokumen berasal dari 120 template dasar (30 per genre), sehingga keberagaman struktur kalimat masih lebih seragam daripada teks warga nyata.
- **Format alamat masih rapi:** `buat_alamat` selalu menghasilkan format lengkap dari `Jl.` sampai provinsi, sedangkan pada chat WhatsApp nyata alamat warga sering terpotong (misalnya hanya gang/RT/RW dan nama kelurahan) atau ditulis huruf kecil semua.
- **Pola tepi yang belum dicakup di v0:** NIK salah ketik menjadi 15 digit, plat nomor tanpa spasi huruf kecil (`d4521abc`), nomor telepon rumah (`021-...`), nama berpola `bin`/`binti`, serta nama berulang yang merujuk orang yang sama dalam satu dokumen.
- **Bukan data nyata:** seluruh identitas bersifat fiktif dan hanya untuk evaluasi deteksi serta penyamaran; tidak mencerminkan kepatuhan hukum UU 27/2022 secara otomatis.
