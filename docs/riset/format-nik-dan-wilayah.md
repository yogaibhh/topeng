# Riset Dasar Resmi: Struktur NIK, Kode Wilayah, dan Pengenal Indonesia

Tanggal verifikasi: 20 Desember 2026.

Dokumen ini merangkum dasar hukum resmi dan spesifikasi teknis untuk pengenal data pribadi Indonesia yang digunakan oleh generator data sintetis dan modul format `samaran`. Setiap fakta dibedakan secara tegas antara **terverifikasi dari naskah/portal resmi** (JDIH BPK, dokumen resmi OECD/DJP, naskah peraturan PDF) dan **sumber sekunder / media / belum terverifikasi**.

---

## 1. Struktur NIK (Nomor Induk Kependudukan)

### 1.1 Dasar hukum terverifikasi dari sumber resmi

| Peraturan | Status | Ringkasan ketentuan terkait NIK | Sumber resmi |
| --- | --- | --- | --- |
| **UU No. 23 Tahun 2006** tentang Administrasi Kependudukan | Berlaku (diubah oleh UU 24/2013) | Payung hukum nasional Administrasi Kependudukan, mendefinisikan NIK sebagai nomor identitas penduduk yang unik/khas, tunggal, dan melekat. | [JDIH BPK â€” UU 23/2006](https://peraturan.bpk.go.id/Details/40202/uu-no-23-tahun-2006) |
| **UU No. 24 Tahun 2013** tentang Perubahan atas UU No. 23 Tahun 2006 | Berlaku | Mengubah beberapa ketentuan Adminduk, termasuk penguatan NIK sebagai nomor identitas tunggal untuk semua urusan pelayanan publik. | [JDIH BPK â€” UU 24/2013](https://peraturan.bpk.go.id/Details/38985/uu-no-24-tahun-2013) |
| **PP No. 37 Tahun 2007** (jo. PP No. 102 Tahun 2012) tentang Pelaksanaan UU 23/2006 | **Dicabut** oleh PP 40/2019 | Peraturan pelaksana awal yang mengatur struktur NIK 16 digit (digantikan PP 40/2019). | [JDIH BPK â€” PP 37/2007](https://peraturan.bpk.go.id/Details/4759/pp-no-37-tahun-2007) |
| **PP No. 40 Tahun 2019** tentang Pelaksanaan UU 23/2006 sebagaimana diubah UU 24/2013 | **Berlaku** | **Dasar hukum utama struktur NIK 16 digit saat ini** (Bab III, Pasal 30â€“32; diverifikasi langsung dari naskah PDF resmi di JDIH BPK). | [JDIH BPK â€” PP 40/2019](https://peraturan.bpk.go.id/Details/108801/pp-no-40-tahun-2019) |
| **Permendagri No. 95 Tahun 2019** tentang Sistem Informasi Administrasi Kependudukan (SIAK) | Berlaku | Peraturan teknis Kemendagri tentang pengelolaan SIAK sebagai sistem pemroses NIK. Rincian pasal mengenai penomoran urut NIK di dalam naskah ini **belum terverifikasi** secara langsung. | [JDIH BPK â€” Permendagri 95/2019](https://peraturan.bpk.go.id/Details/138603/permendagri-no-95-tahun-2019) |

> **Catatan tentang Perpres/Permendagri:** Struktur 16 digit NIK beserta aturan penambahan angka 40 untuk perempuan diatur pada tingkat **Peraturan Pemerintah** (PP No. 40 Tahun 2019, Pasal 31â€“32), bukan sekadar Permendagri atau Perpres. Pasal 31 ayat (7) PP 40/2019 mendelegasikan tata cara penerbitan NIK lebih lanjut ke Peraturan Menteri (Permendagri). Peraturan Presiden khusus yang mengatur struktur digit NIK tidak ditemukan; Perpres terkait persyaratan dan tata cara pendaftaran penduduk dan pencatatan sipil (seperti Perpres No. 96 Tahun 2018) belum diperiksa batang tubuhnya (**belum terverifikasi** apakah memuat ulang struktur 16 digit).

### 1.2 Rincian struktur 16 digit NIK (terverifikasi dari PDF resmi PP No. 40 Tahun 2019)

Berdasarkan **Pasal 30 ayat (1)â€“(2) PP No. 40 Tahun 2019**:
- NIK merupakan nomor identitas tunggal untuk semua urusan pelayanan publik.
- NIK berlaku seumur hidup dan selamanya, **tidak berubah, dan tidak mengikuti perubahan domisili**.

Berdasarkan **Pasal 31 ayat (1)â€“(2) PP No. 40 Tahun 2019** (penduduk di dalam wilayah NKRI):
1. **6 digit pertama (`PPKKCC`):** kode wilayah provinsi (2 digit), kabupaten/kota (2 digit), dan kecamatan (2 digit) tempat tinggal pada saat mendaftar.
2. **6 digit kedua (`DDMMYY`):** tanggal, bulan, dan tahun kelahiran; **khusus untuk perempuan tanggal lahirnya ditambah angka 40** (sehingga rentang hari laki-laki `01`â€“`31` dan perempuan `41`â€“`71`).
3. **4 digit terakhir (`NNNN`):** nomor urut penerbitan NIK yang diproses secara otomatis oleh SIAK.
4. Posisi 16 digit diletakkan secara mendatar.

Berdasarkan **Pasal 32 ayat (3) PP No. 40 Tahun 2019** (kasus khusus WNI di luar negeri yang belum memiliki NIK):
- 6 digit pertama terdiri atas: 2 digit angka `99`, 3 digit kode negara, dan 1 digit kode Perwakilan RI.
- 6 digit kedua dan 4 digit terakhir mengikuti aturan yang sama dengan Pasal 31 ayat (1).

### 1.3 Catatan implementasi dan hal yang berasal dari media / belum terverifikasi

- **Nomor urut dimulai dari `0001` (bukan `0000`):** disebutkan luas di portal Dukcapil daerah dan media (misalnya artikel [detik](https://news.detik.com/berita/d-8191210/mengenal-struktur-nik-ktp-dan-arti-di-balik-16-digit-kodenya)), konsisten dengan praktik SIAK, namun batasan eksplisit `>= 0001` tidak tertulis di Pasal 31 PP 40/2019 (**belum terverifikasi** pada naskah teknis SIAK/Permendagri). Dalam `samaran`, nomor urut `0000` ditolak sesuai spesifikasi proyek.
- **Urutan tanggal `DDMMYY`:** PP 40/2019 Pasal 31 ayat (1) huruf b menyebut "tanggal, bulan, dan tahun kelahiran" (berurutan DD, MM, YY). Penjelasan bahwa tahun diambil 2 digit terakhir dan format nol-di-depan (`01`â€“`31`, `01`â€“`12`) dikonfirmasi dari contoh-contoh resmi Dukcapil daerah dan media.
- **Kode wilayah historis / pemekaran:** karena NIK tidak berubah meski ada pemekaran daerah (Pasal 30 ayat (2) PP 40/2019), penduduk yang terdaftar sebelum pemekaran (misalnya sebelum pembentukan 4 provinsi baru Papua `93`â€“`96` tahun 2022) dapat memiliki NIK sah dengan kode wilayah lama yang tidak lagi muncul di Kepmendagri terbaru. Modul `topeng.formats.wilayah` saat ini memuat daftar Kepmendagri terbaru (2025); pengecekan kode historis menjadi catatan pengembangan berikutnya.
- **NIK WNI luar negeri (`99xxxx`):** belum dimuat di `wilayah.csv` karena daftar kode negara/perwakilan Kemlu untuk SIAK belum tersedia dalam dataset wilayah Kemendagri.

---

## 2. Daftar Kode Wilayah Kemendagri dan Dataset Terbuka

### 2.1 Dasar hukum kode wilayah (terverifikasi di JDIH BPK)

Kode 6 digit pertama NIK mengacu pada kode wilayah administrasi pemerintahan yang ditetapkan Menteri Dalam Negeri:

| Peraturan | Status | Cakupan / Keterangan | Sumber resmi |
| --- | --- | --- | --- |
| **Permendagri No. 58 Tahun 2021** tentang Kode, Data Wilayah Administrasi Pemerintahan, dan Pulau | Berlaku (payung Permendagri) | Menggantikan Permendagri No. 137 Tahun 2017 jo. Permendagri No. 72 Tahun 2019. Pemutakhiran berkala berikutnya ditetapkan lewat Kepmendagri. | [JDIH BPK â€” Permendagri 58/2021](https://peraturan.bpk.go.id/Details/196233/permendagri-no-58-tahun-2021) |
| **Kepmendagri No. 050-145 Tahun 2022** & **Kepmendagri No. 100.1.1-6117 Tahun 2022** | Dicabut | Pemutakhiran kode wilayah tahun 2021â€“2022; telah dicabut oleh Kepmendagri 300.2.2-2138 Tahun 2025. Tautan langsung JDIH BPK untuk kedua Kepmendagri lama ini **belum terverifikasi**. | â€” |
| **Kepmendagri No. 300.2.2-2138 Tahun 2025** tentang Pemberian dan Pemutakhiran Kode, Data Wilayah Administrasi Pemerintahan, dan Pulau | Diubah sebagian oleh 300.2.2-2430/2025 | Pemutakhiran nasional terbaru setelah moratorium Pemilu/Pilkada 2024: **38 provinsi, 416 kabupaten, 98 kota (514 kab/kota), 7.285 kecamatan**. | [JDIH BPK â€” Kepmendagri 300.2.2-2138/2025](https://peraturan.bpk.go.id/Details/322942/keputusan-mendagri-no-nomor-30022-2138-tahun) |
| **Kepmendagri No. 300.2.2-2430 Tahun 2025** tentang Perubahan atas Kepmendagri No. 300.2.2-2138 Tahun 2025 | **Berlaku (terbaru)** | Penyesuaian data 4 pulau antara Provinsi Aceh dan Sumatera Utara (tidak mengubah daftar provinsi/kabupaten/kecamatan). | [JDIH BPK â€” Kepmendagri 300.2.2-2430/2025](https://peraturan.bpk.go.id/Details/322912/keputusan-mendagri-no-30022-2430-tahun-2025) |

> **Catatan tentang penulisan kode:** Di Kepmendagri, kode ditulis dengan pemisah titik (`PP.KK.CC`, misalnya `32.73.01` untuk Kecamatan Sukasari, Kota Bandung). Pada NIK dan `src/topeng/formats/data/wilayah.csv`, pemisah titik dihapus menjadi 2, 4, dan 6 digit rapat (`32`, `3273`, `327301`).

### 2.2 Dataset terbuka dan perbandingan lisensi

Verifikasi dilakukan langsung melalui GitHub API dan berkas `LICENSE` pada 20 Desember 2026:

| Repositori | Acuan Kepmendagri / Permendagri | Format | Lisensi (terverifikasi) | Kompatibel Apache-2.0? |
| --- | --- | --- | --- | --- |
| [`cahyadsn/wilayah`](https://github.com/cahyadsn/wilayah) | Kepmendagri No. 300.2.2-2138 & 300.2.2-2430 Tahun 2025 (38 prov, 514 kab/kota, 7.285 kec) | SQL (`db/wilayah.sql`) | **MIT License** (`Copyright (c) 2017-2025 Cahya DSN`) | **Ya** (dipakai di `samaran`) |
| [`vermaysha/database-wilayah-indonesia`](https://github.com/vermaysha/database-wilayah-indonesia) | Kepmendagri No. 100.1.1-6117 Tahun 2022 | SQL, SQLite3 | **MIT License** | Ya (lebih lama dari 2025) |
| [`edwardsamuel/Wilayah-Administratif-Indonesia`](https://github.com/edwardsamuel/Wilayah-Administratif-Indonesia) | Data wilayah hingga ~2022 | CSV, SQL | **MIT License** | Ya (tidak mutakhir) |
| [`kodewilayah/permendagri-72-2019`](https://github.com/kodewilayah/permendagri-72-2019) | Permendagri No. 72 Tahun 2019 | CSV | **CC0-1.0** | Ya (tidak mutakhir, belum 38 prov) |
| [`emsifa/api-wilayah-indonesia`](https://github.com/emsifa/api-wilayah-indonesia) | Data wilayah Indonesia (statis API) | JSON | **Tidak ada berkas lisensi (`None`)** | **Tidak jelas â€” dihindari** |

`topeng` menggunakan ekstrak 2, 4, dan 6 digit dari `cahyadsn/wilayah` (berlisensi MIT) dengan menyertakan atribusi dan teks lisensi MIT di `src/topeng/formats/data/SUMBER.md`.

---

## 3. Ringkasan Pengenal Lain

### 3.1 NPWP (15 digit dan 16 digit)

- **Dasar hukum terverifikasi dari sumber resmi:**
  - **UU No. 7 Tahun 2021** tentang Harmonisasi Peraturan Perpajakan (mengubah UU KUP, mengatur penggunaan NIK sebagai NPWP): [JDIH BPK â€” UU 7/2021](https://peraturan.bpk.go.id/Details/185162/uu-no-7-tahun-2021).
  - **PMK No. 112/PMK.03/2022** tentang NPWP bagi Wajib Pajak Orang Pribadi, Wajib Pajak Badan, dan Wajib Pajak Instansi Pemerintah (diverifikasi dari PDF resmi di JDIH BPK): [JDIH BPK â€” PMK 112/PMK.03/2022](https://peraturan.bpk.go.id/Details/217310/pmk-no-112pmk032022).
  - **PMK No. 136 Tahun 2023** tentang Perubahan atas PMK 112/PMK.03/2022 (memperpanjang batas implementasi penuh ke 1 Juli 2024): [JDIH BPK â€” PMK 136/2023](https://peraturan.bpk.go.id/Details/283367/pmk-no-136-tahun-2023).
  - **Dokumen OECD / DJP:** [OECD â€” Indonesia Tax Identification Numbers (PDF)](https://www.oecd.org/tax/automatic-exchange/crs-implementation-and-assistance/tax-identification-numbers/Indonesia-TIN.pdf) (diverifikasi langsung dari PDF).
- **Format terverifikasi (PMK 112/PMK.03/2022 Pasal 2, 3, 7, 10 & OECD PDF):**
  - **NPWP 16 digit (sejak 14 Juli 2022):**
    - Wajib Pajak Orang Pribadi Penduduk: menggunakan **NIK 16 digit**.
    - Wajib Pajak Orang Pribadi bukan Penduduk, Wajib Pajak Badan, dan Wajib Pajak Instansi Pemerintah: **16 digit** dari DJP; bagi yang sudah terdaftar sebelum 14 Juli 2022 dibentuk dengan menambahkan angka `0` di depan NPWP 15 digit lama (Pasal 7 ayat (2)).
  - **NPWP 15 digit (format lama, masih muncul di arsip/dokumen lama):**
    - Lazim ditulis `XX.XXX.XXX.X-XXX.XXX` (2 digit kode jenis wajib pajak, 6 digit nomor pokok, 1 digit cek, 3 digit kode KPP, 3 digit kode cabang).
- **Belum terverifikasi dari sumber resmi DJP:**
  - Daftar resmi dua digit awal kode jenis wajib pajak pada NPWP 15 digit (`01`â€“`03` badan, `04`/`06` pengusaha, `05` karyawan, `07`â€“`09` orang pribadi, `00` bendahara/instansi pemerintah â€” ini banyak beredar di artikel pajak/media dan pustaka terbuka, namun naskah peraturan DJP penetapannya **belum terverifikasi**).
  - Algoritma **check digit** (digit ke-9 pada NPWP 15 digit, misalnya varian Luhn yang dipakai di beberapa pustaka terbuka seperti `kawalLM`) **belum terverifikasi** ke spesifikasi resmi DJP.

### 3.2 Nomor Kartu JKN (BPJS Kesehatan)

- **Format umum:** **13 digit angka** (umumnya diawali nol seperti `000xxxxxxxxxx`), tercantum pada kartu fisik KIS dan kartu digital Mobile JKN.
- **Status verifikasi:**
  - Penggunaan **13 digit** pada kartu JKN/KIS tersebar luas di media, materi panduan rumah sakit/faskes, dan portal informasi (mis. [IDX Channel](https://www.idxchannel.com/milenomic/nomor-jkn-itu-yang-mana-2-cara-melihatnya-di-aplikasi-mobile-jkn-dengan-mudah/all), halaman panduan layanan BPJS Kesehatan dan faskes).
  - Peraturan BPJS Kesehatan yang secara eksplisit menetapkan spesifikasi struktur/digit internal nomor kartu 13 digit (serta apakah ada check digit atau kode segmen di dalamnya) **belum terverifikasi** dari naskah peraturan resmi.
  - Catatan kebijakan: secara operasional peserta JKN juga dapat berobat menggunakan NIK (integrasi identitas tunggal peserta JKN berdasarkan mandat UU No. 24 Tahun 2011 tentang BPJS).

### 3.3 Plat Nomor Kendaraan (NRKB / TNKB)

- **Dasar hukum terverifikasi dari sumber resmi:**
  - **Perpol No. 7 Tahun 2021** tentang Registrasi dan Identifikasi Kendaraan Bermotor (mencabut Perkap No. 4 Tahun 2006 dan Perkap No. 5 Tahun 2012; diverifikasi langsung dari PDF resmi di JDIH BPK): [JDIH BPK â€” Perpol 7/2021](https://peraturan.bpk.go.id/Details/225016/perpol-no-7-tahun-2021).
- **Struktur NRKB terverifikasi (Pasal 6 Perpol No. 7 Tahun 2021):**
  - Terdiri atas urutan: **(a) kode wilayah/kode registrasi**, **(b) nomor urut registrasi**, dan **(c) seri huruf**.
  - **Nomor urut registrasi:** 1 sampai 4 angka (`1`â€“`9999`), dialokasikan menurut jenis kendaraan (Pasal 6 ayat (5)).
  - **Seri huruf:** tanpa huruf, 1 huruf, 2 huruf, atau lebih dari 2 huruf (lazimnya 1â€“3 huruf; penambahan lebih dari 2 huruf ditetapkan dengan Keputusan Kapolda atas persetujuan Kakorlantas Polri, Pasal 6 ayat (6)â€“(7)).
  - **Kode wilayah:** 1â€“2 huruf (mis. `B` DKI Jakarta/sekitarnya, `D` Bandung, `L` Surabaya, `AB` DIY, `DK` Bali, `BK` Sumut, `DD` Sulsel, dll.).
- **Catatan verifikasi:** Pasal 6 ayat (8) menyatakan format lengkap kode wilayah, nomor urut, dan seri huruf dimuat dalam Lampiran Perpol No. 7 Tahun 2021. Salinan PDF di JDIH BPK (80 halaman) hanya memuat batang tubuh tanpa lampiran; sehingga daftar lengkap kode wilayah huruf dan alokasi rentang angka per jenis kendaraan di generator mengacu pada pengetahuan publik/media ([detikOto](https://oto.detik.com/tips-and-tricks/d-5789056/ini-arti-kode-angka-dan-huruf-di-pelat-nomor-kendaraan)) dan **Lampiran resmi Perpol 7/2021 belum terverifikasi langsung**.

### 3.4 Nomor HP (Seluler Indonesia)

- **Dasar hukum terverifikasi di JDIH BPK:**
  - **Permenkominfo No. 14 Tahun 2018** tentang Rencana Dasar Teknis (*Fundamental Technical Plan* / FTP) Telekomunikasi Nasional (menggantikan KM Perhubungan No. 4 Tahun 2001): [JDIH BPK â€” Permenkominfo 14/2018](https://peraturan.bpk.go.id/Details/149731/permenkominfo-no-14-tahun-2018).
- **Struktur umum:**
  - Kode negara ITU-T E.164 Indonesia: **`+62`** (atau `62`), awalan nasional **`0`**.
  - Nomor seluler (MSISDN) diawali **`08xx`** (nasional) atau **`+628xx`** / **`628xx`** (internasional), dengan panjang total lazim **10â€“13 digit** dalam format nasional `08...` (setara 9â€“12 digit setelah `62`).
  - Prefix 4 digit umum operator di Indonesia (mis. `0811`â€“`0813`, `0821`â€“`0823`, `0852`â€“`0853` Telkomsel; `0814`â€“`0816`, `0855`â€“`0858` Indosat; `0817`â€“`0819`, `0859`, `0877`â€“`0878` XL; `0831`â€“`0838` Axis; `0895`â€“`0899` Tri; `0881`â€“`0889` Smartfren).
- **Belum terverifikasi langsung:** tabel alokasi NDC (National Destination Code) per operator dan batas panjang digit minimum/maksimum di dalam Lampiran teknis PDF Permenkominfo 14/2018 belum dibuka dan diperiksa satu per satu (**belum terverifikasi** langsung dari lampiran peraturan).
