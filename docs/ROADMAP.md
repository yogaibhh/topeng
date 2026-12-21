# Roadmap Topeng

## Masalah

Agen AI yang membaca tabel pengaduan, dokumen, atau chat warga mengirim isinya ke LLM pihak ketiga. Isi itu memuat nama, NIK, nomor HP, dan alamat. [UU 27/2022 tentang Pelindungan Data Pribadi](https://peraturan.bpk.go.id/Details/229798/uu-no-27-tahun-2022) mencakup data pribadi umum (termasuk nama dan data yang digabung untuk mengenali orang) dan data spesifik (kesehatan, biometrik, data anak, keuangan pribadi). Topeng adalah lapisan yang menyamarkan data itu sebelum terkirim, mengembalikannya sesudah jawaban datang, dan mencatat setiap akses. Topeng membantu kepatuhan, tidak menjaminnya.

## Prinsip

- **Merangkai, bukan menulis ulang.** Pengenal nomor dari [kawalLM](https://github.com/susiloharjo/kawalLM), nama dan alamat dari model NER Indonesia yang sudah ada ([IndoPII Mini](https://huggingface.co/AIbnuHibban/indopii-mini), [Redakta PDP](https://huggingface.co/nusaterra/redakta-pdp-278m)). Celah yang ditemukan dikirim sebagai issue atau PR ke proyek hulu.
- **Samaran yang tetap berguna.** NIK palsu yang strukturnya valid dan mempertahankan atribut yang diizinkan kebijakan (kabupaten, kelompok umur, jenis kelamin), supaya agen tetap bisa menjawab pertanyaan agregat.
- **Ukur, laporkan apa adanya.** Angka utama adalah tingkat bocor per dokumen. Kalau Topeng kalah di satu angka, itu dilaporkan.
- **Hanya data sintetis.** Tidak ada data asli dari instansi atau aplikasi mana pun, termasuk yang sudah disamarkan.

## Lingkup v0.1

| Bagian | v0.1 | Sesudahnya |
| --- | --- | --- |
| Benchmark | 600 dokumen sintetis 4 genre, 150 dicek manusia; skor kawalLM, IndoPII Mini, Redakta, Presidio | 2.000+ dokumen, papan peringkat publik, kontribusi komunitas |
| Detektor | Rangkaian kawalLM + IndoPII Mini (+ Redakta di mode teliti), penengah tumpang-tindih | Pengenal tambahan disumbangkan ke hulu |
| Penyamaran | Samaran kotak dan samaran berguna untuk NIK dan nama, bisa dikembalikan, peta di memori | Peta terenkripsi, samaran berguna untuk alamat dan NPWP, skor risiko data gabungan |
| Proxy MCP | Server MCP stdio yang membungkus satu server MCP lain | Mode HTTP, banyak server, kebijakan per tool |
| Log audit | JSONL: waktu, tool, jenis entitas, jumlah, tanpa nilai asli | Ekspor ke SIEM |
| Uji utilitas agen | 50 tugas x 3 mode (asli, kotak, berguna) | Lebih banyak model dan jenis tugas |

Di luar lingkup sampai ada alasan kuat: OCR KTP, antarmuka web, sertifikasi kepatuhan, bahasa daerah.

## Status (21 Desember 2026)

- [x] Riset dasar format NIK dan kode wilayah ([docs/riset/format-nik-dan-wilayah.md](riset/format-nik-dan-wilayah.md))
- [x] Generator entitas dan dokumen sintetis, dataset v0 dan v0.1 (belum dicek manusia)
- [x] Benchmark deteksi di 20 kalimat sulit, v0, v0.1, dan IndoPII-Bench ([docs/riset/temuan-minggu-1.md](riset/temuan-minggu-1.md))
- [x] Pustaka inti: penengah, samaran kotak dan berguna, peta sesi, audit, adaptor detektor
- [x] Uji utilitas agen dengan oracle terprogram ([docs/riset/utilitas-agen.md](riset/utilitas-agen.md))
- [ ] Cek manusia 150 dokumen dan kesepakatan antar-penilai (`feat/cek-manusia`)
- [ ] Uji utilitas agen dengan LLM nyata, minimal dua model (`feat/uji-llm`): 1 model selesai (`gemini-3.5-flash-lite`: 84% berguna vs 48% kotak dan 86% asli, [laporan](riset/utilitas-agen-gemini.md)); 1 model lagi menyusul
- [x] Proxy MCP stdio (`feat/proxy-mcp`): diuji ujung ke ujung dengan server MCP palsu (test otomatis) dan sekali dengan klien serta server SDK MCP Python 2.4 (manual); belum dicoba dengan Claude Desktop
- [ ] Laporan teknis, kartu dataset final, rilis v0.1 (`docs/laporan-teknis`)

## Alur branch

- `main`: stabil, test lulus.
- `develop`: integrasi; branch fitur digabung ke sini dulu.
- `feat/*`, `docs/*`: satu pekerjaan per branch, dibuat dari `develop`.
