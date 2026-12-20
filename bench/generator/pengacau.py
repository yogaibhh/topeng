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
    "nik_salah_ketik",
    "terapkan_pengacau",
    "terapkan_pengacau_v01",
]

NAMA_PENGACAU = (
    "pisah_nomor",
    "karakter_tak_terlihat",
    "kapital_acak_nama",
    "panjangkan_huruf",
    "salah_ketik",
    "pengecoh_16_digit",
    "nik_salah_ketik",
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
_POLA_BATAS_KALIMAT = re.compile(r"\.\s+(?=[A-Z])")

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

_TEMPLATE_PENGECOH_TENGAH = (
    "Kode transaksi {angka} sudah tercatat di sistem. ",
    "Nomor rekening tujuan {angka} sedang diverifikasi. ",
    "Nomor VA pembayaran {angka} telah diterima. ",
    "No. referensi layanan {angka} terlampir pada berkas. ",
)


def _salin_entitas(entitas: list[dict]) -> list[dict]:
    return [dict(e) for e in entitas]


def _ganti_entitas(
    teks: str,
    entitas: list[dict],
    idx: int,
    nilai_baru: str,
    *,
    entitas_lain: list[dict] | None = None,
) -> tuple[str, list[dict], list[dict]]:
    """Ganti nilai entitas pada indeks `idx` dan geser span sesudahnya (utama & lain)."""
    hasil = _salin_entitas(entitas)
    lain = _salin_entitas(entitas_lain) if entitas_lain is not None else []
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
        for e in lain:
            if e["start"] >= end:
                e["start"] += delta
                e["end"] += delta

    return teks_baru, hasil, lain


def _ganti_luar_entitas(
    teks: str,
    entitas: list[dict],
    start: int,
    end: int,
    pengganti: str,
    *,
    entitas_lain: list[dict] | None = None,
) -> tuple[str, list[dict], list[dict]]:
    """Ganti rentang [start:end] di luar semua entitas dan geser span sesudahnya."""
    semua_dilindungi = entitas + (entitas_lain or [])
    for e in semua_dilindungi:
        if not (end <= e["start"] or start >= e["end"]):
            raise ValueError(
                f"edit [{start}:{end}] bertabrakan dengan entitas [{e['start']}:{e['end']}]"
            )

    hasil = _salin_entitas(entitas)
    lain = _salin_entitas(entitas_lain) if entitas_lain is not None else []
    delta = len(pengganti) - (end - start)
    teks_baru = teks[:start] + pengganti + teks[end:]

    if delta != 0:
        for e in hasil:
            if e["start"] >= end:
                e["start"] += delta
                e["end"] += delta
        for e in lain:
            if e["start"] >= end:
                e["start"] += delta
                e["end"] += delta

    return teks_baru, hasil, lain


def _celah_luar_entitas(
    teks: str,
    entitas: list[dict],
    entitas_lain: list[dict] | None = None,
) -> list[tuple[int, int]]:
    """Kembalikan daftar rentang (start, end) yang tidak berisi entitas utama maupun lain."""
    semua = sorted(entitas + (entitas_lain or []), key=lambda e: (e["start"], e["end"]))
    celah: list[tuple[int, int]] = []
    pos = 0
    for e in semua:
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
    return sep.join(digit[i : i + 4] for i in range(0, n, 4))


def _pisah_nomor_impl(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
    entitas_lain: list[dict] | None = None,
) -> tuple[str, list[dict], list[dict], bool]:
    kandidat = [
        i
        for i, e in enumerate(entitas)
        if e["type"] in _TIPE_NOMOR
        and not e.get("rusak")
        and e["nilai"].isascii()
        and e["nilai"].isdigit()
        and len(e["nilai"]) >= 10
    ]
    lain_cur = _salin_entitas(entitas_lain) if entitas_lain is not None else []
    if not kandidat:
        return teks, _salin_entitas(entitas), lain_cur, False

    jumlah = 1 if len(kandidat) == 1 else rng.choice((1, 2))
    dipilih = sorted(rng.sample(kandidat, k=min(jumlah, len(kandidat))))

    teks_cur = teks
    ent_cur = _salin_entitas(entitas)
    for idx in dipilih:
        baru = _format_pisah_digit(rng, ent_cur[idx]["nilai"], ent_cur[idx]["type"])
        teks_cur, ent_cur, lain_cur = _ganti_entitas(
            teks_cur, ent_cur, idx, baru, entitas_lain=lain_cur
        )

    return teks_cur, ent_cur, lain_cur, True


def pisah_nomor(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
) -> tuple[str, list[dict], bool]:
    """Pisahkan nomor (NIK/NPWP/JKN/NIP/HP rapat) dengan spasi, titik, atau tanda hubung."""
    t, e, _, berubah = _pisah_nomor_impl(rng, teks, entitas)
    return t, e, berubah


def _karakter_tak_terlihat_impl(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
    entitas_lain: list[dict] | None = None,
) -> tuple[str, list[dict], list[dict], bool]:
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

    lain_cur = _salin_entitas(entitas_lain) if entitas_lain is not None else []
    if not kandidat:
        return teks, _salin_entitas(entitas), lain_cur, False

    idx, posisi = rng.choice(kandidat)
    jumlah_sisip = min(rng.choice((1, 2)), len(posisi))
    titik = sorted(rng.sample(posisi, k=jumlah_sisip), reverse=True)

    val = entitas[idx]["nilai"]
    for p in titik:
        val = val[:p] + "\u200b" + val[p:]

    teks_baru, ent_baru, lain_baru = _ganti_entitas(
        teks, entitas, idx, val, entitas_lain=lain_cur
    )
    return teks_baru, ent_baru, lain_baru, True


def karakter_tak_terlihat(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
) -> tuple[str, list[dict], bool]:
    """Sisipkan karakter tak terlihat U+200B (zero-width space) di tengah nomor."""
    t, e, _, berubah = _karakter_tak_terlihat_impl(rng, teks, entitas)
    return t, e, berubah


def _kapital_acak_nama_impl(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
    entitas_lain: list[dict] | None = None,
) -> tuple[str, list[dict], list[dict], bool]:
    """Ubah kapitalisasi pada entitas NAMA: dominan huruf kecil / kapital semua, sedikit acak."""
    kandidat = [i for i, e in enumerate(entitas) if e["type"] == "NAMA"]
    lain_cur = _salin_entitas(entitas_lain) if entitas_lain is not None else []
    if not kandidat:
        return teks, _salin_entitas(entitas), lain_cur, False

    jumlah = 1 if len(kandidat) == 1 else rng.choice((1, 2))
    dipilih = sorted(rng.sample(kandidat, k=min(jumlah, len(kandidat))))

    teks_cur = teks
    ent_cur = _salin_entitas(entitas)
    berubah = False

    for idx in dipilih:
        asli = ent_cur[idx]["nilai"]
        # Huruf kecil semua (48%) dan kapital semua (42%) jauh lebih umum daripada acak per huruf (10%)
        mode = rng.choices(("lower", "upper", "acak"), weights=(48, 42, 10), k=1)[0]
        if mode == "lower":
            baru = asli.lower()
        elif mode == "upper":
            # Untuk pola bin/binti, kadang biarkan kata "bin"/"binti" tetap huruf kecil (mis. SUPRIYADI bin KARTO)
            kata_list = asli.split(" ")
            if any(k.lower() in ("bin", "binti") for k in kata_list) and rng.random() < 0.6:
                baru = " ".join(
                    k.lower() if k.lower() in ("bin", "binti") else k.upper()
                    for k in kata_list
                )
            else:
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
            teks_cur, ent_cur, lain_cur = _ganti_entitas(
                teks_cur, ent_cur, idx, baru, entitas_lain=lain_cur
            )
            berubah = True

    return teks_cur, ent_cur, lain_cur, berubah


def kapital_acak_nama(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
) -> tuple[str, list[dict], bool]:
    """Ubah kapitalisasi pada entitas NAMA (dominan huruf kecil/kapital semua, sedikit acak)."""
    t, e, _, berubah = _kapital_acak_nama_impl(rng, teks, entitas)
    return t, e, berubah


def _panjangkan_huruf_impl(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
    entitas_lain: list[dict] | None = None,
) -> tuple[str, list[dict], list[dict], bool]:
    utama: list[tuple[int, int, str]] = []
    cadangan: list[tuple[int, int, str]] = []

    for g_start, g_end in _celah_luar_entitas(teks, entitas, entitas_lain):
        potongan = teks[g_start:g_end]
        for m in _POLA_KATA.finditer(potongan):
            kata = m.group(0)
            abs_start = g_start + m.start()
            abs_end = g_start + m.end()
            if kata.lower() in _KATA_PANJANG_UTAMA:
                utama.append((abs_start, abs_end, kata))
            elif len(kata) >= 3 and kata.islower():
                cadangan.append((abs_start, abs_end, kata))

    lain_cur = _salin_entitas(entitas_lain) if entitas_lain is not None else []
    kolam = utama if utama else cadangan
    if not kolam:
        return teks, _salin_entitas(entitas), lain_cur, False

    start, end, kata = rng.choice(kolam)
    ekstra = rng.choice((2, 3))
    pengganti = kata + kata[-1] * ekstra
    teks_baru, ent_baru, lain_baru = _ganti_luar_entitas(
        teks, entitas, start, end, pengganti, entitas_lain=lain_cur
    )
    return teks_baru, ent_baru, lain_baru, True


def panjangkan_huruf(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
) -> tuple[str, list[dict], bool]:
    """Panjangkan huruf terakhir satu kata di luar entitas (contoh: 'pak' -> 'pakkk')."""
    t, e, _, berubah = _panjangkan_huruf_impl(rng, teks, entitas)
    return t, e, berubah


def _salah_ketik_impl(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
    entitas_lain: list[dict] | None = None,
) -> tuple[str, list[dict], list[dict], bool]:
    kandidat: list[tuple[int, int, str]] = []
    for g_start, g_end in _celah_luar_entitas(teks, entitas, entitas_lain):
        potongan = teks[g_start:g_end]
        for m in _POLA_KATA.finditer(potongan):
            kata = m.group(0)
            if len(kata) >= 5 and kata.islower():
                kandidat.append((g_start + m.start(), g_start + m.end(), kata))

    lain_cur = _salin_entitas(entitas_lain) if entitas_lain is not None else []
    if not kandidat:
        return teks, _salin_entitas(entitas), lain_cur, False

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

    teks_baru, ent_baru, lain_baru = _ganti_luar_entitas(
        teks, entitas, start, end, pengganti, entitas_lain=lain_cur
    )
    return teks_baru, ent_baru, lain_baru, True


def salah_ketik(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
) -> tuple[str, list[dict], bool]:
    """Sisipkan salah ketik realistis (tukar/hapus/gandakan huruf) di luar entitas."""
    t, e, _, berubah = _salah_ketik_impl(rng, teks, entitas)
    return t, e, berubah


def _nik_salah_ketik_impl(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
    entitas_lain: list[dict] | None = None,
) -> tuple[str, list[dict], list[dict], bool]:
    """Hilangkan 1 digit dari satu entitas NIK (menjadi 15 digit) dan tandai rusak=True."""
    kandidat = [
        i
        for i, e in enumerate(entitas)
        if e["type"] == "NIK"
        and not e.get("rusak")
        and sum(ch.isascii() and ch.isdigit() for ch in e["nilai"]) == 16
    ]
    lain_cur = _salin_entitas(entitas_lain) if entitas_lain is not None else []
    if not kandidat:
        return teks, _salin_entitas(entitas), lain_cur, False

    idx = rng.choice(kandidat)
    val = entitas[idx]["nilai"]
    posisi_digit = [p for p, ch in enumerate(val) if ch.isascii() and ch.isdigit()]
    # Hapus digit terakhir (paling sering saat ketik ulang) atau salah satu digit akhir/tengah
    buang = posisi_digit[-1] if rng.random() < 0.6 else rng.choice(posisi_digit[6:])
    baru = val[:buang] + val[buang + 1 :]

    teks_baru, ent_baru, lain_baru = _ganti_entitas(
        teks, entitas, idx, baru, entitas_lain=lain_cur
    )
    ent_baru[idx]["rusak"] = True
    return teks_baru, ent_baru, lain_baru, True


def nik_salah_ketik(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
) -> tuple[str, list[dict], bool]:
    """Hilangkan satu digit dari NIK (15 digit) dan tandai 'rusak': True pada entitas."""
    t, e, _, berubah = _nik_salah_ketik_impl(rng, teks, entitas)
    return t, e, berubah


def _buat_angka_16_pengecoh(rng: random.Random) -> str:
    """Buat 16 digit bukan NIK (rekening/VA/kode transaksi) dengan konteks jelas."""
    if rng.random() < 0.7:
        prefix = rng.choice(_PREFIX_BUKAN_PROV)
        ekor = "".join(str(rng.randint(0, 9)) for _ in range(14))
        return prefix + ekor
    hari = rng.randint(1, 28)
    bulan = rng.randint(1, 12)
    urut = rng.randint(1, 9999)
    return f"3201{hari:02d}{bulan:02d}2026{urut:04d}"


def _pengecoh_16_digit_impl(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
    entitas_lain: list[dict] | None = None,
) -> tuple[str, list[dict], list[dict], bool]:
    """Tambahkan angka 16 digit bukan NIK (di tengah paragraf, awal, atau akhir) tanpa label."""
    angka = _buat_angka_16_pengecoh(rng)
    lain_cur = _salin_entitas(entitas_lain) if entitas_lain is not None else []

    # Cari batas kalimat di tengah paragraf yang berada di luar seluruh entitas
    titik_tengah: list[int] = []
    for g_start, g_end in _celah_luar_entitas(teks, entitas, lain_cur):
        potongan = teks[g_start:g_end]
        for m in _POLA_BATAS_KALIMAT.finditer(potongan):
            pos_sisip = g_start + m.end()
            if 0 < pos_sisip < len(teks):
                titik_tengah.append(pos_sisip)

    if titik_tengah and rng.random() < 0.55:
        pos = rng.choice(titik_tengah)
        sisipan = rng.choice(_TEMPLATE_PENGECOH_TENGAH).format(angka=angka)
        teks_baru, ent_baru, lain_baru = _ganti_luar_entitas(
            teks, entitas, pos, pos, sisipan, entitas_lain=lain_cur
        )
        return teks_baru, ent_baru, lain_baru, True

    if rng.random() < 0.25:
        awalan = rng.choice(_TEMPLATE_PENGECOH_AWAL).format(angka=angka)
        teks_baru, ent_baru, lain_baru = _ganti_luar_entitas(
            teks, entitas, 0, 0, awalan, entitas_lain=lain_cur
        )
        return teks_baru, ent_baru, lain_baru, True

    akhiran = rng.choice(_TEMPLATE_PENGECOH_AKHIR).format(angka=angka)
    pos_akhir = len(teks)
    semua_akhir = entitas + lain_cur
    batas_terakhir = max((e["end"] for e in semua_akhir), default=0)
    if akhiran.startswith(" (") and teks and teks[-1] in ".?!":
        if batas_terakhir <= pos_akhir - 1:
            teks_baru, ent_baru, lain_baru = _ganti_luar_entitas(
                teks, entitas, pos_akhir - 1, pos_akhir, akhiran, entitas_lain=lain_cur
            )
            return teks_baru, ent_baru, lain_baru, True
        akhiran = f" Kode transaksi: {angka}."
    teks_baru, ent_baru, lain_baru = _ganti_luar_entitas(
        teks, entitas, pos_akhir, pos_akhir, akhiran, entitas_lain=lain_cur
    )
    return teks_baru, ent_baru, lain_baru, True


def pengecoh_16_digit(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
) -> tuple[str, list[dict], bool]:
    """Tambahkan angka 16 digit bukan NIK (rekening/kode transaksi) tanpa melabelinya."""
    t, e, _, berubah = _pengecoh_16_digit_impl(rng, teks, entitas)
    return t, e, berubah


_PROFIL_GENRE: dict[str, dict[str, float]] = {
    "wa": {
        "peluang_bersih": 0.12,
        "pisah_nomor": 0.42,
        "karakter_tak_terlihat": 0.20,
        "nik_salah_ketik": 0.16,
        "kapital_acak_nama": 0.52,
        "panjangkan_huruf": 0.42,
        "salah_ketik": 0.32,
        "pengecoh_16_digit": 0.20,
    },
    "pengaduan": {
        "peluang_bersih": 0.22,
        "pisah_nomor": 0.32,
        "karakter_tak_terlihat": 0.16,
        "nik_salah_ketik": 0.12,
        "kapital_acak_nama": 0.30,
        "panjangkan_huruf": 0.12,
        "salah_ketik": 0.28,
        "pengecoh_16_digit": 0.32,
    },
    "surat": {
        "peluang_bersih": 0.38,
        "pisah_nomor": 0.22,
        "karakter_tak_terlihat": 0.14,
        "nik_salah_ketik": 0.05,
        "kapital_acak_nama": 0.18,
        "panjangkan_huruf": 0.0,
        "salah_ketik": 0.08,
        "pengecoh_16_digit": 0.28,
    },
    "notulen": {
        "peluang_bersih": 0.28,
        "pisah_nomor": 0.24,
        "karakter_tak_terlihat": 0.14,
        "nik_salah_ketik": 0.08,
        "kapital_acak_nama": 0.26,
        "panjangkan_huruf": 0.05,
        "salah_ketik": 0.24,
        "pengecoh_16_digit": 0.30,
    },
}

_FUNGSI_PENGACAU_IMPL = (
    ("pisah_nomor", _pisah_nomor_impl),
    ("karakter_tak_terlihat", _karakter_tak_terlihat_impl),
    ("nik_salah_ketik", _nik_salah_ketik_impl),
    ("kapital_acak_nama", _kapital_acak_nama_impl),
    ("panjangkan_huruf", _panjangkan_huruf_impl),
    ("salah_ketik", _salah_ketik_impl),
    ("pengecoh_16_digit", _pengecoh_16_digit_impl),
)


def terapkan_pengacau_v01(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
    entitas_lain: list[dict] | None = None,
    *,
    genre: str = "wa",
) -> tuple[str, list[dict], list[dict], list[str]]:
    """Terapkan pengacau v0.1 sekaligus menjaga keutuhan span `entitas` dan `entitas_lain`."""
    profil = _PROFIL_GENRE.get(genre, _PROFIL_GENRE["wa"])
    ent_cur = _salin_entitas(entitas)
    lain_cur = _salin_entitas(entitas_lain) if entitas_lain is not None else []

    if rng.random() < profil["peluang_bersih"]:
        return teks, ent_cur, lain_cur, []

    teks_cur = teks
    aktif: list[str] = []
    for nama, fn in _FUNGSI_PENGACAU_IMPL:
        if rng.random() < profil[nama]:
            teks_cur, ent_cur, lain_cur, berubah = fn(rng, teks_cur, ent_cur, lain_cur)
            if berubah:
                aktif.append(nama)

    return teks_cur, ent_cur, lain_cur, aktif


def terapkan_pengacau(
    rng: random.Random,
    teks: str,
    entitas: list[dict],
    *,
    genre: str = "wa",
) -> tuple[str, list[dict], list[str]]:
    """Terapkan himpunan pengacau sesuai profil genre dan kembalikan daftar yang aktif."""
    teks_cur, ent_cur, _, aktif = terapkan_pengacau_v01(
        rng, teks, entitas, None, genre=genre
    )
    return teks_cur, ent_cur, aktif
