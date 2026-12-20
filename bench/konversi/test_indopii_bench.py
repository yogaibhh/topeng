"""Pengujian konverter IndoPII-Bench (bench.konversi.indopii_bench)."""

import json
from pathlib import Path

import pytest

from bench.konversi.indopii_bench import LABEL_LAIN, PETA_LABEL, konversi_baris, konversi_berkas
from topeng.types import EntityType


def test_peta_label_menuju_entity_type_valid() -> None:
    assert set(PETA_LABEL.values()) == set(EntityType)
    assert PETA_LABEL["NAME"] is EntityType.NAMA
    assert PETA_LABEL["ADDRESS"] is EntityType.ALAMAT
    assert PETA_LABEL["BPJS"] is EntityType.JKN
    assert PETA_LABEL["PLATE"] is EntityType.PLAT
    assert PETA_LABEL["PHONE"] is EntityType.HP
    assert not (set(PETA_LABEL.keys()) & set(LABEL_LAIN))


def test_konversi_baris_memisahkan_entitas_dan_entitas_lain() -> None:
    row = {
        "id": "demo-001",
        "genre": "chat_cs",
        "text": "Halo Rina, email rina@example.com, lahir 12-05-1990, HP 081234567890.",
        "entities": [
            {"label": "PHONE", "start": 56, "end": 68, "text": "081234567890"},
            {"label": "NAME", "start": 5, "end": 9, "text": "Rina"},
            {"label": "EMAIL", "start": 17, "end": 33, "text": "rina@example.com"},
            {"label": "BIRTH_DATE", "start": 41, "end": 51, "text": "12-05-1990"},
        ],
    }
    hasil = konversi_baris(row)
    assert hasil["id"] == "demo-001"
    assert hasil["genre"] == "chat_cs"
    assert hasil["teks"] == row["text"]
    assert hasil["entitas"] == [
        {"start": 5, "end": 9, "type": "NAMA", "nilai": "Rina"},
        {"start": 56, "end": 68, "type": "HP", "nilai": "081234567890"},
    ]
    assert hasil["entitas_lain"] == [
        {"start": 17, "end": 33, "type": "EMAIL", "nilai": "rina@example.com"},
        {"start": 41, "end": 51, "type": "BIRTH_DATE", "nilai": "12-05-1990"},
    ]


def test_konversi_baris_span_tidak_cocok_error() -> None:
    row = {
        "id": "rusak-001",
        "genre": "chat_cs",
        "text": "Halo Rina",
        "entities": [{"label": "NAME", "start": 5, "end": 9, "text": "Budi"}],
    }
    with pytest.raises(ValueError):
        konversi_baris(row)


def test_konversi_berkas_roundtrip(tmp_path: Path) -> None:
    src = tmp_path / "in.jsonl"
    dst = tmp_path / "out.jsonl"
    baris = [
        {
            "id": "a-1",
            "genre": "medical",
            "text": "Pasien Budi BPJS 0001234567890",
            "entities": [
                {"label": "NAME", "start": 7, "end": 11, "text": "Budi"},
                {"label": "BPJS", "start": 17, "end": 30, "text": "0001234567890"},
            ],
        },
        {
            "id": "a-2",
            "genre": "negatives_hard",
            "text": "Tidak ada data pribadi di sini.",
            "entities": [],
        },
    ]
    src.write_text("\n".join(json.dumps(b) for b in baris) + "\n", encoding="utf-8")

    jumlah, utama, lain = konversi_berkas(src, dst)
    assert jumlah == 2
    assert dict(utama) == {"NAMA": 1, "JKN": 1}
    assert dict(lain) == {}

    keluaran = [json.loads(l) for l in dst.read_text(encoding="utf-8").splitlines()]
    assert len(keluaran) == 2
    assert keluaran[0]["entitas"][1]["type"] == "JKN"
    assert keluaran[1]["entitas"] == []
