"""Uji "4 mesin, 20 kalimat sulit" (minggu 1 rencana proyek).

Mesin: kawalLM, IndoPII Mini (aturan saja dan aturan+model), Redakta PDP (ONNX int8),
Presidio bawaan (spaCy en_core_web_lg), dan gabungan kawalLM + IndoPII Mini lewat
topeng.merge sebagai pratinjau gerbang.

Kriteria tertangkap: semua karakter huruf/angka di entitas emas tertutup oleh span
prediksi, apa pun labelnya (sisa yang tidak tertutup = bocor).

Butuh: pip install -e ".[semua,bench]" (tokenizers<1 ikut terpasang lewat extra `ner`),
plus spaCy en_core_web_lg untuk Presidio (opsional; dilewati kalau belum ada).
Mesin IndoPII Mini dan Redakta memakai adaptor pustaka di topeng.detectors.

Jalankan dari akar repo:
    uv run python bench/kalimat_sulit/run.py --models C:/Users/ASUS/orca/models
"""

from __future__ import annotations

import argparse
import json
import time
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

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
    """Keluaran mentah (semua label IndoPII) dari adaptor pustaka topeng.detectors.indopii."""

    def __init__(self, models, with_model):
        from topeng.detectors.indopii import IndoPIIDetector

        self.det = IndoPIIDetector(Path(models) / "indopii-mini", pakai_model=with_model)
        self.name = "IndoPII Mini (aturan+model)" if with_model else "IndoPII Mini (aturan saja)"

    def __call__(self, text):
        return [Pred(s, e, label) for label, s, e in self.det.detect_mentah(text)]


class Redakta:
    """Keluaran mentah (semua label Redakta) dari adaptor pustaka topeng.detectors.redakta."""

    name = "Redakta PDP 278M (ONNX int8)"

    def __init__(self, models):
        from topeng.detectors.redakta import RedaktaDetector

        self.det = RedaktaDetector(Path(models) / "redakta-pdp-278m")

    def __call__(self, text):
        return [Pred(s, e, label) for label, s, e in self.det.detect_mentah(text)]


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
    """Gerbang Topeng: adaptor pustaka (kawalLM + IndoPII Mini [+ Redakta]) ditengahi topeng.merge.gabung.

    Sama dengan topeng.detectors.rangkaian("cepat" | "teliti").
    """

    name = "topeng: kawalLM + IndoPII Mini"

    def __init__(self, models, indopii_model, praproses=False, redakta_model=None):
        from topeng.detectors.kawallm import KawalLMDetector

        self.detektor = [KawalLMDetector(), indopii_model.det]
        if redakta_model is not None:
            self.detektor.append(redakta_model.det)
            self.name = "topeng: kawalLM + IndoPII Mini + Redakta"
        self.praproses = praproses
        if praproses:
            self.name += " + rapikan kapital"

    def __call__(self, text):
        from topeng.merge import gabung
        from topeng.praproses import rapikan_kapital

        if self.praproses:
            text = rapikan_kapital(text)  # panjang tetap, span berlaku untuk teks asli
        return [Pred(s.start, s.end, s.type.value) for s in gabung(*(d.detect(text) for d in self.detektor))]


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
