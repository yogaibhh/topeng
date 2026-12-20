"""Pengujian modul samaran.formats.nik."""

from datetime import date
import random

import pytest

from samaran.formats.nik import NikInfo, buat_nik, normalisasi_angka, parse_nik


def test_round_trip_1000_seed() -> None:
    acuan = date(2026, 12, 20)
    for seed in range(1000):
        nik1 = buat_nik(random.Random(seed))
        nik2 = buat_nik(random.Random(seed))
        assert nik1 == nik2
        assert len(nik1) == 16 and nik1.isascii() and nik1.isdigit()

        info = parse_nik(nik1, hari_ini=acuan)
        assert info is not None
        assert isinstance(info, NikInfo)
        assert info.kode_provinsi == nik1[0:2]
        assert info.kode_kabupaten == nik1[0:4]
        assert info.kode_kecamatan == nik1[0:6]
        assert info.nomor_urut == nik1[12:16]
        assert info.nomor_urut != "0000"

        # Bangun ulang dengan atribut hasil parse dan cek persis struktur awalnya
        ulang = buat_nik(
            random.Random(seed + 10_000),
            kode_kecamatan=info.kode_kecamatan,
            tanggal_lahir=info.tanggal_lahir,
            perempuan=info.perempuan,
        )
        assert ulang[:12] == nik1[:12]


def test_perempuan_menambah_40_ke_hari() -> None:
    tgl = date(1992, 8, 17)
    nik_l = buat_nik(random.Random(1), kode_kecamatan="327301", tanggal_lahir=tgl, perempuan=False)
    nik_p = buat_nik(random.Random(1), kode_kecamatan="327301", tanggal_lahir=tgl, perempuan=True)

    assert nik_l[6:12] == "170892"
    assert nik_p[6:12] == "570892"

    info_l = parse_nik(nik_l, hari_ini=date(2026, 12, 20))
    info_p = parse_nik(nik_p, hari_ini=date(2026, 12, 20))
    assert info_l is not None and info_l.perempuan is False and info_l.tanggal_lahir == tgl
    assert info_p is not None and info_p.perempuan is True and info_p.tanggal_lahir == tgl


@pytest.mark.parametrize(
    "nik_invalid",
    [
        "3273013102900001",  # 31 Februari (laki-laki)
        "3273017102900001",  # 31 Februari (perempuan: 31 + 40 = 71)
        "3273013002900001",  # 30 Februari
        "3273012902250001",  # 29 Februari bukan tahun kabisat (2025)
        "3273010005900001",  # hari 00
        "3273013205900001",  # hari 32 (di antara 31 dan 41)
        "3273014005900001",  # hari 40 (perempuan mulai 41)
        "3273017205900001",  # hari 72 (> 71)
        "3273011500900001",  # bulan 00
        "3273011513900001",  # bulan 13
        "9999991505900001",  # kode kecamatan tidak dikenal
        "0000001505900001",  # kode kecamatan tidak dikenal
        "3273991505900001",  # kode kecamatan tidak terdaftar di Kota Bandung
        "3273011505900000",  # nomor urut 0000
        "327301150590001",   # terlalu pendek (15 digit)
        "32730115059000012", # terlalu panjang (17 digit)
        "327301150590000A",  # non-digit
        "327301 150590 0001",  # ada spasi (belum dinormalisasi)
        "٣٢٧٣٠١١٥٠٥٩٠٠٠٠١",  # digit non-ASCII
    ],
)
def test_parse_nik_menolak_tidak_valid(nik_invalid: str) -> None:
    assert parse_nik(nik_invalid, hari_ini=date(2026, 12, 20)) is None


def test_parse_nik_tahun_kabisat() -> None:
    info_2000 = parse_nik("3273012902000001", hari_ini=date(2026, 12, 20))
    assert info_2000 is not None
    assert info_2000.tanggal_lahir == date(2000, 2, 29)

    info_1996_p = parse_nik("3273016902960001", hari_ini=date(2026, 12, 20))
    assert info_1996_p is not None
    assert info_1996_p.perempuan is True
    assert info_1996_p.tanggal_lahir == date(1996, 2, 29)

    # Pada 2000-01-15, "290200" jatuh ke 1900 (bukan tahun kabisat) -> ditolak
    assert parse_nik("3273012902000001", hari_ini=date(2000, 1, 15)) is None


def test_parse_nik_batas_abad() -> None:
    acuan = date(2026, 12, 20)
    # Lahir tepat hari ini -> 2026 (umur 0)
    assert parse_nik("3273012012260001", hari_ini=acuan).tanggal_lahir == date(2026, 12, 20)
    # Besok di tahun 2026 belum lewat -> 1926 (umur 99)
    assert parse_nik("3273012112260001", hari_ini=acuan).tanggal_lahir == date(1926, 12, 21)
    # Tahun 27 -> 1927
    assert parse_nik("3273010101270001", hari_ini=acuan).tanggal_lahir == date(1927, 1, 1)
    # Tahun 00 -> 2000
    assert parse_nik("3273010101000001", hari_ini=acuan).tanggal_lahir == date(2000, 1, 1)


def test_buat_nik_kecamatan_tidak_dikenal_error() -> None:
    with pytest.raises(ValueError):
        buat_nik(random.Random(1), kode_kecamatan="999999")


def test_normalisasi_angka() -> None:
    kotor = "\ufeff 3273.01-15\u200b05\u00a090\u201300\u00ad01 \t\n"
    assert normalisasi_angka(kotor) == "3273011505900001"
    assert normalisasi_angka("+62 812-3456.7890") == "+6281234567890"
    assert parse_nik(normalisasi_angka("3273 0115-0590.0001"), hari_ini=date(2026, 12, 20)) is not None
