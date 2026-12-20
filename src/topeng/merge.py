"""Penengah tumpang-tindih antar detektor.

Span yang saling tumpang-tindih (langsung atau berantai) dikelompokkan. Untuk
tiap kelompok:

1. Kalau ada span yang menutup seluruh kelompok, pilih yang terbaik di antara
   span itu: jenis lebih penting (nomor identitas di atas nama dan alamat), lalu
   skor lebih tinggi, lalu lebih panjang.
2. Kalau tidak ada, pilih span terbaik dan perlebar sampai menutup seluruh
   kelompok.

Alasannya: membuang span yang kalah bisa meninggalkan sisa yang bocor. Contoh
dari benchmark v0.1: Redakta membaca NPWP '0027449487296000' sebagai NIK
'27449487296000'; kalau NIK itu menang dan NPWP utuh dari detektor lain dibuang,
'00' di depan tetap terlihat. Untuk gerbang privasi, menutup terlalu luas lebih
aman daripada menyisakan potongan.
"""

from __future__ import annotations

from collections.abc import Iterable

from topeng.types import EntityType, Span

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


def _peringkat(s: Span) -> tuple:
    return (PRIORITAS.get(s.type, 0), s.score, s.length, -s.start)


def gabung(*kelompok: Iterable[Span]) -> list[Span]:
    """Gabungkan hasil beberapa detektor jadi satu daftar tanpa tumpang-tindih, urut posisi."""
    semua = sorted((s for k in kelompok for s in k), key=lambda s: (s.start, -s.end))
    hasil: list[Span] = []
    i = 0
    while i < len(semua):
        grup = [semua[i]]
        akhir = semua[i].end
        i += 1
        while i < len(semua) and semua[i].start < akhir:
            grup.append(semua[i])
            akhir = max(akhir, semua[i].end)
            i += 1
        awal = grup[0].start
        penuh = [s for s in grup if s.start == awal and s.end == akhir]
        if penuh:
            hasil.append(max(penuh, key=_peringkat))
        else:
            terbaik = max(grup, key=_peringkat)
            hasil.append(Span(awal, akhir, terbaik.type, terbaik.score, terbaik.source))
    return hasil
