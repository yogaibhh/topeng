"""Adaptor IndoPII Mini (Apache-2.0, AIbnuHibban/indopii-mini): aturan + model ONNX 19,6 juta parameter.

Kuat di nama, alamat, plat, dan JKN. Paket `indopii` tidak ada di PyPI; ia ikut di
repo model Hugging Face, jadi adaptor ini memuatnya dari folder model yang sudah
diunduh (`topeng.detectors.unduh_model("indopii-mini", folder)`). Baca kodenya
sebelum dipakai: ini kode pihak ketiga yang dijalankan di proses Anda.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from topeng.detectors._onnx import folder_model, pastikan_tokenizers
from topeng.types import EntityType, Span

PETA_JENIS: dict[str, EntityType] = {
    "NAME": EntityType.NAMA,
    "ADDRESS": EntityType.ALAMAT,
    "NIK": EntityType.NIK,
    "NPWP": EntityType.NPWP,
    "BPJS": EntityType.JKN,
    "PLATE": EntityType.PLAT,
    "PHONE": EntityType.HP,
    "NIP": EntityType.NIP,
}


def _muat_paket(folder: Path):
    if "indopii" in sys.modules:
        return sys.modules["indopii"]
    init = folder / "indopii" / "__init__.py"
    if not init.is_file():
        raise FileNotFoundError(f"paket indopii tidak ada di {folder}")
    spec = importlib.util.spec_from_file_location("indopii", init, submodule_search_locations=[str(init.parent)])
    modul = importlib.util.module_from_spec(spec)
    sys.modules["indopii"] = modul
    try:
        spec.loader.exec_module(modul)
    except BaseException:
        del sys.modules["indopii"]
        raise
    return modul


class IndoPIIDetector:
    name = "indopii-mini"

    def __init__(self, folder: str | Path | None = None, *, pakai_model: bool = True, threshold: float = 0.5,
                 skor: float = 0.8) -> None:
        pastikan_tokenizers()
        f = folder_model("indopii-mini", folder)
        indopii = _muat_paket(f)
        self._d = indopii.Detector(model=str(f) if pakai_model else None, threshold=threshold)
        self.skor = skor
        if not pakai_model:
            self.name = "indopii-mini-aturan"

    def detect_mentah(self, text: str) -> list[tuple[str, int, int]]:
        """Semua label IndoPII, termasuk yang belum punya EntityType (BIRTH_DATE, EMAIL, ...)."""
        return [(e.label, e.start, e.end) for e in self._d.detect(text)]

    def detect(self, text: str) -> list[Span]:
        return [Span(s, e, PETA_JENIS[label], self.skor, self.name)
                for label, s, e in self.detect_mentah(text) if label in PETA_JENIS and e > s]
