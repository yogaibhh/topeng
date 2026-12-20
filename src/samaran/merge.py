"""Penengah tumpang-tindih antar detektor.

Aturan: untuk span yang tumpang-tindih, menangkan yang jenisnya lebih penting
(nomor identitas di atas nama dan alamat), lalu skor lebih tinggi, lalu span
lebih panjang. Span yang kalah dibuang utuh, tidak dipotong.
"""

from __future__ import annotations

from collections.abc import Iterable

from samaran.types import EntityType, Span

PRIORITAS: dict[EntityType, int] = {
    EntityType.NIK: 100,
    EntityType.NIP: 95,
    EntityType.NPWP: 90,
    EntityType.JKN: 80,
    EntityType.HP: 60,
    EntityType.NAMA: 50,
    EntityType.ALAMAT: 48,
    EntityType.PLAT: 40,
}


def gabung(*kelompok: Iterable[Span]) -> list[Span]:
    """Gabungkan hasil beberapa detektor jadi satu daftar tanpa tumpang-tindih, urut posisi."""
    semua = [s for k in kelompok for s in k]
    semua.sort(key=lambda s: (-PRIORITAS.get(s.type, 0), -s.score, -s.length, s.start))
    terpilih: list[Span] = []
    for s in semua:
        if not any(s.overlaps(t) for t in terpilih):
            terpilih.append(s)
    terpilih.sort(key=lambda s: s.start)
    return terpilih
