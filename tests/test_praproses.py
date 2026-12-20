import pytest

from topeng.praproses import DenganPraproses, rapikan_kapital
from topeng.types import EntityType as E
from topeng.types import Span


def test_rapikan_hanya_kapital_tak_beraturan():
    assert rapikan_kapital("a.n. RInI pErMANa, ujang, SUPRIYADI, Budi") == "a.n. Rini Permana, ujang, SUPRIYADI, Budi"


def test_panjang_dan_angka_tetap():
    t = "nik 3201 0157 0885 0003 hP 0812 a.N. hEsTi"
    r = rapikan_kapital(t)
    assert len(r) == len(t) and "Hp" in r and "Hesti" in r
    assert [c for c in r if c.isdigit()] == [c for c in t if c.isdigit()]


def test_detektor_dibungkus_melihat_teks_rapi():
    class NamaTitle:
        name = "uji"

        def detect(self, t):
            i = t.find("Rini Permana")
            return [Span(i, i + 12, E.NAMA)] if i >= 0 else []

    t = "a.n. RInI pErMANa ya"
    assert NamaTitle().detect(t) == []
    hasil = DenganPraproses(NamaTitle()).detect(t)
    assert t[hasil[0].start : hasil[0].end] == "RInI pErMANa"


def test_praproses_yang_mengubah_panjang_ditolak():
    class Kosong:
        name = "k"

        def detect(self, t):
            return []

    with pytest.raises(ValueError):
        DenganPraproses(Kosong(), praproses=lambda t: t + "x").detect("a")
