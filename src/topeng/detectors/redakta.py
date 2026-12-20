"""Adaptor Redakta PDP 278M (MIT, nusaterra/redakta-pdp-278m): XLM-R base, ONNX int8.

Kuat di nama. Tidak punya label plat dan BPJS/JKN, dan kadang memotong nomor,
jadi pakai bersama kawalLM dan IndoPII Mini lewat `topeng.merge.gabung`.

Teks lebih panjang dari 512 token diproses dengan jendela bergeser (stride 64),
supaya entitas di bagian belakang dokumen tidak terlewat.
"""

from __future__ import annotations

import json
from pathlib import Path

from topeng.detectors._onnx import folder_model, pastikan_tokenizers
from topeng.types import EntityType, Span

PETA_JENIS: dict[str, EntityType] = {
    "NAMA": EntityType.NAMA,
    "ALAMAT": EntityType.ALAMAT,
    "NIK": EntityType.NIK,
    "NIP": EntityType.NIP,
    "NO_HP": EntityType.HP,
    "NPWP": EntityType.NPWP,
}

MAKS_TOKEN = 512
STRIDE = 64


class RedaktaDetector:
    name = "redakta-pdp-278m"

    def __init__(self, folder: str | Path | None = None, *, skor: float = 0.8, threads: int | None = None) -> None:
        pastikan_tokenizers()
        import onnxruntime as ort
        from tokenizers import Tokenizer

        onnx = folder_model("redakta-pdp-278m", folder) / "onnx"
        cfg = json.loads((onnx / "config.json").read_text(encoding="utf-8"))
        self.id2label = {int(k): v for k, v in cfg["id2label"].items()}
        self.tok = Tokenizer.from_file(str(onnx / "tokenizer.json"))
        self.tok.no_truncation()
        self.tok.no_padding()
        self.cls_id = self.tok.token_to_id("<s>")
        self.sep_id = self.tok.token_to_id("</s>")
        opts = ort.SessionOptions()
        if threads:
            opts.intra_op_num_threads = threads
        self.sess = ort.InferenceSession(str(onnx / "model_int8.onnx"), opts, providers=["CPUExecutionProvider"])
        self.masukan = {i.name for i in self.sess.get_inputs()}
        self.skor = skor

    def _jendela(self, n: int) -> list[tuple[int, int]]:
        badan = MAKS_TOKEN - 2
        if n <= badan:
            return [(0, n)]
        out, s = [], 0
        while True:
            e = min(n, s + badan)
            out.append((s, e))
            if e == n:
                return out
            s = e - STRIDE

    def _label_token(self, ids: list[int]):
        import numpy as np

        n = len(ids)
        logit_total = None
        bobot = np.zeros(n, dtype=np.float32)
        for s, e in self._jendela(n):
            potong = [self.cls_id, *ids[s:e], self.sep_id]
            feed = {"input_ids": np.array([potong], dtype=np.int64),
                    "attention_mask": np.ones((1, len(potong)), dtype=np.int64)}
            if "token_type_ids" in self.masukan:
                feed["token_type_ids"] = np.zeros_like(feed["input_ids"])
            logit = self.sess.run(None, {k: v for k, v in feed.items() if k in self.masukan})[0][0][1:-1]
            if logit_total is None:
                logit_total = np.zeros((n, logit.shape[-1]), dtype=np.float32)
            p = np.exp(logit - logit.max(-1, keepdims=True))
            p /= p.sum(-1, keepdims=True)
            logit_total[s:e] += p
            bobot[s:e] += 1
        return (logit_total / bobot[:, None]).argmax(-1).tolist()

    def detect_mentah(self, text: str) -> list[tuple[str, int, int]]:
        """Semua label Redakta, termasuk yang belum punya EntityType (TTL, EMAIL, REKENING, ...)."""
        enc = self.tok.encode(text, add_special_tokens=False)
        if not enc.ids:
            return []
        hasil: list[list] = []
        akhir: list | None = None  # span yang sedang dibangun; token O memutusnya
        for (s, e), k in zip(enc.offsets, self._label_token(enc.ids)):
            if s == e:
                continue
            label = self.id2label[int(k)]
            if label == "O":
                akhir = None
                continue
            tag, _, jenis = label.partition("-") if "-" in label else ("B", "", label)
            if akhir is not None and akhir[0] == jenis and (tag == "I" or s <= akhir[2] + 1):
                akhir[2] = e
            else:
                akhir = [jenis, s, e]
                hasil.append(akhir)
        return [tuple(h) for h in hasil]

    def detect(self, text: str) -> list[Span]:
        return [Span(s, e, PETA_JENIS[label], self.skor, self.name)
                for label, s, e in self.detect_mentah(text) if label in PETA_JENIS and e > s]
