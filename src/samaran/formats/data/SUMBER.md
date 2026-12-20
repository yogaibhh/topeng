# Sumber dan Lisensi Data Wilayah (`wilayah.csv`)

## Ringkasan

- **Berkas:** `src/samaran/formats/data/wilayah.csv`
- **Isi:** 7.837 baris data (+ 1 baris header `kode,nama`), terdiri atas:
  - 38 provinsi (kode 2 digit)
  - 514 kabupaten/kota (kode 4 digit: 416 kabupaten + 98 kota)
  - 7.285 kecamatan (kode 6 digit)
- **Format:** CSV UTF-8, kolom `kode,nama`, kode tanpa pemisah titik (mengikuti konvensi 6 digit awal NIK).
- **Acuan regulasi resmi:** Keputusan Menteri Dalam Negeri (Kepmendagri) Nomor 300.2.2-2138 Tahun 2025 tentang Pemberian dan Pemutakhiran Kode, Data Wilayah Administrasi Pemerintahan, dan Pulau (sebagaimana diubah sebagian oleh Kepmendagri Nomor 300.2.2-2430 Tahun 2025 untuk data pulau).

## Sumber Dataset Terbuka

- **Repositori:** [`cahyadsn/wilayah`](https://github.com/cahyadsn/wilayah)
- **Berkas asal:** `db/wilayah.sql`
- **Commit yang diambil:** `9234574b241218d2f6063bfa3893da9e5239d8d3` (18 Desember 2026)
- **Perubahan yang dilakukan:** Diekstrak hanya tingkat provinsi (2 digit), kabupaten/kota (4 digit), dan kecamatan (6 digit); tingkat kelurahan/desa (10 digit) dibuang; tanda titik pada kode dihapus; diurutkan berdasarkan `kode` dan disimpan sebagai CSV.

## Lisensi

Dataset asal dari `cahyadsn/wilayah` berlisensi **MIT License**, yang mengizinkan penggunaan, modifikasi, dan redistribusi di dalam repositori berlisensi Apache-2.0 ini dengan menyertakan pemberitahuan hak cipta dan izin MIT berikut:

```text
MIT License

Copyright (c) 2017-2025 Cahya DSN

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
