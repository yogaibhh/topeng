"""Peta sesi: nilai asli <-> samaran, hanya di memori (v0.1).

Nilai yang sama mendapat samaran yang sama selama satu sesi, supaya agen tetap
bisa menghitung "berapa laporan dari orang yang sama". Nomor dibandingkan
setelah pemisahnya dibuang, jadi "3201 0405 ..." dan "32010405..." satu orang.
"""

from __future__ import annotations

import re
from collections.abc import Callable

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


# buat(jenis, nilai_asli) -> samaran; boleh mengembalikan None kalau tidak bisa (pemanggil pakai cadangan)
Pembuat = Callable[[EntityType, str], str]


class PetaSesi:
    def __init__(self) -> None:
        self._ke_samaran: dict[tuple[EntityType, str], str] = {}
        self._ke_asli: dict[str, str] = {}
        self._asli_dilihat: set[str] = set()

    def samaran_untuk(self, nilai: str, jenis: EntityType, buat: Pembuat, *, percobaan: int = 20) -> str:
        """Samaran yang sudah ada, atau buat baru yang tidak bentrok dengan samaran atau nilai asli lain."""
        k = (jenis, kunci(nilai, jenis))
        s = self._ke_samaran.get(k)
        if s is not None:
            return s
        self._asli_dilihat.add(kunci(nilai, jenis))
        for _ in range(percobaan):
            s = buat(jenis, nilai)
            if s not in self._ke_asli and kunci(s, jenis) not in self._asli_dilihat:
                break
        else:
            raise ValueError(f"tidak bisa membuat samaran unik untuk {jenis.value}")
        self._ke_samaran[k] = s
        self._ke_asli[s] = nilai
        return s

    def alias(self, samaran: str, asli: str) -> None:
        """Catat bentuk lain dari samaran yang sama (mis. NIK berpemisah) untuk kemunculan `asli` ini."""
        lama = self._ke_asli.get(samaran)
        if lama is not None and _BUKAN_ANGKA.sub("", lama) != _BUKAN_ANGKA.sub("", asli):
            raise ValueError("alias bentrok dengan samaran orang lain")
        self._ke_asli[samaran] = asli

    def asli(self, samaran: str) -> str | None:
        return self._ke_asli.get(samaran)

    def semua_samaran(self) -> list[str]:
        return list(self._ke_asli)

    def __len__(self) -> int:
        return len(self._ke_asli)
