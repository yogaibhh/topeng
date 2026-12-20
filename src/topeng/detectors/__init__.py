"""Adaptor detektor. Setiap detektor mengembalikan list[Span]; Topeng tidak menulis ulang pengenal.

- KawalLMDetector   (topeng.detectors.kawallm):  nomor; pip install 'topeng[kawallm]'
- IndoPIIDetector   (topeng.detectors.indopii):  nama, alamat, plat, JKN; pip install 'topeng[ner]'
- RedaktaDetector   (topeng.detectors.redakta):  nama; pip install 'topeng[ner]'

Model NER tidak diunduh diam-diam: pakai unduh_model() sekali, lalu beri folder=
atau set TOPENG_MODEL_DIR ke folder induknya.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from topeng.types import Span


class Detector(Protocol):
    name: str

    def detect(self, text: str) -> list[Span]: ...


REPO_MODEL = {
    "indopii-mini": ("AIbnuHibban/indopii-mini", ["model.onnx", "tokenizer.json", "indopii.json", "indopii/*",
                                                   "indopii/resources/*", "README.md"]),
    "redakta-pdp-278m": ("nusaterra/redakta-pdp-278m", ["onnx/*", "README.md", "LICENSE"]),
}


def unduh_model(nama: str, folder: str | Path) -> Path:
    """Unduh model NER dari Hugging Face ke `folder/<nama>`. Redakta sekitar 270 MB."""
    from huggingface_hub import snapshot_download

    repo, pola = REPO_MODEL[nama]
    tujuan = Path(folder) / nama
    snapshot_download(repo, local_dir=str(tujuan), allow_patterns=pola)
    return tujuan


def rangkaian(mode: str = "cepat", folder: str | Path | None = None) -> list[Detector]:
    """Detektor yang dirangkai sesuai temuan benchmark (docs/riset/temuan-minggu-1.md).

    - "cepat":  kawalLM + IndoPII Mini. ~8 ms/dok di CPU laptop.
    - "teliti": kawalLM + IndoPII Mini + Redakta. Dok. bocor di IndoPII-Bench 87 -> 34 dari 390,
                tapi salah deteksi ~2x dan ~40 ms/dok.

    `folder` = folder induk yang berisi indopii-mini/ dan redakta-pdp-278m/ (atau TOPENG_MODEL_DIR).
    """
    from topeng.detectors.indopii import IndoPIIDetector
    from topeng.detectors.kawallm import KawalLMDetector

    if mode not in ("cepat", "teliti"):
        raise ValueError(f"mode tidak dikenal: {mode!r} (cepat | teliti)")
    sub = (lambda nama: Path(folder) / nama) if folder is not None else (lambda nama: None)
    detektor: list[Detector] = [KawalLMDetector(), IndoPIIDetector(sub("indopii-mini"))]
    if mode == "teliti":
        from topeng.detectors.redakta import RedaktaDetector

        detektor.append(RedaktaDetector(sub("redakta-pdp-278m")))
    return detektor


__all__ = ["Detector", "REPO_MODEL", "rangkaian", "unduh_model"]
