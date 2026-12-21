"""Samaran kotak (NIK_1, WARGA_2), penerapan per mode, dan pengembalian ke nilai asli."""

from __future__ import annotations

import random
import re
from collections import Counter
from datetime import date

from topeng.policy import Kebijakan, Mode
from topeng.pseudonym import berguna
from topeng.pseudonym.sesi import PetaSesi
from topeng.types import EntityType, Span

LABEL: dict[EntityType, str] = {
    EntityType.NIK: "NIK",
    EntityType.NPWP: "NPWP",
    EntityType.JKN: "JKN",
    EntityType.PLAT: "PLAT",
    EntityType.HP: "HP",
    EntityType.NAMA: "WARGA",
    EntityType.ALAMAT: "ALAMAT",
    EntityType.NIP: "NIP",
}

_SEMUA_KOTAK = Kebijakan(mode={j: Mode.KOTAK for j in EntityType})


class _Penomor:
    def __init__(self, sesi: PetaSesi) -> None:
        # lanjutkan nomor yang sudah dipakai di sesi ini
        self.hitung: Counter[str] = Counter()
        for s in sesi.semua_samaran():
            label, _, n = s.rpartition("_")
            if label in LABEL.values() and n.isdigit():
                self.hitung[label] = max(self.hitung[label], int(n))

    def __call__(self, jenis: EntityType, _nilai: str = "") -> str:
        label = LABEL[jenis]
        self.hitung[label] += 1
        return f"{label}_{self.hitung[label]}"


def _bukan_kotak(samaran: str) -> bool:
    label, _, n = samaran.rpartition("_")
    return not (label in LABEL.values() and n.isdigit())


class _PembuatBerguna:
    def __init__(
        self,
        kebijakan: Kebijakan,
        rng: random.Random,
        hari_ini: date,
        cadangan: _Penomor,
        sesi: PetaSesi,
    ) -> None:
        self.k, self.rng, self.hari_ini, self.cadangan, self.sesi = kebijakan, rng, hari_ini, cadangan, sesi
        self._sudah_coba_taut: set[str] = set()

    def _depan_terpakai(self) -> set[str]:
        hasil: set[str] = set()
        for _, s in self.sesi.pasangan_nama():
            if not _bukan_kotak(s):
                continue
            sd, _ = berguna.kata_depan_nama(s)
            if sd:
                hasil.add(sd.casefold())
        return hasil

    def _depan_tautan(self, nilai: str) -> str | None:
        """Tautkan nama panggilan 1 kata <-> nama lengkap bila rujukannya tunggal dan tidak ambigu."""
        depan_asli, tunggal = berguna.kata_depan_nama(nilai)
        if not depan_asli:
            return None
        pasangan = [(k, s) for k, s in self.sesi.pasangan_nama() if _bukan_kotak(s)]
        if tunggal:
            cocok: dict[str, str] = {}
            lain_depan: set[str] = set()
            for k, s in pasangan:
                kd, kt = berguna.kata_depan_nama(k)
                sd, _ = berguna.kata_depan_nama(s)
                if not kd or not sd:
                    continue
                if not kt and kd.casefold() == depan_asli.casefold():
                    cocok.setdefault(sd.casefold(), sd)
                else:
                    lain_depan.add(sd.casefold())
            if len(cocok) == 1:
                kandidat = next(iter(cocok.values()))
                if kandidat.casefold() not in lain_depan:
                    return kandidat
            return None

        cocok_tunggal: list[str] = []
        dipakai_panjang: set[str] = set()
        for k, s in pasangan:
            kd, kt = berguna.kata_depan_nama(k)
            sd, _ = berguna.kata_depan_nama(s)
            if not kd or not sd:
                continue
            if kt and kd.casefold() == depan_asli.casefold():
                cocok_tunggal.append(sd)
            elif not kt:
                dipakai_panjang.add(sd.casefold())
        if len(cocok_tunggal) == 1 and cocok_tunggal[0].casefold() not in dipakai_panjang:
            return cocok_tunggal[0]
        return None

    def __call__(self, jenis: EntityType, nilai: str) -> str:
        if jenis is EntityType.NIK:
            digit = "".join(c for c in nilai if c.isdigit())
            baru = berguna.samaran_nik(digit, self.rng, self.k.atribut_nik, self.hari_ini) if len(digit) == 16 else None
            if baru is not None:
                return baru  # 16 digit; pemisah kemunculan ditambahkan di terapkan()
        elif jenis is EntityType.NAMA:
            kunci_coba = " ".join(nilai.split()).casefold()
            depan_taut = None
            if kunci_coba not in self._sudah_coba_taut:
                self._sudah_coba_taut.add(kunci_coba)
                depan_taut = self._depan_tautan(nilai)
            return berguna.samaran_nama(
                nilai,
                self.rng,
                depan_paksa=depan_taut,
                hindari_depan=None if depan_taut else self._depan_terpakai(),
            )
        # jenis lain, atau NIK yang tidak bisa diurai: samaran kotak
        return self.cadangan(jenis, nilai)


def terapkan(
    text: str,
    spans: list[Span],
    sesi: PetaSesi,
    kebijakan: Kebijakan = _SEMUA_KOTAK,
    *,
    rng: random.Random | None = None,
    hari_ini: date | None = None,
) -> str:
    """Samarkan setiap span sesuai mode kebijakannya. `spans` harus tanpa tumpang-tindih (merge.gabung)."""
    penomor = _Penomor(sesi)
    pembuat_berguna = _PembuatBerguna(kebijakan, rng or random.SystemRandom(), hari_ini or date.today(), penomor, sesi)
    urut = sorted(spans, key=lambda s: s.start)
    pos = 0
    for s in urut:
        if s.start < pos:
            raise ValueError("span tumpang-tindih; jalankan merge.gabung dulu")
        pos = s.end
    # teks biasa dicatat dulu, supaya samaran baru di dokumen ini pun tidak memakai katanya
    batas = [0, *[x for s in urut for x in (s.start, s.end)], len(text)]
    sesi.lihat_teks_biasa(" ".join(text[batas[i] : batas[i + 1]] for i in range(0, len(batas), 2)))

    keluaran: list[str] = []
    pos = 0
    for s in urut:
        keluaran.append(text[pos : s.start])
        nilai = text[s.start : s.end]
        mode = kebijakan.mode_untuk(s.type)
        if mode is Mode.BIARKAN:
            keluaran.append(nilai)
        else:
            pembuat = pembuat_berguna if mode is Mode.BERGUNA else penomor
            samaran = sesi.samaran_untuk(nilai, s.type, pembuat)
            if samaran.isdigit() and len(samaran) == sum(c.isdigit() for c in nilai):
                # NIK berguna: ikuti pemisah kemunculan ini, catat supaya bisa dikembalikan persis
                samaran = berguna.format_seperti(samaran, nilai)
                sesi.alias(samaran, nilai, s.type)
            elif mode is Mode.BERGUNA and s.type is EntityType.NAMA:
                # nama yang sama dengan kapitalisasi lain: ikuti kemunculan ini, kembalikan persis
                samaran = berguna.ikuti_huruf_kemunculan(samaran, nilai)
                sesi.alias(samaran, nilai, s.type)
            keluaran.append(samaran)
        pos = s.end
    keluaran.append(text[pos:])
    return "".join(keluaran)


def samarkan_kotak(text: str, spans: list[Span], sesi: PetaSesi) -> str:
    return terapkan(text, spans, sesi)


def _pola_samaran(sesi: PetaSesi) -> re.Pattern[str] | None:
    samaran = sorted(sesi.semua_samaran(), key=len, reverse=True)
    if not samaran:
        return None
    return re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, samaran)) + r")(?!\w)")


def cari_samaran(text: str, sesi: PetaSesi) -> list[Span]:
    """Posisi dan jenis setiap samaran yang dikenal sesi di `text` (untuk log audit arah argumen)."""
    pola = _pola_samaran(sesi)
    if pola is None:
        return []
    return [Span(m.start(), m.end(), sesi.jenis(m.group(0)), source="sesi") for m in pola.finditer(text)]


def kembalikan(text: str, sesi: PetaSesi) -> str:
    """Ganti setiap samaran yang dikenal sesi dengan nilai aslinya. Teks lain, termasuk label asing, dibiarkan.

    Samaran di `sesi.bentrok` juga muncul sebagai teks biasa di dokumen lain sesi ini, jadi
    pengembaliannya bisa salah tempat; gerbang memberi peringatan untuk kasus itu.
    """
    pola = _pola_samaran(sesi)
    if pola is None:
        return text
    if sesi.bentrok:
        import warnings

        warnings.warn(f"{len(sesi.bentrok)} samaran juga muncul sebagai teks biasa; pengembalian bisa ambigu",
                      stacklevel=2)
    return pola.sub(lambda m: sesi.asli(m.group(0)) or m.group(0), text)
