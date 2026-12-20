"""Gerbang: rangkai detektor -> penengah -> samaran -> log audit.

Ini yang nanti dipanggil proxy MCP untuk setiap hasil dan argumen tool.
"""

from __future__ import annotations

from collections.abc import Sequence

from samaran.audit import LogAudit
from samaran.detectors import Detector
from samaran.merge import gabung
from samaran.policy import Kebijakan, Mode
from samaran.pseudonym import PetaSesi, kembalikan, samarkan_kotak
from samaran.types import Span


class Gerbang:
    def __init__(
        self,
        detektor: Sequence[Detector],
        *,
        kebijakan: Kebijakan | None = None,
        audit: LogAudit | None = None,
    ) -> None:
        self.detektor = list(detektor)
        self.kebijakan = kebijakan or Kebijakan()
        self.audit = audit
        self.sesi = PetaSesi()

    def deteksi(self, text: str) -> list[Span]:
        spans = gabung(*(d.detect(text) for d in self.detektor))
        return [s for s in spans if self.kebijakan.mode_untuk(s.type) is not Mode.BIARKAN]

    def samarkan(self, text: str, *, tool: str = "-") -> str:
        spans = self.deteksi(text)
        if any(self.kebijakan.mode_untuk(s.type) is Mode.BERGUNA for s in spans):
            # samaran berguna menunggu samaran.formats (NIK) dari branch generator
            raise NotImplementedError("mode berguna belum tersedia di v0.0.1")
        if self.audit:
            self.audit.catat(tool=tool, arah="hasil", spans=spans)
        return samarkan_kotak(text, spans, self.sesi)

    def kembalikan(self, text: str) -> str:
        return kembalikan(text, self.sesi)
