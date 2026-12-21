"""Gerbang: rangkai detektor -> penengah -> samaran -> log audit.

Ini yang nanti dipanggil proxy MCP untuk setiap hasil dan argumen tool:

- `samarkan()` untuk hasil tool (server -> LLM), dicatat dengan arah "hasil";
- `kembalikan()` untuk argumen tool (LLM -> server), dicatat dengan arah "argumen".
"""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence
from datetime import date
from typing import Any

from topeng.audit import LogAudit
from topeng.detectors import Detector
from topeng.merge import gabung
from topeng.policy import Kebijakan, Mode
from topeng.pseudonym import PetaSesi, cari_samaran, kembalikan, terapkan
from topeng.types import Span


class Gerbang:
    def __init__(
        self,
        detektor: Sequence[Detector],
        *,
        kebijakan: Kebijakan | None = None,
        audit: LogAudit | None = None,
        rng: random.Random | None = None,
        hari_ini: date | None = None,
    ) -> None:
        self.detektor = list(detektor)
        self.kebijakan = kebijakan or Kebijakan()
        self.audit = audit
        self.rng = rng or random.SystemRandom()  # samaran tidak boleh bisa ditebak
        self.hari_ini = hari_ini
        self.sesi = PetaSesi()

    def deteksi(self, text: str) -> list[Span]:
        # Jenis yang dibiarkan dibuang SEBELUM penengah. Kalau dibuang sesudahnya, span "biarkan"
        # yang menang di penengah (misalnya HP yang ikut menutup nama di depannya) akan
        # meloloskan entitas lain yang seharusnya disamarkan.
        disaring = (
            [s for s in d.detect(text) if self.kebijakan.mode_untuk(s.type) is not Mode.BIARKAN]
            for d in self.detektor
        )
        return gabung(*disaring)

    def samarkan(self, text: str, *, tool: str = "-") -> str:
        spans = self.deteksi(text)
        if self.audit:
            self.audit.catat(tool=tool, arah="hasil", spans=spans)
        return terapkan(text, spans, self.sesi, self.kebijakan, rng=self.rng, hari_ini=self.hari_ini)

    def kembalikan(self, text: str, *, tool: str = "-") -> str:
        if self.audit:
            self.audit.catat(tool=tool, arah="argumen", spans=cari_samaran(text, self.sesi))
        return kembalikan(text, self.sesi)

    # ---------- struktur JSON (dipakai proxy MCP) ----------

    def samarkan_json(self, data: Any, *, tool: str = "-") -> Any:
        """Samarkan setiap nilai string di struktur JSON (kunci dibiarkan). Satu baris audit per panggilan."""
        semua: list[Span] = []

        def satu(teks: str) -> str:
            spans = self.deteksi(teks)
            semua.extend(spans)
            return terapkan(teks, spans, self.sesi, self.kebijakan, rng=self.rng, hari_ini=self.hari_ini)

        hasil = _petakan_string(data, satu)
        if self.audit:
            self.audit.catat(tool=tool, arah="hasil", spans=semua)
        return hasil

    def kembalikan_json(self, data: Any, *, tool: str = "-") -> Any:
        """Kembalikan samaran di setiap nilai string struktur JSON. Satu baris audit per panggilan."""
        semua: list[Span] = []

        def satu(teks: str) -> str:
            semua.extend(cari_samaran(teks, self.sesi))
            return kembalikan(teks, self.sesi)

        hasil = _petakan_string(data, satu)
        if self.audit:
            self.audit.catat(tool=tool, arah="argumen", spans=semua)
        return hasil


def _petakan_string(data: Any, f: Callable[[str], str]) -> Any:
    if isinstance(data, str):
        return f(data)
    if isinstance(data, list):
        return [_petakan_string(x, f) for x in data]
    if isinstance(data, dict):
        return {k: _petakan_string(v, f) for k, v in data.items()}
    return data
