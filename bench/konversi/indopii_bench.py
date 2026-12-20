"""Konverter IndoPII-Bench (AIbnuHibban/indopii-bench) ke format dataset Topeng.

Sumber dataset:
    https://huggingface.co/datasets/AIbnuHibban/indopii-bench
Lisensi dataset asal:
    CC BY-SA 4.0 (ShareAlike). Karena lisensi tidak kompatibel untuk diredistribusi
    di repositori Apache-2.0 / CC BY 4.0 ini tanpa syarat ShareAlike, berkas mentah
    maupun hasil konversi disimpan di luar repo (mis. C:/Users/ASUS/orca/data/indopii-bench/).

Tabel pemetaan label IndoPII-Bench (21 label) -> Topeng:

| Label IndoPII-Bench | Tujuan di Topeng | Kolom |
| --- | --- | --- |
| `NAME` | `NAMA` (`EntityType.NAMA`) | `entitas` |
| `ADDRESS` | `ALAMAT` (`EntityType.ALAMAT`) | `entitas` |
| `NIK` | `NIK` (`EntityType.NIK`) | `entitas` |
| `NPWP` | `NPWP` (`EntityType.NPWP`) | `entitas` |
| `BPJS` | `JKN` (`EntityType.JKN`) | `entitas` |
| `PLATE` | `PLAT` (`EntityType.PLAT`) | `entitas` |
| `PHONE` | `HP` (`EntityType.HP`) | `entitas` |
| `NIP` | `NIP` (`EntityType.NIP`) | `entitas` |
| `BIRTH_DATE` | `BIRTH_DATE` (dipertahankan) | `entitas_lain` |
| `BIRTH_PLACE` | `BIRTH_PLACE` (dipertahankan) | `entitas_lain` |
| `GENDER` | `GENDER` (dipertahankan) | `entitas_lain` |
| `RELIGION` | `RELIGION` (dipertahankan) | `entitas_lain` |
| `MARITAL_STATUS` | `MARITAL_STATUS` (dipertahankan) | `entitas_lain` |
| `KK` | `KK` (dipertahankan) | `entitas_lain` |
| `PASSPORT` | `PASSPORT` (dipertahankan) | `entitas_lain` |
| `SIM` | `SIM` (dipertahankan) | `entitas_lain` |
| `EMAIL` | `EMAIL` (dipertahankan) | `entitas_lain` |
| `IP_ADDRESS` | `IP_ADDRESS` (dipertahankan) | `entitas_lain` |
| `USERNAME` | `USERNAME` (dipertahankan) | `entitas_lain` |
| `BANK_ACCOUNT` | `BANK_ACCOUNT` (dipertahankan) | `entitas_lain` |
| `CARD_NUMBER` | `CARD_NUMBER` (dipertahankan) | `entitas_lain` |

Pemakaian CLI:
    python -m bench.konversi.indopii_bench \
        --in C:/Users/ASUS/orca/data/indopii-bench/test.jsonl \
        --out C:/Users/ASUS/orca/data/indopii-bench/test_topeng.jsonl
"""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

from topeng.types import EntityType

__all__ = ["PETA_LABEL", "LABEL_LAIN", "konversi_baris", "konversi_berkas"]

PETA_LABEL: dict[str, EntityType] = {
    "NAME": EntityType.NAMA,
    "ADDRESS": EntityType.ALAMAT,
    "NIK": EntityType.NIK,
    "NPWP": EntityType.NPWP,
    "BPJS": EntityType.JKN,
    "PLATE": EntityType.PLAT,
    "PHONE": EntityType.HP,
    "NIP": EntityType.NIP,
}

LABEL_LAIN: frozenset[str] = frozenset(
    {
        "BIRTH_DATE",
        "BIRTH_PLACE",
        "GENDER",
        "RELIGION",
        "MARITAL_STATUS",
        "KK",
        "PASSPORT",
        "SIM",
        "EMAIL",
        "IP_ADDRESS",
        "USERNAME",
        "BANK_ACCOUNT",
        "CARD_NUMBER",
    }
)


def konversi_baris(row: dict) -> dict:
    """Ubah satu baris IndoPII-Bench ke format dataset Topeng."""
    teks = row["text"]
    entitas: list[dict] = []
    entitas_lain: list[dict] = []

    for ent in sorted(row.get("entities", []), key=lambda e: (e["start"], e["end"])):
        start = int(ent["start"])
        end = int(ent["end"])
        nilai = ent["text"]
        label = ent["label"]
        if teks[start:end] != nilai:
            raise ValueError(
                f"Span tidak cocok pada {row.get('id')}: "
                f"teks[{start}:{end}]={teks[start:end]!r} != {nilai!r}"
            )

        if label in PETA_LABEL:
            entitas.append(
                {
                    "start": start,
                    "end": end,
                    "type": PETA_LABEL[label].value,
                    "nilai": nilai,
                }
            )
        else:
            entitas_lain.append(
                {
                    "start": start,
                    "end": end,
                    "type": label,
                    "nilai": nilai,
                }
            )

    hasil: dict = {
        "id": row["id"],
        "genre": row.get("genre", "unknown"),
        "teks": teks,
        "entitas": entitas,
    }
    if entitas_lain:
        hasil["entitas_lain"] = entitas_lain
    else:
        hasil["entitas_lain"] = []
    return hasil


def konversi_berkas(in_path: Path, out_path: Path) -> tuple[int, Counter[str], Counter[str]]:
    """Konversi berkas JSONL IndoPII-Bench ke JSONL format Topeng."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    hitung_utama: Counter[str] = Counter()
    hitung_lain: Counter[str] = Counter()
    jumlah = 0

    with in_path.open("r", encoding="utf-8") as fin, out_path.open(
        "w", encoding="utf-8", newline="\n"
    ) as fout:
        for line in fin:
            if not line.strip():
                continue
            dok = konversi_baris(json.loads(line))
            fout.write(json.dumps(dok, ensure_ascii=False) + "\n")
            jumlah += 1
            for e in dok["entitas"]:
                hitung_utama[e["type"]] += 1
            for e in dok["entitas_lain"]:
                hitung_lain[e["type"]] += 1

    return jumlah, hitung_utama, hitung_lain


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Konversi IndoPII-Bench ke format dataset Topeng.")
    ap.add_argument("--in", dest="in_path", type=Path, required=True, help="Berkas JSONL IndoPII-Bench")
    ap.add_argument("--out", dest="out_path", type=Path, required=True, help="Berkas JSONL hasil konversi")
    args = ap.parse_args(argv)

    jumlah, hitung_utama, hitung_lain = konversi_berkas(args.in_path, args.out_path)
    print(f"Konversi selesai: {jumlah} dokumen -> {args.out_path}")
    print(f"Entitas dipetakan ({sum(hitung_utama.values())}):", dict(sorted(hitung_utama.items())))
    print(f"Entitas lain ({sum(hitung_lain.values())}):", dict(sorted(hitung_lain.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
