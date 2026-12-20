# samaran

Gerbang privasi data pribadi Indonesia untuk agen AI.

Agen AI yang membaca tabel pengaduan, dokumen, atau chat warga mengirim isinya ke LLM pihak ketiga. Isi itu memuat nama, NIK, nomor HP, dan alamat. `samaran` duduk di antara agen dan server MCP: data pribadi disamarkan sebelum masuk ke konteks LLM, dikembalikan ke nilai asli sebelum argumen tool diteruskan, dan setiap akses dicatat tanpa nilai aslinya.

> **Status:** v0.0.1, tahap awal. Belum siap dipakai di produksi. Baca [DISCLAIMER.md](DISCLAIMER.md).

## Yang membedakan

- **Merangkai, bukan menulis ulang.** Nomor (NIK, NPWP, BPJS, plat, HP) dideteksi lewat [kawalLM](https://github.com/susiloharjo/kawalLM); nama dan alamat lewat model NER Indonesia yang sudah ada.
- **Samaran yang tetap berguna.** Selain samaran kotak (`NIK_1`), `samaran` bisa membuat NIK palsu yang strukturnya valid dan mempertahankan atribut yang diizinkan kebijakan (kabupaten, kelompok umur, jenis kelamin), supaya agen masih bisa menjawab "berapa pelapor lansia di Kecamatan X".
- **Benchmark yang dicek manusia**, termasuk tugas agen yang mengukur berapa akurasi yang hilang karena penyamaran.

## Struktur

```
src/samaran/
  detectors/   adaptor detektor (kawalLM, IndoPII Mini, Redakta, Presidio)
  merge.py     penengah tumpang-tindih antar detektor
  pseudonym/   samaran kotak dan samaran berguna, peta sesi
  policy.py    atribut yang boleh dipertahankan
  audit.py     log JSONL tanpa nilai asli
  mcp_proxy/   server MCP stdio pembungkus (direncanakan)
bench/
  generator/   pembuat entitas dan dokumen sintetis
  data/        dataset rilis + kartu dataset
  tasks/       tugas agen dan jawaban benar
docs/          rencana proyek dan catatan riset
```

## Pengembangan

```
uv venv
uv pip install -e ".[dev]"
uv run pytest
```

Semua data uji sintetis. Tidak ada data asli dari pekerjaan mana pun, termasuk yang sudah disamarkan.

## Lisensi

Kode: Apache-2.0. Dataset di `bench/data`: CC BY 4.0.
