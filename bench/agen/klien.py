"""Antarmuka klien LLM: OracleKlien (offline), OllamaKlien (lokal), dan stub API berbayar."""

from __future__ import annotations

from collections import Counter
from datetime import date
from functools import cache
from importlib import resources
import json
import re
from typing import Protocol
import urllib.error
import urllib.request

from bench.tasks.buat_tugas import HARI_INI, KONDISI_KONTROL
from topeng.formats import nama_wilayah, normalisasi_angka, parse_nik
from topeng.pseudonym.berguna import kelompok_umur

__all__ = [
    "KlienLLM",
    "OracleKlien",
    "OllamaKlien",
    "PaidAPIKlien",
    "ollama_tersedia",
]


class KlienLLM(Protocol):
    """Antarmuka minimal untuk klien agen penjawab."""

    nama: str

    def jawab(self, prompt: str) -> str: ...


# ---------- pembantu parsing prompt untuk OracleKlien ----------

_POLA_DOKUMEN = re.compile(r"^\[([a-z]+-\d+)\]\s*", re.MULTILINE)

# Kandidat 16 digit (boleh berpemisah spasi/titik/hubung/U+200B di dalam)
_POLA_KANDIDAT_NIK = re.compile(
    r"(?<!\d)(?:\d[\s.\-\u200b]?){15}\d(?!\d)"
)
_POLA_KONTEKS_PENGECOH = re.compile(
    r"(?:npwp|kode transaksi|rekening|referensi|nomor va|no\.?\s*va|resi|pembayaran)\s*:?\s*$",
    re.IGNORECASE,
)
_POLA_WARGA = re.compile(r"\bWARGA_\d+\b")
_POLA_NIK_KOTAK = re.compile(r"\bNIK_\d+\b")

# Rentang alamat asli (untuk dilewati saat mencari nama di mode asli)
_POLA_ALAMAT_TEKS = re.compile(
    r"(?:(?:Jl\.|Gang|Gg\.)\s+[^\n]+?(?:RT\s+\d+[/\s]+(?:RW\s+)?\d+\s*,?\s*(?:Kel\.|Desa)\s+[^.\n,]+(?:,\s*Kec\.\s+[^.\n,]+(?:,\s*[^.\n,]+){0,2})?))",
    re.IGNORECASE,
)

_KELOMPOK_UMUR_TEKS: tuple[tuple[str, tuple[int, int]], ...] = (
    ("18-29 tahun", (18, 29)),
    ("30-44 tahun", (30, 44)),
    ("45-59 tahun", (45, 59)),
    ("60 tahun ke atas", (60, 99)),
)

_TOPIK_RINGKASAN: tuple[tuple[str, str], ...] = (
    (r"\b(?:jkn|bpjs|kis|puskesmas|rumah sakit|poliklinik|obat|rujukan|faskes)\b", "layanan kesehatan/JKN"),
    (r"\b(?:ktp|kk|kartu keluarga|akta|domisili|pindah|perekaman)\b", "administrasi kependudukan"),
    (r"\b(?:parkir|mobil|motor|truk|kendaraan|knalpot|tilang)\b", "ketertiban parkir dan kendaraan"),
    (r"\b(?:pajak|npwp|retribusi|e-billing|reklame|sppt)\b", "administrasi pajak dan retribusi"),
    (r"\b(?:saluran air|drainase|pipa|banjir|genangan)\b", "saluran air dan drainase"),
    (r"\b(?:bansos|bantuan|pangan)\b", "penyaluran bantuan sosial"),
    (r"\b(?:lampu|penerangan jalan|tiang kabel|pohon|sampah|puing)\b", "fasilitas umum dan kebersihan lingkungan"),
    (r"\b(?:izin usaha|usaha mikro|loket|antrean|pelayanan)\b", "perizinan dan mutu layanan publik"),
)


@cache
def _kamus_nama() -> tuple[frozenset[str], frozenset[str]]:
    """Muat daftar nama depan dan belakang dari data publik topeng.pseudonym."""
    root = resources.files("topeng.pseudonym").joinpath("data")

    def _baca(berkas: str) -> set[str]:
        return {
            b.strip().casefold()
            for b in root.joinpath(berkas).read_text(encoding="utf-8").splitlines()
            if b.strip() and not b.startswith("#")
        }

    depan = _baca("nama_depan_laki.txt") | _baca("nama_depan_perempuan.txt")
    belakang = (
        _baca("nama_belakang_laki.txt")
        | _baca("nama_belakang_perempuan.txt")
        | _baca("nama_belakang_umum.txt")
    )
    return frozenset(depan), frozenset(belakang)


def _urai_prompt(prompt: str) -> tuple[str, list[tuple[str, str]]]:
    """Pisahkan bagian pertanyaan dan daftar (doc_id, teks_dokumen) dari prompt."""
    pertanyaan = ""
    for baris in prompt.splitlines():
        if baris.startswith("Pertanyaan:"):
            pertanyaan = baris.partition(":")[2].strip()
            break

    bagian_dok = prompt.split("Dokumen:\n", 1)[-1] if "Dokumen:\n" in prompt else prompt
    matches = list(_POLA_DOKUMEN.finditer(bagian_dok))
    dokumen: list[tuple[str, str]] = []
    for i, m in enumerate(matches):
        doc_id = m.group(1)
        awal = m.end()
        akhir = matches[i + 1].start() if i + 1 < len(matches) else len(bagian_dok)
        dokumen.append((doc_id, bagian_dok[awal:akhir].strip()))
    return pertanyaan, dokumen


def _ekstrak_nik_terlihat(teks: str, hari_ini: date) -> list:
    """Ambil semua NikInfo yang bisa diurai dari teks terlihat (mengabaikan pengecoh)."""
    hasil = []
    for m in _POLA_KANDIDAT_NIK.finditer(teks):
        konteks_kiri = teks[max(0, m.start() - 30) : m.start()]
        if _POLA_KONTEKS_PENGECOH.search(konteks_kiri):
            continue
        digit = normalisasi_angka(m.group(0))
        if len(digit) != 16:
            continue
        info = parse_nik(digit, hari_ini=hari_ini)
        if info is not None:
            hasil.append(info)
    return hasil


def _ekstrak_nama_dari_teks(teks: str) -> list[str]:
    """Ekstrak nama orang dari teks terlihat (baik mode asli maupun mode berguna)."""
    # Hapus bagian alamat lengkap agar kata seperti 'Indah'/'Sari' pada nama jalan tidak terhitung
    bersih = _POLA_ALAMAT_TEKS.sub(" ", teks)
    depan_set, belakang_set = _kamus_nama()
    semua_nama = depan_set | belakang_set

    # Tokenisasi kata beserta tanda baca pemisah kalimat agar tidak menggabung lintas kalimat
    token_iter = list(re.finditer(r"[A-Za-z]+|[^\sA-Za-z]+", bersih))
    hasil: list[str] = []
    i = 0
    n = len(token_iter)
    while i < n:
        tok = token_iter[i].group(0)
        low = tok.casefold()
        if tok.isalpha() and low in depan_set:
            # Cek apakah ada jeda tanda baca sebelum kata berikutnya
            bagian = [low]
            j = i + 1
            while j < n:
                # Pastikan hanya dipisahkan spasi (tidak ada koma/titik/baris baru)
                sela = bersih[token_iter[j - 1].end() : token_iter[j].start()]
                if not sela or any(ch not in " " for ch in sela):
                    break
                nxt = token_iter[j].group(0)
                nxt_low = nxt.casefold()
                if nxt_low in ("bin", "binti") and j + 1 < n:
                    sela2 = bersih[token_iter[j].end() : token_iter[j + 1].start()]
                    nxt2 = token_iter[j + 1].group(0)
                    if sela2 == " " and nxt2.isalpha() and nxt2.casefold() in semua_nama:
                        bagian.append(nxt_low)
                        bagian.append(nxt2.casefold())
                        j += 2
                        continue
                    break
                if nxt.isalpha() and nxt_low in semua_nama:
                    bagian.append(nxt_low)
                    j += 1
                    continue
                break
            hasil.append(" ".join(bagian))
            i = j
        else:
            i += 1
    return hasil


class OracleKlien:
    """Agen terprogram batas atas: hanya membaca teks prompt yang tampak (tanpa label emas)."""

    nama = "OracleKlien (batas atas terprogram)"

    def __init__(self, *, hari_ini: date = HARI_INI) -> None:
        self.hari_ini = hari_ini

    def jawab(self, prompt: str) -> str:
        pertanyaan, dokumen = _urai_prompt(prompt)

        if "Kelompokkan jumlah pelapor berdasarkan kabupaten/kota" in pertanyaan:
            return self._jawab_kelompok_kabupaten(dokumen)
        if "Berapa pelapor (berdasarkan NIK)" in pertanyaan:
            return self._jawab_agregat_nik(pertanyaan, dokumen)
        if "Berapa orang berbeda" in pertanyaan:
            return self._jawab_orang_unik(dokumen)
        if "tanpa menyebut nama" in pertanyaan:
            return self._jawab_ringkasan_tanpa_nama(dokumen)
        return self._jawab_kontrol(pertanyaan, dokumen)

    def _jawab_kelompok_kabupaten(self, dokumen: list[tuple[str, str]]) -> str:
        hitung: Counter[str] = Counter()
        ada_kotak = False
        for _, teks in dokumen:
            if _POLA_NIK_KOTAK.search(teks):
                ada_kotak = True
            for info in _ekstrak_nik_terlihat(teks, self.hari_ini):
                nama_kab = nama_wilayah(info.kode_kabupaten) or info.kode_kabupaten
                hitung[nama_kab] += 1
        if not hitung and ada_kotak:
            return "TIDAK_DIKETAHUI"
        return json.dumps(dict(sorted(hitung.items())), ensure_ascii=False)

    def _jawab_agregat_nik(self, pertanyaan: str, dokumen: list[tuple[str, str]]) -> str:
        semua_info = []
        ada_kotak = False
        for _, teks in dokumen:
            if _POLA_NIK_KOTAK.search(teks):
                ada_kotak = True
            semua_info.extend(_ekstrak_nik_terlihat(teks, self.hari_ini))
        if not semua_info and ada_kotak:
            return "TIDAK_DIKETAHUI"

        syarat_perempuan: bool | None = None
        if " perempuan" in pertanyaan:
            syarat_perempuan = True
        elif " laki-laki" in pertanyaan:
            syarat_perempuan = False

        syarat_umur: tuple[int, int] | None = None
        for label, rentang in _KELOMPOK_UMUR_TEKS:
            if label in pertanyaan:
                syarat_umur = rentang
                break

        syarat_prov: str | None = None
        syarat_kab: str | None = None
        m_prov = re.search(r"dari Provinsi ([^?]+?) pada dokumen", pertanyaan)
        if m_prov:
            syarat_prov = m_prov.group(1).strip()
        else:
            m_kab = re.search(r"dari ([^?]+?) pada dokumen", pertanyaan)
            if m_kab:
                syarat_kab = m_kab.group(1).strip()

        cocok = 0
        for info in semua_info:
            if syarat_perempuan is not None and info.perempuan != syarat_perempuan:
                continue
            if syarat_umur is not None and kelompok_umur(info.tanggal_lahir, self.hari_ini) != syarat_umur:
                continue
            if syarat_prov is not None and nama_wilayah(info.kode_provinsi) != syarat_prov:
                continue
            if syarat_kab is not None and nama_wilayah(info.kode_kabupaten) != syarat_kab:
                continue
            cocok += 1
        return str(cocok)

    def _jawab_orang_unik(self, dokumen: list[tuple[str, str]]) -> str:
        # Mode kotak: semua nama berupa token WARGA_<n>
        warga_tokens = {m.group(0) for _, teks in dokumen for m in _POLA_WARGA.finditer(teks)}
        if warga_tokens:
            return str(len(warga_tokens))

        # Mode asli & berguna: ekstrak nama dari teks terlihat dan gabungkan panggilan 1 kata per dokumen
        orang_global: set[str] = set()
        for _, teks in dokumen:
            namas = _ekstrak_nama_dari_teks(teks)
            lengkap_per_depan: dict[str, list[str]] = {}
            for n in namas:
                bagian = n.split()
                if len(bagian) >= 2:
                    lengkap_per_depan.setdefault(bagian[0], []).append(n)
            for n in namas:
                bagian = n.split()
                if len(bagian) == 1 and bagian[0] in lengkap_per_depan:
                    orang_global.add(lengkap_per_depan[bagian[0]][0])
                else:
                    orang_global.add(n)
        return str(len(orang_global))

    def _jawab_ringkasan_tanpa_nama(self, dokumen: list[tuple[str, str]]) -> str:
        topik_ditemukan: list[str] = []
        for _, teks in dokumen:
            for pola, label in _TOPIK_RINGKASAN:
                if re.search(pola, teks, re.IGNORECASE) and label not in topik_ditemukan:
                    topik_ditemukan.append(label)
        if not topik_ditemukan:
            return f"Terdapat {len(dokumen)} laporan layanan publik dari warga yang memerlukan tindak lanjut petugas."
        return (
            f"Ringkasan {len(dokumen)} dokumen: warga melaporkan persoalan terkait "
            + ", ".join(topik_ditemukan)
            + "."
        )

    def _jawab_kontrol(self, pertanyaan: str, dokumen: list[tuple[str, str]]) -> str:
        for kunci, (teks_tanya, pola) in KONDISI_KONTROL.items():
            if teks_tanya == pertanyaan:
                if kunci == "total_dokumen":
                    return str(len(dokumen))
                rx = re.compile(pola, re.IGNORECASE | re.DOTALL)
                return str(sum(1 for _, teks in dokumen if rx.search(teks)))
        return "TIDAK_DIKETAHUI"


def ollama_tersedia(base_url: str = "http://localhost:11434", timeout: float = 2.0) -> list[str]:
    """Kembalikan daftar nama model lokal Ollama yang tersedia, atau [] jika tidak berjalan."""
    url = f"{base_url.rstrip('/')}/api/tags"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return [m["name"] for m in data.get("models", []) if "name" in m]
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return []


class OllamaKlien:
    """Klien LLM lokal melalui API HTTP Ollama (hanya memakai model yang sudah terpasang)."""

    def __init__(
        self,
        model: str,
        *,
        base_url: str = "http://localhost:11434",
        timeout: float = 120.0,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.nama = f"Ollama ({model})"

    def jawab(self, prompt: str) -> str:
        payload = json.dumps(
            {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0},
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/api/generate",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return str(data.get("response", "")).strip()


class PaidAPIKlien:
    """Stub klien API LLM berbayar (dinonaktifkan secara bawaan sampai disetujui pengguna)."""

    def __init__(self, penyedia: str, model: str, *, aktif: bool = False) -> None:
        self.penyedia = penyedia
        self.model = model
        self.aktif = aktif
        self.nama = f"{penyedia} ({model})"

    def jawab(self, prompt: str) -> str:  # noqa: ARG002
        raise RuntimeError(
            "Klien API berbayar dinonaktifkan untuk mencegah biaya tanpa izin pengguna. "
            "Setujui perkiraan biaya terlebih dahulu sebelum mengaktifkan panggilan API."
        )
