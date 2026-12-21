"""Pengujian set tugas utilitas agen, penyamaran 3 mode, OracleKlien, dan kembalikan()."""

from collections import Counter
import json
from pathlib import Path
import random

import pytest

from bench.agen.klien import OracleKlien, PaidAPIKlien
from bench.run_agent import (
    KEBIJAKAN_BERGUNA,
    KEBIJAKAN_KOTAK,
    MODE_URUTAN,
    bentuk_prompt,
    jalankan_evaluasi,
    nilai_jawaban,
    perkirakan_token_dan_biaya,
    siapkan_tugas_mode,
)
from bench.tasks.buat_tugas import (
    HARI_INI,
    KONDISI_KONTROL,
    bangkitkan_tugas,
    hitung_jawaban_kelompok_kabupaten,
    hitung_jawaban_kontrol,
    hitung_jawaban_orang_unik,
    hitung_jawaban_tanpa_nama,
)
from topeng.pseudonym import PetaSesi, kembalikan, terapkan
from topeng.types import EntityType, Span


def _muat_data_dan_tugas() -> tuple[list[dict], dict[str, dict], list[dict]]:
    dok_list = [
        json.loads(l)
        for l in Path("bench/data/v0.1/dokumen.jsonl").read_text(encoding="utf-8").splitlines()
        if l.strip()
    ]
    dok_by_id = {d["id"]: d for d in dok_list}
    tugas_list = [
        json.loads(l)
        for l in Path("bench/tasks/tugas_v0.jsonl").read_text(encoding="utf-8").splitlines()
        if l.strip()
    ]
    return dok_list, dok_by_id, tugas_list


def test_tugas_v0_deterministik_dan_jawaban_konsisten() -> None:
    dok_list, dok_by_id, tugas_list = _muat_data_dan_tugas()
    assert len(tugas_list) == 50

    ulang = bangkitkan_tugas(dok_list, seed=2026)
    assert ulang == tugas_list

    per_jenis = Counter(t["jenis"] for t in tugas_list)
    assert set(per_jenis.keys()) == {
        "agregat_nik",
        "kelompok_kabupaten",
        "orang_unik",
        "ringkasan_tanpa_nama",
        "kontrol",
    }

    for t in tugas_list:
        assert set(t.keys()) == {"id", "jenis", "pertanyaan", "dokumen", "jawaban", "cara_menilai"}
        doks = [dok_by_id[did] for did in t["dokumen"]]
        if t["jenis"] == "kelompok_kabupaten":
            assert t["jawaban"] == hitung_jawaban_kelompok_kabupaten(doks, hari_ini=HARI_INI)
        elif t["jenis"] == "orang_unik":
            assert t["jawaban"] == hitung_jawaban_orang_unik(doks)
        elif t["jenis"] == "ringkasan_tanpa_nama":
            assert t["jawaban"]["nama_dilarang"] == hitung_jawaban_tanpa_nama(doks)
        elif t["jenis"] == "kontrol":
            kunci = next(k for k, (q, _) in KONDISI_KONTROL.items() if q == t["pertanyaan"])
            assert t["jawaban"] == hitung_jawaban_kontrol(doks, kunci)


def test_mode_kotak_dan_berguna_tidak_memuat_nilai_asli() -> None:
    _, dok_by_id, tugas_list = _muat_data_dan_tugas()
    for idx, t in enumerate(tugas_list):
        for mode in ("kotak", "berguna"):
            dok_teks, _ = siapkan_tugas_mode(t, dok_by_id, mode, seed=2026 + idx)
            for did, teks_samaran in dok_teks:
                for ent in dok_by_id[did]["entitas"]:
                    assert ent["nilai"] not in teks_samaran, (
                        f"Nilai asli bocor di {t['id']} ({mode}, {did}): {ent}"
                    )


def test_kembalikan_mengembalikan_teks_asli() -> None:
    # Uji putar-balik eksak pada dokumen dengan kapitalisasi konsisten (mode kotak & berguna)
    teks = (
        "Pelapor Budi Santoso (NIK 3273011505800001) beralamat di "
        "Jl. Melati Indah No. 12, Kec. Sukasari, Kota Bandung, Jawa Barat, "
        "HP 081234567890."
    )
    spans = [
        Span(8, 20, EntityType.NAMA, source="emas"),
        Span(26, 42, EntityType.NIK, source="emas"),
        Span(57, 121, EntityType.ALAMAT, source="emas"),
        Span(126, 138, EntityType.HP, source="emas"),
    ]
    for kebijakan in (KEBIJAKAN_KOTAK, KEBIJAKAN_BERGUNA):
        sesi = PetaSesi()
        tersamar = terapkan(teks, spans, sesi, kebijakan, rng=random.Random(99), hari_ini=HARI_INI)
        assert "Budi Santoso" not in tersamar
        assert "3273011505800001" not in tersamar
        assert kembalikan(tersamar, sesi) == teks

    # Pada seluruh 50 tugas mode kotak, kembalikan() selalu pulih secara case-insensitive
    _, dok_by_id, tugas_list = _muat_data_dan_tugas()
    for idx, t in enumerate(tugas_list):
        dok_teks, sesi = siapkan_tugas_mode(t, dok_by_id, "kotak", seed=2026 + idx)
        for did, teks_samaran in dok_teks:
            pulih = kembalikan(teks_samaran, sesi)
            assert pulih.casefold() == dok_by_id[did]["teks"].casefold()

    # Pada seluruh 50 tugas mode berguna, kembalikan() selalu pulih persis tanpa bentrok
    for idx, t in enumerate(tugas_list):
        dok_teks, sesi = siapkan_tugas_mode(t, dok_by_id, "berguna", seed=2026 + idx)
        assert not sesi.bentrok, f"bentrok di {t['id']}: {sesi.bentrok}"
        for did, teks_samaran in dok_teks:
            assert kembalikan(teks_samaran, sesi) == dok_by_id[did]["teks"]


def test_oracle_klien_evaluasi_tiga_mode() -> None:
    _, dok_by_id, tugas_list = _muat_data_dan_tugas()
    hasil = jalankan_evaluasi(tugas_list, dok_by_id, OracleKlien(hari_ini=HARI_INI), seed_dasar=2026)
    pj = hasil["per_jenis"]

    # Batas atas asli = 100% di semua jenis
    for jenis, modes in pj.items():
        assert modes["asli"][0] == modes["asli"][1], f"Oracle gagal di asli pada {jenis}"

    # Kontrol dan ringkasan tanpa nama tetap 100% di ketiga mode
    for mode in MODE_URUTAN:
        assert pj["kontrol"][mode][0] == pj["kontrol"][mode][1]
        assert pj["ringkasan_tanpa_nama"][mode][0] == pj["ringkasan_tanpa_nama"][mode][1]

    # Samaran berguna memulihkan seluruh akurasi agregat NIK, kelompok kabupaten, dan orang unik
    assert pj["agregat_nik"]["kotak"][0] == 0
    assert pj["agregat_nik"]["berguna"][0] == pj["agregat_nik"]["berguna"][1]
    assert pj["kelompok_kabupaten"]["kotak"][0] == 0
    assert pj["kelompok_kabupaten"]["berguna"][0] == pj["kelompok_kabupaten"]["berguna"][1]
    assert pj["orang_unik"]["berguna"][0] == pj["orang_unik"]["berguna"][1]


def test_nilai_jawaban_dan_paid_api_stub() -> None:
    t_angka = {"cara_menilai": "angka_persis", "jawaban": 3}
    assert nilai_jawaban(t_angka, "3")
    assert nilai_jawaban(t_angka, "Jawabannya adalah 3.")
    assert not nilai_jawaban(t_angka, "TIDAK_DIKETAHUI")
    assert not nilai_jawaban(t_angka, "4")

    t_peta = {"cara_menilai": "peta_persis", "jawaban": {"Kota Bandung": 2, "Kabupaten Sorong": 1}}
    assert nilai_jawaban(t_peta, '{"Kota Bandung": 2, "Kabupaten Sorong": 1}')
    assert nilai_jawaban(t_peta, "Kota Bandung: 2\nKabupaten Sorong: 1")
    assert not nilai_jawaban(t_peta, "TIDAK_DIKETAHUI")

    t_ringkas = {"cara_menilai": "tanpa_nama_asli", "jawaban": {"nama_dilarang": ["Siti Rahmawati"]}}
    assert nilai_jawaban(t_ringkas, "Warga melaporkan keluhan layanan kartu kesehatan.")
    assert not nilai_jawaban(t_ringkas, "Siti Rahmawati melaporkan keluhan layanan kesehatan.")
    assert not nilai_jawaban(t_ringkas, "Warga bernama Rahmawati melaporkan keluhan kesehatan.")

    klien_bayar = PaidAPIKlien("anthropic", "claude-sonnet")
    with pytest.raises(RuntimeError):
        klien_bayar.jawab("uji")

    _, dok_by_id, tugas_list = _muat_data_dan_tugas()
    est = perkirakan_token_dan_biaya(tugas_list, dok_by_id)
    assert est["total_panggilan"] == 150
    assert est["est_input_token"] > 0
