# Topeng

**Topeng untuk data warga: identitas tertutup, maknanya tetap.**

Gerbang privasi data pribadi Indonesia untuk agen AI.

Agen AI yang membaca tabel pengaduan, dokumen, atau chat warga mengirim isinya ke LLM pihak ketiga. Isi itu memuat nama, NIK, nomor HP, dan alamat. Topeng duduk di antara agen dan server MCP: data pribadi disamarkan sebelum masuk ke konteks LLM, dikembalikan ke nilai asli sebelum argumen tool diteruskan, dan setiap akses dicatat tanpa nilai aslinya.

> **Status:** v0.0.1, tahap awal. Belum siap dipakai di produksi. Baca [DISCLAIMER.md](DISCLAIMER.md).

## Seperti topeng

Topeng menutup wajah, tapi bentuknya tetap terbaca. Topeng memperlakukan data warga dengan cara yang sama:

```
asli     nik ibu 3273.0244.1262.0007 a.n. Euis Komalasari, hp 0812 8834 2291
kotak    nik ibu NIK_1 a.n. WARGA_1, hp HP_1
berguna  nik ibu 3273.1163.0737.1691 a.n. Lestari Maharani, hp HP_1
```

Di mode **samaran berguna**, NIK palsu tetap valid strukturnya dan, sesuai kebijakan, mempertahankan kabupaten (3273, Kota Bandung), jenis kelamin, dan kelompok umur. Tanggal lahir persis, kecamatan, dan nomor urut diganti. Nama palsu mempertahankan jenis kelamin, jumlah kata, dan gelar. Agen tetap bisa menjawab "berapa pelapor perempuan lansia di Kota Bandung" tanpa melihat identitas siapa pun, dan teks bisa dikembalikan persis ke aslinya.

## Yang membedakan

- **Merangkai, bukan menulis ulang.** Nomor (NIK, NPWP, BPJS, plat, HP) dideteksi lewat [kawalLM](https://github.com/susiloharjo/kawalLM); nama dan alamat lewat model NER Indonesia yang sudah ada.
- **Samaran yang tetap berguna**, bukan hanya `<NIK_1>`.
- **Benchmark yang dicek manusia**, termasuk tugas agen yang mengukur berapa akurasi yang hilang karena penyamaran.

## Contoh

```python
from topeng.gerbang import Gerbang
from topeng.detectors.kawallm import KawalLMDetector
from topeng.policy import Kebijakan, Mode
from topeng.types import EntityType

g = Gerbang([KawalLMDetector()], kebijakan=Kebijakan(mode={EntityType.NIK: Mode.BERGUNA}))
tersamar = g.samarkan("nik sy 3201015708850003 hp 0812-3456-7890")
asli = g.kembalikan(tersamar)
```

## Struktur

```
src/topeng/
  detectors/   adaptor detektor (kawalLM; IndoPII Mini, Redakta, Presidio menyusul)
  formats/     struktur NIK dan data kode wilayah Kemendagri
  merge.py     penengah tumpang-tindih antar detektor
  pseudonym/   samaran kotak dan samaran berguna, peta sesi
  policy.py    mode per jenis entitas dan atribut yang boleh dipertahankan
  audit.py     log JSONL tanpa nilai asli
  gerbang.py   rangkaian detektor -> penengah -> samaran -> audit
  mcp_proxy/   server MCP stdio pembungkus (direncanakan)
bench/
  generator/     pembuat entitas dan dokumen sintetis
  kalimat_sulit/ uji 20 kalimat sulit untuk beberapa mesin
  data/          dataset rilis + kartu dataset
  tasks/         tugas agen dan jawaban benar
docs/            roadmap (ROADMAP.md) dan catatan riset
```

## Pengembangan

```
uv venv
uv pip install -e ".[dev,kawallm]"
uv run pytest
```

Semua data uji sintetis. Tidak ada data asli dari pekerjaan mana pun, termasuk yang sudah disamarkan.

## Lisensi

Kode: Apache-2.0. Dataset di `bench/data`: CC BY 4.0. Data kode wilayah dari [cahyadsn/wilayah](https://github.com/cahyadsn/wilayah) (MIT), lihat `src/topeng/formats/data/SUMBER.md`.
