"""Gerbang: rangkai detektor -> penengah -> samaran -> log audit.

Ini yang nanti dipanggil proxy MCP untuk setiap hasil dan argumen tool.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from datetime import date

from samaran.audit import LogAudit
from samaran.detectors import Detector
from samaran.merge import gabung
from samaran.policy import Kebijakan, Mode
from samaran.pseudonym import PetaSesi, kembalikan, terapkan
from samaran.types import Span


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
        spans = gabung(*(d.detect(text) for d in self.detektor))
        return [s for s in spans if self.kebijakan.mode_untuk(s.type) is not Mode.BIARKAN]

    def samarkan(self, text: str, *, tool: str = "-") -> str:
        spans = self.deteksi(text)
        if self.audit:
            self.audit.catat(tool=tool, arah="hasil", spans=spans)
        return terapkan(text, spans, self.sesi, self.kebijakan, rng=self.rng, hari_ini=self.hari_ini)

    def kembalikan(self, text: str) -> str:
        return kembalikan(text, self.sesi)
