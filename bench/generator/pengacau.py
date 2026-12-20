"""Pengacau teks sintetis yang mengubah teks sekaligus menggeser span label secara akurat."""

from __future__ import annotations

import random
import re

__all__ = [
    "NAMA_PENGACAU",
    "pisah_nomor",
    "karakter_tak_terlihat",
    "kapital_acak_nama",
    "panjangkan_huruf",
    "salah_ketik",
    "pengecoh_16_digit",
    "terapkan_pengacau",
]

NAMA_PENGACAU = (
    "pisah_nomor",
    "karakter_tak_terlihat",
    "kapital_acak_nama",
    "panjangkan_huruf",
    "salah_ketik",
    "pengecoh_16_digit",
)

_TIPE_NOMOR = frozenset({"NIK", "NPWP", "JKN", "HP", "NIP"})

_KATA_PANJANG_UTAMA = frozenset(
    {
        "pak",
        "bu",
        "min",
        "admin",
        "kak",
        "mas",
        "mbak",
        "bang",
        "tolong",
        "mohon",
        "dong",
        "ya",
        "makasih",
        "jadi",
        "belum",
        "blm",
        "lama",
        "cepat",
        "bantu",
        "halo",
        "pagi",
        "siang",
        "sore",
        "malam",
        "permisi",
        "segera",
    }
)

_POLA_KATA = re.compile(r"\b[a-zA-Z]{2,}\b")

_PREFIX_BUKAN_PROV = ("45", "54", "60", "77", "88", "90")

_TEMPLATE_PENGECOH_AKHIR = (
    " (kode transaksi {angka}).",
    " Nomor rekening tujuan: {angka}.",
    " No. referensi pembayaran {angka}.",
    " Nomor VA {angka} sudah tercatat di sistem.",
    " Nomor resi pengiriman berkas {angka}.",
)

_TEMPLATE_PENGECOH_AWAL = (
    "Kode transaksi {angka}: ",
    "Ref. pembayaran {angka} - ",
    "Nomor rekening tujuan {angka}. ",
)


def _salin_entitas(entitas: list[dict]) -> list[dict]:
    return [dict(e) for e in entitas]


def _ganti_entitas(
    teks: str,
    entitas: list[dict],
    idx: int,
    nilai_baru: str,
) -> tuple[str, list[dict]]:
    """Ganti nilai entitas pada indeks `idx` dan geser span sesudahnya."""
    hasil = _salin_entitas(entitas)
    target = hasil[idx]
    start, end = target["start"], target["end"]
    delta = len(nilai_baru) - (end - start)

    teks_baru = teks[:start] + nilai_baru + teks[end:]
    target["end"] = start + len(nilai_baru)
    target["nilai"] = nilai_baru

    if delta != 0:
        for e in hasil[idx + 1 :]:
            e["start"] += delta
            e["end"] += delta

    return teks_baru, hasil


def _ganti_luar_entitas(
    teks: str,
    entitas: list[dict],
    start: int,
    end: int,
    pengganti: str,
) -> tuple[str, list[dict]]:
    """Ganti rentang [start:end] di luar semua entitas dan geser span sesudahnya."""
    for e in entitas:
        if not (end <= e["start"] or start >= e["end"]):
            raise ValueError(
                f"edit [{start}:{end}] bertabrakan dengan entitas [{e['start']}:{e['end']}]"
            )

    hasil = _salin_entitas(entitas)
    delta = len(pengganti) - (end - start)
    teks_baru = teks[:start] + pengganti + teks[end:]

    if delta != 0:
        for e in hasil:
            if e["start"] >= end:
                e["start"] += delta
                e["end"] += delta

    return teks_baru, hasil


def _celah_luar_entitas(teks: str, entitas: list[dict]) -> list[tuple[int, int]]:
    """Kembalikan daftar rentang (start, end) yang tidak berisi entitas."""
    celah: list[tuple[int, int]] = []
    pos = 0
    for e in entitas:
        if e["start"] > pos:
            celah.append((pos, e["start"]))
        pos = max(pos, e["end"])
    if pos < len(teks):
        celah.append((pos, len(teks)))
    return celah


def _format_pisah_digit(rng: random.Random, digit: str, tipe: str) -> str:
    sep = rng.choice((" ", ".", "-"))
    n = len(digit)
    if tipe in ("NIK", "NPWP") and n == 16:
        if rng.choice((True, False)):
            bagian = (digit[0:4], digit[4:8], digit[8:12], digit[12:16])
        else:
            bagian = (digit[0:6], digit[6:12], digit[12:16])
        return sep.join(bagian)
    if tipe == "JKN" and n == 13:
        bagian = (digit[0:4], digit[4:8], digit[8:13])
        return sep.join(bagian)
    if tipe == "NIP" and n == 18:
        bagian = (digit[0:8], digit[8:14], digit[14:15], digit[15:18])
        return sep.join(bagian)
    if tipe == "HP" and n >= 10:
        bagian = (digit[0:4], digit[4:8], digit[8:])
        return sep.join(bagian)
    # Fallback umum tiap 4 digit
    return sep.join(digit[i : i + 4] for i in range(0, n, 4))


def pisah_nomor(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
) -> tuple[str, list[dict], bool]:
    """Pisahkan nomor (NIK/NPWP/JKN/NIP/HP rapat) dengan spasi, titik, atau tanda hubung."""
    kandidat = [
        i
        for i, e in enumerate(entitas)
        if e["type"] in _TIPE_NOMOR
        and e["nilai"].isascii()
        and e["nilai"].isdigit()
        and len(e["nilai"]) >= 10
    ]
    if not kandidat:
        return teks, _salin_entitas(entitas), False

    jumlah = 1 if len(kandidat) == 1 else rng.choice((1, 2))
    dipilih = sorted(rng.sample(kandidat, k=min(jumlah, len(kandidat))))

    teks_cur = teks
    ent_cur = _salin_entitas(entitas)
    for idx in dipilih:
        baru = _format_pisah_digit(rng, ent_cur[idx]["nilai"], ent_cur[idx]["type"])
        teks_cur, ent_cur = _ganti_entitas(teks_cur, ent_cur, idx, baru)

    return teks_cur, ent_cur, True


def karakter_tak_terlihat(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
) -> tuple[str, list[dict], bool]:
    """Sisipkan karakter tak terlihat U+200B (zero-width space) di tengah nomor."""
    kandidat: list[tuple[int, list[int]]] = []
    for i, e in enumerate(entitas):
        if e["type"] not in _TIPE_NOMOR:
            continue
        val = e["nilai"]
        posisi = [
            p
            for p in range(1, len(val))
            if val[p - 1].isascii()
            and val[p - 1].isdigit()
            and val[p].isascii()
            and val[p].isdigit()
        ]
        if posisi:
            kandidat.append((i, posisi))

    if not kandidat:
        return teks, _salin_entitas(entitas), False

    idx, posisi = rng.choice(kandidat)
    jumlah_sisip = min(rng.choice((1, 2)), len(posisi))
    titik = sorted(rng.sample(posisi, k=jumlah_sisip), reverse=True)

    val = entitas[idx]["nilai"]
    for p in titik:
        val = val[:p] + "\u200b" + val[p:]

    teks_baru, ent_baru = _ganti_entitas(teks, entitas, idx, val)
    return teks_baru, ent_baru, True


def kapital_acak_nama(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
) -> tuple[str, list[dict], bool]:
    """Ubah kapitalisasi pada entitas NAMA (huruf kecil, kapital semua, atau acak)."""
    kandidat = [i for i, e in enumerate(entitas) if e["type"] == "NAMA"]
    if not kandidat:
        return teks, _salin_entitas(entitas), False

    jumlah = 1 if len(kandidat) == 1 else rng.choice((1, 2))
    dipilih = sorted(rng.sample(kandidat, k=min(jumlah, len(kandidat))))

    teks_cur = teks
    ent_cur = _salin_entitas(entitas)
    berubah = False

    for idx in dipilih:
        asli = ent_cur[idx]["nilai"]
        mode = rng.choice(("lower", "upper", "acak"))
        if mode == "lower":
            baru = asli.lower()
        elif mode == "upper":
            baru = asli.upper()
        else:
            huruf = [
                (ch.upper() if rng.choice((True, False)) else ch.lower()) if ch.isalpha() else ch
                for ch in asli
            ]
            baru = "".join(huruf)
            if baru == asli:
                baru = asli.lower() if asli != asli.lower() else asli.upper()

        if baru != asli:
            teks_cur, ent_cur = _ganti_entitas(teks_cur, ent_cur, idx, baru)
            berubah = True

    return teks_cur, ent_cur, berubah


def panjangkan_huruf(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
) -> tuple[str, list[dict], bool]:
    """Panjangkan huruf terakhir satu kata di luar entitas (contoh: 'pak' -> 'pakkk')."""
    utama: list[tuple[int, int, str]] = []
    cadangan: list[tuple[int, int, str]] = []

    for g_start, g_end in _celah_luar_entitas(teks, entitas):
        potongan = teks[g_start:g_end]
        for m in _POLA_KATA.finditer(potongan):
            kata = m.group(0)
            abs_start = g_start + m.start()
            abs_end = g_start + m.end()
            if kata.lower() in _KATA_PANJANG_UTAMA:
                utama.append((abs_start, abs_end, kata))
            elif len(kata) >= 3 and kata.islower():
                cadangan.append((abs_start, abs_end, kata))

    kolam = utama if utama else cadangan
    if not kolam:
        return teks, _salin_entitas(entitas), False

    start, end, kata = rng.choice(kolam)
    ekstra = rng.choice((2, 3))
    pengganti = kata + kata[-1] * ekstra
    teks_baru, ent_baru = _ganti_luar_entitas(teks, entitas, start, end, pengganti)
    return teks_baru, ent_baru, True


def salah_ketik(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
) -> tuple[str, list[dict], bool]:
    """Sisipkan salah ketik realistis (tukar/hapus/gandakan huruf) di luar entitas."""
    kandidat: list[tuple[int, int, str]] = []
    for g_start, g_end in _celah_luar_entitas(teks, entitas):
        potongan = teks[g_start:g_end]
        for m in _POLA_KATA.finditer(potongan):
            kata = m.group(0)
            # Hanya kata huruf kecil >= 5 karakter agar singkatan resmi tidak rusak
            if len(kata) >= 5 and kata.islower():
                kandidat.append((g_start + m.start(), g_start + m.end(), kata))

    if not kandidat:
        return teks, _salin_entitas(entitas), False

    start, end, kata = rng.choice(kandidat)
    operasi = rng.choice(("tukar", "hapus", "ganda"))

    if operasi == "tukar":
        posisi_tukar = [
            i for i in range(1, len(kata) - 2) if kata[i] != kata[i + 1]
        ]
        if posisi_tukar:
            i = rng.choice(posisi_tukar)
            pengganti = kata[:i] + kata[i + 1] + kata[i] + kata[i + 2 :]
        else:
            i = rng.randint(1, len(kata) - 2)
            pengganti = kata[:i] + kata[i + 1 :]
    elif operasi == "hapus":
        i = rng.randint(1, len(kata) - 2)
        pengganti = kata[:i] + kata[i + 1 :]
    else:
        i = rng.randint(1, len(kata) - 2)
        pengganti = kata[: i + 1] + kata[i:]

    teks_baru, ent_baru = _ganti_luar_entitas(teks, entitas, start, end, pengganti)
    return teks_baru, ent_baru, True


def _buat_angka_16_pengecoh(rng: random.Random) -> str:
    """Buat 16 digit bukan NIK (rekening/VA/kode transaksi) dengan konteks jelas."""
    if rng.random() < 0.7:
        prefix = rng.choice(_PREFIX_BUKAN_PROV)
        ekor = "".join(str(rng.randint(0, 9)) for _ in range(14))
        return prefix + ekor
    # Jebakan struktur mirip tanggal/kode wilayah namun dalam konteks kode transaksi
    hari = rng.randint(1, 28)
    bulan = rng.randint(1, 12)
    urut = rng.randint(1, 9999)
    return f"3201{hari:02d}{bulan:02d}2026{urut:04d}"


def pengecoh_16_digit(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
) -> tuple[str, list[dict], bool]:
    """Tambahkan angka 16 digit bukan NIK (rekening/kode transaksi) tanpa melabelinya."""
    angka = _buat_angka_16_pengecoh(rng)
    if rng.random() < 0.25:
        awalan = rng.choice(_TEMPLATE_PENGECOH_AWAL).format(angka=angka)
        teks_baru, ent_baru = _ganti_luar_entitas(teks, entitas, 0, 0, awalan)
        return teks_baru, ent_baru, True

    akhiran = rng.choice(_TEMPLATE_PENGECOH_AKHIR).format(angka=angka)
    pos_akhir = len(teks)
    # Jika teks berakhir dengan tanda titik/tanya/seru dan akhiran diawali " (",
    # sisipkan di akhir teks tanpa menyentuh entitas.
    if akhiran.startswith(" (") and teks and teks[-1] in ".?!":
        # Cek apakah titik terakhir berada di luar entitas
        if not entitas or entitas[-1]["end"] <= pos_akhir - 1:
            teks_baru, ent_baru = _ganti_luar_entitas(
                teks, entitas, pos_akhir - 1, pos_akhir, akhiran
            )
            return teks_baru, ent_baru, True
        akhiran = f" Kode transaksi: {angka}."
    teks_baru, ent_baru = _ganti_luar_entitas(teks, entitas, pos_akhir, pos_akhir, akhiran)
    return teks_baru, ent_baru, True


# Profil peluang pengacau per genre (sebagian dokumen sengaja tetap bersih tanpa pengacau)
_PROFIL_GENRE: dict[str, dict[str, float]] = {
    "wa": {
        "peluang_bersih": 0.15,
        "pisah_nomor": 0.45,
        "karakter_tak_terlihat": 0.22,
        "kapital_acak_nama": 0.50,
        "panjangkan_huruf": 0.45,
        "salah_ketik": 0.35,
        "pengecoh_16_digit": 0.18,
    },
    "pengaduan": {
        "peluang_bersih": 0.25,
        "pisah_nomor": 0.35,
        "karakter_tak_terlihat": 0.18,
        "kapital_acak_nama": 0.30,
        "panjangkan_huruf": 0.12,
        "salah_ketik": 0.30,
        "pengecoh_16_digit": 0.28,
    },
    "surat": {
        "peluang_bersih": 0.40,
        "pisah_nomor": 0.25,
        "karakter_tak_terlihat": 0.15,
        "kapital_acak_nama": 0.18,
        "panjangkan_huruf": 0.0,
        "salah_ketik": 0.08,
        "pengecoh_16_digit": 0.25,
    },
    "notulen": {
        "peluang_bersih": 0.30,
        "pisah_nomor": 0.25,
        "karakter_tak_terlihat": 0.15,
        "kapital_acak_nama": 0.25,
        "panjangkan_huruf": 0.05,
        "salah_ketik": 0.25,
        "pengecoh_16_digit": 0.25,
    },
}

_FUNGSI_PENGACAU = (
    ("pisah_nomor", pisah_nomor),
    ("karakter_tak_terlihat", karakter_tak_terlihat),
    ("kapital_acak_nama", kapital_acak_nama),
    ("panjangkan_huruf", panjangkan_huruf),
    ("salah_ketik", salah_ketik),
    ("pengecoh_16_digit", pengecoh_16_digit),
)


def terapkan_pengacau(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
    *,
    genre: str = "wa",
) -> tuple[str, list[dict], list[str]]:
    """Terapkan himpunan pengacau sesuai profil genre dan kembalikan daftar yang aktif."""
    profil = _PROFIL_GENRE.get(genre, _PROFIL_GENRE["wa"])
    ent_cur = _salin_entitas(entitas)

    if rng.random() < profil["peluang_bersih"]:
        return teks, ent_cur, []

    teks_cur = teks
    aktif: list[str] = []
    for nama, fn in _FUNGSI_PENGACAU:
        if rng.random() < profil[nama]:
            teks_cur, ent_cur, berubah = fn(rng, teks_cur, ent_cur)
            if berubah:
                aktif.append(nama)

    return teks_cur, ent_cur, aktif
