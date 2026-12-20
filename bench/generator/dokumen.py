"""Generator dokumen sintetis 4 genre (wa, pengaduan, surat, notulen) beserta CLI."""

from __future__ import annotations

import argparse
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import random
import re

from bench.generator.entitas import (
    buat_alamat,
    buat_hp,
    buat_jkn,
    buat_nama,
    buat_nip,
    buat_npwp,
    buat_plat,
)
from bench.generator.pengacau import terapkan_pengacau
from samaran.formats.nik import buat_nik
from samaran.formats.wilayah import _muat_wilayah, kecamatan_di
from samaran.types import EntityType

__all__ = ["GENRE_VALID", "muat_template", "buat_dokumen"]

GENRE_VALID = ("wa", "pengaduan", "surat", "notulen")

_TEMPLATE_DIR = Path(__file__).resolve().parent / "template"
_POLA_SLOT = re.compile(r"\{([A-Z_]+)\}")

_SLOT_KE_TIPE: dict[str, EntityType] = {
    "NAMA": EntityType.NAMA,
    "NAMA_P": EntityType.NAMA,
    "NAMA_L": EntityType.NAMA,
    "NIK": EntityType.NIK,
    "NPWP": EntityType.NPWP,
    "JKN": EntityType.JKN,
    "PLAT": EntityType.PLAT,
    "HP": EntityType.HP,
    "ALAMAT": EntityType.ALAMAT,
    "NIP": EntityType.NIP,
}

_GAYA_HP_GENRE: dict[str, tuple[str, ...]] = {
    "wa": ("rapat", "spasi", "hubung", "+62"),
    "pengaduan": ("rapat", "hubung", "spasi", "+62"),
    "surat": ("rapat", "hubung", "+62"),
    "notulen": ("rapat", "hubung", "spasi"),
}


@lru_cache(maxsize=None)
def muat_template(genre: str) -> tuple[str, ...]:
    """Muat daftar template untuk satu genre dari bench/generator/template/<genre>.txt."""
    if genre not in GENRE_VALID:
        raise ValueError(f"genre tidak dikenal: {genre!r} (pilih dari {GENRE_VALID})")

    jalur = _TEMPLATE_DIR / f"{genre}.txt"
    baris_bersih = [
        line
        for line in jalur.read_text(encoding="utf-8").splitlines()
        if not line.lstrip().startswith("#")
    ]
    isi = "\n".join(baris_bersih)
    potongan = [blok.strip() for blok in re.split(r"(?m)^---\s*$", isi) if blok.strip()]

    for idx, tpl in enumerate(potongan):
        for m in _POLA_SLOT.finditer(tpl):
            slot = m.group(1)
            if slot not in _SLOT_KE_TIPE:
                raise ValueError(
                    f"slot tidak dikenal '{{{slot}}}' pada {jalur.name} template #{idx + 1}"
                )

    return tuple(potongan)


def _isi_template(
    rng: random.Random,
    template: str,
    genre: str,
) -> tuple[str, list[dict]]:
    """Isi semua slot pada template sambil mencatat span (start, end, type, nilai) tepat."""
    slot_ditemukan = [m.group(1) for m in _POLA_SLOT.finditer(template)]

    # Konsistensi identitas utama per dokumen (wilayah dan jenis kelamin)
    _, _, semua_kec = _muat_wilayah()
    kec_utama = rng.choice(semua_kec)
    kec_tetangga = kecamatan_di(kec_utama[:4]) or [kec_utama]

    ada_p = "NAMA_P" in slot_ditemukan
    ada_l = "NAMA_L" in slot_ditemukan
    if ada_p and not ada_l:
        perempuan_utama: bool | None = True
    elif ada_l and not ada_p:
        perempuan_utama = False
    else:
        perempuan_utama = rng.choice((False, True))

    nama_terpakai: set[str] = set()
    jk_terakhir: bool | None = None
    nik_ke = 0
    alamat_ke = 0
    gaya_hp_pool = _GAYA_HP_GENRE[genre]

    bagian_teks: list[str] = []
    entitas: list[dict] = []
    pos_tulis = 0
    pos_baca = 0

    for m in _POLA_SLOT.finditer(template):
        teks_sela = template[pos_baca : m.start()]
        if teks_sela:
            bagian_teks.append(teks_sela)
            pos_tulis += len(teks_sela)

        slot = m.group(1)
        tipe = _SLOT_KE_TIPE[slot]

        if slot in ("NAMA", "NAMA_P", "NAMA_L"):
            if slot == "NAMA_P":
                jk: bool | None = True
            elif slot == "NAMA_L":
                jk = False
            else:
                jk = perempuan_utama if not nama_terpakai else None
            # Pastikan nama berbeda jika ada beberapa orang di dokumen yang sama
            for _ in range(10):
                nilai, jk_hasil = buat_nama(rng, perempuan=jk, gelar=False)
                if nilai not in nama_terpakai:
                    break
            nama_terpakai.add(nilai)
            jk_terakhir = jk_hasil
            if not ada_p and not ada_l and len(nama_terpakai) == 1:
                perempuan_utama = jk_hasil
        elif slot == "NIK":
            kec = kec_utama if nik_ke == 0 else rng.choice(kec_tetangga)
            jk_nik = jk_terakhir if jk_terakhir is not None else perempuan_utama
            nilai = buat_nik(rng, kode_kecamatan=kec, perempuan=jk_nik)
            nik_ke += 1
        elif slot == "NPWP":
            digit = 16 if rng.random() < 0.6 else 15
            nilai = buat_npwp(rng, digit=digit)
        elif slot == "JKN":
            nilai = buat_jkn(rng)
        elif slot == "PLAT":
            nilai = buat_plat(rng)
        elif slot == "HP":
            nilai = buat_hp(rng, gaya=rng.choice(gaya_hp_pool))
        elif slot == "ALAMAT":
            kec = kec_utama if alamat_ke == 0 else rng.choice(kec_tetangga)
            nilai = buat_alamat(rng, kode_kecamatan=kec)
            alamat_ke += 1
        elif slot == "NIP":
            gaya_nip = "spasi" if rng.random() < 0.7 else "rapat"
            jk_nip = jk_terakhir if jk_terakhir is not None else perempuan_utama
            nilai = buat_nip(rng, perempuan=jk_nip, gaya=gaya_nip)
        else:  # pragma: no cover
            raise ValueError(f"slot tidak dikenal: {slot}")

        start = pos_tulis
        end = start + len(nilai)
        bagian_teks.append(nilai)
        pos_tulis = end
        entitas.append(
            {
                "start": start,
                "end": end,
                "type": tipe.value,
                "nilai": nilai,
            }
        )
        pos_baca = m.end()

    sisa = template[pos_baca:]
    if sisa:
        bagian_teks.append(sisa)

    return "".join(bagian_teks), entitas


def buat_dokumen(
    rng: random.Random,
    genre: str,
    *,
    doc_id: str | None = None,
) -> dict:
    """Bangkitkan satu dokumen sintetis berlabel dengan pengacau sesuai genre."""
    templates = muat_template(genre)
    template = rng.choice(templates)

    teks, entitas = _isi_template(rng, template, genre)
    teks, entitas, pengacau = terapkan_pengacau(rng, teks, entitas, genre=genre)

    if doc_id is None:
        doc_id = f"{genre}-{rng.randint(0, 999_999):06d}"

    return {
        "id": doc_id,
        "genre": genre,
        "teks": teks,
        "entitas": entitas,
        "pengacau": pengacau,
    }


def _serialisasi_jsonl(dokumen: dict) -> str:
    """Serialisasi satu dokumen ke JSONL UTF-8 dengan U+200B tetap tampak eksplisit."""
    return json.dumps(dokumen, ensure_ascii=False).replace("\u200b", "\\u200b")


def buat_dataset(
    n_per_genre: int,
    seed: int,
    out_path: Path,
) -> tuple[Counter[str], Counter[str], int]:
    """Hasilkan dataset JSONL penuh untuk keempat genre secara deterministik."""
    rng = random.Random(seed)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    hitung_genre: Counter[str] = Counter()
    hitung_entitas: Counter[str] = Counter()
    jumlah_bersih = 0

    with out_path.open("w", encoding="utf-8", newline="\n") as f:
        for genre in GENRE_VALID:
            for i in range(1, n_per_genre + 1):
                doc_id = f"{genre}-{i:03d}"
                dok = buat_dokumen(rng, genre, doc_id=doc_id)
                f.write(_serialisasi_jsonl(dok) + "\n")
                hitung_genre[genre] += 1
                if not dok["entitas"]:
                    jumlah_bersih += 1
                for ent in dok["entitas"]:
                    hitung_entitas[ent["type"]] += 1

    return hitung_genre, hitung_entitas, jumlah_bersih


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Bangkitkan dataset dokumen sintetis berlabel untuk benchmark samaran."
    )
    parser.add_argument("--n-per-genre", type=int, default=150, help="Jumlah dokumen per genre")
    parser.add_argument("--seed", type=int, default=2026, help="Seed acak deterministik")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("bench/data/v0/dokumen.jsonl"),
        help="Path berkas output JSONL",
    )
    args = parser.parse_args(argv)

    hitung_genre, hitung_entitas, jumlah_bersih = buat_dataset(
        n_per_genre=args.n_per_genre,
        seed=args.seed,
        out_path=args.out,
    )
    total = sum(hitung_genre.values())
    print(f"Tulis {total} dokumen ({jumlah_bersih} bersih tanpa entitas) ke {args.out}")
    print("Per genre:", dict(hitung_genre))
    print("Per entitas:", dict(sorted(hitung_entitas.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
