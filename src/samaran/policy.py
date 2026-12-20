"""Kebijakan: per jenis entitas, samarkan kotak, samarkan berguna, atau biarkan."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from samaran.types import EntityType


class Mode(str, Enum):
    KOTAK = "kotak"
    BERGUNA = "berguna"
    BIARKAN = "biarkan"


ATRIBUT_NIK = frozenset({"provinsi", "kabupaten", "kelompok_umur", "jenis_kelamin"})


@dataclass(frozen=True)
class Kebijakan:
    mode: dict[EntityType, Mode] = field(default_factory=lambda: {j: Mode.KOTAK for j in EntityType})
    # atribut NIK yang boleh dipertahankan di samaran berguna
    atribut_nik: frozenset[str] = frozenset({"kabupaten", "kelompok_umur", "jenis_kelamin"})
    blokir_kalau_ragu: bool = False

    def __post_init__(self) -> None:
        asing = self.atribut_nik - ATRIBUT_NIK
        if asing:
            raise ValueError(f"atribut NIK tidak dikenal: {sorted(asing)}")

    def mode_untuk(self, jenis: EntityType) -> Mode:
        return self.mode.get(jenis, Mode.KOTAK)
