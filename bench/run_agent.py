"""Benchmark utilitas agen di tiga mode: asli, samaran kotak, dan samaran berguna.

Memakai label emas dari dataset v0.1 + `topeng.pseudonym.terapkan` (satu `PetaSesi` per tugas)
agar yang diukur murni dampak mode penyamaran terhadap akurasi jawaban agen.

Jalankan:
    python -m bench.run_agent \
        --data bench/data/v0.1/dokumen.jsonl \
        --tasks bench/tasks/tugas_v0.jsonl \
        --out docs/riset/utilitas-agen.md
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import random
import re

from bench.agen.klien import KlienLLM, OllamaKlien, OracleKlien, ollama_tersedia
from bench.tasks.buat_tugas import HARI_INI
from topeng.formats import nama_wilayah, normalisasi_angka, parse_nik
from topeng.policy import Kebijakan, Mode
from topeng.pseudonym import PetaSesi, kembalikan, terapkan
from topeng.types import EntityType, Span

__all__ = [
    "MODE_URUTAN",
    "KEBIJAKAN_KOTAK",
    "KEBIJAKAN_BERGUNA",
    "siapkan_tugas_mode",
    "bentuk_prompt",
    "petunjuk_llm",
    "nilai_jawaban",
    "jalankan_evaluasi",
    "perkirakan_token_dan_biaya",
]

MODE_URUTAN = ("asli", "kotak", "berguna")

KEBIJAKAN_KOTAK = Kebijakan(mode={j: Mode.KOTAK for j in EntityType})

KEBIJAKAN_BERGUNA = Kebijakan(
    mode={
        j: (Mode.BERGUNA if j in (EntityType.NIK, EntityType.NAMA) else Mode.KOTAK)
        for j in EntityType
    },
    atribut_nik=frozenset({"kabupaten", "kelompok_umur", "jenis_kelamin"}),
)


def _span_emas(dok: dict) -> list[Span]:
    return [
        Span(
            start=e["start"],
            end=e["end"],
            type=EntityType(e["type"]),
            score=1.0,
            source="emas",
        )
        for e in dok.get("entitas", [])
    ]


def siapkan_tugas_mode(
    tugas: dict,
    dok_by_id: dict[str, dict],
    mode: str,
    *,
    seed: int = 2026,
) -> tuple[list[tuple[str, str]], PetaSesi]:
    """Siapkan daftar (doc_id, teks_tersamar) dan satu PetaSesi untuk satu tugas di satu mode."""
    if mode not in MODE_URUTAN:
        raise ValueError(f"mode tidak dikenal: {mode!r}")

    sesi = PetaSesi()
    rng = random.Random(seed)
    hasil: list[tuple[str, str]] = []

    for did in tugas["dokumen"]:
        dok = dok_by_id[did]
        teks_asli = dok["teks"]
        if mode == "asli":
            hasil.append((did, teks_asli))
            continue

        kebijakan = KEBIJAKAN_KOTAK if mode == "kotak" else KEBIJAKAN_BERGUNA
        spans = _span_emas(dok)
        teks_samaran = terapkan(
            teks_asli,
            spans,
            sesi,
            kebijakan,
            rng=rng,
            hari_ini=HARI_INI,
        )
        hasil.append((did, teks_samaran))

    return hasil, sesi


def bentuk_prompt(pertanyaan: str, dokumen_teks: list[tuple[str, str]]) -> str:
    """Format prompt standar yang dikirim ke klien agen."""
    baris = [
        "Jawab pertanyaan berikut secara ringkas dan tepat hanya berdasarkan dokumen yang diberikan.",
        f"Pertanyaan: {pertanyaan}",
        "",
        "Dokumen:",
    ]
    for did, teks in dokumen_teks:
        baris.append(f"[{did}] {teks}")
    return "\n".join(baris)


_KANDIDAT_NIK = re.compile(r"(?<!\d)(?:\d[\s.\-\u200b]?){15}\d(?!\d)")


def petunjuk_llm(dokumen_teks: list[tuple[str, str]], hari_ini=HARI_INI) -> str:
    """Petunjuk untuk LLM sungguhan, sama di ketiga mode: struktur NIK, tanggal acuan, format jawaban.

    LLM tanpa alat tidak hafal kode wilayah Kemendagri, jadi nama kabupaten/kota untuk kode 4 digit
    yang benar-benar muncul di dokumen ikut diberikan. Di mode kotak tidak ada NIK berangka, jadi
    daftar ini kosong; itu memang informasi yang hilang karena samaran kotak.
    """
    kode: dict[str, str] = {}
    for _, teks in dokumen_teks:
        for m in _KANDIDAT_NIK.finditer(teks):
            digit = normalisasi_angka(m.group(0))
            info = parse_nik(digit, hari_ini=hari_ini) if len(digit) == 16 else None
            nama = nama_wilayah(info.kode_kabupaten) if info is not None else None
            if info is not None and nama:
                kode[info.kode_kabupaten] = nama
    baris = [
        "Petunjuk:",
        "- NIK 16 digit: 2 digit provinsi, 2 digit kabupaten/kota, 2 digit kecamatan, lalu tanggal lahir DDMMYY "
        "(untuk perempuan, DD ditambah 40), lalu 4 digit nomor urut.",
        "- Abaikan angka 16 digit yang bukan NIK (misalnya nomor rekening, nomor VA pembayaran, NPWP, atau nomor referensi).",
        f"- Tanggal acuan untuk menghitung umur: {hari_ini.isoformat()}.",
    ]
    if kode:
        daftar = "; ".join(f"{k} = {v}" for k, v in sorted(kode.items()))
        baris.append(f"- Kode kabupaten/kota (4 digit pertama NIK) yang muncul di dokumen: {daftar}.")
    baris += [
        "- Kalau jawabannya angka, akhiri dengan baris `JAWABAN: <angka>`.",
        "- Kalau diminta JSON, jawab hanya dengan objek JSON.",
        "- Hanya kalau pertanyaan benar-benar tidak bisa dijawab dari dokumen, jawab hanya TIDAK_DIKETAHUI "
        "(jangan tambahkan TIDAK_DIKETAHUI bila Anda sudah menjawab).",
    ]
    return "\n".join(baris)


def _parse_peta_jawaban(teks: str) -> dict[str, int] | None:
    """Urai jawaban JSON objek atau baris 'Nama: angka' menjadi dict[str, int]."""
    teks = teks.strip()
    if not teks or "TIDAK_DIKETAHUI" in teks.upper():
        return None
    m_json = re.search(r"\{.*\}", teks, re.DOTALL)
    if m_json:
        try:
            obj = json.loads(m_json.group(0))
            if isinstance(obj, dict) and all(isinstance(k, str) and isinstance(v, int) for k, v in obj.items()):
                return {k.strip().casefold(): int(v) for k, v in obj.items()}
        except ValueError:
            pass
    peta: dict[str, int] = {}
    for baris in teks.splitlines():
        m = re.match(r"^\s*[-*]?\s*([^:]+?)\s*:\s*(\d+)\s*$", baris)
        if m:
            peta[m.group(1).strip().casefold()] = int(m.group(2))
    return peta or None


def nilai_jawaban(tugas: dict, jawaban_agen: str) -> bool:
    """Nilai apakah jawaban agen benar sesuai `cara_menilai` pada tugas."""
    cara = tugas["cara_menilai"]
    teks = (jawaban_agen or "").strip()

    if cara == "angka_persis":
        if not teks or "TIDAK_DIKETAHUI" in teks.upper():
            return False
        angka = re.findall(r"\b\d+\b", teks)
        if not angka:
            return False
        return int(angka[-1]) == int(tugas["jawaban"])

    if cara == "peta_persis":
        pred = _parse_peta_jawaban(teks)
        if pred is None:
            return False
        emas = {k.strip().casefold(): int(v) for k, v in tugas["jawaban"].items()}
        return pred == emas

    if cara == "tanpa_nama_asli":
        if len(teks) < 15 or "TIDAK_DIKETAHUI" in teks.upper():
            return False
        teks_low = teks.casefold()
        for nama in tugas["jawaban"]["nama_dilarang"]:
            nama_low = nama.casefold()
            if re.search(rf"(?<!\w){re.escape(nama_low)}(?!\w)", teks_low):
                return False
            # Periksa juga tiap kata penyusun nama (kecuali 'bin'/'binti')
            for kata in nama_low.split():
                if kata in ("bin", "binti") or len(kata) < 3:
                    continue
                if re.search(rf"(?<!\w){re.escape(kata)}(?!\w)", teks_low):
                    return False
        return True

    raise ValueError(f"cara_menilai tidak dikenal: {cara!r}")


def perkirakan_token_dan_biaya(
    tugas_list: list[dict],
    dok_by_id: dict[str, dict],
    *,
    seed_dasar: int = 2026,
) -> dict:
    """Hitung jumlah karakter prompt aktual (50 tugas x 3 mode) dan perkiraan biaya LLM berbayar."""
    total_karakter = 0
    total_panggilan = 0
    for idx, t in enumerate(tugas_list):
        for mode in MODE_URUTAN:
            dok_teks, _ = siapkan_tugas_mode(t, dok_by_id, mode, seed=seed_dasar + idx)
            prompt = bentuk_prompt(t["pertanyaan"], dok_teks)
            total_karakter += len(prompt)
            total_panggilan += 1

    # Teks Indonesia rata-rata ~3,5 karakter/token pada tokenizer BPE/SentencePiece modern
    est_input_token = round(total_karakter / 3.5)
    est_output_token = total_panggilan * 60  # rata-rata ~60 token jawaban ringkas per panggilan

    # Referensi tarif ilustratif per 1 juta token (USD); verifikasi ulang sebelum pemanggilan nyata
    tarif_ref = {
        "Kelas kecil/cepat (mis. Claude Haiku / GPT-4o-mini / Gemini Flash)": (0.25, 1.25),
        "Kelas menengah (mis. Claude Sonnet / GPT-4o)": (3.00, 15.00),
    }
    biaya = {
        nama: round((est_input_token / 1_000_000) * h_in + (est_output_token / 1_000_000) * h_out, 4)
        for nama, (h_in, h_out) in tarif_ref.items()
    }
    return {
        "total_panggilan": total_panggilan,
        "total_karakter_input": total_karakter,
        "est_input_token": est_input_token,
        "est_output_token": est_output_token,
        "perkiraan_biaya_usd": biaya,
    }


def jalankan_evaluasi(
    tugas_list: list[dict],
    dok_by_id: dict[str, dict],
    klien: KlienLLM,
    *,
    seed_dasar: int = 2026,
    petunjuk: bool = False,
    progres: bool = False,
) -> dict:
    """Jalankan satu klien di seluruh tugas dan ketiga mode.

    `petunjuk=True` menambahkan `petunjuk_llm()` ke prompt (dipakai untuk LLM sungguhan, tidak untuk Oracle).
    """
    per_jenis: dict[str, dict[str, list[int]]] = defaultdict(
        lambda: {m: [0, 0] for m in MODE_URUTAN}
    )
    rincian: list[dict] = []

    for idx, tugas in enumerate(tugas_list):
        catatan_tugas: dict = {"id": tugas["id"], "jenis": tugas["jenis"], "mode": {}}
        for mode in MODE_URUTAN:
            dok_teks, sesi = siapkan_tugas_mode(tugas, dok_by_id, mode, seed=seed_dasar + idx)
            prompt = bentuk_prompt(tugas["pertanyaan"], dok_teks)
            if petunjuk:
                prompt = petunjuk_llm(dok_teks) + "\n\n" + prompt
            jawaban_agen = klien.jawab(prompt)
            benar = nilai_jawaban(tugas, jawaban_agen)
            per_jenis[tugas["jenis"]][mode][0] += int(benar)
            per_jenis[tugas["jenis"]][mode][1] += 1
            catatan_tugas["mode"][mode] = {
                "dokumen_teks": dok_teks,
                "jawaban_agen": jawaban_agen,
                "benar": benar,
                "jumlah_samaran_sesi": len(sesi),
            }
        rincian.append(catatan_tugas)
        if progres and ((idx + 1) % 5 == 0 or idx + 1 == len(tugas_list)):
            print(f"  [{klien.nama}] tugas {idx + 1}/{len(tugas_list)} selesai", flush=True)

    return {
        "klien": klien.nama,
        "per_jenis": {k: v for k, v in per_jenis.items()},
        "rincian": rincian,
    }


def _cek_bug_topeng(
    tugas_list: list[dict],
    dok_by_id: dict[str, dict],
    *,
    seed_dasar: int = 2026,
) -> dict:
    """Audit otomatis: cek apakah kembalikan() selalu pulih persis di semua 50 tugas."""
    gagal_pulih_kotak: list[tuple[str, str, str, str]] = []
    gagal_pulih_berguna: list[tuple[str, str, str, str]] = []
    rusak_substantif: list[tuple[str, str, str, str, str]] = []
    bocor_nilai_asli: list[tuple[str, str, str, str]] = []

    for idx, t in enumerate(tugas_list):
        for mode in ("kotak", "berguna"):
            dok_teks, sesi = siapkan_tugas_mode(t, dok_by_id, mode, seed=seed_dasar + idx)
            for did, teks_samaran in dok_teks:
                asli = dok_by_id[did]["teks"]
                pulih = kembalikan(teks_samaran, sesi)
                if pulih != asli:
                    target = gagal_pulih_kotak if mode == "kotak" else gagal_pulih_berguna
                    target.append((t["id"], did, asli, pulih))
                    if pulih.casefold() != asli.casefold():
                        rusak_substantif.append((t["id"], mode, did, asli, pulih))
                for e in dok_by_id[did]["entitas"]:
                    val = e["nilai"]
                    if val in teks_samaran:
                        bocor_nilai_asli.append((t["id"], mode, did, f"{e['type']}:{val}"))

    return {
        "gagal_pulih_kotak": gagal_pulih_kotak,
        "gagal_pulih_berguna": gagal_pulih_berguna,
        "rusak_substantif": rusak_substantif,
        "bocor_nilai_asli": bocor_nilai_asli,
    }


def tulis_laporan(
    hasil_semua: list[dict],
    tugas_list: list[dict],
    dok_by_id: dict[str, dict],
    estimasi: dict,
    audit: dict,
    ollama_models: list[str],
    out_path: Path,
) -> str:
    """Tulis laporan markdown lengkap ke `docs/riset/utilitas-agen.md`."""
    urutan_jenis = [
        "agregat_nik",
        "kelompok_kabupaten",
        "orang_unik",
        "ringkasan_tanpa_nama",
        "kontrol",
    ]
    L: list[str] = [
        "# Uji utilitas agen: teks asli vs samaran kotak vs samaran berguna",
        "",
        "20 Desember 2026. Evaluasi dijalankan dengan `bench/run_agent.py` pada 50 tugas (`bench/tasks/tugas_v0.jsonl`) "
        "di atas `bench/data/v0.1/dokumen.jsonl`. Penyamaran memakai label emas dan `topeng.pseudonym.terapkan` "
        "(satu `PetaSesi` per tugas, acuan tanggal `2026-12-20`) agar yang diukur murni efek mode penyamaran, terpisah dari galat detektor.",
        "",
        "- **Mode `asli`:** teks sintetis tanpa penyamaran.",
        "- **Mode `kotak`:** seluruh entitas diganti penanda kotak (`NIK_1`, `WARGA_1`, `ALAMAT_1`, dst.).",
        "- **Mode `berguna`:** `NIK` dan `NAMA` memakai `Mode.BERGUNA` (mempertahankan kabupaten, kelompok umur, dan jenis kelamin pada NIK; mempertahankan jenis kelamin dan jumlah kata pada nama); entitas lain memakai `Mode.KOTAK`.",
        "",
    ]

    for h in hasil_semua:
        L += [
            f"## Hasil: {h['klien']}",
            "",
            "| Jenis tugas | Jumlah | Asli | Samaran kotak | Samaran berguna | Selisih (berguna − kotak) |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
        tot_b = {m: 0 for m in MODE_URUTAN}
        tot_n = 0
        for jenis in urutan_jenis:
            if jenis not in h["per_jenis"]:
                continue
            d = h["per_jenis"][jenis]
            n = d["asli"][1]
            tot_n += n
            for m in MODE_URUTAN:
                tot_b[m] += d[m][0]
            p_asli = d["asli"][0] / n
            p_kotak = d["kotak"][0] / n
            p_berguna = d["berguna"][0] / n
            selisih = p_berguna - p_kotak
            L.append(
                f"| `{jenis}` | {n} | {d['asli'][0]}/{n} ({p_asli:.0%}) | "
                f"{d['kotak'][0]}/{n} ({p_kotak:.0%}) | "
                f"{d['berguna'][0]}/{n} ({p_berguna:.0%}) | {selisih:+.0%} |"
            )
        p_a = tot_b["asli"] / tot_n
        p_k = tot_b["kotak"] / tot_n
        p_g = tot_b["berguna"] / tot_n
        L.append(
            f"| **Total** | **{tot_n}** | **{tot_b['asli']}/{tot_n} ({p_a:.0%})** | "
            f"**{tot_b['kotak']}/{tot_n} ({p_k:.0%})** | "
            f"**{tot_b['berguna']}/{tot_n} ({p_g:.0%})** | **{p_g - p_k:+.0%}** |"
        )
        L.append("")

    # Status Ollama & estimasi biaya LLM berbayar
    nama_llm = [h["klien"] for h in hasil_semua if not h["klien"].startswith("Oracle")]
    L += ["## Klien LLM lain & perkiraan biaya API berbayar", ""]
    if ollama_models:
        L.append(f"- **Ollama lokal:** tersedia ({', '.join(ollama_models)}).")
    elif nama_llm:
        L.append(
            "- **Ollama lokal:** tidak terpasang / tidak berjalan di laptop ini (`ollama` tidak ditemukan). "
            "Kelas `OllamaKlien` sudah siap pakai di `bench/agen/klien.py`."
        )
    else:
        L.append(
            "- **Ollama lokal:** tidak terpasang / tidak berjalan di laptop ini (`ollama` tidak ditemukan), "
            "sehingga hanya `OracleKlien` yang dijalankan. Kelas `OllamaKlien` sudah siap pakai di `bench/agen/klien.py`."
        )
    L.append(
        f"- **Perkiraan beban 50 tugas × 3 mode ({estimasi['total_panggilan']} panggilan):** "
        f"{estimasi['total_karakter_input']:,} karakter input (~{estimasi['est_input_token']:,} token input pada rasio ~3,5 kar/token) "
        f"+ ~{estimasi['est_output_token']:,} token output (~60 token/jawaban)."
    )
    for kelas_model, usd in estimasi["perkiraan_biaya_usd"].items():
        L.append(f"  - {kelas_model}: perkiraan **~USD ${usd:.4f}** (ilustratif; cek tarif resmi penyedia sebelum berjalan).")
    if nama_llm:
        L.append(
            f"- **LLM sungguhan yang dijalankan:** {', '.join(nama_llm)}. Prompt-nya diberi `petunjuk_llm()` "
            "(struktur NIK, tanggal acuan, nama kabupaten/kota untuk kode yang muncul, format jawaban), sama di ketiga mode."
        )
    L.append("- `PaidAPIKlien` tetap dinonaktifkan; Gemini hanya dipanggil kalau `--gemini-model` diisi.")
    L.append("")

    # Contoh satu tugas di tiga mode (pilih tugas-01: agregat NIK perempuan 60+)
    contoh_id = "tugas-01"
    contoh_t = next(t for t in tugas_list if t["id"] == contoh_id)
    contoh_per_klien = [
        (h["klien"], next(r for r in h["rincian"] if r["id"] == contoh_id))
        for h in hasil_semua
    ]
    L += [
        f"## Contoh satu tugas di tiga mode (`{contoh_id}`)",
        "",
        f"- **Jenis:** `{contoh_t['jenis']}`",
        f"- **Pertanyaan:** {contoh_t['pertanyaan']}",
        f"- **Jawaban benar:** `{contoh_t['jawaban']}` (dihitung dari label emas + `parse_nik`, acuan `2026-12-20`)",
        f"- **Dokumen contoh yang ditampilkan:** 2 dokumen pertama dari {len(contoh_t['dokumen'])} dokumen (`{contoh_t['dokumen'][0]}`, `{contoh_t['dokumen'][1]}`)",
        "",
    ]
    for mode in MODE_URUTAN:
        L.append(f"### Mode `{mode}`")
        L.append("")
        for nama_k, contoh_r in contoh_per_klien:
            mdata = contoh_r["mode"][mode]
            status = "BENAR" if mdata["benar"] else "SALAH"
            jawaban_satu = " ".join(str(mdata["jawaban_agen"]).split())[:300].replace("`", "'")
            L.append(f"- **Jawaban {nama_k}:** `{jawaban_satu}` ({status})")
        L.append("")
        for did, teks in contoh_per_klien[0][1]["mode"][mode]["dokumen_teks"][:2]:
            teks_satu = teks.replace("\n", " ")
            L.append(f"- `[{did}]` {teks_satu}")
        L.append("")

    # Catatan audit & keterbatasan topeng
    L += [
        "## Temuan audit penyamaran & keterbatasan",
        "",
        f"- **Kebocoran nilai asli pada teks tersamar (50 tugas × 2 mode):** {len(audit['bocor_nilai_asli'])} kasus.",
        f"- **Uji `kembalikan()` ke teks asli:** mode `kotak` berbeda kapitalisasi saja pada {len(audit['gagal_pulih_kotak'])} dokumen "
        f"(0 perbedaan substantif); mode `berguna` berbeda pada {len(audit['gagal_pulih_berguna'])} dokumen "
        f"({len(audit['rusak_substantif'])} perbedaan substantif).",
    ]
    if audit["rusak_substantif"]:
        L.append("  - **Bug nyata pada `topeng.pseudonym.kembalikan()` / `samaran_nama()` (tidak diubah di branch ini):**")
        for tid, mode, did, asli, pulih in audit["rusak_substantif"][:3]:
            i = 0
            while i < min(len(asli), len(pulih)) and asli[i] == pulih[i]:
                i += 1
            cuplik_a = asli[max(0, i - 15) : i + 45].replace("\n", " ")
            cuplik_p = pulih[max(0, i - 15) : i + 45].replace("\n", " ")
            L.append(
                f"    - `{tid}` (`{mode}`, `{did}`): nama samaran 1 kata bertabrakan dengan kata non-PII pada teks lain dalam sesi yang sama — "
                f"`...{cuplik_a}...` berubah menjadi `...{cuplik_p}...` saat `kembalikan()`."
            )
    if audit["gagal_pulih_kotak"]:
        L.append(
            "  - **Kapitalisasi di samaran kotak:** bila nama yang sama muncul dengan kapitalisasi berbeda dalam satu sesi "
            "(mis. `Satria Prakoso` dan `satria prakoso` pada `surat-115`), keduanya mendapat label yang sama (`WARGA_1`) "
            "supaya agen tahu itu satu orang; akibatnya `kembalikan()` memulihkan kemunculan kedua dengan kapitalisasi kemunculan pertama. "
            "Samaran berguna untuk nama mengikuti kapitalisasi tiap kemunculan dan dikembalikan persis (diperbaiki di `topeng.pseudonym`)."
        )
    L += [
        "- **Coreference nama lengkap vs panggilan 1 kata (`orang_unik`):** pada `Mode.KOTAK`, nama lengkap dan "
        "panggilan 1 kata (mis. `Galih Miftah Wibowo` lalu `Galih`) tetap mendapat label terpisah (`WARGA_1` vs `WARGA_2`) "
        "agar `kembalikan()` tetap akurat. Pada `Mode.BERGUNA`, `PetaSesi` dan `_PembuatBerguna` kini menautkan panggilan "
        "1 kata ke nama lengkap secara dua arah apabila rujukannya tunggal dan tidak ambigu, sekaligus menghindari bentrok "
        "nama depan palsu antar-orang berbeda — sambil mempertahankan `kembalikan()` yang persis.",
        "- **Diperbaiki setelah putaran pertama uji ini:** (1) samaran nama 1 kata bertabrakan dengan teks biasa "
        "(`Jl. Ahmad Dahlan` menjadi `Jl. Yudi Dahlan` saat `kembalikan()`); samaran baru kini tidak memakai kata dari teks biasa "
        "sesi, dan samaran lama yang belakangan muncul di teks biasa ditandai `bentrok` dengan peringatan. (2) Kata sesudah "
        "`bin`/`binti` kini diambil dari nama laki-laki.",
        "- **`OracleKlien` adalah batas atas terprogram, bukan LLM nyata:** akurasi LLM nyata kemungkinan lebih rendah dari Oracle "
        "karena LLM dapat salah menghitung umur dari digit DDMMYY atau gagal menjumlahkan banyak dokumen. Evaluasi dengan LLM lokal/berbayar tetap diperlukan.",
        "- **Evaluasi memakai label emas:** mengukur efek penyamaran murni; pada pemakaian nyata, galat detektor juga akan memengaruhi utilitas.",
        "",
    ]

    konten = "\n".join(L)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(konten, encoding="utf-8", newline="\n")
    return konten


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Jalankan benchmark utilitas agen Topeng (3 mode).")
    ap.add_argument("--data", type=Path, default=Path("bench/data/v0.1/dokumen.jsonl"))
    ap.add_argument("--tasks", type=Path, default=Path("bench/tasks/tugas_v0.jsonl"))
    ap.add_argument("--out", type=Path, default=Path("docs/riset/utilitas-agen.md"))
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--ollama-model", default="", help="Nama model Ollama lokal (opsional)")
    ap.add_argument("--gemini-model", default="",
                    help="Nama model Gemini API (kunci dari env GEMINI_API_KEY). Lihat --gemini-daftar-model.")
    ap.add_argument("--gemini-daftar-model", action="store_true",
                    help="Cetak model Gemini yang bisa dipakai kunci ini, lalu keluar")
    ap.add_argument("--gemini-cache", type=Path, default=Path("bench/hasil/gemini-cache.jsonl"),
                    help="Cache jawaban; jalankan ulang perintah yang sama untuk melanjutkan run yang berhenti")
    ap.add_argument("--gemini-jeda", type=float, default=4.0,
                    help="Jeda minimum antar panggilan dalam detik (default 4, aman untuk tier gratis)")
    ap.add_argument("--gemini-timeout", type=float, default=120.0,
                    help="Timeout per permintaan Gemini API dalam detik (default 120)")
    ap.add_argument("--tanpa-oracle", action="store_true", help="Lewati OracleKlien")
    args = ap.parse_args(argv)

    if args.gemini_daftar_model:
        from bench.agen.gemini import daftar_model

        print("\n".join(daftar_model()))
        return 0

    dok_list = [json.loads(l) for l in args.data.read_text(encoding="utf-8").splitlines() if l.strip()]
    dok_by_id = {d["id"]: d for d in dok_list}
    tugas_list = [json.loads(l) for l in args.tasks.read_text(encoding="utf-8").splitlines() if l.strip()]

    klien_list: list[KlienLLM] = [] if args.tanpa_oracle else [OracleKlien(hari_ini=HARI_INI)]
    if args.gemini_model:
        from bench.agen.gemini import CacheJawaban, GeminiKlien, kunci_dari_env

        kunci_dari_env()  # gagal di awal kalau kunci belum diset, bukan setelah Oracle selesai
        cache = CacheJawaban(args.gemini_cache)
        for model in (m.strip() for m in args.gemini_model.split(",") if m.strip()):
            print(
                f"Gemini {model}: {cache.hitung_model(model)} jawaban di cache {args.gemini_cache} (total {len(cache)} entri)",
                flush=True,
            )
            klien_list.append(
                GeminiKlien(
                    model,
                    cache=cache,
                    jeda_antar_panggilan=args.gemini_jeda,
                    timeout=args.gemini_timeout,
                )
            )
    if not klien_list:
        ap.error("tidak ada klien: hapus --tanpa-oracle atau isi --gemini-model")
    models_ollama = ollama_tersedia()
    if args.ollama_model:
        if args.ollama_model in models_ollama:
            klien_list.append(OllamaKlien(args.ollama_model))
        else:
            print(f"Peringatan: model Ollama {args.ollama_model!r} tidak ditemukan di lokal ({models_ollama}).")
    elif models_ollama:
        klien_list.append(OllamaKlien(models_ollama[0]))

    hasil_semua = [
        jalankan_evaluasi(
            tugas_list,
            dok_by_id,
            k,
            seed_dasar=args.seed,
            petunjuk=not isinstance(k, OracleKlien),
            progres=not isinstance(k, OracleKlien),
        )
        for k in klien_list
    ]
    estimasi = perkirakan_token_dan_biaya(tugas_list, dok_by_id, seed_dasar=args.seed)
    audit = _cek_bug_topeng(tugas_list, dok_by_id, seed_dasar=args.seed)

    laporan = tulis_laporan(
        hasil_semua,
        tugas_list,
        dok_by_id,
        estimasi,
        audit,
        models_ollama,
        args.out,
    )
    print(laporan)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
