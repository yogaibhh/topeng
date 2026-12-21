"""Coba Topeng tanpa mengunduh model NER dan tanpa kawalLM.

Detektor di sini sengaja sederhana (regex NIK + daftar nama), hanya untuk melihat alur
samarkan -> kirim ke LLM -> kembalikan. Untuk deteksi sungguhan pakai
topeng.detectors.rangkaian("cepat" | "teliti").

    python examples/coba_tanpa_model.py

Semua data di bawah sintetis.
"""

from __future__ import annotations

import random
import re
from datetime import date

from topeng.gerbang import Gerbang
from topeng.policy import Kebijakan, Mode
from topeng.types import EntityType, Span


class DetektorContoh:
    """NIK 16 digit (boleh berpemisah titik, spasi, atau tanda hubung) dan nama dari daftar tetap."""

    name = "contoh"
    _NIK = re.compile(r"(?<!\d)\d{4}[.\s-]?\d{4}[.\s-]?\d{4}[.\s-]?\d{4}(?!\d)")

    def __init__(self, nama: list[str]) -> None:
        self.nama = nama

    def detect(self, text: str) -> list[Span]:
        spans = [Span(m.start(), m.end(), EntityType.NIK, 1.0, self.name) for m in self._NIK.finditer(text)]
        for n in self.nama:
            for m in re.finditer(re.escape(n), text):
                spans.append(Span(m.start(), m.end(), EntityType.NAMA, 1.0, self.name))
        return spans


def main() -> None:
    teks = "nik ibu 3273.0244.1262.0007 a.n. Euis Komalasari. Euis Komalasari melapor lagi kemarin."
    gerbang = Gerbang(
        [DetektorContoh(["Euis Komalasari"])],
        kebijakan=Kebijakan(mode={EntityType.NIK: Mode.BERGUNA, EntityType.NAMA: Mode.BERGUNA}),
        rng=random.Random(2026),  # hanya supaya contoh ini bisa diulang; di produksi biarkan default
        hari_ini=date(2026, 12, 21),
    )
    tersamar = gerbang.samarkan(teks, tool="baca_pengaduan")
    asli = gerbang.kembalikan(tersamar)
    print("asli      :", teks)
    print("tersamar  :", tersamar)
    print("kembali   :", asli)
    assert asli == teks
    assert "Euis" not in tersamar and "0244.1262.0007" not in tersamar


if __name__ == "__main__":
    main()
