"""Samaran kotak: ganti entitas dengan label bernomor (NIK_1, WARGA_2) yang bisa dikembalikan."""

from __future__ import annotations

import re
from collections import Counter

from samaran.pseudonym.sesi import PetaSesi
from samaran.types import EntityType, Span

LABEL: dict[EntityType, str] = {
    EntityType.NIK: "NIK",
    EntityType.NPWP: "NPWP",
    EntityType.JKN: "JKN",
    EntityType.PLAT: "PLAT",
    EntityType.HP: "HP",
    EntityType.NAMA: "WARGA",
    EntityType.ALAMAT: "ALAMAT",
    EntityType.NIP: "NIP",
}

_POLA_LABEL = re.compile(r"\b(?:" + "|".join(sorted(set(LABEL.values()))) + r")_\d+\b")


class _Penomor:
    def __init__(self, sesi: PetaSesi) -> None:
        # lanjutkan nomor yang sudah dipakai di sesi ini
        self.hitung: Counter[str] = Counter()
        for s in sesi.semua_samaran():
            label, _, n = s.rpartition("_")
            if n.isdigit():
                self.hitung[label] = max(self.hitung[label], int(n))

    def __call__(self, jenis: EntityType) -> str:
        label = LABEL[jenis]
        self.hitung[label] += 1
        return f"{label}_{self.hitung[label]}"


def samarkan_kotak(text: str, spans: list[Span], sesi: PetaSesi) -> str:
    """`spans` harus sudah tanpa tumpang-tindih (lihat merge.gabung)."""
    penomor = _Penomor(sesi)
    keluaran: list[str] = []
    pos = 0
    for s in sorted(spans, key=lambda s: s.start):
        if s.start < pos:
            raise ValueError("span tumpang-tindih; jalankan merge.gabung dulu")
        keluaran.append(text[pos : s.start])
        keluaran.append(sesi.samaran_untuk(text[s.start : s.end], s.type, penomor))
        pos = s.end
    keluaran.append(text[pos:])
    return "".join(keluaran)


def kembalikan(text: str, sesi: PetaSesi) -> str:
    """Ganti setiap label yang dikenal sesi dengan nilai aslinya. Label asing dibiarkan."""
    return _POLA_LABEL.sub(lambda m: sesi.asli(m.group(0)) or m.group(0), text)
