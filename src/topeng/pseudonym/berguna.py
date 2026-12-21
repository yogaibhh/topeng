"""Samaran berguna: ganti nilai dengan nilai palsu yang tetap membawa atribut yang diizinkan.

NIK palsu tetap valid strukturnya dan, sesuai kebijakan, mempertahankan provinsi,
kabupaten, kelompok umur, dan jenis kelamin. Tanggal lahir persis, kecamatan
(kecuali tidak ada pilihan lain), dan nomor urut selalu diganti.

Nama palsu mempertahankan jumlah kata, gelar (kata yang berakhir titik atau
berkoma), dan jenis kelamin kalau bisa ditebak dari daftar nama depan.
"""

from __future__ import annotations

import random
from datetime import date, timedelta
from functools import cache
from importlib import resources

from topeng.formats import kecamatan_di, parse_nik, semua_kecamatan
from topeng.formats import buat_nik as _buat_nik

# (umur minimum, umur maksimum) inklusif; 60+ dibatasi 99 supaya abad di NIK tidak ambigu
KELOMPOK_UMUR: tuple[tuple[int, int], ...] = ((0, 17), (18, 29), (30, 44), (45, 59), (60, 99))


def umur(tgl: date, hari_ini: date) -> int:
    return hari_ini.year - tgl.year - ((hari_ini.month, hari_ini.day) < (tgl.month, tgl.day))


def kelompok_umur(tgl: date, hari_ini: date) -> tuple[int, int]:
    u = umur(tgl, hari_ini)
    for k in KELOMPOK_UMUR:
        if k[0] <= u <= k[1]:
            return k
    return KELOMPOK_UMUR[-1]


def _mundur_tahun(d: date, n: int) -> date:
    try:
        return d.replace(year=d.year - n)
    except ValueError:  # 29 Februari
        return d.replace(year=d.year - n, day=28)


def _tanggal_dalam_kelompok(rng: random.Random, k: tuple[int, int], hari_ini: date) -> date:
    paling_akhir = _mundur_tahun(hari_ini, k[0])  # tepat berumur k[0]
    paling_awal = _mundur_tahun(hari_ini, k[1] + 1) + timedelta(days=1)  # sehari sebelum berumur k[1]+1
    return paling_awal + timedelta(days=rng.randint(0, (paling_akhir - paling_awal).days))


def samaran_nik(nik_digit: str, rng: random.Random, atribut: frozenset[str], hari_ini: date) -> str | None:
    """`nik_digit` = 16 digit tanpa pemisah. None kalau NIK tidak bisa diurai (pakai samaran kotak)."""
    info = parse_nik(nik_digit, hari_ini=hari_ini)
    if info is None:
        return None
    if "kabupaten" in atribut:
        calon = kecamatan_di(info.kode_kabupaten)
    elif "provinsi" in atribut:
        calon = [k for k in semua_kecamatan() if k.startswith(info.kode_provinsi)]
    else:
        calon = semua_kecamatan()
    lain = [k for k in calon if k != info.kode_kecamatan] or calon
    k = kelompok_umur(info.tanggal_lahir, hari_ini) if "kelompok_umur" in atribut else (18, 79)
    for _ in range(20):
        tgl = _tanggal_dalam_kelompok(rng, k, hari_ini)
        if tgl != info.tanggal_lahir:
            break
    perempuan = info.perempuan if "jenis_kelamin" in atribut else rng.choice((False, True))
    return _buat_nik(rng, kode_kecamatan=rng.choice(lain), tanggal_lahir=tgl, perempuan=perempuan)


def format_seperti(digit_baru: str, asli: str) -> str:
    """Taruh digit baru di posisi digit pada `asli`, pemisah dipertahankan ("3201 0157 ..." tetap berspasi)."""
    it = iter(digit_baru)
    return "".join(next(it) if c.isdigit() else c for c in asli)


# ---------- nama ----------

@cache
def _daftar(nama_file: str) -> tuple[str, ...]:
    teks = resources.files("topeng.pseudonym").joinpath("data", nama_file).read_text(encoding="utf-8")
    return tuple(b.strip() for b in teks.splitlines() if b.strip() and not b.startswith("#"))


def tebak_perempuan(nama: str) -> bool | None:
    kata = [k for k in nama.replace(",", " ").split() if not k.endswith(".")]
    if not kata:
        return None
    depan = kata[0].casefold()
    if depan in {n.casefold() for n in _daftar("nama_depan_perempuan.txt")}:
        return True
    if depan in {n.casefold() for n in _daftar("nama_depan_laki.txt")}:
        return False
    return None


def _ikuti_huruf(baru: str, contoh: str) -> str:
    if contoh.isupper():
        return baru.upper()
    if contoh.islower():
        return baru.lower()
    return baru


def _huruf_kata(baru: str, contoh: str) -> str:
    huruf = [c for c in contoh if c.isalpha()]
    if not huruf:
        return baru
    if all(c.isupper() for c in huruf):
        return baru.upper()
    if all(c.islower() for c in huruf):
        return baru.lower()
    if contoh[:1].isupper() and all(c.islower() for c in huruf[1:]):
        return baru[:1].upper() + baru[1:].lower()
    # kapital acak ("wULandari"): salin pola huruf per posisi, ulangi pola terakhir
    pola = [c.isupper() for c in contoh if c.isalpha()]
    keluar, i = [], 0
    for c in baru:
        if c.isalpha():
            keluar.append(c.upper() if pola[min(i, len(pola) - 1)] else c.lower())
            i += 1
        else:
            keluar.append(c)
    return "".join(keluar)


def ikuti_huruf_kemunculan(samaran: str, asli: str) -> str:
    """Kapitalisasi samaran nama ditentukan penuh oleh kemunculan ini, kata per kata.

    Bentuk asli yang berbeda ("Yulia Safitri", "yulia safitri", "YULIA SAFITRI") mendapat
    bentuk samaran yang berbeda, sehingga kembalikan() memulihkan tiap kemunculan persis.
    """
    kata_s, kata_a = samaran.split(" "), asli.split(" ")
    if len(kata_s) != len(kata_a):
        return _huruf_kata(samaran, asli)
    return " ".join(_huruf_kata(s, a) for s, a in zip(kata_s, kata_a))


def kata_depan_nama(nama: str) -> tuple[str | None, bool]:
    """Kembalikan (kata_depan_asli, adalah_nama_tunggal) dari nama tanpa gelar (berakhir titik)."""
    kata = [k.rstrip(",") for k in nama.split() if k.rstrip(",") and not k.rstrip(",").endswith(".")]
    if not kata or kata[0].casefold() in {"bin", "binti"}:
        return None, False
    return kata[0], len(kata) == 1


def samaran_nama(
    nama: str,
    rng: random.Random,
    *,
    depan_paksa: str | None = None,
    hindari_depan: set[str] | None = None,
) -> str:
    perempuan = tebak_perempuan(nama)
    if perempuan is None:
        perempuan = rng.choice((False, True))
    depan = _daftar("nama_depan_perempuan.txt" if perempuan else "nama_depan_laki.txt")
    if hindari_depan:
        calon_depan = tuple(n for n in depan if n.casefold() not in hindari_depan) or depan
    else:
        calon_depan = depan
    belakang = _daftar("nama_belakang_perempuan.txt" if perempuan else "nama_belakang_laki.txt") \
        + _daftar("nama_belakang_umum.txt")
    keluar, pertama, nama_ayah = [], True, False
    for kata in nama.split(" "):
        inti = kata.rstrip(",")
        if not inti or inti.endswith("."):
            keluar.append(kata)  # gelar, spasi ganda
            continue
        if inti.casefold() in {"bin", "binti"}:
            keluar.append(kata)
            nama_ayah = True  # kata berikutnya nama ayah: selalu laki-laki
            continue
        if nama_ayah:
            baru = rng.choice(_daftar("nama_depan_laki.txt"))
            nama_ayah = False
        elif pertama and depan_paksa is not None:
            baru = depan_paksa
        else:
            baru = rng.choice(calon_depan if pertama else belakang)
        pertama = False
        keluar.append(_ikuti_huruf(baru, inti) + kata[len(inti):])
    return " ".join(keluar)
