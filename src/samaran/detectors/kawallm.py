"""Adaptor kawalLM (Apache-2.0) untuk nomor: NIK, NPWP, BPJS Kesehatan, plat, HP, NIP.

Pasang dengan `pip install samaran[kawallm]`.
"""

from __future__ import annotations

from samaran.types import EntityType, Span

# Jenis kawalLM yang belum punya padanan di EntityType sengaja dilewati
# (EMAIL, rekening, paspor, dll.) sampai benchmark mencakupnya.
PETA_JENIS: dict[str, EntityType] = {
    "ID_NIK": EntityType.NIK,
    "ID_NPWP": EntityType.NPWP,
    "ID_BPJS_KES": EntityType.JKN,
    "ID_PLATE": EntityType.PLAT,
    "ID_PHONE": EntityType.HP,
    "ID_NIP": EntityType.NIP,
}


class KawalLMDetector:
    name = "kawallm"

    def __init__(self, *, check_region: bool = True) -> None:
        try:
            import kawallm
        except ImportError as e:  # pragma: no cover - tergantung instalasi
            raise ImportError("kawalLM belum terpasang: pip install 'samaran[kawallm]'") from e
        self._detect = kawallm.detect_pii
        self._check_region = check_region

    def detect(self, text: str) -> list[Span]:
        spans: list[Span] = []
        for m in self._detect(text, check_region=self._check_region):
            jenis = PETA_JENIS.get(m.entity)
            if jenis is None or m.end <= m.start:
                continue
            spans.append(Span(m.start, m.end, jenis, float(m.score), self.name))
        return spans
