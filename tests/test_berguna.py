import random
from datetime import date

import pytest

from samaran.formats import buat_nik, parse_nik
from samaran.gerbang import Gerbang
from samaran.policy import Kebijakan, Mode
from samaran.pseudonym import PetaSesi, kembalikan, terapkan
from samaran.pseudonym.berguna import (
    KELOMPOK_UMUR,
    format_seperti,
    kelompok_umur,
    samaran_nama,
    samaran_nik,
    tebak_perempuan,
)
from samaran.types import EntityType as E
from samaran.types import Span

HARI_INI = date(2026, 12, 20)
SEMUA = frozenset({"kabupaten", "kelompok_umur", "jenis_kelamin"})
BERGUNA = Kebijakan(mode={E.NIK: Mode.BERGUNA, E.NAMA: Mode.BERGUNA})


@pytest.mark.parametrize("seed", range(2000))
def test_nik_berguna_valid_dan_mempertahankan_atribut(seed):
    rng = random.Random(seed)
    asli = buat_nik(rng)
    a = parse_nik(asli, hari_ini=HARI_INI)
    baru = samaran_nik(asli, rng, SEMUA, HARI_INI)
    b = parse_nik(baru, hari_ini=HARI_INI)
    assert b is not None, baru
    assert baru != asli
    assert b.kode_kabupaten == a.kode_kabupaten
    assert b.perempuan == a.perempuan
    assert kelompok_umur(b.tanggal_lahir, HARI_INI) == kelompok_umur(a.tanggal_lahir, HARI_INI)
    assert b.tanggal_lahir != a.tanggal_lahir


def test_nik_tanpa_atribut_tidak_mengikat_kabupaten():
    rng = random.Random(1)
    asli = "3201015708850003"
    kab = {parse_nik(samaran_nik(asli, rng, frozenset(), HARI_INI), hari_ini=HARI_INI).kode_kabupaten
           for _ in range(30)}
    assert len(kab) > 1


def test_nik_tidak_valid_kembali_none():
    assert samaran_nik("9999999999999999", random.Random(0), SEMUA, HARI_INI) is None


def test_format_seperti_mempertahankan_pemisah():
    assert format_seperti("1234567890123456", "3201 0157.0885-0003") == "1234 5678.9012-3456"


def test_kelompok_umur_batas():
    assert kelompok_umur(date(1966, 12, 20), HARI_INI) == (60, 99)
    assert kelompok_umur(date(1966, 12, 21), HARI_INI) == (45, 59)
    assert KELOMPOK_UMUR[0] == (0, 17)


def test_nama_berguna_jenis_kelamin_jumlah_kata_dan_gelar():
    rng = random.Random(3)
    for _ in range(50):
        baru = samaran_nama("Drs. H. Anisa Putri, M.Si.", rng)
        kata = baru.split(" ")
        assert kata[0] == "Drs." and kata[1] == "H." and kata[-1] == "M.Si."
        assert kata[3].endswith(",") and len(kata) == 5
        assert tebak_perempuan(baru) is True
        assert "Anisa" not in baru


def test_nama_mengikuti_huruf_kapital():
    baru = samaran_nama("SUPRIYADI bin KARTO", random.Random(5))
    a, b, c = baru.split(" ")
    assert a.isupper() and b == "bin" and c.isupper()


def test_terapkan_berguna_bolak_balik_dan_konsisten():
    teks = "Ani (NIK 3201 0157 0885 0003) lapor lagi; NIK 3201015708850003 sama, HP 081234567890."
    spans = [Span(0, 3, E.NAMA), Span(9, 28, E.NIK), Span(46, 62, E.NIK), Span(72, 84, E.HP)]
    sesi = PetaSesi()
    hasil = terapkan(teks, spans, sesi, BERGUNA, rng=random.Random(9), hari_ini=HARI_INI)
    assert "Ani" not in hasil and "3201015708850003" not in hasil and "0157 0885" not in hasil
    assert "HP_1" in hasil  # HP tidak berguna -> kotak
    import re

    berspasi = re.search(r"\d{4} \d{4} \d{4} \d{4}", hasil)  # pemisah dipertahankan
    rapat = re.search(r"NIK (\d{16}) sama", hasil)
    assert berspasi and rapat
    assert berspasi.group(0).replace(" ", "") == rapat.group(1)  # orang yang sama, samaran sama
    assert kembalikan(hasil, sesi) == teks


def test_gerbang_berguna_menjawab_pertanyaan_agregat():
    """Agen tetap bisa menghitung pelapor perempuan lansia di Kabupaten Bogor dari teks tersamar."""
    rng = random.Random(11)
    nik = [buat_nik(rng, kode_kecamatan="320101", tanggal_lahir=date(1950, 3, 1), perempuan=True),
           buat_nik(rng, kode_kecamatan="320101", tanggal_lahir=date(1990, 3, 1), perempuan=True),
           buat_nik(rng, kode_kecamatan="327302", tanggal_lahir=date(1955, 3, 1), perempuan=True)]

    class Det:
        name = "uji"

        def detect(self, t):
            return [Span(t.index(n), t.index(n) + 16, E.NIK) for n in nik]

    g = Gerbang([Det()], kebijakan=BERGUNA, rng=random.Random(2), hari_ini=HARI_INI)
    tersamar = g.samarkan(" ; ".join(nik))
    hitung = 0
    for n in tersamar.split(" ; "):
        assert n not in nik
        info = parse_nik(n, hari_ini=HARI_INI)
        hitung += info.kode_kabupaten == "3201" and info.perempuan and kelompok_umur(info.tanggal_lahir, HARI_INI)[0] >= 60
    assert hitung == 1
