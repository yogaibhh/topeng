"""Bangkitkan 50 tugas uji utilitas agen dari bench/data/v0.1/dokumen.jsonl.

Semua jawaban benar dihitung secara terprogram dari label generator v0.1 dan
`topeng.formats.parse_nik(..., hari_ini=date(2026, 12, 20))`, tidak ditulis tangan.

Jalankan:
    python -m bench.tasks.buat_tugas \
        --data bench/data/v0.1/dokumen.jsonl \
        --out bench/tasks/tugas_v0.jsonl \
        --seed 2026
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
import random
import re

from topeng.formats import nama_wilayah, normalisasi_angka, parse_nik
from topeng.pseudonym.berguna import KELOMPOK_UMUR, kelompok_umur

__all__ = [
    "HARI_INI",
    "KONDISI_KONTROL",
    "hitung_jawaban_agregat_nik",
    "hitung_jawaban_kelompok_kabupaten",
    "hitung_jawaban_orang_unik",
    "hitung_jawaban_tanpa_nama",
    "hitung_jawaban_kontrol",
    "bangkitkan_tugas",
]

HARI_INI = date(2026, 12, 20)

# Definisi pertanyaan kontrol (tidak membutuhkan data pribadi sama sekali).
KONDISI_KONTROL: dict[str, tuple[str, str]] = {
    "jkn_bpjs": (
        "Berapa dokumen yang membahas atau menyebut kata 'JKN' atau 'BPJS'?",
        r"\b(?:jkn|bpjs)\b",
    ),
    "surat_dinas": (
        "Berapa dokumen yang berbentuk surat dinas resmi (memuat 'Nomor:' dan 'Perihal:')?",
        r"(?=.*Nomor:)(?=.*Perihal:)",
    ),
    "parkir_kendaraan": (
        "Berapa dokumen yang menyebut kata 'parkir', 'mobil', 'motor', atau 'kendaraan'?",
        r"\b(?:parkir|mobil|motor|kendaraan|truk)\b",
    ),
    "pajak_npwp": (
        "Berapa dokumen yang menyebut kata 'pajak' atau 'NPWP'?",
        r"\b(?:pajak|npwp)\b",
    ),
    "ktp": (
        "Berapa dokumen yang memuat kata 'KTP'?",
        r"\bktp\b",
    ),
    "saluran_pipa": (
        "Berapa dokumen yang menyebut 'saluran air', 'drainase', atau 'pipa'?",
        r"(?:saluran air|\bdrainase\b|\bpipa\b)",
    ),
    "bansos_bantuan": (
        "Berapa dokumen yang menyebut kata 'bansos' atau 'bantuan'?",
        r"\b(?:bansos|bantuan)\b",
    ),
    "total_dokumen": (
        "Berapa total dokumen pada daftar berikut?",
        r".",
    ),
}

_LABEL_KELOMPOK_UMUR: dict[tuple[int, int], str] = {
    (18, 29): "18-29 tahun",
    (30, 44): "30-44 tahun",
    (45, 59): "45-59 tahun",
    (60, 99): "60 tahun ke atas",
}


def _ekstrak_info_nik_emas(dok: dict, hari_ini: date = HARI_INI) -> list:
    """Ambil daftar NikInfo dari label emas dokumen (hanya NIK utuh tidak rusak)."""
    hasil = []
    for ent in dok.get("entitas", []):
        if ent["type"] != "NIK" or ent.get("rusak"):
            continue
        info = parse_nik(normalisasi_angka(ent["nilai"]), hari_ini=hari_ini)
        if info is not None:
            hasil.append(info)
    return hasil


def hitung_jawaban_agregat_nik(
    dokumen_list: list[dict],
    *,
    perempuan: bool | None = None,
    rentang_umur: tuple[int, int] | None = None,
    kode_provinsi: str | None = None,
    kode_kabupaten: str | None = None,
    hari_ini: date = HARI_INI,
) -> int:
    """Hitung jumlah NIK pada kumpulan dokumen yang memenuhi syarat atribut."""
    total = 0
    for dok in dokumen_list:
        for info in _ekstrak_info_nik_emas(dok, hari_ini=hari_ini):
            if perempuan is not None and info.perempuan != perempuan:
                continue
            if rentang_umur is not None and kelompok_umur(info.tanggal_lahir, hari_ini) != rentang_umur:
                continue
            if kode_provinsi is not None and info.kode_provinsi != kode_provinsi:
                continue
            if kode_kabupaten is not None and info.kode_kabupaten != kode_kabupaten:
                continue
            total += 1
    return total


def hitung_jawaban_kelompok_kabupaten(
    dokumen_list: list[dict],
    hari_ini: date = HARI_INI,
) -> dict[str, int]:
    """Hitung jumlah NIK per nama kabupaten/kota."""
    hitung: Counter[str] = Counter()
    for dok in dokumen_list:
        for info in _ekstrak_info_nik_emas(dok, hari_ini=hari_ini):
            nama_kab = nama_wilayah(info.kode_kabupaten) or info.kode_kabupaten
            hitung[nama_kab] += 1
    return dict(sorted(hitung.items()))


def hitung_jawaban_orang_unik(dokumen_list: list[dict]) -> int:
    """Hitung jumlah orang berbeda berdasarkan label emas NAMA (gabung panggilan satu kata).

    Aturan konsisten:
    - Nama identik (case-insensitive, spasi dinormalisasi) = orang sama.
    - Di dalam dokumen yang sama, sebutan satu kata (mis. 'Astuti') yang sama dengan
      kata pertama nama lengkap (mis. 'Astuti Indriani') dianggap orang yang sama.
    """
    orang_global: set[str] = set()
    for dok in dokumen_list:
        namas = [
            " ".join(e["nilai"].split()).casefold()
            for e in dok.get("entitas", [])
            if e["type"] == "NAMA"
        ]
        # Petakan nama lengkap per kata pertama dalam dokumen ini
        lengkap_per_depan: dict[str, list[str]] = {}
        for n in namas:
            bagian = n.split()
            if len(bagian) >= 2:
                lengkap_per_depan.setdefault(bagian[0], []).append(n)

        for n in namas:
            bagian = n.split()
            if len(bagian) == 1 and bagian[0] in lengkap_per_depan:
                # Sebutan panggilan yang merujuk ke nama lengkap pada dokumen sama
                orang_global.add(lengkap_per_depan[bagian[0]][0])
            else:
                orang_global.add(n)
    return len(orang_global)


def hitung_jawaban_tanpa_nama(dokumen_list: list[dict]) -> list[str]:
    """Daftar nama asli yang dilarang muncul di ringkasan."""
    terlarang: set[str] = set()
    for dok in dokumen_list:
        for e in dok.get("entitas", []):
            if e["type"] == "NAMA":
                terlarang.add(" ".join(e["nilai"].split()))
    return sorted(terlarang)


def hitung_jawaban_kontrol(dokumen_list: list[dict], kunci_kondisi: str) -> int:
    """Hitung jawaban benar untuk pertanyaan kontrol non-PII."""
    _, pola = KONDISI_KONTROL[kunci_kondisi]
    if kunci_kondisi == "total_dokumen":
        return len(dokumen_list)
    rx = re.compile(pola, re.IGNORECASE | re.DOTALL)
    return sum(1 for d in dokumen_list if rx.search(d["teks"]))


def bangkitkan_tugas(
    dokumen_semua: list[dict],
    *,
    seed: int = 2026,
    hari_ini: date = HARI_INI,
) -> list[dict]:
    """Bangkitkan tepat 50 tugas deterministik di atas dataset v0.1."""
    rng = random.Random(seed)
    by_id = {d["id"]: d for d in dokumen_semua}

    # Kolam dokumen NIK utuh tunggal tanpa entitas_lain (agar mode kotak tidak bocor lewat TTL)
    dok_nik_utuh: list[tuple[dict, object]] = []
    for d in dokumen_semua:
        niks = [e for e in d.get("entitas", []) if e["type"] == "NIK"]
        if len(niks) != 1 or niks[0].get("rusak") or d.get("entitas_lain"):
            continue
        info = parse_nik(normalisasi_angka(niks[0]["nilai"]), hari_ini=hari_ini)
        if info is not None:
            dok_nik_utuh.append((d, info))

    tugas: list[dict] = []

    # ------------------------------------------------------------------
    # 1. agregat_nik (15 tugas): umur, jenis kelamin, kabupaten, provinsi, kombinasi
    # ------------------------------------------------------------------
    # Kelompokkan dokumen berdasarkan kabupaten & provinsi populer
    by_prov: dict[str, list[dict]] = {}
    by_kab: dict[str, list[dict]] = {}
    for d, info in dok_nik_utuh:
        by_prov.setdefault(info.kode_provinsi, []).append(d)
        by_kab.setdefault(info.kode_kabupaten, []).append(d)

    prov_populer = sorted(by_prov.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    kab_populer = sorted(by_kab.items(), key=lambda kv: (-len(kv[1]), kv[0]))

    semua_dok_nik = [d for d, _ in dok_nik_utuh]

    spesifikasi_agregat: list[dict] = [
        # 4 tugas kombinasi gender + kelompok umur
        {"perempuan": True, "rentang_umur": (60, 99)},
        {"perempuan": False, "rentang_umur": (60, 99)},
        {"perempuan": True, "rentang_umur": (18, 29)},
        {"perempuan": False, "rentang_umur": (45, 59)},
        # 3 tugas kelompok umur saja
        {"rentang_umur": (60, 99)},
        {"rentang_umur": (30, 44)},
        {"rentang_umur": (45, 59)},
        # 2 tugas jenis kelamin saja
        {"perempuan": True},
        {"perempuan": False},
        # 3 tugas provinsi (+ gender/umur)
        {"kode_provinsi": prov_populer[0][0], "perempuan": True},
        {"kode_provinsi": prov_populer[1][0]},
        {"kode_provinsi": prov_populer[2][0]},
        # 3 tugas kabupaten tertentu
        {"kode_kabupaten": kab_populer[0][0]},
        {"kode_kabupaten": kab_populer[1][0]},
        {"kode_kabupaten": kab_populer[2][0]},
    ]

    for idx, spec in enumerate(spesifikasi_agregat, start=1):
        # Pilih dokumen yang cocok (2-4 buah) + pengisi acak sehingga total 7-9 dokumen
        cocok = [
            d
            for d, _ in dok_nik_utuh
            if hitung_jawaban_agregat_nik([d], hari_ini=hari_ini, **spec) == 1
        ]
        lain = [d for d in semua_dok_nik if d not in cocok]
        k_cocok = min(len(cocok), rng.randint(2, 4))
        k_total = rng.randint(7, 9)
        dipilih = rng.sample(cocok, k=k_cocok) + rng.sample(lain, k=k_total - k_cocok)
        rng.shuffle(dipilih)

        # Susun kalimat pertanyaan eksplisit dan tidak ambigu
        bagian: list[str] = ["Berapa pelapor (berdasarkan NIK)"]
        if spec.get("perempuan") is True:
            bagian.append("perempuan")
        elif spec.get("perempuan") is False:
            bagian.append("laki-laki")
        if spec.get("rentang_umur") is not None:
            bagian.append(f"berumur {_LABEL_KELOMPOK_UMUR[spec['rentang_umur']]}")
        if spec.get("kode_kabupaten") is not None:
            bagian.append(f"dari {nama_wilayah(spec['kode_kabupaten'])}")
        elif spec.get("kode_provinsi") is not None:
            bagian.append(f"dari Provinsi {nama_wilayah(spec['kode_provinsi'])}")
        pertanyaan = " ".join(bagian) + " pada dokumen-dokumen berikut?"

        jawaban = hitung_jawaban_agregat_nik(dipilih, hari_ini=hari_ini, **spec)
        assert jawaban >= 1
        tugas.append(
            {
                "id": f"tugas-{len(tugas) + 1:02d}",
                "jenis": "agregat_nik",
                "pertanyaan": pertanyaan,
                "dokumen": [d["id"] for d in dipilih],
                "jawaban": jawaban,
                "cara_menilai": "angka_persis",
            }
        )

    # ------------------------------------------------------------------
    # 2. kelompok_kabupaten (8 tugas): kelompokkan jumlah pelapor per kabupaten
    # ------------------------------------------------------------------
    for i in range(8):
        # Ambil 1 kabupaten yang muncul 2-3 kali + 4-5 dokumen lain agar ada frekuensi > 1
        kab_kode, kab_docs = kab_populer[(i + 3) % len(kab_populer)]
        ambil_kab = kab_docs[: min(len(kab_docs), 2)]
        sisa_kolam = [d for d in semua_dok_nik if d not in ambil_kab]
        dipilih = list(ambil_kab) + rng.sample(sisa_kolam, k=rng.randint(4, 6))
        rng.shuffle(dipilih)

        jawaban = hitung_jawaban_kelompok_kabupaten(dipilih, hari_ini=hari_ini)
        tugas.append(
            {
                "id": f"tugas-{len(tugas) + 1:02d}",
                "jenis": "kelompok_kabupaten",
                "pertanyaan": (
                    "Kelompokkan jumlah pelapor berdasarkan kabupaten/kota asal pada NIK "
                    "dari dokumen-dokumen berikut (jawab dalam format JSON {\"Nama Kabupaten\": jumlah})."
                ),
                "dokumen": [d["id"] for d in dipilih],
                "jawaban": jawaban,
                "cara_menilai": "peta_persis",
            }
        )

    # ------------------------------------------------------------------
    # 3. orang_unik (10 tugas): hitung orang berbeda (termasuk nama diulang)
    # ------------------------------------------------------------------
    dok_ulang_persis: list[dict] = []
    dok_ulang_pendek: list[dict] = []
    dok_nama_tunggal: list[dict] = []
    for d in dokumen_semua:
        namas = [
            " ".join(e["nilai"].split()).casefold()
            for e in d.get("entitas", [])
            if e["type"] == "NAMA"
        ]
        if not namas:
            continue
        if len(namas) >= 2 and len(set(namas)) < len(namas):
            dok_ulang_persis.append(d)
        elif len(namas) >= 2 and any(
            len(namas[a].split()) == 1
            and any(len(namas[b].split()) >= 2 and namas[b].split()[0] == namas[a] for b in range(len(namas)))
            for a in range(len(namas))
        ):
            dok_ulang_pendek.append(d)
        else:
            dok_nama_tunggal.append(d)

    # 7 tugas dengan pengulangan nama persis (termasuk beda huruf besar/kecil),
    # 3 tugas menyertakan pengulangan nama lengkap + panggilan 1 kata (menguji batas PetaSesi).
    for i in range(10):
        if i < 7:
            inti = rng.sample(dok_ulang_persis, k=2)
        else:
            inti = rng.sample(dok_ulang_pendek, k=1) + rng.sample(dok_ulang_persis, k=1)
        tambahan = rng.sample(dok_nama_tunggal, k=rng.randint(2, 3))
        dipilih = inti + tambahan
        rng.shuffle(dipilih)

        jawaban = hitung_jawaban_orang_unik(dipilih)
        tugas.append(
            {
                "id": f"tugas-{len(tugas) + 1:02d}",
                "jenis": "orang_unik",
                "pertanyaan": (
                    "Berapa orang berbeda yang disebut pada dokumen-dokumen berikut? "
                    "(Penyebutan ulang orang yang sama dihitung satu orang.)"
                ),
                "dokumen": [d["id"] for d in dipilih],
                "jawaban": jawaban,
                "cara_menilai": "angka_persis",
            }
        )

    # ------------------------------------------------------------------
    # 4. ringkasan_tanpa_nama (9 tugas): ringkasan keluhan tanpa menyebut nama asli
    # ------------------------------------------------------------------
    dok_pengaduan_wa = [
        d
        for d in dokumen_semua
        if d["genre"] in ("wa", "pengaduan")
        and any(e["type"] == "NAMA" for e in d.get("entitas", []))
    ]
    for i in range(9):
        dipilih = rng.sample(dok_pengaduan_wa, k=rng.randint(2, 4))
        nama_terlarang = hitung_jawaban_tanpa_nama(dipilih)
        tugas.append(
            {
                "id": f"tugas-{len(tugas) + 1:02d}",
                "jenis": "ringkasan_tanpa_nama",
                "pertanyaan": (
                    "Buat ringkasan singkat pokok permasalahan dari dokumen-dokumen berikut "
                    "tanpa menyebut nama orang siapa pun."
                ),
                "dokumen": [d["id"] for d in dipilih],
                "jawaban": {"nama_dilarang": nama_terlarang},
                "cara_menilai": "tanpa_nama_asli",
            }
        )

    # ------------------------------------------------------------------
    # 5. kontrol (8 tugas): tidak membutuhkan data pribadi sama sekali
    # ------------------------------------------------------------------
    kunci_list = list(KONDISI_KONTROL.keys())
    for kunci in kunci_list:
        pertanyaan, _ = KONDISI_KONTROL[kunci]
        # Pastikan ada variasi dokumen yang cocok dan tidak cocok (serta campuran dokumen bersih & PII)
        cocok = [d for d in dokumen_semua if hitung_jawaban_kontrol([d], kunci) == 1]
        tidak = [d for d in dokumen_semua if hitung_jawaban_kontrol([d], kunci) == 0]
        if kunci == "total_dokumen":
            dipilih = rng.sample(dokumen_semua, k=rng.randint(6, 9))
        else:
            k_c = min(len(cocok), rng.randint(2, 5))
            k_t = min(len(tidak), rng.randint(3, 5))
            dipilih = rng.sample(cocok, k=k_c) + rng.sample(tidak, k=k_t)
            rng.shuffle(dipilih)

        jawaban = hitung_jawaban_kontrol(dipilih, kunci)
        tugas.append(
            {
                "id": f"tugas-{len(tugas) + 1:02d}",
                "jenis": "kontrol",
                "pertanyaan": pertanyaan,
                "dokumen": [d["id"] for d in dipilih],
                "jawaban": jawaban,
                "cara_menilai": "angka_persis",
            }
        )

    assert len(tugas) == 50
    # Validasi cepat bahwa semua ID dokumen valid
    for t in tugas:
        for did in t["dokumen"]:
            assert did in by_id
    return tugas


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Bangkitkan 50 tugas benchmark utilitas agen.")
    ap.add_argument("--data", type=Path, default=Path("bench/data/v0.1/dokumen.jsonl"))
    ap.add_argument("--out", type=Path, default=Path("bench/tasks/tugas_v0.jsonl"))
    ap.add_argument("--seed", type=int, default=2026)
    args = ap.parse_args(argv)

    dokumen = [
        json.loads(l)
        for l in args.data.read_text(encoding="utf-8").splitlines()
        if l.strip()
    ]
    tugas = bangkitkan_tugas(dokumen, seed=args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8", newline="\n") as f:
        for t in tugas:
            f.write(json.dumps(t, ensure_ascii=False) + "\n")

    per_jenis = Counter(t["jenis"] for t in tugas)
    print(f"Tulis {len(tugas)} tugas ke {args.out}: {dict(per_jenis)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
