"""Parser, generator, dan normalisasi untuk struktur NIK 16 digit (PP 40/2019)."""

from __future__ import annotations

import random
import unicodedata
from dataclasses import dataclass
from datetime import date, timedelta

from samaran.formats.wilayah import _muat_wilayah, _set_kecamatan

__all__ = ["NikInfo", "parse_nik", "buat_nik", "normalisasi_angka"]

# Rentang tanggal lahir deterministik untuk buat_nik() saat tanggal_lahir=None.
# Mewakili warga dewasa (usia 20-76 pada 2026) dan aman dalam jendela 0..100 tahun.
_TGL_LAHIR_MIN = date(1950, 1, 1)
_TGL_LAHIR_MAX = date(2006, 12, 31)
_RENTANG_HARI = (_TGL_LAHIR_MAX - _TGL_LAHIR_MIN).days

# Tanda hubung / dash Unicode dan titik yang dibuang oleh normalisasi_angka.
_PEMISAH_BUANG = frozenset(
    {
        ".",
        "-",
        "\u2010",  # HYPHEN
        "\u2011",  # NON-BREAKING HYPHEN
        "\u2012",  # FIGURE DASH
        "\u2013",  # EN DASH
        "\u2014",  # EM DASH
        "\u2212",  # MINUS SIGN
    }
)
_KATEGORI_TAK_TERLIHAT = frozenset({"Cf", "Cc", "Zs", "Zl", "Zp"})


@dataclass(frozen=True)
class NikInfo:
    kode_provinsi: str      # 2 digit
    kode_kabupaten: str     # 4 digit (provinsi + kabupaten)
    kode_kecamatan: str     # 6 digit
    tanggal_lahir: date
    perempuan: bool
    nomor_urut: str         # 4 digit


def normalisasi_angka(teks: str) -> str:
    """Buang spasi, titik, tanda hubung, dan karakter tak terlihat dari teks angka."""
    hasil: list[str] = []
    for ch in teks:
        if ch.isspace() or ch in _PEMISAH_BUANG:
            continue
        if unicodedata.category(ch) in _KATEGORI_TAK_TERLIHAT:
            continue
        hasil.append(ch)
    return "".join(hasil)


def parse_nik(nik: str, *, hari_ini: date | None = None) -> NikInfo | None:
    """Urai NIK 16 digit tanpa pemisah; kembalikan None jika struktur tidak valid."""
    if len(nik) != 16 or not (nik.isascii() and nik.isdigit()):
        return None

    kode_kecamatan = nik[0:6]
    if kode_kecamatan not in _set_kecamatan():
        return None

    nomor_urut = nik[12:16]
    if nomor_urut == "0000":
        return None

    hari_raw = int(nik[6:8])
    bulan = int(nik[8:10])
    tahun_2d = int(nik[10:12])

    if 1 <= hari_raw <= 31:
        perempuan = False
        hari = hari_raw
    elif 41 <= hari_raw <= 71:
        perempuan = True
        hari = hari_raw - 40
    else:
        return None

    if not 1 <= bulan <= 12:
        return None

    acuan = hari_ini if hari_ini is not None else date.today()
    tahun = (acuan.year // 100) * 100 + tahun_2d
    if tahun > acuan.year or (tahun == acuan.year and (bulan, hari) > (acuan.month, acuan.day)):
        tahun -= 100

    try:
        tanggal_lahir = date(tahun, bulan, hari)
    except ValueError:
        return None

    return NikInfo(
        kode_provinsi=nik[0:2],
        kode_kabupaten=nik[0:4],
        kode_kecamatan=kode_kecamatan,
        tanggal_lahir=tanggal_lahir,
        perempuan=perempuan,
        nomor_urut=nomor_urut,
    )


def buat_nik(
    rng: random.Random,
    *,
    kode_kecamatan: str | None = None,
    tanggal_lahir: date | None = None,
    perempuan: bool | None = None,
) -> str:
    """Buat NIK sintetis 16 digit yang strukturnya valid; argumen None dipilih acak."""
    if kode_kecamatan is None:
        _, _, daftar_kec = _muat_wilayah()
        kec = rng.choice(daftar_kec)
    else:
        if kode_kecamatan not in _set_kecamatan():
            raise ValueError(f"kode kecamatan tidak dikenal: {kode_kecamatan!r}")
        kec = kode_kecamatan

    if tanggal_lahir is None:
        tgl = _TGL_LAHIR_MIN + timedelta(days=rng.randint(0, _RENTANG_HARI))
    else:
        tgl = tanggal_lahir

    if perempuan is None:
        is_perempuan = rng.choice((False, True))
    else:
        is_perempuan = perempuan

    hari_kode = tgl.day + (40 if is_perempuan else 0)
    urut = rng.randint(1, 9999)
    return f"{kec}{hari_kode:02d}{tgl.month:02d}{tgl.year % 100:02d}{urut:04d}"
