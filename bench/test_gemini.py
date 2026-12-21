"""GeminiKlien dan petunjuk LLM, tanpa jaringan dan tanpa kunci API sungguhan."""

import json
import re

import pytest

from bench.agen import gemini
from bench.agen.gemini import CacheJawaban, GalatGemini, GeminiKlien, daftar_model, kunci_dari_env
from bench.run_agent import main, petunjuk_llm, siapkan_tugas_mode

KUNCI_PALSU = "kunci-palsu-jangan-bocor"


def _ok(teks, thought=None):
    parts = ([{"text": thought, "thought": True}] if thought else []) + [{"text": teks}]
    return 200, {"candidates": [{"content": {"parts": parts}}]}


class Server:
    def __init__(self, jawaban):
        self.jawaban = list(jawaban)
        self.minta = []

    def __call__(self, url, kunci, body, timeout):
        self.minta.append((url, kunci, body))
        return self.jawaban.pop(0)


def _klien(server, cache=None, log=None):
    return GeminiKlien("gemini-uji", kunci=KUNCI_PALSU, cache=cache, jeda_antar_panggilan=0,
                       kirim=server, tidur=lambda _: None, log=log or (lambda _: None))


def test_jawaban_dan_bagian_thought_dibuang():
    s = Server([_ok("JAWABAN: 3", thought="hmm, hitung dulu")])
    assert _klien(s).jawab("berapa?") == "JAWABAN: 3"
    url, kunci, body = s.minta[0]
    assert url.endswith("/models/gemini-uji:generateContent") and KUNCI_PALSU not in url
    assert kunci == KUNCI_PALSU
    assert body["generationConfig"]["temperature"] == 0


def test_429_dicoba_ulang_dengan_retry_delay_server():
    tidur = []
    galat = {"error": {"message": "quota", "details": [{"retryDelay": "7s"}]}}
    s = Server([(429, galat), (503, {}), _ok("ok")])
    k = GeminiKlien("m", kunci=KUNCI_PALSU, jeda_antar_panggilan=0, kirim=s, tidur=tidur.append, log=lambda _: None)
    assert k.jawab("p") == "ok"
    assert tidur == [7.0, 20.0]  # jeda sendiri berlipat tiap percobaan


def test_kuota_habis_berhenti_dengan_pesan_lanjutkan_tanpa_kunci():
    s = Server([(429, {})] * 3)
    k = GeminiKlien("m", kunci=KUNCI_PALSU, maks_coba=3, jeda_antar_panggilan=0, kirim=s,
                    tidur=lambda _: None, log=lambda _: None)
    with pytest.raises(GalatGemini, match="lanjutkan|jalankan perintah yang sama") as e:
        k.jawab("p")
    assert KUNCI_PALSU not in str(e.value) and KUNCI_PALSU not in repr(k)


def test_galat_400_tidak_dicoba_ulang():
    s = Server([(400, {"error": {"message": "model tidak ada"}})])
    with pytest.raises(GalatGemini, match="model tidak ada"):
        _klien(s).jawab("p")
    assert len(s.minta) == 1


def test_cache_membuat_run_bisa_dilanjutkan(tmp_path):
    path = tmp_path / "cache.jsonl"
    s1 = Server([_ok("satu"), _ok("dua")])
    k1 = _klien(s1, cache=CacheJawaban(path))
    assert [k1.jawab("a"), k1.jawab("b")] == ["satu", "dua"]
    s2 = Server([_ok("tiga")])
    k2 = _klien(s2, cache=CacheJawaban(path))
    assert [k2.jawab("a"), k2.jawab("b"), k2.jawab("c")] == ["satu", "dua", "tiga"]
    assert len(s2.minta) == 1  # hanya prompt baru yang dipanggil
    assert KUNCI_PALSU not in path.read_text(encoding="utf-8")


def test_tanpa_kunci_pesannya_jelas(monkeypatch):
    for nama in gemini.ENV_KUNCI:
        monkeypatch.delenv(nama, raising=False)
    with pytest.raises(GalatGemini, match="GEMINI_API_KEY"):
        kunci_dari_env()
    monkeypatch.setenv("GEMINI_API_KEY", KUNCI_PALSU)
    assert kunci_dari_env() == KUNCI_PALSU


def test_daftar_model_hanya_yang_bisa_generate(monkeypatch):
    monkeypatch.setattr(gemini, "_kirim", lambda *a: (200, {"models": [
        {"name": "models/b-flash", "supportedGenerationMethods": ["generateContent"]},
        {"name": "models/embed", "supportedGenerationMethods": ["embedContent"]},
        {"name": "models/a-pro", "supportedGenerationMethods": ["generateContent", "countTokens"]},
    ]}))
    assert daftar_model(KUNCI_PALSU) == ["a-pro", "b-flash"]


def _data():
    from pathlib import Path

    dok = [json.loads(b) for b in Path("bench/data/v0.1/dokumen.jsonl").read_text(encoding="utf-8").splitlines() if b]
    tugas = [json.loads(b) for b in Path("bench/tasks/tugas_v0.jsonl").read_text(encoding="utf-8").splitlines() if b]
    return {d["id"]: d for d in dok}, tugas


def test_petunjuk_memberi_kode_wilayah_di_berguna_tapi_tidak_di_kotak():
    dok_by_id, tugas = _data()
    t = next(x for x in tugas if x["jenis"] == "kelompok_kabupaten")
    berguna, _ = siapkan_tugas_mode(t, dok_by_id, "berguna")
    kotak, _ = siapkan_tugas_mode(t, dok_by_id, "kotak")
    def kode(teks):
        baris = [b for b in teks.splitlines() if b.startswith("- Kode kabupaten/kota")]
        return set(re.findall(r"\b\d{4}\b", baris[0])) if baris else set()

    # kode dari NIK hanya terbawa di mode berguna; di mode kotak tidak ada kode wilayah palsu dari nomor VA/rekening
    assert kode(petunjuk_llm(kotak)) == set()
    assert kode(petunjuk_llm(berguna))
    assert "2026-12-20" in petunjuk_llm(kotak)


def test_main_dengan_gemini_palsu_menulis_laporan_tanpa_oracle(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", KUNCI_PALSU)
    prompt_dilihat = []

    def kirim(url, kunci, body, timeout):
        prompt_dilihat.append(body["contents"][0]["parts"][0]["text"])
        return _ok("JAWABAN: 0")

    monkeypatch.setattr(gemini, "_kirim", kirim)
    out = tmp_path / "laporan.md"
    assert main(["--tanpa-oracle", "--gemini-model", "gemini-uji", "--gemini-jeda", "0",
                 "--gemini-cache", str(tmp_path / "c.jsonl"), "--out", str(out)]) == 0
    assert len(prompt_dilihat) == 150 and all(p.startswith("Petunjuk:") for p in prompt_dilihat)
    laporan = out.read_text(encoding="utf-8")
    assert "## Hasil: Gemini (gemini-uji)" in laporan and KUNCI_PALSU not in laporan
    # run kedua sepenuhnya dari cache
    prompt_dilihat.clear()
    assert main(["--tanpa-oracle", "--gemini-model", "gemini-uji", "--gemini-jeda", "0",
                 "--gemini-cache", str(tmp_path / "c.jsonl"), "--out", str(out)]) == 0
    assert prompt_dilihat == []


def test_main_dengan_beberapa_model_gemini_dipisah_koma(tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", KUNCI_PALSU)
    dipanggil = []

    def kirim(url, kunci, body, timeout):
        dipanggil.append(url)
        return _ok("JAWABAN: 0")

    monkeypatch.setattr(gemini, "_kirim", kirim)
    out = tmp_path / "laporan.md"
    assert main(["--tanpa-oracle", "--gemini-model", "m1, m2", "--gemini-jeda", "0",
                 "--gemini-cache", str(tmp_path / "c.jsonl"), "--out", str(out)]) == 0
    assert len(dipanggil) == 300
    assert any("/models/m1:generateContent" in u for u in dipanggil)
    assert any("/models/m2:generateContent" in u for u in dipanggil)
    laporan = out.read_text(encoding="utf-8")
    assert "## Hasil: Gemini (m1)" in laporan
    assert "## Hasil: Gemini (m2)" in laporan
    assert KUNCI_PALSU not in laporan


def test_timeout_dicoba_ulang():
    tidur = []
    percobaan = [0]

    def kirim(url, kunci, body, timeout):
        percobaan[0] += 1
        if percobaan[0] == 1:
            raise TimeoutError("timed out")
        return _ok("ok")

    k = GeminiKlien("m", kunci=KUNCI_PALSU, jeda_antar_panggilan=0, kirim=kirim,
                    tidur=tidur.append, log=lambda _: None)
    assert k.jawab("p") == "ok"
    assert tidur == [10.0]
    assert k.panggilan == 2


def test_cache_hitung_model(tmp_path):
    cache = CacheJawaban(tmp_path / "cache.jsonl")
    cache.simpan("m1", "a", "1")
    cache.simpan("m1", "b", "2")
    cache.simpan("m2", "a", "3")
    assert cache.hitung_model("m1") == 2
    assert cache.hitung_model("m2") == 1
    assert cache.hitung_model("m3") == 0
    ulang = CacheJawaban(tmp_path / "cache.jsonl")
    assert ulang.hitung_model("m1") == 2
    assert ulang.hitung_model("m2") == 1
