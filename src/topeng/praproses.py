"""Praproses teks sebelum detektor, dengan panjang tetap supaya posisi span tidak bergeser.

Temuan dari benchmark (docs/riset/temuan-minggu-1.md): model NER melewatkan nama
yang kapitalisasinya tak beraturan ("RInI pErMANa"). Merapikan kata seperti itu
menjadi "Rini Permana" sebelum deteksi menurunkan dokumen bocor di dataset v0
dari 53 ke 33 tanpa menambah salah deteksi. Kata yang huruf kecil semua atau
kapital semua tidak disentuh, karena itu juga gaya kata biasa.
"""

from __future__ import annotations

import re

from topeng.detectors import Detector
from topeng.types import Span

_KATA = re.compile(r"[A-Za-z]+")


def rapikan_kapital(teks: str) -> str:
    def ganti(m: re.Match[str]) -> str:
        w = m.group(0)
        if len(w) < 2 or w.islower() or w.isupper() or w.istitle():
            return w
        return w[0].upper() + w[1:].lower()

    return _KATA.sub(ganti, teks)


class DenganPraproses:
    """Bungkus detektor: deteksi dijalankan di teks yang dirapikan, span berlaku untuk teks asli."""

    def __init__(self, detektor: Detector, praproses=rapikan_kapital) -> None:
        self.detektor = detektor
        self.praproses = praproses
        self.name = f"{detektor.name}+praproses"

    def detect(self, text: str) -> list[Span]:
        rapi = self.praproses(text)
        if len(rapi) != len(text):
            raise ValueError("praproses harus mempertahankan panjang teks")
        return self.detektor.detect(rapi)
