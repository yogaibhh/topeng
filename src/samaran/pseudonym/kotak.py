"""Samaran kotak (NIK_1, WARGA_2), penerapan per mode, dan pengembalian ke nilai asli."""

from __future__ import annotations

import random
import re
from collections import Counter
from datetime import date

from samaran.policy import Kebijakan, Mode
from samaran.pseudonym import berguna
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

_SEMUA_KOTAK = Kebijakan(mode={j: Mode.KOTAK for j in EntityType})


class _Penomor:
    def __init__(self, sesi: PetaSesi) -> None:
        # lanjutkan nomor yang sudah dipakai di sesi ini
        self.hitung: Counter[str] = Counter()
        for s in sesi.semua_samaran():
            label, _, n = s.rpartition("_")
            if label in LABEL.values() and n.isdigit():
                self.hitung[label] = max(self.hitung[label], int(n))

    def __call__(self, jenis: EntityType, _nilai: str = "") -> str:
        label = LABEL[jenis]
        self.hitung[label] += 1
        return f"{label}_{self.hitung[label]}"


class _PembuatBerguna:
    def __init__(self, kebijakan: Kebijakan, rng: random.Random, hari_ini: date, cadangan: _Penomor) -> None:
        self.k, self.rng, self.hari_ini, self.cadangan = kebijakan, rng, hari_ini, cadangan

    def __call__(self, jenis: EntityType, nilai: str) -> str:
        if jenis is EntityType.NIK:
            digit = "".join(c for c in nilai if c.isdigit())
            baru = berguna.samaran_nik(digit, self.rng, self.k.atribut_nik, self.hari_ini) if len(digit) == 16 else None
            if baru is not None:
                return baru  # 16 digit; pemisah kemunculan ditambahkan di terapkan()
        elif jenis is EntityType.NAMA:
            return berguna.samaran_nama(nilai, self.rng)
        # jenis lain, atau NIK yang tidak bisa diurai: samaran kotak
        return self.cadangan(jenis, nilai)


def terapkan(
    text: str,
    spans: list[Span],
    sesi: PetaSesi,
    kebijakan: Kebijakan = _SEMUA_KOTAK,
    *,
    rng: random.Random | None = None,
    hari_ini: date | None = None,
) -> str:
    """Samarkan setiap span sesuai mode kebijakannya. `spans` harus tanpa tumpang-tindih (merge.gabung)."""
    penomor = _Penomor(sesi)
    pembuat_berguna = _PembuatBerguna(kebijakan, rng or random.SystemRandom(), hari_ini or date.today(), penomor)
    keluaran: list[str] = []
    pos = 0
    for s in sorted(spans, key=lambda s: s.start):
        if s.start < pos:
            raise ValueError("span tumpang-tindih; jalankan merge.gabung dulu")
        keluaran.append(text[pos : s.start])
        nilai = text[s.start : s.end]
        mode = kebijakan.mode_untuk(s.type)
        if mode is Mode.BIARKAN:
            keluaran.append(nilai)
        else:
            pembuat = pembuat_berguna if mode is Mode.BERGUNA else penomor
            samaran = sesi.samaran_untuk(nilai, s.type, pembuat)
            if samaran.isdigit() and len(samaran) == sum(c.isdigit() for c in nilai):
                # NIK berguna: ikuti pemisah kemunculan ini, catat supaya bisa dikembalikan persis
                samaran = berguna.format_seperti(samaran, nilai)
                sesi.alias(samaran, nilai)
            keluaran.append(samaran)
        pos = s.end
    keluaran.append(text[pos:])
    return "".join(keluaran)


def samarkan_kotak(text: str, spans: list[Span], sesi: PetaSesi) -> str:
    return terapkan(text, spans, sesi)


def kembalikan(text: str, sesi: PetaSesi) -> str:
    """Ganti setiap samaran yang dikenal sesi dengan nilai aslinya. Teks lain, termasuk label asing, dibiarkan."""
    samaran = sorted(sesi.semua_samaran(), key=len, reverse=True)
    if not samaran:
        return text
    pola = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, samaran)) + r")(?!\w)")
    return pola.sub(lambda m: sesi.asli(m.group(0)) or m.group(0), text)
