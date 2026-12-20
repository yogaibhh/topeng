"""Pengujian generator dokumen 4 genre, pengacau, template, dan dataset v0/v0.1."""

from collections import Counter
from datetime import date
import json
from pathlib import Path
import random
import re

import pytest

from bench.generator.dokumen import GENRE_VALID, buat_dokumen, muat_template
from bench.generator.pengacau import (
    NAMA_PENGACAU,
    kapital_acak_nama,
    karakter_tak_terlihat,
    nik_salah_ketik,
    panjangkan_huruf,
    pengecoh_16_digit,
    pisah_nomor,
    salah_ketik,
)
from topeng.formats.nik import normalisasi_angka, parse_nik
from topeng.types import EntityType, Span

_ACUAN = date(2026, 12, 20)
_VALID_TYPES = {t.value for t in EntityType}
_VALID_LAIN_TYPES = {"TEMPAT_LAHIR", "TGL_LAHIR"}


def _cek_invarian_dokumen(dok: dict, *, wajib_entitas_lain: bool = False) -> None:
    kunci_wajib = {"id", "genre", "teks", "entitas", "pengacau"}
    if wajib_entitas_lain:
        assert set(dok.keys()) == kunci_wajib | {"entitas_lain"}
    else:
        assert kunci_wajib.issubset(set(dok.keys()))
    assert dok["genre"] in GENRE_VALID
    teks = dok["teks"]
    assert isinstance(teks, str) and teks

    entitas_utama = dok["entitas"]
    entitas_lain = dok.get("entitas_lain", [])

    # Validasi span utama + entitas_lain tidak saling tumpang-tindih
    semua_span: list[Span] = []
    semua_terurut = sorted(entitas_utama + entitas_lain, key=lambda e: (e["start"], e["end"]))
    prev_end = 0
    for ent in semua_terurut:
        start, end = ent["start"], ent["end"]
        assert 0 <= start < end <= len(teks)
        assert start >= prev_end, f"label tumpang-tindih pada {dok['id']}: {semua_terurut}"
        assert teks[start:end] == ent["nilai"], (
            f"teks[{start}:{end}]={teks[start:end]!r} != nilai={ent['nilai']!r}"
        )
        prev_end = end

    for ent in entitas_utama:
        assert {"start", "end", "type", "nilai"}.issubset(set(ent.keys()))
        assert ent["type"] in _VALID_TYPES
        span = Span(start=ent["start"], end=ent["end"], type=EntityType(ent["type"]), source="generator")
        for s in semua_span:
            assert not span.overlaps(s)
        semua_span.append(span)

        if ent["type"] == EntityType.NIK.value:
            nik_norm = normalisasi_angka(ent["nilai"])
            if ent.get("rusak"):
                assert len(nik_norm) == 15 and nik_norm.isdigit()
            else:
                assert parse_nik(nik_norm, hari_ini=_ACUAN) is not None, (
                    f"NIK di label tidak valid setelah normalisasi: {ent['nilai']!r} -> {nik_norm!r}"
                )

    for ent in entitas_lain:
        assert set(ent.keys()) == {"start", "end", "type", "nilai"}
        assert ent["type"] in _VALID_LAIN_TYPES

    for nama_p in dok["pengacau"]:
        assert nama_p in NAMA_PENGACAU


def test_template_4_genre_memenuhi_syarat() -> None:
    pola_nik_hardcoded = re.compile(r"\b\d{16}\b")
    for genre in GENRE_VALID:
        templates = muat_template(genre)
        assert len(templates) >= 25, f"genre {genre} hanya punya {len(templates)} template"
        bersih = [t for t in templates if "{" not in t]
        assert len(bersih) >= 2, f"genre {genre} kurang template bersih tanpa slot"
        rasio_bersih = len(bersih) / len(templates)
        assert 0.08 <= rasio_bersih <= 0.15
        for tpl in templates:
            assert not pola_nik_hardcoded.search(tpl), f"angka 16 digit hardcoded di {genre}: {tpl}"


def test_200_seed_semua_genre_valid_dan_deterministik() -> None:
    for seed in range(200):
        for genre in GENRE_VALID:
            dok1 = buat_dokumen(random.Random(seed), genre)
            dok2 = buat_dokumen(random.Random(seed), genre)
            assert dok1 == dok2
            _cek_invarian_dokumen(dok1, wajib_entitas_lain=True)


def test_genre_tidak_valid_error() -> None:
    with pytest.raises(ValueError):
        buat_dokumen(random.Random(1), "email")


def test_setiap_pengacau_menggeser_span_dengan_benar() -> None:
    teks_awal = (
        "Permisi pak, sy Siti Rahmawati mau cek berkas. "
        "Nik 3273015708920001 dan hp 081234567890. Terima kasih banyak."
    )
    ent_awal = [
        {"start": 16, "end": 30, "type": "NAMA", "nilai": "Siti Rahmawati"},
        {"start": 51, "end": 67, "type": "NIK", "nilai": "3273015708920001"},
        {"start": 75, "end": 87, "type": "HP", "nilai": "081234567890"},
    ]
    for ent in ent_awal:
        assert teks_awal[ent["start"] : ent["end"]] == ent["nilai"]

    # 1. pisah_nomor
    t, e, berubah = pisah_nomor(random.Random(1), teks_awal, ent_awal)
    assert berubah
    assert any(c in e[1]["nilai"] or c in e[2]["nilai"] for c in (" ", ".", "-"))
    _cek_invarian_dokumen({"id": "t1", "genre": "wa", "teks": t, "entitas": e, "pengacau": ["pisah_nomor"]})

    # 2. karakter_tak_terlihat
    t, e, berubah = karakter_tak_terlihat(random.Random(2), teks_awal, ent_awal)
    assert berubah
    assert "\u200b" in t
    assert any("\u200b" in ent["nilai"] for ent in e)
    _cek_invarian_dokumen({"id": "t2", "genre": "wa", "teks": t, "entitas": e, "pengacau": ["karakter_tak_terlihat"]})

    # 3. kapital_acak_nama
    t, e, berubah = kapital_acak_nama(random.Random(3), teks_awal, ent_awal)
    assert berubah
    assert e[0]["nilai"] != "Siti Rahmawati"
    assert e[0]["nilai"].lower() == "siti rahmawati"
    _cek_invarian_dokumen({"id": "t3", "genre": "wa", "teks": t, "entitas": e, "pengacau": ["kapital_acak_nama"]})

    # 4. panjangkan_huruf (hanya di luar entitas -> nilai entitas tak berubah, span bergeser)
    t, e, berubah = panjangkan_huruf(random.Random(4), teks_awal, ent_awal)
    assert berubah
    assert len(t) > len(teks_awal)
    assert [x["nilai"] for x in e] == [x["nilai"] for x in ent_awal]
    _cek_invarian_dokumen({"id": "t4", "genre": "wa", "teks": t, "entitas": e, "pengacau": ["panjangkan_huruf"]})

    # 5. salah_ketik (hanya di luar entitas -> nilai entitas tetap utuh)
    t, e, berubah = salah_ketik(random.Random(5), teks_awal, ent_awal)
    assert berubah
    assert t != teks_awal
    assert [x["nilai"] for x in e] == [x["nilai"] for x in ent_awal]
    _cek_invarian_dokumen({"id": "t5", "genre": "wa", "teks": t, "entitas": e, "pengacau": ["salah_ketik"]})

    # 6. pengecoh_16_digit (termasuk tengah paragraf; jumlah label tetap sama)
    ada_tengah = False
    for seed in range(30):
        t, e, berubah = pengecoh_16_digit(random.Random(seed), teks_awal, ent_awal)
        assert berubah
        assert len(e) == len(ent_awal)
        assert [x["nilai"] for x in e] == [x["nilai"] for x in ent_awal]
        if e[0]["start"] == ent_awal[0]["start"] and e[1]["start"] > ent_awal[1]["start"]:
            ada_tengah = True
        _cek_invarian_dokumen(
            {"id": f"t6-{seed}", "genre": "wa", "teks": t, "entitas": e, "pengacau": ["pengecoh_16_digit"]}
        )
    assert ada_tengah

    # 7. nik_salah_ketik (hilangkan 1 digit -> 15 digit, tandai rusak=True, geser HP)
    t, e, berubah = nik_salah_ketik(random.Random(6), teks_awal, ent_awal)
    assert berubah
    assert e[1].get("rusak") is True
    assert len(normalisasi_angka(e[1]["nilai"])) == 15
    assert e[2]["start"] == ent_awal[2]["start"] - 1
    assert e[2]["nilai"] == ent_awal[2]["nilai"]
    _cek_invarian_dokumen({"id": "t7", "genre": "wa", "teks": t, "entitas": e, "pengacau": ["nik_salah_ketik"]})


def test_dataset_v0_valid_dan_lengkap() -> None:
    jalur = Path("bench/data/v0/dokumen.jsonl")
    assert jalur.exists()
    baris = jalur.read_text(encoding="utf-8").splitlines()
    assert len(baris) == 600

    hitung_genre: Counter[str] = Counter()
    hitung_entitas: Counter[str] = Counter()
    dok_bersih = 0
    ids: set[str] = set()

    for line in baris:
        dok = json.loads(line)
        _cek_invarian_dokumen(dok)
        assert dok["id"] not in ids
        ids.add(dok["id"])
        hitung_genre[dok["genre"]] += 1
        if not dok["entitas"]:
            dok_bersih += 1
        for ent in dok["entitas"]:
            hitung_entitas[ent["type"]] += 1

    for genre in GENRE_VALID:
        assert hitung_genre[genre] == 150
    assert dok_bersih >= 30
    assert set(hitung_entitas.keys()) == _VALID_TYPES


def test_dataset_v01_valid_dan_kasus_tepi_hadir() -> None:
    jalur = Path("bench/data/v0.1/dokumen.jsonl")
    assert jalur.exists()
    baris = jalur.read_text(encoding="utf-8").splitlines()
    assert len(baris) == 600

    hitung_genre: Counter[str] = Counter()
    hitung_entitas: Counter[str] = Counter()
    hitung_lain: Counter[str] = Counter()
    nik_rusak = 0
    plat_rapat_kecil = 0
    telepon_rumah = 0
    nama_bin_binti = 0
    alamat_huruf_kecil = 0

    for line in baris:
        dok = json.loads(line)
        _cek_invarian_dokumen(dok, wajib_entitas_lain=True)
        hitung_genre[dok["genre"]] += 1
        for ent in dok["entitas"]:
            hitung_entitas[ent["type"]] += 1
            val = ent["nilai"]
            if ent["type"] == "NIK" and ent.get("rusak"):
                nik_rusak += 1
            elif ent["type"] == "PLAT" and " " not in val and val == val.lower():
                plat_rapat_kecil += 1
            elif ent["type"] == "HP" and (val.startswith("(") or re.match(r"^0[2-7]\d{1,2}-", val)):
                telepon_rumah += 1
            elif ent["type"] == "NAMA" and (" bin " in val.lower() or " binti " in val.lower()):
                nama_bin_binti += 1
            elif ent["type"] == "ALAMAT" and val == val.lower():
                alamat_huruf_kecil += 1
        for ent in dok["entitas_lain"]:
            hitung_lain[ent["type"]] += 1

    for genre in GENRE_VALID:
        assert hitung_genre[genre] == 150
    assert set(hitung_entitas.keys()) == _VALID_TYPES
    assert set(hitung_lain.keys()) == _VALID_LAIN_TYPES
    assert nik_rusak >= 10
    assert plat_rapat_kecil >= 15
    assert telepon_rumah >= 20
    assert nama_bin_binti >= 30
    assert alamat_huruf_kecil >= 20
