"""Peta sesi: nilai asli <-> samaran, hanya di memori (v0.1).

Nilai yang sama mendapat samaran yang sama selama satu sesi, supaya agen tetap
bisa menghitung "berapa laporan dari orang yang sama". Nomor dibandingkan
setelah pemisahnya dibuang, jadi "3201 0405 ..." dan "32010405..." satu orang.
"""

from __future__ import annotations

import re

from samaran.types import EntityType

_JENIS_ANGKA = {EntityType.NIK, EntityType.NPWP, EntityType.JKN, EntityType.HP, EntityType.NIP}
_BUKAN_ANGKA = re.compile(r"[^0-9]")


def kunci(nilai: str, jenis: EntityType) -> str:
    if jenis in _JENIS_ANGKA:
        k = _BUKAN_ANGKA.sub("", nilai)
        if jenis is EntityType.HP and k.startswith("62"):
            k = "0" + k[2:]
        return k
    return " ".join(nilai.split()).casefold()


class PetaSesi:
    def __init__(self) -> None:
        self._ke_samaran: dict[tuple[EntityType, str], str] = {}
        self._ke_asli: dict[str, str] = {}

    def samaran_untuk(self, nilai: str, jenis: EntityType, buat) -> str:
        """Kembalikan samaran yang sudah ada, atau panggil `buat(jenis)` dan simpan hasilnya."""
        k = (jenis, kunci(nilai, jenis))
        s = self._ke_samaran.get(k)
        if s is None:
            s = buat(jenis)
            if s in self._ke_asli:
                raise ValueError(f"samaran bentrok: {s}")
            self._ke_samaran[k] = s
            self._ke_asli[s] = nilai
        return s

    def asli(self, samaran: str) -> str | None:
        return self._ke_asli.get(samaran)

    def semua_samaran(self) -> list[str]:
        return list(self._ke_asli)

    def __len__(self) -> int:
        return len(self._ke_asli)
