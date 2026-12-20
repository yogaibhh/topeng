"""Pengujian generator entitas sintetis bench.generator.entitas."""

from datetime import date
import random
import re

import pytest

from bench.generator.entitas import (
    _KODE_PLAT,
    _NAMA_TERLARANG,
    buat_alamat,
    buat_hp,
    buat_jkn,
    buat_nama,
    buat_nip,
    buat_npwp,
    buat_plat,
    buat_tempat_lahir,
    buat_tgl_lahir,
)
from topeng.formats.nik import normalisasi_angka, parse_nik
from topeng.formats.wilayah import nama_wilayah


def _cek_luhn_9(sembilan_digit: str) -> bool:
    total = 0
    for idx, ch in enumerate(reversed(sembilan_digit)):
        val = int(ch)
        if idx % 2 == 1:
            val *= 2
            if val > 9:
                val -= 9
        total += val
    return total % 10 == 0


def test_npwp_15_format_luhn_dan_deterministik() -> None:
    pola_15 = re.compile(r"^\d{2}\.\d{3}\.\d{3}\.\d-\d{3}\.\d{3}$")
    for seed in range(200):
        a = buat_npwp(random.Random(seed), digit=15)
        b = buat_npwp(random.Random(seed), digit=15)
        assert a == b
        assert pola_15.match(a), f"format NPWP 15 salah: {a}"
        angka = normalisasi_angka(a)
        assert len(angka) == 15 and angka.isdigit()
        assert _cek_luhn_9(angka[:9]), f"check digit Luhn gagal: {a}"


def test_npwp_16_format_dan_deterministik() -> None:
    ada_nik = False
    ada_badan = False
    acuan = date(2026, 12, 20)
    for seed in range(200):
        a = buat_npwp(random.Random(seed), digit=16)
        b = buat_npwp(random.Random(seed), digit=16)
        assert a == b
        assert len(a) == 16 and a.isascii() and a.isdigit()
        if a.startswith("0"):
            ada_badan = True
            assert _cek_luhn_9(a[1:10]), f"check digit badan gagal: {a}"
        else:
            ada_nik = True
            assert parse_nik(a, hari_ini=acuan) is not None
    assert ada_nik and ada_badan


def test_npwp_digit_invalid() -> None:
    with pytest.raises(ValueError):
        buat_npwp(random.Random(1), digit=14)


def test_jkn_format_dan_deterministik() -> None:
    for seed in range(200):
        a = buat_jkn(random.Random(seed))
        b = buat_jkn(random.Random(seed))
        assert a == b
        assert len(a) == 13 and a.isascii() and a.isdigit()
        assert a.startswith("000")
        assert a != "0" * 13


def test_plat_format_dan_deterministik() -> None:
    pola_plat = re.compile(r"^([A-Z]{1,2}) ([1-9]\d{0,3}) ([A-Z]{1,3})$")
    kode_valid = set(_KODE_PLAT)
    for seed in range(200):
        a = buat_plat(random.Random(seed))
        b = buat_plat(random.Random(seed))
        assert a == b
        m = pola_plat.match(a)
        assert m is not None, f"format plat salah: {a}"
        assert m.group(1) in kode_valid


@pytest.mark.parametrize("gaya", ["rapat", "spasi", "hubung", "+62"])
def test_hp_format_dan_deterministik(gaya: str) -> None:
    for seed in range(100):
        a = buat_hp(random.Random(seed), gaya=gaya)
        b = buat_hp(random.Random(seed), gaya=gaya)
        assert a == b
        norm = normalisasi_angka(a)
        if gaya == "rapat":
            assert a == norm
            assert a.startswith("08") and 10 <= len(a) <= 13
        elif gaya == "spasi":
            assert " " in a and "-" not in a
            assert norm.startswith("08") and 10 <= len(norm) <= 13
        elif gaya == "hubung":
            assert "-" in a and " " not in a
            assert norm.startswith("08") and 10 <= len(norm) <= 13
        elif gaya == "+62":
            assert a.startswith("+628")
            assert a[1:].isdigit() and 11 <= len(a[1:]) <= 14


def test_hp_gaya_invalid() -> None:
    with pytest.raises(ValueError):
        buat_hp(random.Random(1), gaya="titik")


def test_nama_format_gender_gelar_dan_deterministik() -> None:
    for seed in range(200):
        n1, p1 = buat_nama(random.Random(seed))
        n2, p2 = buat_nama(random.Random(seed))
        assert (n1, p1) == (n2, p2)
        assert isinstance(n1, str) and n1
        assert isinstance(p1, bool)
        assert n1.lower() not in _NAMA_TERLARANG

        # Tidak ada kata duplikat
        kata = n1.split()
        assert len(kata) == len(set(kata))

    for seed in range(50):
        nl, pl = buat_nama(random.Random(seed), perempuan=False, gelar=True)
        np, pp = buat_nama(random.Random(seed), perempuan=True, gelar=True)
        assert pl is False and pp is True
        assert "." in nl and "." in np  # gelar selalu punya tanda titik
        assert not nl.startswith("Hj. ") and not nl.startswith("Dra. ")
        assert not np.startswith("H. ") and not np.startswith("Drs. ")


def test_alamat_format_wilayah_dan_deterministik() -> None:
    for seed in range(100):
        a = buat_alamat(random.Random(seed))
        b = buat_alamat(random.Random(seed))
        assert a == b
        assert a.startswith("Jl. ")
        assert "No. " in a and "RT " in a and "/RW " in a and "Kec. " in a

    kode = "327301"
    alamat = buat_alamat(random.Random(42), kode_kecamatan=kode)
    assert f"Kec. {nama_wilayah(kode)}" in alamat
    assert nama_wilayah(kode[:4]) in alamat
    assert nama_wilayah(kode[:2]) in alamat

    with pytest.raises(ValueError):
        buat_alamat(random.Random(1), kode_kecamatan="999999")


@pytest.mark.parametrize("gaya", ["spasi", "rapat"])
def test_nip_format_gender_dan_deterministik(gaya: str) -> None:
    pola_spasi = re.compile(r"^\d{8} \d{6} [12] \d{3}$")
    for seed in range(100):
        a = buat_nip(random.Random(seed), gaya=gaya)
        b = buat_nip(random.Random(seed), gaya=gaya)
        assert a == b
        norm = normalisasi_angka(a)
        assert len(norm) == 18 and norm.isdigit()
        if gaya == "spasi":
            assert pola_spasi.match(a)
        else:
            assert a == norm

    nip_l = buat_nip(random.Random(7), perempuan=False, gaya="rapat")
    nip_p = buat_nip(random.Random(7), perempuan=True, gaya="rapat")
    assert nip_l[14] == "1"
    assert nip_p[14] == "2"

    with pytest.raises(ValueError):
        buat_nip(random.Random(1), gaya="titik")


def test_fitur_v01_entitas() -> None:
    # Alamat parsial & huruf kecil
    for seed in range(50):
        al = buat_alamat(random.Random(seed), parsial=True, huruf_kecil=True)
        assert al == al.lower()
        assert "rt " in al and ("kel." in al or "desa " in al)

    # Plat huruf kecil tanpa spasi
    pola_rapat_kecil = re.compile(r"^[a-z]{1,2}[1-9]\d{0,3}[a-z]{1,3}$")
    for seed in range(50):
        pl = buat_plat(random.Random(seed), gaya="rapat_kecil")
        assert pola_rapat_kecil.match(pl)

    # Telepon rumah
    pola_telp = re.compile(r"^(0\d{2,3}-[2-9]\d{5,7}|\(0\d{2,3}\) [2-9]\d{5,7})$")
    for seed in range(50):
        tr = buat_hp(random.Random(seed), gaya="telepon_rumah")
        assert pola_telp.match(tr), f"format telepon rumah tidak sesuai: {tr}"

    # Nama bin / binti
    for seed in range(50):
        nl, pl = buat_nama(random.Random(seed), perempuan=False, bin_binti=True)
        np, pp = buat_nama(random.Random(seed), perempuan=True, bin_binti=True)
        assert pl is False and " bin " in nl
        assert pp is True and " binti " in np

    # Tanggal & tempat lahir
    tgl_str = buat_tgl_lahir(random.Random(42), tanggal_lahir=date(1990, 5, 17))
    assert "1990" in tgl_str
    tmpt = buat_tempat_lahir(random.Random(42), kode_kecamatan="327301")
    assert tmpt == "Bandung"
