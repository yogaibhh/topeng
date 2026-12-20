"""Hal bersama untuk detektor berbasis ONNX: cek versi tokenizers dan muat folder model."""

from __future__ import annotations

import os
from pathlib import Path

ENV_FOLDER_MODEL = "TOPENG_MODEL_DIR"


def pastikan_tokenizers() -> None:
    """IndoPII Mini dan adaptor Redakta memakai API tokenizers 0.x (encode_batch, no_padding, ...)."""
    try:
        import tokenizers
    except ImportError as e:
        raise ImportError("butuh tokenizers<1: pip install 'topeng[ner]'") from e
    utama = int(tokenizers.__version__.split(".")[0])
    if utama >= 1:
        raise ImportError(
            f"tokenizers {tokenizers.__version__} tidak kompatibel (API 1.0 berubah total); "
            "pasang versi 0.x: pip install 'tokenizers<1'"
        )


def folder_model(nama: str, folder: str | Path | None) -> Path:
    """Folder model eksplisit, atau `$TOPENG_MODEL_DIR/<nama>`. Tidak mengunduh apa pun diam-diam."""
    if folder is None:
        akar = os.environ.get(ENV_FOLDER_MODEL)
        if not akar:
            raise FileNotFoundError(
                f"folder model {nama} tidak diberikan; isi argumen folder= atau set {ENV_FOLDER_MODEL}. "
                f"Unduh dengan topeng.detectors.unduh_model('{nama}', <folder>)"
            )
        folder = Path(akar) / nama
    folder = Path(folder)
    if not folder.is_dir():
        raise FileNotFoundError(f"folder model tidak ada: {folder}")
    return folder
