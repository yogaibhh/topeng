<div align="center">

<img src="docs/assets/banner.svg" alt="Topeng: identitas tertutup, maknanya tetap. Gerbang privasi data pribadi Indonesia untuk agen AI." width="100%">

<br>

[![Test](https://github.com/yogaibhh/topeng/actions/workflows/test.yml/badge.svg)](https://github.com/yogaibhh/topeng/actions/workflows/test.yml)
[![Lisensi](https://img.shields.io/badge/lisensi-Apache--2.0-c8932f?style=flat-square)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B-2a1a2c?style=flat-square&logo=python&logoColor=f2cf7a)](pyproject.toml)
[![Status](https://img.shields.io/badge/status-eksperimental-a8322d?style=flat-square)](docs/ROADMAP.md)
[![Data](https://img.shields.io/badge/data-100%25%20sintetis-5b4a6b?style=flat-square)](DISCLAIMER.md)
[![UU PDP](https://img.shields.io/badge/UU%2027%2F2022-membantu%2C%20bukan%20menjamin-17121f?style=flat-square)](DISCLAIMER.md)

**[Cara kerja](#cara-kerja)** · **[Hasil riset](#hasil-riset)** · **[Mulai cepat](#mulai-cepat)** · **[Roadmap](docs/ROADMAP.md)** · **[Disclaimer](DISCLAIMER.md)**

</div>

---

Agen AI yang membaca tabel pengaduan, surat dinas, atau chat warga mengirim isinya ke LLM pihak ketiga, lengkap dengan **nama, NIK, nomor HP, dan alamat**. Topeng duduk di antara agen dan datanya:

- **menyamarkan** data pribadi sebelum masuk ke konteks LLM,
- **mengembalikan** nilai aslinya persis sesudah jawaban datang,
- **mencatat** setiap akses tanpa pernah menyimpan nilai asli.

| Kebocoran deteksi (IndoPII-Bench) | Utilitas agen (Oracle) | Utilitas LLM (`gemini-3.5-flash-lite`) | Keamanan & pemulihan |
| :---: | :---: | :---: | :---: |
| **−61%** dokumen bocor<br><sub>`teliti` 34/390 vs `cepat` 87/390</sub> | **50 / 50 (100%)**<br><sub>`berguna` vs `kotak` 24/50 (**+52%**)</sub> | **42 / 50 (84%)**<br><sub>`berguna` vs `asli` 43/50 & `kotak` 24/50 (**+36%**)</sub> | **0 bocor · 100% pulih**<br><sub>nilai asli tidak pernah tertulis di log</sub> |

## Seperti topeng

Topeng menutup wajah, tapi bentuknya tetap terbaca. Penyamaran biasa mengganti NIK dengan `<NIK_1>`, sehingga agen kehilangan informasi yang sebenarnya dibutuhkan tugasnya. Topeng punya dua mode:

| | Teks |
| --- | --- |
| **Asli** | `nik ibu 3273.0244.1262.0007 a.n. Euis Komalasari, hp 0812 8834 2291` |
| **Samaran kotak** | `nik ibu NIK_1 a.n. WARGA_1, hp HP_1` |
| **Samaran berguna** | `nik ibu 3273.1163.0737.1691 a.n. Lestari Maharani, hp HP_1` |

Di mode **samaran berguna**, NIK palsu tetap valid strukturnya dan mempertahankan hanya atribut yang diizinkan kebijakan: di sini **Kota Bandung (3273), perempuan, kelompok umur 60+**. Tanggal lahir persis, kecamatan, dan nomor urut selalu diganti. Agen tetap bisa menjawab *"berapa pelapor perempuan lansia di Kota Bandung?"* tanpa melihat identitas siapa pun.

Panggilan satu kata juga ikut tertaut dua arah saat rujukannya tidak ambigu: `Galih Miftah Wibowo … Galih` menjadi `Dwi Pangestu Fadillah … Dwi` (bukan dua orang berbeda), dan tetap pulih persis lewat `kembalikan()`.

<details>
<summary><b>Detail samaran berguna</b></summary>

<br>

- **NIK:** dibuat ulang dengan kode wilayah asli Kemendagri, tanggal lahir acak dalam kelompok umur yang sama (0–17, 18–29, 30–44, 45–59, 60+), hari +40 untuk perempuan, nomor urut acak. Pemisah asli (titik, spasi, tanda hubung) diikuti.
- **Nama:** jumlah kata, gelar (`Drs. H. … M.Si.`), `bin`/`binti`, dan kapitalisasi tiap kemunculan dipertahankan. Jenis kelamin ditebak dari daftar nama depan; nama yang tidak dikenal (misalnya "Euis") mendapat jenis kelamin acak. Samaran tidak pernah memakai kata dari nama asli maupun teks biasa sesi.
- **Coreference & anti-bentrok nama:** panggilan 1 kata ditautkan ke nama lengkap secara dua arah bila rujukannya tunggal dan tidak ambigu, dan nama depan palsu antar-orang berbeda dihindari agar penghitungan orang unik tetap tepat.
- **Konsisten per sesi:** orang yang sama mendapat samaran yang sama, termasuk NIK yang ditulis dengan pemisah berbeda, sehingga agen tetap bisa menghitung orang unik.
- **Jenis lain** (HP, NPWP, JKN, plat, alamat) memakai samaran kotak di v0.1.

</details>

## Cara kerja

```mermaid
flowchart LR
    A["Agen AI<br/>(Claude, GPT, ...)"] -->|argumen tool<br/>berisi samaran| G
    G -->|nilai asli| S[("Server MCP<br/>tabel pengaduan")]
    S -->|hasil tool<br/>berisi data pribadi| G
    G -->|teks tersamar| A

    subgraph G["Topeng"]
        direction TB
        D["Detektor<br/>kawalLM · IndoPII Mini · Redakta"] --> M["Penengah<br/>tumpang-tindih"]
        M --> P["Samaran<br/>kotak / berguna"]
        P --> K[("Peta sesi<br/>di memori")]
        P --> L["Log audit JSONL<br/>tanpa nilai asli"]
    end
```

Topeng **merangkai, bukan menulis ulang**. Nomor identitas dideteksi [kawalLM](https://github.com/susiloharjo/kawalLM). Nama dan alamat dideteksi model NER Indonesia yang sudah ada, [IndoPII Mini](https://huggingface.co/AIbnuHibban/indopii-mini) dan [Redakta PDP](https://huggingface.co/nusaterra/redakta-pdp-278m). Bagian yang benar-benar baru adalah penengah antar-detektor, samaran berguna beserta kebijakannya, dan benchmark-nya.

## Hasil riset

> [!NOTE]
> Semua angka di bawah diukur di **data sintetis**. Dataset buatan proyek ini belum dicek manusia, dan IndoPII-Bench dibuat oleh pembuat IndoPII Mini dengan bantuan LLM. Baca [batasannya](docs/riset/temuan-minggu-1.md) sebelum mengutip.

### Seberapa bocor?

Angka utamanya adalah **dokumen bocor**: dokumen yang masih memuat minimal satu data pribadi utuh setelah disaring. Satu NIK yang lolos sudah berarti kebocoran.

| Konfigurasi | IndoPII-Bench | Dataset v0.1 (kasus tepi) | ms/dok |
| --- | ---: | ---: | ---: |
| Presidio bawaan | 302 / 390 | 425 / 526 | 24–28 |
| kawalLM saja | 380 / 390 | 526 / 526 | <1 |
| Redakta saja | 135 / 390 | 242 / 526 | 28–34 |
| IndoPII Mini saja | 87 / 390 | 151 / 526 | 7–8 |
| **Topeng `cepat`**: kawalLM + IndoPII Mini | 87 / 390 | 147 / 526 | 6–8 |
| **Topeng `teliti`**: + Redakta | **34 / 390** | **21 / 526** | 34–49 |

Tidak ada mesin tunggal yang cukup. kawalLM menangkap 100% NIK, HP, JKN, dan NIP di dataset v0 tapi tidak menangani nama. Model NER kuat di nama tapi memotong atau melewatkan nomor. Dirangkai lewat penengah yang **tidak pernah menyisakan potongan nomor**, mode `teliti` menurunkan dokumen bocor di IndoPII-Bench dari 87 ke 34 dari 390 (**−61% dibanding `cepat`**) dan di dataset v0.1 dari 147 ke 21. Di IndoPII-Bench, `cepat` sama dengan IndoPII Mini saja (87), jadi penurunan itu datang dari menambah Redakta. Harganya: salah deteksi sekitar dua kali lipat dan sekitar 5 kali lebih lambat. Waktu diukur per dokumen di CPU laptop.

### Apakah agen masih berguna?

50 tugas agen (agregat per wilayah dan umur, menghitung orang unik, ringkasan tanpa nama, kontrol) di tiga mode — diuji pada **Oracle terprogram** (batas atas) dan LLM sungguhan **`gemini-3.5-flash-lite`** (tier gratis, temperatur 0):

| Penilai | Teks asli | Samaran kotak | Samaran berguna | Selisih (berguna − kotak) | Kebocoran nilai asli |
| --- | ---: | ---: | ---: | ---: | ---: |
| **Oracle** (batas atas) | 50 / 50 (100%) | 24 / 50 (48%) | **50 / 50 (100%)** | **+52%** | **0** |
| **Gemini** (`gemini-3.5-flash-lite`) | 43 / 50 (86%) | 24 / 50 (48%) | **42 / 50 (84%)** | **+36%** | **0** |

Samaran kotak menghapus seluruh informasi wilayah dan umur (0 dari 23 tugas agregat benar). Dengan samaran berguna beserta coreference nama dua arah, **Oracle pulih penuh ke 50/50 (100%)** dan **Gemini (`gemini-3.5-flash-lite`) hampir menyamai teks asli (42/50 vs 43/50)** dengan 0 kebocoran nilai asli.

<details>
<summary><b>Rincian per jenis tugas (Oracle &amp; Gemini)</b></summary>

<br>

| Jenis tugas | Jumlah | Oracle (`asli` / `kotak` / `berguna`) | Gemini `asli` | Gemini `kotak` | Gemini `berguna` | Selisih Gemini (`berguna − kotak`) |
| --- | ---: | :---: | ---: | ---: | ---: | ---: |
| `agregat_nik` | 15 | 15 / 0 / **15** | 11/15 (73%) | 0/15 (0%) | **12/15 (80%)** | **+80%** |
| `kelompok_kabupaten` | 8 | 8 / 0 / **8** | 7/8 (88%) | 0/8 (0%) | **5/8 (62%)** | **+62%** |
| `orang_unik` | 10 | 10 / 7 / **10** | 8/10 (80%) | 7/10 (70%) | **9/10 (90%)** | **+20%** |
| `ringkasan_tanpa_nama` | 9 | 9 / 9 / **9** | 9/9 (100%) | 9/9 (100%) | **8/9 (89%)** | −11% |
| `kontrol` | 8 | 8 / 8 / **8** | 8/8 (100%) | 8/8 (100%) | **8/8 (100%)** | +0% |
| **Total** | **50** | **50 / 24 / 50** | **43/50 (86%)** | **24/50 (48%)** | **42/50 (84%)** | **+36%** |

> Catatan jujur: `gemini-3.5-flash-lite` unggul di `orang_unik` (**9/10** di `berguna` vs 7/10 di `kotak`) dan `agregat_nik` (**12/15** vs 0/15), tetapi masih sesekali salah di `kelompok_kabupaten` (5/8 vs 7/8 di `asli`) karena menghitung manual kode wilayah di banyak dokumen. Baru satu model LLM nyata yang selesai; model Gemini lain sedang mengalami HTTP 503/timeout pada saat pengujian dan akan dilengkapi untuk target minimal dua model.

</details>

Laporan lengkap: [temuan minggu 1](docs/riset/temuan-minggu-1.md) · [utilitas agen (Oracle)](docs/riset/utilitas-agen.md) · [utilitas agen (Gemini)](docs/riset/utilitas-agen-gemini.md) · [format NIK dan wilayah](docs/riset/format-nik-dan-wilayah.md)

## Mulai cepat

```bash
git clone https://github.com/yogaibhh/topeng.git
cd topeng
uv venv && uv pip install -e ".[semua,dev]"     # atau: pip install -e ".[semua,dev]"
```

Mau lihat alurnya dulu tanpa mengunduh apa pun? Contoh ini memakai detektor regex sederhana dan hanya butuh Python:

```bash
pip install -e .
python examples/coba_tanpa_model.py
```

Model NER tidak pernah diunduh diam-diam. Unduh sekali (Redakta sekitar 270 MB):

```python
from topeng.detectors import unduh_model

unduh_model("indopii-mini", "models")
unduh_model("redakta-pdp-278m", "models")   # hanya untuk mode "teliti"
```

Lalu:

```python
from topeng.detectors import rangkaian
from topeng.gerbang import Gerbang
from topeng.policy import Kebijakan, Mode
from topeng.types import EntityType

gerbang = Gerbang(
    rangkaian("cepat", "models"),            # atau "teliti"
    kebijakan=Kebijakan(mode={EntityType.NIK: Mode.BERGUNA, EntityType.NAMA: Mode.BERGUNA}),
)

teks = "nik ibu 3273.0244.1262.0007 a.n. Euis Komalasari, hp 0812 8834 2291"
tersamar = gerbang.samarkan(teks, tool="baca_pengaduan")   # kirim ini ke LLM
asli = gerbang.kembalikan(tersamar)                         # sama persis dengan teks
```

Kalau `Gerbang` diberi `audit=LogAudit("audit.jsonl")`, `samarkan()` dicatat dengan arah `hasil` dan `kembalikan(..., tool=...)` dengan arah `argumen`. Log hanya berisi waktu, tool, arah, dan jumlah per jenis entitas.

### Sebagai proxy MCP

Bungkus server MCP yang sudah ada. Klien (Claude Desktop, IDE, agen) cukup menjalankan proxy sebagai ganti server:

```json
{
  "command": "python",
  "args": ["-m", "topeng.mcp_proxy", "--model-dir", "/path/models", "--audit", "/path/audit.jsonl",
           "--", "python", "/path/server_pengaduan.py"]
}
```

Opsi: `--mode cepat|teliti`, `--berguna NIK,NAMA` (jenis yang memakai samaran berguna; kosongkan untuk kotak semua), `--pabrik modul:fungsi` untuk detektor sendiri. Hasil `tools/call`, `resources/read`, `prompts/get` (termasuk pesan error) dan permintaan `sampling/createMessage` dari server disamarkan. Argumen `tools/call` dan `prompts/get` dikembalikan ke nilai asli sebelum sampai ke server. Pesan lain diteruskan apa adanya, dan baris non-JSON dari server dibuang.

> [!IMPORTANT]
> `tokenizers` 1.0 mengubah API-nya total dan tidak kompatibel dengan IndoPII Mini. Extra `ner` sudah mengunci `tokenizers<1`.

<details>
<summary><b>Menjalankan benchmark</b></summary>

<br>

```bash
uv pip install -e ".[semua,bench]"
uv run pytest                                                   # set TOPENG_MODEL_DIR untuk test model
                                                                # tanpa extra, test kawalLM dan model dilewati
uv run python bench/kalimat_sulit/run.py --models models        # 20 kalimat sulit
uv run python bench/kalimat_sulit/run.py --models models \
    --data bench/data/v0.1/dokumen.jsonl --tanpa-rincian \
    --out docs/riset/mesin-dataset-v0.1.md --judul "Dataset v0.1"
uv run python -m bench.run_agent                                # utilitas agen, 3 mode (oracle)
uv run python -m bench.generator.dokumen --n-per-genre 150 --seed 2026 --out data.jsonl
```

</details>

<details>
<summary><b>Uji utilitas dengan LLM sungguhan (Gemini API)</b></summary>

<br>

Oracle di atas adalah batas atas. Untuk mengukur LLM sungguhan, jalankan 50 tugas x 3 mode dengan model yang sama:

```bash
export GEMINI_API_KEY=...        # buat di Google AI Studio; jangan commit, jangan tempel di chat
uv run python -m bench.run_agent --gemini-daftar-model          # lihat nama model yang tersedia
uv run python -m bench.run_agent --gemini-model <model1,model2> \
    --out docs/riset/utilitas-agen-gemini.md
```

- 150 panggilan per model. `--gemini-model` mendukung beberapa model dipisah koma (`m1,m2`) dan `--gemini-timeout` (bawaan 120 detik).
- Jeda bawaan 4 detik antar panggilan; HTTP 429, 5xx, serta timeout/galat jaringan dicoba ulang otomatis tanpa pernah mencetak kunci API.
- Jawaban disimpan di `bench/hasil/gemini-cache.jsonl` (per model + prompt). Kalau berhenti karena kuota harian habis, jalankan perintah yang sama lagi besok: yang sudah dijawab tidak dipanggil ulang.
- Prompt LLM diberi petunjuk yang sama di ketiga mode: struktur NIK (kandidat 16 digit divalidasi `parse_nik()` agar nomor VA/rekening diabaikan), tanggal acuan, nama kabupaten/kota untuk kode yang muncul di dokumen, dan format jawaban.
- Di tier gratis, Google boleh memakai prompt untuk memperbaiki produknya. Prompt di sini hanya berisi data sintetis, tapi jangan pakai skrip ini untuk data asli.
- Model lokal: `--ollama-model <nama>` memakai Ollama dengan petunjuk yang sama.

</details>

## Yang sudah ada

- [x] Adaptor detektor kawalLM, IndoPII Mini, Redakta (dengan jendela bergeser untuk teks panjang), dan rangkaian `cepat` / `teliti`
- [x] Penengah tumpang-tindih berbasis kelompok
- [x] Samaran kotak dan samaran berguna untuk NIK dan nama (termasuk coreference nama lengkap ↔ panggilan 1 kata dua arah & anti-bentrok nama depan), bisa dikembalikan persis
- [x] Kebijakan per jenis entitas, log audit JSONL tanpa nilai asli
- [x] Data kode wilayah Kemendagri 2025: 38 provinsi, 514 kabupaten/kota, 7.285 kecamatan
- [x] Generator dokumen sintetis 4 genre (chat WA, pengaduan, surat dinas, notulen) dengan pengacau
- [x] Benchmark deteksi dan uji utilitas agen (Oracle **50/50**)
- [x] Proxy MCP stdio: hasil `tools/call`, `resources/read`, `prompts/get`, dan permintaan sampling disamarkan; argumen dikembalikan; diuji ujung ke ujung dengan server MCP palsu
- [x] Test otomatis di GitHub Actions (Python 3.11 sampai 3.13, dengan dan tanpa kawalLM, cek isi wheel)
- [ ] Cek manusia 150 dokumen
- [ ] Uji utilitas dengan LLM sungguhan: 1 model selesai (`gemini-3.5-flash-lite`, [laporan](docs/riset/utilitas-agen-gemini.md)), 1 model lagi untuk target minimal 2 model

<details>
<summary><b>Struktur repo</b></summary>

<br>

```
src/topeng/
  detectors/     adaptor kawalLM, IndoPII Mini, Redakta; rangkaian() dan unduh_model()
  formats/       struktur NIK dan data kode wilayah Kemendagri
  pseudonym/     samaran kotak dan berguna, peta sesi
  merge.py       penengah tumpang-tindih antar-detektor
  policy.py      mode per jenis entitas dan atribut yang boleh dipertahankan
  praproses.py   praproses dengan panjang tetap
  audit.py       log JSONL tanpa nilai asli
  gerbang.py     rangkaian detektor -> penengah -> samaran -> audit
  mcp_proxy/     proxy MCP stdio di depan satu server MCP
bench/
  generator/     pembuat entitas dan dokumen sintetis
  data/          dataset v0 dan v0.1 + kartu dataset
  kalimat_sulit/ 20 kalimat sulit dan skrip benchmark deteksi
  konversi/      konverter IndoPII-Bench (datanya tidak disertakan, CC BY-SA)
  tasks/         50 tugas agen dan jawaban benar
  run_agent.py   uji utilitas agen 3 mode
examples/        contoh tanpa model
docs/            roadmap, catatan riset, aset
```

</details>

## Prinsip

- **Hanya data sintetis.** Tidak ada data asli dari instansi atau aplikasi mana pun, termasuk yang sudah disamarkan.
- **Laporkan apa adanya.** Kalau satu klaim tidak bertahan di set uji lain, klaim itu dikoreksi terbuka. [Contohnya ada.](docs/riset/temuan-minggu-1.md)
- **Komponen, bukan pesaing.** Celah yang ditemukan di detektor hulu dikirim kembali sebagai issue atau PR.

## Lisensi dan atribusi

Kode berlisensi **Apache-2.0**. Dataset di `bench/data` berlisensi **CC BY 4.0**.

Berdiri di atas: [kawalLM](https://github.com/susiloharjo/kawalLM) (Apache-2.0) · [IndoPII Mini](https://huggingface.co/AIbnuHibban/indopii-mini) (Apache-2.0) · [Redakta PDP 278M](https://huggingface.co/nusaterra/redakta-pdp-278m) (MIT) · data kode wilayah [cahyadsn/wilayah](https://github.com/cahyadsn/wilayah) (MIT, lihat [`SUMBER.md`](src/topeng/formats/data/SUMBER.md)).

<div align="center">
<br>
<sub>Topeng membantu mengurangi data pribadi yang terkirim ke model AI, tetapi tidak menjamin semua data pribadi terdeteksi dan bukan pengganti penilaian kepatuhan UU 27/2022. Uji di data Anda sendiri sebelum dipakai di produksi.</sub>
</div>
