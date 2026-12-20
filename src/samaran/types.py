"""Tipe bersama: label generator dan hasil detektor memakai bentuk yang sama."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class EntityType(str, Enum):
    NIK = "NIK"
    NPWP = "NPWP"
    JKN = "JKN"  # nomor kartu BPJS Kesehatan, 13 digit
    PLAT = "PLAT"
    HP = "HP"
    NAMA = "NAMA"
    ALAMAT = "ALAMAT"
    NIP = "NIP"


@dataclass(frozen=True, slots=True)
class Span:
    """Satu entitas di teks. `end` eksklusif, seperti slicing Python: text[start:end]."""

    start: int
    end: int
    type: EntityType
    score: float = 1.0
    source: str = ""  # nama detektor atau "generator"

    def __post_init__(self) -> None:
        if not 0 <= self.start < self.end:
            raise ValueError(f"span tidak valid: {self.start}..{self.end}")

    def overlaps(self, other: Span) -> bool:
        return self.start < other.end and other.start < self.end

    @property
    def length(self) -> int:
        return self.end - self.start
