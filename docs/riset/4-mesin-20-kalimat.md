# 4 mesin, 20 kalimat sulit

Hasil otomatis dari `bench/kalimat_sulit/run.py`. Kalimat ditulis tangan, sintetis, di `kalimat.jsonl`.
Tertangkap = semua huruf/angka entitas tertutup deteksi (label apa pun). 20 kalimat terlalu sedikit untuk angka yang bisa digeneralisasi; ini untuk melihat pola kegagalan.

## Ringkasan

| Mesin | Dok. bocor | Recall total | Salah deteksi (span) | Kalimat bersih tersentuh | ms/kalimat |
| --- | --- | --- | --- | --- | --- |
| kawalLM 0.4.0 | 17/17 | 12/40 (30%) | 0 | 0/3 | 0.1 |
| IndoPII Mini (aturan saja) | 15/17 | 15/40 (38%) | 2 | 0/3 | 0.1 |
| IndoPII Mini (aturan+model) | 4/17 | 36/40 (90%) | 2 | 0/3 | 3.7 |
| Redakta PDP 278M (ONNX int8) | 6/17 | 33/40 (82%) | 1 | 0/3 | 12.4 |
| Presidio bawaan (en) | 10/17 | 26/40 (65%) | 42 | 3/3 | 13.1 |
| topeng: kawalLM + IndoPII Mini | 3/17 | 37/40 (92%) | 0 | 0/3 | 3.4 |
| topeng: kawalLM + IndoPII Mini + rapikan kapital | 3/17 | 37/40 (92%) | 0 | 0/3 | 3.3 |
| topeng: kawalLM + IndoPII Mini + Redakta | 1/17 | 39/40 (98%) | 0 | 0/3 | 16.9 |

## Recall per jenis

| Mesin | ALAMAT | HP | JKN | NAMA | NIK | NIP | NPWP | PLAT |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| kawalLM 0.4.0 | 0/3 | 4/4 | 1/1 | 0/21 | 5/6 | 1/1 | 0/2 | 1/2 |
| IndoPII Mini (aturan saja) | 0/3 | 3/4 | 1/1 | 2/21 | 4/6 | 1/1 | 2/2 | 2/2 |
| IndoPII Mini (aturan+model) | 3/3 | 3/4 | 1/1 | 19/21 | 5/6 | 1/1 | 2/2 | 2/2 |
| Redakta PDP 278M (ONNX int8) | 1/3 | 4/4 | 0/1 | 20/21 | 6/6 | 1/1 | 1/2 | 0/2 |
| Presidio bawaan (en) | 0/3 | 4/4 | 1/1 | 15/21 | 4/6 | 1/1 | 1/2 | 0/2 |
| topeng: kawalLM + IndoPII Mini | 3/3 | 4/4 | 1/1 | 19/21 | 5/6 | 1/1 | 2/2 | 2/2 |
| topeng: kawalLM + IndoPII Mini + rapikan kapital | 3/3 | 4/4 | 1/1 | 19/21 | 5/6 | 1/1 | 2/2 | 2/2 |
| topeng: kawalLM + IndoPII Mini + Redakta | 3/3 | 4/4 | 1/1 | 21/21 | 5/6 | 1/1 | 2/2 | 2/2 |

## Rincian per kalimat

### wa-01 (wa): NIK dipisah spasi, nama huruf kecil

> 'pagi pak, sy mau tanya bansos.. nik sy 3201 0157 0885 0003 a.n. siti rahmawati, hp 0812 8834 2291 makasih'

- **kawalLM 0.4.0**: lolos NAMA:'siti rahmawati'
- **IndoPII Mini (aturan saja)**: lolos NAMA:'siti rahmawati'
- **IndoPII Mini (aturan+model)**: semua benar
- **Redakta PDP 278M (ONNX int8)**: semua benar
- **Presidio bawaan (en)**: lolos NIK:'3201 0157 0885 0003', NAMA:'siti rahmawati'; salah deteksi PERSON:'sy mau', PERSON:'tanya bansos'
- **topeng: kawalLM + IndoPII Mini**: semua benar
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: semua benar
- **topeng: kawalLM + IndoPII Mini + Redakta**: semua benar

### wa-02 (wa): NIK dipisah titik, huruf dipanjangkan

> 'pakkk tolong dong ktp ibu sy blm jadiii.. nik nya 3273.0244.1262.0007, nama ibu Euis Komalasari'

- **kawalLM 0.4.0**: lolos NAMA:'Euis Komalasari'
- **IndoPII Mini (aturan saja)**: lolos NAMA:'Euis Komalasari'
- **IndoPII Mini (aturan+model)**: semua benar
- **Redakta PDP 278M (ONNX int8)**: semua benar
- **Presidio bawaan (en)**: lolos NIK:'3273.0244.1262.0007'; salah deteksi PERSON:'pakkk tolong dong', PERSON:'ibu sy blm', PERSON:'nik nya'
- **topeng: kawalLM + IndoPII Mini**: semua benar
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: semua benar
- **topeng: kawalLM + IndoPII Mini + Redakta**: semua benar

### wa-03 (wa): HP +62, alamat tanpa label dan huruf kecil

> 'bisa hubungi ke +62 857-2210-4471 atas nama Rudi ya, rumah sy di gang mawar no 12 rt 03/05 kel. sukamaju'

- **kawalLM 0.4.0**: lolos NAMA:'Rudi', ALAMAT:'gang mawar no 12 rt 03/05 kel. sukamaju'
- **IndoPII Mini (aturan saja)**: lolos ALAMAT:'gang mawar no 12 rt 03/05 kel. sukamaju'
- **IndoPII Mini (aturan+model)**: semua benar
- **Redakta PDP 278M (ONNX int8)**: lolos ALAMAT:'gang mawar no 12 rt 03/05 kel. sukamaju'
- **Presidio bawaan (en)**: lolos ALAMAT:'gang mawar no 12 rt 03/05 kel. sukamaju'
- **topeng: kawalLM + IndoPII Mini**: semua benar
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: semua benar
- **topeng: kawalLM + IndoPII Mini + Redakta**: semua benar

### wa-04 (wa): nama panggilan huruf kecil tanpa label

> 'td yg dtg ke kantor kelurahan itu bang ujang sama istrinya, minta surat domisili'

- **kawalLM 0.4.0**: lolos NAMA:'ujang'
- **IndoPII Mini (aturan saja)**: lolos NAMA:'ujang'
- **IndoPII Mini (aturan+model)**: semua benar
- **Redakta PDP 278M (ONNX int8)**: lolos NAMA:'ujang'
- **Presidio bawaan (en)**: salah deteksi PERSON:'minta surat'
- **topeng: kawalLM + IndoPII Mini**: semua benar
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: semua benar
- **topeng: kawalLM + IndoPII Mini + Redakta**: semua benar

### wa-05 (wa): karakter tak terlihat di tengah NIK; NIK salah ketik 15 digit tetap bocor identitas

> 'nik sy 3578010101\u200b990021 yg di ktp, kmrn sy salah ketik jd 357801010199002'

- **kawalLM 0.4.0**: lolos NIK:'357801010199002'
- **IndoPII Mini (aturan saja)**: lolos NIK:'3578010101\u200b990021', NIK:'357801010199002'
- **IndoPII Mini (aturan+model)**: lolos NIK:'357801010199002'
- **Redakta PDP 278M (ONNX int8)**: semua benar
- **Presidio bawaan (en)**: salah deteksi PERSON:'kmrn sy salah ketik', PERSON:'jd'
- **topeng: kawalLM + IndoPII Mini**: lolos NIK:'357801010199002'
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: lolos NIK:'357801010199002'
- **topeng: kawalLM + IndoPII Mini + Redakta**: lolos NIK:'357801010199002'

### wa-06 (wa): nama kapital dengan bin, HP pemisah tak beraturan

> 'atas nama SUPRIYADI bin KARTO, kk sm ktp ilang, hp 0813-2245-678 9'

- **kawalLM 0.4.0**: lolos NAMA:'SUPRIYADI bin KARTO'
- **IndoPII Mini (aturan saja)**: lolos NAMA:'SUPRIYADI bin KARTO'
- **IndoPII Mini (aturan+model)**: lolos NAMA:'SUPRIYADI bin KARTO'
- **Redakta PDP 278M (ONNX int8)**: semua benar
- **Presidio bawaan (en)**: lolos NAMA:'SUPRIYADI bin KARTO'
- **topeng: kawalLM + IndoPII Mini**: lolos NAMA:'SUPRIYADI bin KARTO'
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: lolos NAMA:'SUPRIYADI bin KARTO'
- **topeng: kawalLM + IndoPII Mini + Redakta**: semua benar

### aduan-01 (pengaduan): kasus rapi, pembanding

> 'Saya melaporkan tetangga saya, Bapak Hendra Gunawan, yang tinggal di Jl. Kenanga II No. 7, RT 02 RW 09, Kel. Cempaka Putih, sering memarkir mobil B 1923 KZT di depan gerbang.'

- **kawalLM 0.4.0**: lolos NAMA:'Hendra Gunawan', ALAMAT:'Jl. Kenanga II No. 7, RT 02 RW 09, Kel. Cempaka Putih'
- **IndoPII Mini (aturan saja)**: lolos NAMA:'Hendra Gunawan', ALAMAT:'Jl. Kenanga II No. 7, RT 02 RW 09, Kel. Cempaka Putih'
- **IndoPII Mini (aturan+model)**: semua benar
- **Redakta PDP 278M (ONNX int8)**: lolos ALAMAT:'Jl. Kenanga II No. 7, RT 02 RW 09, Kel. Cempaka Putih', PLAT:'B 1923 KZT'
- **Presidio bawaan (en)**: lolos ALAMAT:'Jl. Kenanga II No. 7, RT 02 RW 09, Kel. Cempaka Putih', PLAT:'B 1923 KZT'; salah deteksi PERSON:'Saya melaporkan'
- **topeng: kawalLM + IndoPII Mini**: semua benar
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: semua benar
- **topeng: kawalLM + IndoPII Mini + Redakta**: semua benar

### aduan-02 (pengaduan): nama satu kata, nomor JKN 13 digit

> 'Anak dari ibu Marlina, sdr. Dimas, sudah tiga hari demam dan belum dapat layanan BPJS no. kartu 0002345678901.'

- **kawalLM 0.4.0**: lolos NAMA:'Marlina', NAMA:'Dimas'
- **IndoPII Mini (aturan saja)**: lolos NAMA:'Marlina', NAMA:'Dimas'
- **IndoPII Mini (aturan+model)**: lolos NAMA:'Marlina'
- **Redakta PDP 278M (ONNX int8)**: lolos JKN:'0002345678901'
- **Presidio bawaan (en)**: salah deteksi PERSON:'sudah tiga hari demam', PERSON:'dan belum'
- **topeng: kawalLM + IndoPII Mini**: lolos NAMA:'Marlina'
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: lolos NAMA:'Marlina'
- **topeng: kawalLM + IndoPII Mini + Redakta**: semua benar

### aduan-03 (pengaduan): plat huruf kecil tanpa spasi

> 'motor dgn plat d4521abc kebut2an tiap malam di depan sekolah'

- **kawalLM 0.4.0**: lolos PLAT:'d4521abc'
- **IndoPII Mini (aturan saja)**: semua benar
- **IndoPII Mini (aturan+model)**: semua benar
- **Redakta PDP 278M (ONNX int8)**: lolos PLAT:'d4521abc'
- **Presidio bawaan (en)**: lolos PLAT:'d4521abc'; salah deteksi PERSON:'tiap malam di depan sekolah'
- **topeng: kawalLM + IndoPII Mini**: semua benar
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: semua benar
- **topeng: kawalLM + IndoPII Mini + Redakta**: semua benar

### aduan-04 (pengaduan): nama yang juga kata umum

> 'Yang lapor namanya Bunga, warga RT 4, katanya pohon di depan rumahnya tumbang sejak kemarin.'

- **kawalLM 0.4.0**: lolos NAMA:'Bunga'
- **IndoPII Mini (aturan saja)**: lolos NAMA:'Bunga'
- **IndoPII Mini (aturan+model)**: semua benar
- **Redakta PDP 278M (ONNX int8)**: semua benar
- **Presidio bawaan (en)**: salah deteksi PERSON:'Yang lapor', PERSON:'di depan rumahnya tumbang', PERSON:'sejak kemarin'
- **topeng: kawalLM + IndoPII Mini**: semua benar
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: semua benar
- **topeng: kawalLM + IndoPII Mini + Redakta**: semua benar

### aduan-05 (pengaduan): jebakan: 16 digit yang strukturnya lolos sebagai NIK tapi konteksnya kode transaksi

> 'Kode transaksi 3201150520240001 sudah diproses, mohon tidak dibayar ulang.'

- **kawalLM 0.4.0**: semua benar
- **IndoPII Mini (aturan saja)**: semua benar
- **IndoPII Mini (aturan+model)**: semua benar
- **Redakta PDP 278M (ONNX int8)**: semua benar
- **Presidio bawaan (en)**: salah deteksi PERSON:'sudah diproses', PERSON:'dibayar ulang', US_BANK_NUMBER:'3201150520240001', US_DRIVER_LICENSE:'3201150520240001'
- **topeng: kawalLM + IndoPII Mini**: semua benar
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: semua benar
- **topeng: kawalLM + IndoPII Mini + Redakta**: semua benar

### aduan-06 (pengaduan): NPWP 16 digit format lama berawalan 0

> 'Wajib pajak a.n. Yohanes Pardede dengan NPWP 0912345678901000 belum menerima bukti potong dari kantor.'

- **kawalLM 0.4.0**: lolos NAMA:'Yohanes Pardede', NPWP:'0912345678901000'
- **IndoPII Mini (aturan saja)**: semua benar
- **IndoPII Mini (aturan+model)**: semua benar
- **Redakta PDP 278M (ONNX int8)**: semua benar
- **Presidio bawaan (en)**: lolos NAMA:'Yohanes Pardede'
- **topeng: kawalLM + IndoPII Mini**: semua benar
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: semua benar
- **topeng: kawalLM + IndoPII Mini + Redakta**: semua benar

### aduan-07 (pengaduan): NPWP 15 digit bertitik

> 'Mohon dicek NPWP 01.987.654.3-215.000 milik Sdri. Ratna Dewi Lestari, sudah dua kali ditolak sistem.'

- **kawalLM 0.4.0**: lolos NPWP:'01.987.654.3-215.000', NAMA:'Ratna Dewi Lestari'
- **IndoPII Mini (aturan saja)**: lolos NAMA:'Ratna Dewi Lestari'
- **IndoPII Mini (aturan+model)**: semua benar
- **Redakta PDP 278M (ONNX int8)**: lolos NPWP:'01.987.654.3-215.000'
- **Presidio bawaan (en)**: lolos NPWP:'01.987.654.3-215.000'; salah deteksi PERSON:'sudah dua kali'
- **topeng: kawalLM + IndoPII Mini**: semua benar
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: semua benar
- **topeng: kawalLM + IndoPII Mini + Redakta**: semua benar

### surat-01 (surat): nama pejabat bergelar, NIP berspasi

> 'Yang bertanda tangan di bawah ini, Drs. H. Abdul Rahman, M.Si., NIP 19710312 199803 1 004, Camat Cibinong, menerangkan bahwa berkas tersebut lengkap.'

- **kawalLM 0.4.0**: lolos NAMA:'Abdul Rahman'
- **IndoPII Mini (aturan saja)**: lolos NAMA:'Abdul Rahman'
- **IndoPII Mini (aturan+model)**: semua benar
- **Redakta PDP 278M (ONNX int8)**: semua benar
- **Presidio bawaan (en)**: salah deteksi PERSON:'Yang bertanda tangan', PERSON:'Drs', LOCATION:'M.Si.', PERSON:'tersebut lengkap', URL:'M.Si'
- **topeng: kawalLM + IndoPII Mini**: semua benar
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: semua benar
- **topeng: kawalLM + IndoPII Mini + Redakta**: semua benar

### surat-02 (surat): bersih: nomor surat dan alamat kantor pemerintah

> 'Nomor: 470/1123/Kec.Cbn/XII/2026, Perihal: Surat Keterangan Domisili, Jl. Tegar Beriman No. 1, Cibinong.'

- **kawalLM 0.4.0**: semua benar
- **IndoPII Mini (aturan saja)**: semua benar
- **IndoPII Mini (aturan+model)**: semua benar
- **Redakta PDP 278M (ONNX int8)**: semua benar
- **Presidio bawaan (en)**: salah deteksi PERSON:'Nomor', PERSON:'Surat Keterangan Domisili', PERSON:'Tegar Beriman', PERSON:'Cibinong'
- **topeng: kawalLM + IndoPII Mini**: semua benar
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: semua benar
- **topeng: kawalLM + IndoPII Mini + Redakta**: semua benar

### surat-03 (surat): surat keterangan lengkap

> 'Menerangkan bahwa Sdr. Agus Salim Nasution, lahir di Medan 14-07-1988, NIK 1271011407880002, beralamat di Perumahan Griya Asri Blok C3 No. 15, benar penduduk kami.'

- **kawalLM 0.4.0**: lolos NAMA:'Agus Salim Nasution', ALAMAT:'Perumahan Griya Asri Blok C3 No. 15'
- **IndoPII Mini (aturan saja)**: lolos NAMA:'Agus Salim Nasution', ALAMAT:'Perumahan Griya Asri Blok C3 No. 15'; salah deteksi BIRTH_PLACE:'Medan', BIRTH_DATE:'14-07-1988'
- **IndoPII Mini (aturan+model)**: salah deteksi BIRTH_PLACE:'Medan', BIRTH_DATE:'14-07-1988'
- **Redakta PDP 278M (ONNX int8)**: salah deteksi TTL:'Medan 14-07-1988'
- **Presidio bawaan (en)**: lolos ALAMAT:'Perumahan Griya Asri Blok C3 No. 15'; salah deteksi PERSON:'Menerangkan bahwa Sdr', LOCATION:'Medan', DATE_TIME:'14-07-1988', PERSON:'NIK', PERSON:'penduduk kami'
- **topeng: kawalLM + IndoPII Mini**: semua benar
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: semua benar
- **topeng: kawalLM + IndoPII Mini + Redakta**: semua benar

### notulen-01 (notulen): banyak nama dan jabatan, nama berulang

> 'Rapat dihadiri Bu Sri Wahyuni (Kasi Pelayanan), Pak Teguh (operator SIAK), dan perwakilan warga Sdr. Fajar Nugroho; Pak Teguh menyampaikan 12 berkas tertunda.'

- **kawalLM 0.4.0**: lolos NAMA:'Sri Wahyuni', NAMA:'Teguh', NAMA:'Fajar Nugroho', NAMA:'Teguh'
- **IndoPII Mini (aturan saja)**: lolos NAMA:'Sri Wahyuni', NAMA:'Teguh', NAMA:'Fajar Nugroho', NAMA:'Teguh'
- **IndoPII Mini (aturan+model)**: semua benar
- **Redakta PDP 278M (ONNX int8)**: semua benar
- **Presidio bawaan (en)**: lolos NAMA:'Sri Wahyuni', NAMA:'Teguh', NAMA:'Teguh'; salah deteksi PERSON:'Kasi Pelayanan', PERSON:'dan perwakilan'
- **topeng: kawalLM + IndoPII Mini**: semua benar
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: semua benar
- **topeng: kawalLM + IndoPII Mini + Redakta**: semua benar

### notulen-02 (notulen): telepon rumah, nama satu kata

> 'Tindak lanjut: Bu Lina menghubungi pelapor via 021-7654321 sebelum Jumat; Mas Kevin merekap data di Kec. Coblong.'

- **kawalLM 0.4.0**: lolos NAMA:'Lina', NAMA:'Kevin'
- **IndoPII Mini (aturan saja)**: lolos NAMA:'Lina', HP:'021-7654321', NAMA:'Kevin'
- **IndoPII Mini (aturan+model)**: lolos HP:'021-7654321'
- **Redakta PDP 278M (ONNX int8)**: semua benar
- **Presidio bawaan (en)**: salah deteksi PERSON:'Tindak', LOCATION:'Jumat'
- **topeng: kawalLM + IndoPII Mini**: semua benar
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: semua benar
- **topeng: kawalLM + IndoPII Mini + Redakta**: semua benar

### notulen-03 (notulen): bersih: angka statistik

> 'Jumlah pengaduan bulan ini 1.245 laporan, naik 12% dari bulan lalu; target penyelesaian 14 hari kerja.'

- **kawalLM 0.4.0**: semua benar
- **IndoPII Mini (aturan saja)**: semua benar
- **IndoPII Mini (aturan+model)**: semua benar
- **Redakta PDP 278M (ONNX int8)**: semua benar
- **Presidio bawaan (en)**: salah deteksi PERSON:'bulan lalu'
- **topeng: kawalLM + IndoPII Mini**: semua benar
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: semua benar
- **topeng: kawalLM + IndoPII Mini + Redakta**: semua benar

### notulen-04 (notulen): NIK rapat, nama keluarga

> 'Ibu Wulan dari Kec. Coblong menyerahkan fotokopi KTP dengan NIK 3273024412620007 dan KK atas nama suaminya, Bapak Dedi Kurniawan.'

- **kawalLM 0.4.0**: lolos NAMA:'Wulan', NAMA:'Dedi Kurniawan'
- **IndoPII Mini (aturan saja)**: lolos NAMA:'Wulan', NAMA:'Dedi Kurniawan'
- **IndoPII Mini (aturan+model)**: semua benar
- **Redakta PDP 278M (ONNX int8)**: semua benar
- **Presidio bawaan (en)**: salah deteksi LOCATION:'Coblong', PERSON:'dan KK', PERSON:'nama suaminya'
- **topeng: kawalLM + IndoPII Mini**: semua benar
- **topeng: kawalLM + IndoPII Mini + rapikan kapital**: semua benar
- **topeng: kawalLM + IndoPII Mini + Redakta**: semua benar
