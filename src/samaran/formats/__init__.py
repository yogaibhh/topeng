"""Modul format dan data acuan pengenal Indonesia."""

from samaran.formats.nik import NikInfo, buat_nik, normalisasi_angka, parse_nik
from samaran.formats.wilayah import kecamatan_di, nama_wilayah, semua_kecamatan

__all__ = [
    "NikInfo",
    "buat_nik",
    "kecamatan_di",
    "nama_wilayah",
    "normalisasi_angka",
    "parse_nik",
    "semua_kecamatan",
]
