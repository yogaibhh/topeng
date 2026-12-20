"""Daftar kode wilayah administrasi Indonesia (Kepmendagri 2025)."""

from __future__ import annotations

import csv
from functools import lru_cache
from importlib import resources

__all__ = ["nama_wilayah", "kecamatan_di", "semua_kecamatan"]


@lru_cache(maxsize=1)
def _muat_wilayah() -> tuple[dict[str, str], dict[str, tuple[str, ...]], tuple[str, ...]]:
    """Muat wilayah.csv sekali lalu simpan di memori."""
    nama_by_kode: dict[str, str] = {}
    kec_by_kab: dict[str, list[str]] = {}
    daftar_kec: list[str] = []

    data_file = resources.files(__package__).joinpath("data", "wilayah.csv")
    with data_file.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            kode = row["kode"].strip()
            nama = row["nama"].strip()
            nama_by_kode[kode] = nama
            if len(kode) == 6:
                daftar_kec.append(kode)
                kec_by_kab.setdefault(kode[:4], []).append(kode)

    daftar_kec.sort()
    kec_by_kab_frozen = {k: tuple(sorted(v)) for k, v in kec_by_kab.items()}
    return nama_by_kode, kec_by_kab_frozen, tuple(daftar_kec)


@lru_cache(maxsize=1)
def _set_kecamatan() -> frozenset[str]:
    """Himpunan semua kode kecamatan 6 digit untuk cek O(1)."""
    _, _, daftar_kec = _muat_wilayah()
    return frozenset(daftar_kec)


def nama_wilayah(kode: str) -> str | None:
    """Kembalikan nama wilayah untuk kode 2, 4, atau 6 digit tanpa titik."""
    nama_by_kode, _, _ = _muat_wilayah()
    return nama_by_kode.get(kode)


def kecamatan_di(kode_kabupaten: str) -> list[str]:
    """Kembalikan daftar kode kecamatan 6 digit dalam kabupaten/kota (kode 4 digit)."""
    _, kec_by_kab, _ = _muat_wilayah()
    return list(kec_by_kab.get(kode_kabupaten, ()))


def semua_kecamatan() -> list[str]:
    """Kembalikan seluruh kode kecamatan 6 digit yang terdaftar."""
    _, _, daftar_kec = _muat_wilayah()
    return list(daftar_kec)
