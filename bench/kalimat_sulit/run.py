"""Uji "4 mesin, 20 kalimat sulit" (minggu 1 rencana proyek).

Mesin: kawalLM, IndoPII Mini (aturan saja dan aturan+model), Redakta PDP (ONNX int8),
Presidio bawaan (spaCy en_core_web_lg), dan gabungan kawalLM + IndoPII Mini lewat
topeng.merge sebagai pratinjau gerbang.

Kriteria tertangkap: semua karakter huruf/angka di entitas emas tertutup oleh span
prediksi, apa pun labelnya (sisa yang tidak tertutup = bocor).

Butuh: onnxruntime, "tokenizers<1" (API 1.0 tidak kompatibel dengan IndoPII Mini dan skrip ini),
presidio-analyzer + spaCy en_core_web_lg (opsional; dilewati kalau belum ada).

Jalankan dari akar repo:
    uv run python bench/kalimat_sulit/run.py --models C:/Users/ASUS/orca/models
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent


@dataclass
class Pred:
    start: int
    end: int
    label: str


# ---------- mesin ----------

class KawalLM:
    name = "kawalLM 0.4.0"

    def __init__(self, _models):
        import kawallm

        self._f = kawallm.detect_pii

    def __call__(self, text):
        return [Pred(m.start, m.end, m.entity) for m in self._f(text)]


class IndoPII:
    def __init__(self, models, with_model):
        sys.path.insert(0, str(Path(models) / "indopii-mini"))
        import indopii

        path = str(Path(models) / "indopii-mini")
        self._d = indopii.Detector(model=path if with_model else None)
        self.name = "IndoPII Mini (aturan+model)" if with_model else "IndoPII Mini (aturan saja)"

    def __call__(self, text):
        return [Pred(e.start, e.end, e.label) for e in self._d.detect(text)]


class Redakta:
    name = "Redakta PDP 278M (ONNX int8)"

    def __init__(self, models):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        root = Path(models) / "redakta-pdp-278m"
        cfg = json.loads((root / "onnx" / "config.json").read_text(encoding="utf-8"))
        self.id2label = {int(k): v for k, v in cfg["id2label"].items()}
        self.tok = Tokenizer.from_file(str(root / "onnx" / "tokenizer.json"))
        self.tok.enable_truncation(512)
        self.sess = ort.InferenceSession(str(root / "onnx" / "model_int8.onnx"), providers=["CPUExecutionProvider"])
        self.inputs = {i.name for i in self.sess.get_inputs()}

    def __call__(self, text):
        enc = self.tok.encode(text)
        feed = {"input_ids": np.array([enc.ids], dtype=np.int64),
                "attention_mask": np.array([enc.attention_mask], dtype=np.int64)}
        if "token_type_ids" in self.inputs:
            feed["token_type_ids"] = np.zeros_like(feed["input_ids"])
        logits = self.sess.run(None, {k: v for k, v in feed.items() if k in self.inputs})[0][0]
        labels = [self.id2label[int(i)] for i in logits.argmax(-1)]
        preds: list[Pred] = []
        cur: Pred | None = None
        for (s, e), lab in zip(enc.offsets, labels):
            if s == e:  # token khusus
                continue
            if lab == "O":
                cur = None
                continue
            tag, _, ent = lab.partition("-") if "-" in lab else ("B", "", lab)
            if cur is not None and cur.label == ent and (tag == "I" or s <= cur.end + 1):
                cur.end = e
            else:
                cur = Pred(s, e, ent)
                preds.append(cur)
        return preds


class Presidio:
    name = "Presidio bawaan (en)"

    def __init__(self, _models):
        import spacy.util

        # AnalyzerEngine() mengunduh model sendiri kalau belum ada; jangan diam-diam mengunduh 400 MB di sini
        if not spacy.util.is_package("en_core_web_lg"):
            raise RuntimeError("model spaCy en_core_web_lg belum terpasang (python -m spacy download en_core_web_lg)")
        from presidio_analyzer import AnalyzerEngine

        self._a = AnalyzerEngine()

    def __call__(self, text):
        return [Pred(r.start, r.end, r.entity_type) for r in self._a.analyze(text=text, language="en")]


class GabunganSamaran:
    """Pratinjau gerbang: kawalLM untuk nomor + IndoPII Mini (model) untuk nama/alamat, ditengahi topeng.merge."""

    name = "topeng: kawalLM + IndoPII Mini"

    PETA = {"NAME": "NAMA", "ADDRESS": "ALAMAT", "NIK": "NIK", "NPWP": "NPWP", "BPJS": "JKN",
            "PLATE": "PLAT", "PHONE": "HP", "NIP": "NIP"}

    PETA_REDAKTA = {"NAMA": "NAMA", "ALAMAT": "ALAMAT", "NIK": "NIK", "NIP": "NIP", "NO_HP": "HP", "NPWP": "NPWP"}

    def __init__(self, models, indopii_model, praproses=False, redakta_model=None):
        from topeng.detectors.kawallm import KawalLMDetector

        self.k = KawalLMDetector()
        self.i = indopii_model
        self.r = redakta_model
        self.praproses = praproses
        if redakta_model is not None:
            self.name = "topeng: kawalLM + IndoPII Mini + Redakta"
        if praproses:
            self.name += " + rapikan kapital"

    def __call__(self, text):
        from topeng.merge import gabung
        from topeng.praproses import rapikan_kapital
        from topeng.types import EntityType, Span

        if self.praproses:
            text = rapikan_kapital(text)  # panjang tetap, span berlaku untuk teks asli

        dari_indopii = [Span(p.start, p.end, EntityType(self.PETA[p.label]), 0.8, "indopii")
                        for p in self.i(text) if p.label in self.PETA]
        dari_redakta = []
        if self.r is not None:
            dari_redakta = [Span(p.start, p.end, EntityType(self.PETA_REDAKTA[p.label]), 0.8, "redakta")
                            for p in self.r(text) if p.label in self.PETA_REDAKTA]
        return [Pred(s.start, s.end, s.type.value)
                for s in gabung(self.k.detect(text), dari_indopii, dari_redakta)]


# ---------- skor ----------

def emas(row):
    """Ubah label jadi span. Format dataset v0: {start,end,type}. Format kalimat sulit: [nilai, jenis]."""
    if row["entitas"] and isinstance(row["entitas"][0], dict):
        return [(e["start"], e["end"], e["type"]) for e in row["entitas"]]
    out, cari_dari = [], defaultdict(int)
    for nilai, jenis in row["entitas"]:
        i = row["teks"].index(nilai, cari_dari[nilai])
        cari_dari[nilai] = i + 1
        out.append((i, i + len(nilai), jenis))
    return out


def tertangkap(text, g, preds):
    tutup = set()
    for p in preds:
        tutup.update(range(p.start, p.end))
    return all(i in tutup for i in range(g[0], g[1]) if text[i].isalnum())


def nilai(rows, mesin):
    hasil = {"per_jenis": defaultdict(lambda: [0, 0]), "bocor_dok": 0, "dok_pii": 0,
             "salah_deteksi": 0, "dok_bersih_tersentuh": 0, "dok_bersih": 0, "ms": 0.0, "rinci": {}}
    for row in rows:
        t = row["teks"]
        t0 = time.perf_counter()
        preds = mesin(t)
        hasil["ms"] += (time.perf_counter() - t0) * 1000
        gs = emas(row)
        lolos = []
        for g in gs:
            ok = tertangkap(t, g, preds)
            hasil["per_jenis"][g[2]][0] += ok
            hasil["per_jenis"][g[2]][1] += 1
            if not ok:
                lolos.append(f"{g[2]}:{t[g[0]:g[1]]!r}")
        # data pribadi yang belum punya EntityType (tanggal lahir, email, ...) tidak dihitung recall,
        # tapi deteksinya juga bukan salah deteksi
        lain = [(e["start"], e["end"]) for e in row.get("entitas_lain", [])]
        fp = [p for p in preds if not any(p.start < g[1] and g[0] < p.end for g in [*gs, *lain])]
        hasil["salah_deteksi"] += len(fp)
        if gs:
            hasil["dok_pii"] += 1
            hasil["bocor_dok"] += bool(lolos)
        elif lain:
            pass  # bukan dokumen bersih
        else:
            hasil["dok_bersih"] += 1
            hasil["dok_bersih_tersentuh"] += bool(fp)
        hasil["rinci"][row["id"]] = {"lolos": lolos, "salah": [f"{p.label}:{t[p.start:p.end]!r}" for p in fp]}
    hasil["ms"] /= len(rows)
    return hasil


def laporan(rows, semua):
    jenis = sorted({g[2] for r in rows for g in emas(r)})
    L = ["# 4 mesin, 20 kalimat sulit", "",
         "Hasil otomatis dari `bench/kalimat_sulit/run.py`. Kalimat ditulis tangan, sintetis, di `kalimat.jsonl`.",
         "Tertangkap = semua huruf/angka entitas tertutup deteksi (label apa pun). 20 kalimat terlalu sedikit untuk angka yang bisa digeneralisasi; ini untuk melihat pola kegagalan.", "",
         "## Ringkasan", "",
         "| Mesin | Dok. bocor | Recall total | Salah deteksi (span) | Kalimat bersih tersentuh | ms/kalimat |",
         "| --- | --- | --- | --- | --- | --- |"]
    for nama, h in semua.items():
        tk = sum(v[0] for v in h["per_jenis"].values()); n = sum(v[1] for v in h["per_jenis"].values())
        L.append(f"| {nama} | {h['bocor_dok']}/{h['dok_pii']} | {tk}/{n} ({tk / n:.0%}) | {h['salah_deteksi']} | "
                 f"{h['dok_bersih_tersentuh']}/{h['dok_bersih']} | {h['ms']:.1f} |")
    L += ["", "## Recall per jenis", "", "| Mesin | " + " | ".join(jenis) + " |", "| --- |" + " --- |" * len(jenis)]
    for nama, h in semua.items():
        L.append(f"| {nama} | " + " | ".join(f"{h['per_jenis'][j][0]}/{h['per_jenis'][j][1]}" for j in jenis) + " |")
    L += ["", "## Rincian per kalimat", ""]
    for r in rows:
        L += [f"### {r['id']} ({r['genre']}): {r['catatan']}", "", f"> {r['teks']!r}", ""]
        for nama, h in semua.items():
            d = h["rinci"][r["id"]]
            if d["lolos"] or d["salah"]:
                bag = []
                if d["lolos"]:
                    bag.append("lolos " + ", ".join(d["lolos"]))
                if d["salah"]:
                    bag.append("salah deteksi " + ", ".join(d["salah"]))
                L.append(f"- **{nama}**: " + "; ".join(bag))
            else:
                L.append(f"- **{nama}**: semua benar")
        L.append("")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True, help="folder berisi indopii-mini/ dan redakta-pdp-278m/")
    ap.add_argument("--data", default=str(HERE / "kalimat.jsonl"), help="jsonl: kalimat sulit atau dataset v0")
    ap.add_argument("--out", default=str(Path("docs/riset/4-mesin-20-kalimat.md")))
    ap.add_argument("--judul", default="4 mesin, 20 kalimat sulit")
    ap.add_argument("--tanpa-rincian", action="store_true", help="hanya ringkasan (untuk dataset besar)")
    a = ap.parse_args()
    rows = [json.loads(l) for l in Path(a.data).read_text(encoding="utf-8").splitlines() if l.strip()]
    for r in rows:
        r.setdefault("catatan", ", ".join(r.get("pengacau", [])) or "-")
    indopii_model = IndoPII(a.models, True)
    try:
        redakta_model = Redakta(a.models)
    except Exception:
        redakta_model = None
    mesin, dilewati = [], []
    for buat in (lambda: KawalLM(a.models), lambda: IndoPII(a.models, False), lambda: indopii_model,
                 lambda: redakta_model or Redakta(a.models), lambda: Presidio(a.models),
                 lambda: GabunganSamaran(a.models, indopii_model),
                 lambda: GabunganSamaran(a.models, indopii_model, praproses=True),
                 lambda: GabunganSamaran(a.models, indopii_model, redakta_model=redakta_model or Redakta(a.models))):
        try:
            m = buat()
            m(rows[0]["teks"])  # pemanasan, tidak dihitung
            mesin.append(m)
        except Exception as e:  # model belum terunduh, dsb.
            dilewati.append(f"{type(e).__name__}: {str(e)[:120]}")
    semua = {m.name: nilai(rows, m) for m in mesin}
    teks = laporan(rows, semua).replace("# 4 mesin, 20 kalimat sulit", f"# {a.judul}", 1)
    if a.tanpa_rincian:
        teks = teks.split("## Rincian")[0]
    if a.data != str(HERE / "kalimat.jsonl"):
        teks = teks.replace("Kalimat ditulis tangan, sintetis, di `kalimat.jsonl`.",
                            f"Data: `{Path(a.data).as_posix()}` ({len(rows)} dokumen sintetis, belum dicek manusia).", 1)
        teks = teks.replace(" 20 kalimat terlalu sedikit untuk angka yang bisa digeneralisasi; ini untuk melihat pola kegagalan.", "", 1)
    if dilewati:
        teks = teks.replace("## Ringkasan", "**Mesin yang belum bisa dijalankan:** " + "; ".join(dilewati)
                            + "\n\n## Ringkasan", 1)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(teks, encoding="utf-8")
    print(teks.split("## Rincian")[0])


if __name__ == "__main__":
    main()
