"""Klien Gemini API untuk uji utilitas agen dengan LLM sungguhan. Hanya pustaka standar.

- Kunci API dibaca dari env `GEMINI_API_KEY` (atau `GOOGLE_API_KEY`), dikirim lewat header,
  tidak pernah lewat URL, dan tidak pernah dicetak atau ditulis ke file.
- 429 (batas kuota tier gratis) dan 5xx dicoba ulang dengan jeda bertambah; kalau server
  memberi `retryDelay`, jeda itu yang dipakai.
- Jawaban disimpan di cache JSONL (kunci: model + prompt), jadi run yang berhenti karena
  kuota harian bisa dilanjutkan besok tanpa mengulang panggilan yang sudah jadi.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

URL_DASAR = "https://generativelanguage.googleapis.com/v1beta"
ENV_KUNCI = ("GEMINI_API_KEY", "GOOGLE_API_KEY")


class GalatGemini(RuntimeError):
    pass


def kunci_dari_env() -> str:
    for nama in ENV_KUNCI:
        nilai = os.environ.get(nama, "").strip()
        if nilai:
            return nilai
    raise GalatGemini(
        "kunci API Gemini tidak ditemukan; set env GEMINI_API_KEY di laptopmu "
        "(jangan tulis kuncinya di kode, commit, atau chat)"
    )


def _kirim(url: str, kunci: str, body: dict | None, timeout: float) -> tuple[int, dict]:
    """Kirim permintaan; kembalikan (status, json). Pesan galat tidak pernah memuat kunci."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        url, data=data, method="POST" if body is not None else "GET",
        headers={"Content-Type": "application/json", "x-goog-api-key": kunci},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        try:
            isi = json.loads(e.read().decode("utf-8") or "{}")
        except ValueError:
            isi = {}
        return e.code, isi


def _jeda_dari_server(isi: dict) -> float | None:
    """Ambil `retryDelay` ("31s" atau "1.5s") dari detail galat 429, kalau ada."""
    for d in isi.get("error", {}).get("details", []) or []:
        m = re.fullmatch(r"(\d+(?:\.\d+)?)s", str(d.get("retryDelay", "")))
        if m:
            return float(m.group(1))
    return None


def daftar_model(kunci: str | None = None, *, timeout: float = 30.0) -> list[str]:
    """Nama model yang mendukung generateContent untuk kunci ini (untuk memilih --gemini-model)."""
    kunci = kunci or kunci_dari_env()
    status, isi = _kirim(f"{URL_DASAR}/models?pageSize=1000", kunci, None, timeout)
    if status != 200:
        raise GalatGemini(f"gagal membaca daftar model (HTTP {status}): {isi.get('error', {}).get('message', '')}")
    return sorted(
        m["name"].removeprefix("models/")
        for m in isi.get("models", [])
        if "generateContent" in m.get("supportedGenerationMethods", [])
    )


class CacheJawaban:
    """Cache JSONL append-only: satu baris {"kunci": sha256, "model": ..., "jawaban": ...}."""

    def __init__(self, path: str | Path | None) -> None:
        self.path = Path(path) if path else None
        self._isi: dict[str, str] = {}
        self._model: dict[str, str] = {}
        if self.path and self.path.exists():
            for baris in self.path.read_text(encoding="utf-8").splitlines():
                if baris.strip():
                    rec = json.loads(baris)
                    self._isi[rec["kunci"]] = rec["jawaban"]
                    self._model[rec["kunci"]] = rec.get("model", "")

    @staticmethod
    def kunci(model: str, prompt: str) -> str:
        return hashlib.sha256(f"{model}\n{prompt}".encode()).hexdigest()

    def ambil(self, model: str, prompt: str) -> str | None:
        return self._isi.get(self.kunci(model, prompt))

    def simpan(self, model: str, prompt: str, jawaban: str) -> None:
        k = self.kunci(model, prompt)
        self._isi[k] = jawaban
        self._model[k] = model
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"kunci": k, "model": model, "jawaban": jawaban}, ensure_ascii=False) + "\n")

    def hitung_model(self, model: str) -> int:
        return sum(1 for m in self._model.values() if m == model)

    def __len__(self) -> int:
        return len(self._isi)


class GeminiKlien:
    """Klien Gemini `generateContent`, temperatur 0, dengan coba ulang dan cache."""

    def __init__(
        self,
        model: str,
        *,
        kunci: str | None = None,
        cache: CacheJawaban | None = None,
        jeda_antar_panggilan: float = 4.0,
        maks_coba: int = 6,
        timeout: float = 120.0,
        kirim: Callable[[str, str, dict | None, float], tuple[int, dict]] | None = None,
        tidur: Callable[[float], None] = time.sleep,
        log: Callable[[str], None] = print,
    ) -> None:
        if not model:
            raise ValueError("nama model Gemini wajib diisi (lihat --gemini-daftar-model)")
        self.model = model.removeprefix("models/")
        self.nama = f"Gemini ({self.model})"
        self._kunci = kunci  # dibaca dari env saat panggilan pertama, supaya cache saja tidak butuh kunci
        self.cache = cache if cache is not None else CacheJawaban(None)  # cache kosong bernilai False
        self.jeda = jeda_antar_panggilan
        self.maks_coba = maks_coba
        self.timeout = timeout
        self._kirim, self._tidur, self._log = kirim, tidur, log
        self._terakhir = 0.0
        self.panggilan = 0

    def __repr__(self) -> str:  # jangan pernah menampilkan kunci
        return f"GeminiKlien(model={self.model!r})"

    def jawab(self, prompt: str) -> str:
        tersimpan = self.cache.ambil(self.model, prompt)
        if tersimpan is not None:
            return tersimpan
        if self._kunci is None:
            self._kunci = kunci_dari_env()
        body = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0},
        }
        url = f"{URL_DASAR}/models/{self.model}:generateContent"
        jeda_coba = 10.0
        for coba in range(1, self.maks_coba + 1):
            tunggu = self.jeda - (time.monotonic() - self._terakhir)
            if tunggu > 0:
                self._tidur(tunggu)
            self._terakhir = time.monotonic()
            try:
                status, isi = (self._kirim or _kirim)(url, self._kunci, body, self.timeout)
            except (TimeoutError, urllib.error.URLError) as e:
                self.panggilan += 1
                self._log(
                    f"Gemini galat jaringan ({type(e).__name__}), coba lagi dalam {jeda_coba:.0f} detik ({coba}/{self.maks_coba})"
                )
                self._tidur(jeda_coba)
                jeda_coba = min(jeda_coba * 2, 300.0)
                continue
            self.panggilan += 1
            if status == 200:
                jawaban = _teks_jawaban(isi)
                self.cache.simpan(self.model, prompt, jawaban)
                return jawaban
            pesan = isi.get("error", {}).get("message", "")
            if status == 429 or status >= 500:
                jeda = _jeda_dari_server(isi) or jeda_coba
                self._log(f"Gemini HTTP {status}, coba lagi dalam {jeda:.0f} detik ({coba}/{self.maks_coba})")
                self._tidur(jeda)
                jeda_coba = min(jeda_coba * 2, 300.0)
                continue
            raise GalatGemini(f"Gemini menolak permintaan (HTTP {status}): {pesan}")
        raise GalatGemini(
            f"Gemini masih membatasi setelah {self.maks_coba} percobaan; kuota mungkin habis. "
            "Jawaban yang sudah jadi tersimpan di cache: jalankan perintah yang sama lagi nanti untuk melanjutkan."
        )


def _teks_jawaban(isi: dict) -> str:
    kandidat = isi.get("candidates") or []
    if not kandidat:
        alasan = isi.get("promptFeedback", {}).get("blockReason", "tanpa kandidat")
        return f"TIDAK_DIKETAHUI ({alasan})"
    bagian = kandidat[0].get("content", {}).get("parts", []) or []
    # bagian "thought" (model berpikir) bukan jawaban
    return "".join(p.get("text", "") for p in bagian if not p.get("thought")).strip()
