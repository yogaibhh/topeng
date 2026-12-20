"""Pengujian generator dokumen 4 genre, pengacau, template, dan dataset v0."""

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
    panjangkan_huruf,
    pengecoh_16_digit,
    pisah_nomor,
    salah_ketik,
)
from samaran.formats.nik import normalisasi_angka, parse_nik
from samaran.types import EntityType, Span

_ACUAN = date(2026, 12, 20)
_VALID_TYPES = {t.value for t in EntityType}


def _cek_invarian_dokumen(dok: dict) -> None:
    assert set(dok.keys()) == {"id", "genre", "teks", "entitas", "pengacau"}
    assert dok["genre"] in GENRE_VALID
    teks = dok["teks"]
    assert isinstance(teks, str) and teks

    spans: list[Span] = []
    prev_end = 0
    for ent in dok["entitas"]:
        assert set(ent.keys()) == {"start", "end", "type", "nilai"}
        assert ent["type"] in _VALID_TYPES
        start, end = ent["start"], ent["end"]
        assert 0 <= start < end <= len(teks)
        assert start >= prev_end, f"label tumpang-tindih pada {dok['id']}: {dok['entitas']}"
        assert teks[start:end] == ent["nilai"], (
            f"teks[{start}:{end}]={teks[start:end]!r} != nilai={ent['nilai']!r}"
        )
        span = Span(start=start, end=end, type=EntityType(ent["type"]), source="generator")
        for s in spans:
            assert not span.overlaps(s)
        spans.append(span)
        prev_end = end

        if ent["type"] == EntityType.NIK.value:
            nik_norm = normalisasi_angka(ent["nilai"])
            assert parse_nik(nik_norm, hari_ini=_ACUAN) is not None, (
                f"NIK di label tidak valid setelah normalisasi: {ent['nilai']!r} -> {nik_norm!r}"
            )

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
            _cek_invarian_dokumen(dok1)


def test_genre_tidak_valid_error() -> None:
    with pytest.raises(ValueError):
        buat_dokumen(random.Random(1), "email")


def test_setiap_pengacau_menggeser_span_dengan_benar() -> None:
    teks_awal = (
        "permisi pak, sy Siti Rahmawati mau cek berkas. "
        "nik 3273015708920001 dan hp 081234567890 terima kasih"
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

    # 6. pengecoh_16_digit (tambah 16 digit bukan NIK, jumlah label tetap sama)
    for seed in range(20):
        t, e, berubah = pengecoh_16_digit(random.Random(seed), teks_awal, ent_awal)
        assert berubah
        assert len(e) == len(ent_awal)
        assert [x["nilai"] for x in e] == [x["nilai"] for x in ent_awal]
        _cek_invarian_dokumen(
            {"id": f"t6-{seed}", "genre": "wa", "teks": t, "entitas": e, "pengacau": ["pengecoh_16_digit"]}
        )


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
