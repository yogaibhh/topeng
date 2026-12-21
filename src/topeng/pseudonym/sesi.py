"""Peta sesi: nilai asli <-> samaran, hanya di memori (v0.1).

Nilai yang sama mendapat samaran yang sama selama satu sesi, supaya agen tetap
bisa menghitung "berapa laporan dari orang yang sama". Nomor dibandingkan
setelah pemisahnya dibuang, jadi "3201 0405 ..." dan "32010405..." satu orang.
"""

from __future__ import annotations

import re
from collections.abc import Callable

from topeng.types import EntityType

_JENIS_ANGKA = {EntityType.NIK, EntityType.NPWP, EntityType.JKN, EntityType.HP, EntityType.NIP}
_BUKAN_ANGKA = re.compile(r"[^0-9]")


def kunci(nilai: str, jenis: EntityType) -> str:
    if jenis in _JENIS_ANGKA:
        k = _BUKAN_ANGKA.sub("", nilai)
        if jenis is EntityType.HP and k.startswith("62"):
            k = "0" + k[2:]
        return k
    return " ".join(nilai.split()).casefold()


# buat(jenis, nilai_asli) -> samaran; boleh mengembalikan None kalau tidak bisa (pemanggil pakai cadangan)
Pembuat = Callable[[EntityType, str], str]


_KATA = re.compile(r"\w+")


def kata_dari(teks: str) -> set[str]:
    return {k.casefold() for k in _KATA.findall(teks)}


def _kata_nama(nama: str) -> set[str]:
    """Kata inti nama: tanpa gelar (berakhir titik) dan bin/binti, yang memang dipertahankan samaran."""
    inti = [k.rstrip(",") for k in nama.split() if not k.rstrip(",").endswith(".")]
    return {k.casefold() for k in inti if k.casefold() not in {"bin", "binti"}}


class PetaSesi:
    def __init__(self) -> None:
        self._ke_samaran: dict[tuple[EntityType, str], str] = {}
        self._ke_asli: dict[str, str] = {}
        self._jenis: dict[str, EntityType] = {}
        self._asli_dilihat: set[str] = set()
        # kata di luar entitas yang pernah lewat gerbang; samaran baru tidak boleh memakai kata ini semua,
        # supaya kembalikan() tidak mengubah teks biasa ("Jl. Ahmad Dahlan" kalau samarannya "Ahmad")
        self.kata_dilihat: set[str] = set()
        # samaran yang belakangan muncul di teks biasa: kembalikan() untuk samaran ini bisa ambigu
        self.bentrok: set[str] = set()

    def lihat_teks_biasa(self, teks: str) -> None:
        """Catat teks di luar entitas; tandai samaran lama yang ternyata muncul di sana."""
        baru = kata_dari(teks)
        self.kata_dilihat |= baru
        for s in self._ke_asli:
            if kata_dari(s) <= baru and re.search(r"(?<!\w)" + re.escape(s) + r"(?!\w)", teks, re.IGNORECASE):
                self.bentrok.add(s)

    def _boleh(self, s: str, jenis: EntityType, nilai: str) -> bool:
        if s in self._ke_asli or kunci(s, jenis) in self._asli_dilihat:
            return False
        kata = kata_dari(s)
        if kata and kata <= self.kata_dilihat:
            return False
        if jenis is EntityType.NAMA and _kata_nama(s) & _kata_nama(nilai):
            return False  # "Hana Yulia" untuk "Yulia Safitri" masih membuka sebagian nama asli
        return True

    def samaran_untuk(self, nilai: str, jenis: EntityType, buat: Pembuat, *, percobaan: int = 50) -> str:
        """Samaran yang sudah ada, atau buat baru yang tidak bentrok dengan samaran, nilai asli, atau teks biasa."""
        k = (jenis, kunci(nilai, jenis))
        s = self._ke_samaran.get(k)
        if s is not None:
            return s
        self._asli_dilihat.add(kunci(nilai, jenis))
        for _ in range(percobaan):
            s = buat(jenis, nilai)
            if self._boleh(s, jenis, nilai):
                break
        else:
            raise ValueError(f"tidak bisa membuat samaran unik untuk {jenis.value}")
        self._ke_samaran[k] = s
        self._ke_asli[s] = nilai
        self._jenis[s] = jenis
        return s

    def alias(self, samaran: str, asli: str, jenis: EntityType) -> None:
        """Catat bentuk lain dari samaran yang sama (NIK berpemisah, nama huruf kecil) untuk kemunculan ini."""
        lama = self._ke_asli.get(samaran)
        if lama is not None and kunci(lama, jenis) != kunci(asli, jenis):
            raise ValueError("alias bentrok dengan samaran orang lain")
        self._ke_asli[samaran] = asli
        self._jenis[samaran] = jenis

    def asli(self, samaran: str) -> str | None:
        return self._ke_asli.get(samaran)

    def jenis(self, samaran: str) -> EntityType:
        return self._jenis[samaran]

    def semua_samaran(self) -> list[str]:
        return list(self._ke_asli)

    def pasangan_nama(self) -> list[tuple[str, str]]:
        """Daftar (kunci_asli, samaran) untuk semua entitas NAMA yang sudah dipetakan di sesi ini."""
        return [(k, s) for (j, k), s in self._ke_samaran.items() if j is EntityType.NAMA]

    def __len__(self) -> int:
        return len(self._ke_asli)
