"""Adaptor IndoPII Mini dan Redakta. Test yang butuh model dilewati kalau TOPENG_MODEL_DIR tidak diset."""

import os
import sys
import types
from pathlib import Path

import pytest

from topeng.detectors._onnx import folder_model, pastikan_tokenizers
from topeng.types import EntityType as E

FOLDER = os.environ.get("TOPENG_MODEL_DIR")
butuh_model = pytest.mark.skipif(not FOLDER, reason="set TOPENG_MODEL_DIR ke folder induk model NER")


def test_folder_model_tanpa_argumen_dan_env_memberi_pesan_jelas(monkeypatch):
    monkeypatch.delenv("TOPENG_MODEL_DIR", raising=False)
    with pytest.raises(FileNotFoundError, match="unduh_model"):
        folder_model("indopii-mini", None)


def test_folder_model_yang_tidak_ada_ditolak(tmp_path):
    with pytest.raises(FileNotFoundError):
        folder_model("indopii-mini", tmp_path / "tidak-ada")


def test_tokenizers_versi_1_ditolak(monkeypatch):
    # modul palsu, supaya test ini jalan juga tanpa extra [ner]
    monkeypatch.setitem(sys.modules, "tokenizers", types.SimpleNamespace(__version__="1.0.0"))
    with pytest.raises(ImportError, match="tokenizers<1"):
        pastikan_tokenizers()


def test_tokenizers_versi_0_diterima(monkeypatch):
    monkeypatch.setitem(sys.modules, "tokenizers", types.SimpleNamespace(__version__="0.21.1"))
    pastikan_tokenizers()


def test_rangkaian_mode_tidak_dikenal():
    from topeng.detectors import rangkaian

    with pytest.raises(ValueError):
        rangkaian("kilat")


@pytest.fixture(scope="module")
def indopii():
    from topeng.detectors.indopii import IndoPIIDetector

    return IndoPIIDetector(Path(FOLDER) / "indopii-mini")


@pytest.fixture(scope="module")
def redakta():
    from topeng.detectors.redakta import RedaktaDetector

    return RedaktaDetector(Path(FOLDER) / "redakta-pdp-278m")


@butuh_model
def test_indopii_menemukan_nama_dan_alamat(indopii):
    t = "Saya Hendra Gunawan, tinggal di Jl. Kenanga II No. 7, RT 02 RW 09, Kel. Cempaka Putih."
    jenis = {s.type for s in indopii.detect(t)}
    assert {E.NAMA, E.ALAMAT} <= jenis
    assert all(s.source == "indopii-mini" for s in indopii.detect(t))


@butuh_model
def test_redakta_menemukan_nama(redakta):
    t = "Anak dari ibu Marlina, sdr. Dimas Pratama, sudah tiga hari demam."
    nama = [t[s.start : s.end] for s in redakta.detect(t) if s.type is E.NAMA]
    assert any("Dimas" in n for n in nama)


@butuh_model
def test_redakta_membaca_teks_lebih_dari_512_token(redakta):
    # NIK di ujung dokumen panjang: tanpa jendela bergeser, ini terpotong dan bocor
    isi = "Warga menyampaikan keluhan tentang jalan rusak di desa. " * 120
    t = isi + "NIK pelapor 3201015708850003 atas nama Siti Rahmawati."
    assert len(redakta.tok.encode(t, add_special_tokens=False).ids) > 1000
    i = t.index("3201015708850003")
    assert any(s.start <= i and s.end >= i + 16 for s in redakta.detect(t)), "NIK di akhir teks panjang lolos"


@butuh_model
def test_rangkaian_teliti_lewat_gerbang(indopii, redakta):
    from topeng.detectors import rangkaian
    from topeng.gerbang import Gerbang

    t = "a.n. Euis Komalasari, nik 3273.0244.1262.0007, hp 0812 8834 2291, motor D 4521 ABC"
    g = Gerbang(rangkaian("teliti", FOLDER))
    tersamar = g.samarkan(t)
    for asli in ("Euis", "3273.0244.1262.0007", "0812 8834 2291", "D 4521 ABC"):
        assert asli not in tersamar
    assert g.kembalikan(tersamar) == t
