"""Generator entitas sintetis Indonesia (deterministik per random.Random)."""

from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
import random
import string

from topeng.formats.nik import buat_nik
from topeng.formats.wilayah import _muat_wilayah, _set_kecamatan, nama_wilayah

__all__ = [
    "buat_npwp",
    "buat_jkn",
    "buat_plat",
    "buat_hp",
    "buat_nama",
    "buat_alamat",
    "buat_nip",
    "buat_tgl_lahir",
    "buat_tempat_lahir",
]

_DATA_DIR = Path(__file__).resolve().parent / "data"

# Kode jenis wajib pajak 2 digit pada NPWP format lama (15 digit).
_PREFIX_NPWP_15 = ("01", "02", "03", "04", "05", "06", "07", "08", "09")

# Kode wilayah huruf TNKB / NRKB di Indonesia.
_KODE_PLAT = (
    "A", "B", "D", "E", "F", "G", "H", "K", "L", "M", "N", "P", "R", "S", "T", "W", "Z",
    "AA", "AB", "AD", "AE", "AG",
    "BA", "BB", "BD", "BE", "BG", "BH", "BK", "BL", "BM", "BN", "BP",
    "DA", "DB", "DC", "DD", "DE", "DG", "DH", "DK", "DL", "DM", "DN", "DP", "DR", "DS", "DT", "DW",
    "EA", "EB", "ED",
    "KB", "KH", "KT", "KU",
    "PA", "PB",
)

# Awalan 4 digit (format nasional 08xx) operator seluler Indonesia.
_PREFIX_HP = (
    "0811", "0812", "0813", "0814", "0815", "0816", "0817", "0818", "0819",
    "0821", "0822", "0823",
    "0831", "0838",
    "0851", "0852", "0853", "0856", "0857", "0858", "0859",
    "0877", "0878",
    "0881", "0882",
    "0895", "0896", "0897", "0898", "0899",
)

# Kode area PSTN (telepon rumah/kantor) Indonesia beserta rentang panjang nomor lokal.
_KODE_AREA_TELEPON = (
    ("021", 7, 8),
    ("022", 7, 7),
    ("024", 7, 7),
    ("031", 7, 7),
    ("061", 7, 7),
    ("0274", 6, 7),
    ("0341", 6, 7),
    ("0361", 6, 7),
    ("0411", 6, 7),
    ("0541", 6, 7),
    ("0711", 6, 7),
    ("0751", 6, 7),
)

_NAMA_GANG = (
    "Mawar",
    "Melati",
    "Kenanga",
    "Flamboyan",
    "Teratai",
    "Kamboja",
    "Dahlia",
    "Anggrek",
    "Seruni",
    "Kemuning",
    "Cemara",
    "Beringin",
    "Palem",
    "Damar",
    "Pandan",
    "Delima",
    "Rambutan",
    "Nangka",
)

_NAMA_BULAN = (
    "Januari",
    "Februari",
    "Maret",
    "April",
    "Mei",
    "Juni",
    "Juli",
    "Agustus",
    "September",
    "Oktober",
    "November",
    "Desember",
)

_GELAR_DEPAN_LAKI = ("H.", "Dr.", "Ir.", "Drs.", "Prof. Dr.")
_GELAR_DEPAN_PEREMPUAN = ("Hj.", "Dr.", "Ir.", "Dra.", "Prof. Dr.")
_GELAR_BELAKANG = (
    "S.H.",
    "S.E.",
    "S.T.",
    "S.Kom.",
    "S.Sos.",
    "S.Pd.",
    "S.KM.",
    "S.Psi.",
    "S.IP.",
    "M.Si.",
    "M.M.",
    "M.H.",
    "M.Pd.",
    "A.Md.",
    "S.E., M.M.",
    "S.Sos., M.Si.",
    "S.T., M.T.",
)

# Kombinasi nama penuh tokoh publik nyata yang dihindari agar tidak muncul utuh.
_NAMA_TERLARANG = frozenset(
    {
        "bunga citra lestari",
        "dewi lestari",
        "hendra setiawan",
        "surya saputra",
        "taufik hidayat",
        "budi gunawan",
        "budi hartono",
        "slamet raharjo",
    }
)


@lru_cache(maxsize=None)
def _muat_daftar(nama_berkas: str) -> tuple[str, ...]:
    jalur = _DATA_DIR / nama_berkas
    baris = [
        line.strip()
        for line in jalur.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    return tuple(baris)


def _luhn_check_digit(delapan_digit: str) -> str:
    """Hitung digit cek ke-9 dengan algoritma Luhn mod-10 untuk 8 digit awal NPWP."""
    total = 0
    for idx, ch in enumerate(reversed(delapan_digit)):
        val = int(ch)
        if idx % 2 == 0:
            val *= 2
            if val > 9:
                val -= 9
        total += val
    return str((10 - (total % 10)) % 10)


def _buat_npwp_15_digits(rng: random.Random) -> str:
    prefix = rng.choice(_PREFIX_NPWP_15)
    pokok = f"{rng.randint(0, 999_999):06d}"
    cek = _luhn_check_digit(prefix + pokok)
    kpp = f"{rng.randint(1, 999):03d}"
    cabang = "000" if rng.random() < 0.85 else f"{rng.randint(1, 9):03d}"
    return f"{prefix}{pokok}{cek}{kpp}{cabang}"


def buat_npwp(rng: random.Random, digit: int = 16) -> str:
    """Buat NPWP sintetis format 16 digit (PMK 112/2022) atau 15 digit lama."""
    if digit == 15:
        d = _buat_npwp_15_digits(rng)
        return f"{d[:2]}.{d[2:5]}.{d[5:8]}.{d[8]}-{d[9:12]}.{d[12:15]}"
    if digit == 16:
        # 50% WP Orang Pribadi Penduduk (memakai NIK), 50% WP Badan/Instansi ("0" + 15 digit lama)
        if rng.choice((True, False)):
            return buat_nik(rng)
        return "0" + _buat_npwp_15_digits(rng)
    raise ValueError(f"digit NPWP harus 15 atau 16, diterima: {digit!r}")


def buat_jkn(rng: random.Random) -> str:
    """Buat nomor kartu JKN (BPJS Kesehatan) sintetis 13 digit."""
    ekor = rng.randint(1, 9_999_999_999)
    return f"000{ekor:010d}"


def buat_plat(rng: random.Random, *, gaya: str = "standar") -> str:
    """Buat plat nomor kendaraan sintetis (gaya 'standar' atau 'rapat_kecil')."""
    if gaya not in ("standar", "rapat_kecil"):
        raise ValueError(f"gaya plat tidak dikenal: {gaya!r}")
    wilayah = rng.choice(_KODE_PLAT)
    nomor = rng.randint(1, 9999)
    panjang_seri = rng.choice((1, 2, 2, 3, 3, 3))
    seri = "".join(rng.choice(string.ascii_uppercase) for _ in range(panjang_seri))
    if gaya == "rapat_kecil":
        return f"{wilayah}{nomor}{seri}".lower()
    return f"{wilayah} {nomor} {seri}"


def buat_hp(rng: random.Random, gaya: str = "rapat") -> str:
    """Buat nomor HP/telepon Indonesia sintetis (rapat/spasi/hubung/+62/telepon_rumah)."""
    if gaya not in ("rapat", "spasi", "hubung", "+62", "telepon_rumah"):
        raise ValueError(f"gaya nomor HP tidak dikenal: {gaya!r}")

    if gaya == "telepon_rumah":
        kode_area, min_len, max_len = rng.choice(_KODE_AREA_TELEPON)
        panjang_lokal = rng.randint(min_len, max_len)
        digit_pertama = str(rng.randint(2, 9))
        sisa = "".join(str(rng.randint(0, 9)) for _ in range(panjang_lokal - 1))
        lokal = digit_pertama + sisa
        if rng.choice((True, False)):
            return f"{kode_area}-{lokal}"
        return f"({kode_area}) {lokal}"

    prefix = rng.choice(_PREFIX_HP)
    total_digit = rng.choice((10, 11, 12, 12, 13))
    ekor_len = total_digit - len(prefix)
    ekor = "".join(str(rng.randint(0, 9)) for _ in range(ekor_len))
    nasional = prefix + ekor

    if gaya == "rapat":
        return nasional
    if gaya == "spasi":
        return f"{nasional[:4]} {nasional[4:8]} {nasional[8:]}"
    if gaya == "hubung":
        return f"{nasional[:4]}-{nasional[4:8]}-{nasional[8:]}"
    return f"+62{nasional[1:]}"


def buat_nama(
    rng: random.Random,
    perempuan: bool | None = None,
    gelar: bool = False,
    *,
    bin_binti: bool = False,
) -> tuple[str, bool]:
    """Buat nama orang Indonesia sintetis beserta penanda jenis kelamin (nama, perempuan)."""
    is_perempuan = rng.choice((False, True)) if perempuan is None else perempuan

    if is_perempuan:
        depan_pool = _muat_daftar("nama_depan_perempuan.txt")
        belakang_pool = _muat_daftar("nama_belakang_perempuan.txt") + _muat_daftar("nama_belakang_umum.txt")
        gelar_depan_pool = _GELAR_DEPAN_PEREMPUAN
    else:
        depan_pool = _muat_daftar("nama_depan_laki.txt")
        belakang_pool = _muat_daftar("nama_belakang_laki.txt") + _muat_daftar("nama_belakang_umum.txt")
        gelar_depan_pool = _GELAR_DEPAN_LAKI

    while True:
        if bin_binti:
            depan = rng.choice(depan_pool)
            if rng.random() < 0.45:
                belakang = rng.choice(belakang_pool)
                while belakang == depan:
                    belakang = rng.choice(belakang_pool)
                diri = f"{depan} {belakang}"
            else:
                diri = depan
            ayah_depan = rng.choice(_muat_daftar("nama_depan_laki.txt"))
            while ayah_depan == depan:
                ayah_depan = rng.choice(_muat_daftar("nama_depan_laki.txt"))
            if rng.random() < 0.4:
                ayah_belakang = rng.choice(_muat_daftar("nama_belakang_laki.txt"))
                while ayah_belakang in (depan, ayah_depan):
                    ayah_belakang = rng.choice(_muat_daftar("nama_belakang_laki.txt"))
                ayah = f"{ayah_depan} {ayah_belakang}"
            else:
                ayah = ayah_depan
            penghubung = "binti" if is_perempuan else "bin"
            nama_dasar = f"{diri} {penghubung} {ayah}"
        else:
            jumlah_kata = rng.choices((1, 2, 3), weights=(5, 75, 20), k=1)[0]
            depan = rng.choice(depan_pool)
            if jumlah_kata == 1:
                bagian = [depan]
            elif jumlah_kata == 2:
                belakang = rng.choice(belakang_pool)
                while belakang == depan:
                    belakang = rng.choice(belakang_pool)
                bagian = [depan, belakang]
            else:
                tengah = rng.choice(depan_pool)
                while tengah == depan:
                    tengah = rng.choice(depan_pool)
                belakang = rng.choice(belakang_pool)
                while belakang in (depan, tengah):
                    belakang = rng.choice(belakang_pool)
                bagian = [depan, tengah, belakang]

            nama_dasar = " ".join(bagian)

        if nama_dasar.lower() not in _NAMA_TERLARANG:
            break

    if not gelar:
        return nama_dasar, is_perempuan

    mode_gelar = rng.choice(("depan", "belakang", "keduanya"))
    hasil = nama_dasar
    if mode_gelar in ("depan", "keduanya"):
        hasil = f"{rng.choice(gelar_depan_pool)} {hasil}"
    if mode_gelar in ("belakang", "keduanya"):
        hasil = f"{hasil}, {rng.choice(_GELAR_BELAKANG)}"
    return hasil, is_perempuan


def buat_alamat(
    rng: random.Random,
    kode_kecamatan: str | None = None,
    *,
    parsial: bool = False,
    huruf_kecil: bool = False,
) -> str:
    """Buat alamat sintetis dengan jalan karangan dan wilayah resmi dari wilayah.csv."""
    if kode_kecamatan is None:
        _, _, daftar_kec = _muat_wilayah()
        kec = rng.choice(daftar_kec)
    else:
        if kode_kecamatan not in _set_kecamatan():
            raise ValueError(f"kode kecamatan tidak dikenal: {kode_kecamatan!r}")
        kec = kode_kecamatan

    kelurahan = rng.choice(_muat_daftar("nama_kelurahan.txt"))
    nomor = rng.randint(1, 240)
    akhiran_no = rng.choice(("", "", "", "A", "B", "C"))
    rt = rng.randint(1, 18)
    rw = rng.randint(1, 12)
    label_kel = rng.choice(("Kel.", "Desa"))

    if parsial:
        if rng.random() < 0.65:
            awalan_gang = rng.choice(("Gang", "Gg."))
            jalan_pendek = f"{awalan_gang} {rng.choice(_NAMA_GANG)}"
        else:
            jalan_pendek = rng.choice(_muat_daftar("nama_jalan.txt"))

        gaya_rt = rng.choice(
            (
                f"RT {rt:02d}/{rw:02d}",
                f"RT {rt:02d} RW {rw:02d}",
                f"RT {rt:03d}/RW {rw:03d}",
            )
        )
        no_str = f"No. {nomor}{akhiran_no}" if rng.choice((True, False)) else f"no {nomor}{akhiran_no}"
        if rng.random() < 0.35:
            nama_kec = nama_wilayah(kec)
            hasil = f"{jalan_pendek} {no_str} {gaya_rt} {label_kel} {kelurahan}, Kec. {nama_kec}"
        else:
            hasil = f"{jalan_pendek} {no_str} {gaya_rt} {label_kel} {kelurahan}"
    else:
        jalan = rng.choice(_muat_daftar("nama_jalan.txt"))
        nama_kec = nama_wilayah(kec)
        nama_kab = nama_wilayah(kec[:4])
        nama_prov = nama_wilayah(kec[:2])
        hasil = (
            f"{jalan} No. {nomor}{akhiran_no}, "
            f"RT {rt:03d}/RW {rw:03d}, {label_kel} {kelurahan}, "
            f"Kec. {nama_kec}, {nama_kab}, {nama_prov}"
        )

    return hasil.lower() if huruf_kecil else hasil


_NIP_LAHIR_MIN = date(1966, 1, 1)
_NIP_LAHIR_MAX = date(1998, 12, 31)
_NIP_RENTANG_HARI = (_NIP_LAHIR_MAX - _NIP_LAHIR_MIN).days


def buat_nip(
    rng: random.Random,
    *,
    perempuan: bool | None = None,
    gaya: str = "spasi",
) -> str:
    """Buat NIP PNS sintetis 18 digit (YYYYMMDD YYYYMM G NNN)."""
    if gaya not in ("spasi", "rapat"):
        raise ValueError(f"gaya NIP harus 'spasi' atau 'rapat', diterima: {gaya!r}")

    tgl_lahir = _NIP_LAHIR_MIN + timedelta(days=rng.randint(0, _NIP_RENTANG_HARI))
    tahun_angkat = min(tgl_lahir.year + rng.randint(21, 32), 2025)
    bulan_angkat = rng.choice((1, 2, 3, 4, 5, 6, 9, 10, 11, 12))
    is_perempuan = rng.choice((False, True)) if perempuan is None else perempuan
    kode_jk = "2" if is_perempuan else "1"
    urut = rng.randint(1, 99)

    bagian_lahir = f"{tgl_lahir.year:04d}{tgl_lahir.month:02d}{tgl_lahir.day:02d}"
    bagian_angkat = f"{tahun_angkat:04d}{bulan_angkat:02d}"
    bagian_urut = f"{urut:03d}"

    if gaya == "spasi":
        return f"{bagian_lahir} {bagian_angkat} {kode_jk} {bagian_urut}"
    return f"{bagian_lahir}{bagian_angkat}{kode_jk}{bagian_urut}"


_TGL_MIN = date(1950, 1, 1)
_TGL_MAX = date(2006, 12, 31)
_TGL_RENTANG = (_TGL_MAX - _TGL_MIN).days


def buat_tgl_lahir(rng: random.Random, tanggal_lahir: date | None = None) -> str:
    """Format tanggal lahir sintetis Indonesia (DD-MM-YYYY, DD/MM/YYYY, atau DD Bulan YYYY)."""
    tgl = tanggal_lahir if tanggal_lahir is not None else _TGL_MIN + timedelta(days=rng.randint(0, _TGL_RENTANG))
    gaya = rng.choice(("hubung", "garis_miring", "bulan_penuh"))
    if gaya == "hubung":
        return f"{tgl.day:02d}-{tgl.month:02d}-{tgl.year:04d}"
    if gaya == "garis_miring":
        return f"{tgl.day:02d}/{tgl.month:02d}/{tgl.year:04d}"
    return f"{tgl.day} {_NAMA_BULAN[tgl.month - 1]} {tgl.year:04d}"


def buat_tempat_lahir(rng: random.Random, kode_kecamatan: str | None = None) -> str:
    """Hasilkan nama kota/kabupaten tempat lahir berdasarkan wilayah.csv."""
    if kode_kecamatan is None:
        _, _, daftar_kec = _muat_wilayah()
        kec = rng.choice(daftar_kec)
    else:
        if kode_kecamatan not in _set_kecamatan():
            raise ValueError(f"kode kecamatan tidak dikenal: {kode_kecamatan!r}")
        kec = kode_kecamatan

    kab = nama_wilayah(kec[:4]) or "Bandung"
    for awalan in ("Kota Administrasi ", "Kabupaten Administrasi ", "Kota ", "Kabupaten "):
        if kab.startswith(awalan):
            return kab[len(awalan) :]
    return kab
