import random
from datetime import date

import pytest

from topeng.formats import buat_nik, parse_nik
from topeng.gerbang import Gerbang
from topeng.policy import Kebijakan, Mode
from topeng.pseudonym import PetaSesi, kembalikan, terapkan
from topeng.pseudonym.berguna import (
    KELOMPOK_UMUR,
    format_seperti,
    kelompok_umur,
    samaran_nama,
    samaran_nik,
    tebak_perempuan,
)
from topeng.types import EntityType as E
from topeng.types import Span

HARI_INI = date(2026, 12, 20)
SEMUA = frozenset({"kabupaten", "kelompok_umur", "jenis_kelamin"})
BERGUNA = Kebijakan(mode={E.NIK: Mode.BERGUNA, E.NAMA: Mode.BERGUNA})


@pytest.mark.parametrize("seed", range(2000))
def test_nik_berguna_valid_dan_mempertahankan_atribut(seed):
    rng = random.Random(seed)
    asli = buat_nik(rng)
    a = parse_nik(asli, hari_ini=HARI_INI)
    baru = samaran_nik(asli, rng, SEMUA, HARI_INI)
    b = parse_nik(baru, hari_ini=HARI_INI)
    assert b is not None, baru
    assert baru != asli
    assert b.kode_kabupaten == a.kode_kabupaten
    assert b.perempuan == a.perempuan
    assert kelompok_umur(b.tanggal_lahir, HARI_INI) == kelompok_umur(a.tanggal_lahir, HARI_INI)
    assert b.tanggal_lahir != a.tanggal_lahir


def test_nik_tanpa_atribut_tidak_mengikat_kabupaten():
    rng = random.Random(1)
    asli = "3201015708850003"
    kab = {parse_nik(samaran_nik(asli, rng, frozenset(), HARI_INI), hari_ini=HARI_INI).kode_kabupaten
           for _ in range(30)}
    assert len(kab) > 1


def test_nik_tidak_valid_kembali_none():
    assert samaran_nik("9999999999999999", random.Random(0), SEMUA, HARI_INI) is None


def test_format_seperti_mempertahankan_pemisah():
    assert format_seperti("1234567890123456", "3201 0157.0885-0003") == "1234 5678.9012-3456"


def test_kelompok_umur_batas():
    assert kelompok_umur(date(1966, 12, 20), HARI_INI) == (60, 99)
    assert kelompok_umur(date(1966, 12, 21), HARI_INI) == (45, 59)
    assert KELOMPOK_UMUR[0] == (0, 17)


def test_nama_berguna_jenis_kelamin_jumlah_kata_dan_gelar():
    rng = random.Random(3)
    for _ in range(50):
        baru = samaran_nama("Drs. H. Anisa Putri, M.Si.", rng)
        kata = baru.split(" ")
        assert kata[0] == "Drs." and kata[1] == "H." and kata[-1] == "M.Si."
        assert kata[3].endswith(",") and len(kata) == 5
        assert tebak_perempuan(baru) is True
        assert "Anisa" not in baru


def test_nama_mengikuti_huruf_kapital():
    baru = samaran_nama("SUPRIYADI bin KARTO", random.Random(5))
    a, b, c = baru.split(" ")
    assert a.isupper() and b == "bin" and c.isupper()


def test_terapkan_berguna_bolak_balik_dan_konsisten():
    teks = "Ani (NIK 3201 0157 0885 0003) lapor lagi; NIK 3201015708850003 sama, HP 081234567890."
    spans = [Span(0, 3, E.NAMA), Span(9, 28, E.NIK), Span(46, 62, E.NIK), Span(72, 84, E.HP)]
    sesi = PetaSesi()
    hasil = terapkan(teks, spans, sesi, BERGUNA, rng=random.Random(9), hari_ini=HARI_INI)
    assert "Ani" not in hasil and "3201015708850003" not in hasil and "0157 0885" not in hasil
    assert "HP_1" in hasil  # HP tidak berguna -> kotak
    import re

    berspasi = re.search(r"\d{4} \d{4} \d{4} \d{4}", hasil)  # pemisah dipertahankan
    rapat = re.search(r"NIK (\d{16}) sama", hasil)
    assert berspasi and rapat
    assert berspasi.group(0).replace(" ", "") == rapat.group(1)  # orang yang sama, samaran sama
    assert kembalikan(hasil, sesi) == teks


def test_samaran_tidak_memakai_kata_dari_teks_biasa():
    """Kasus tugas-50/surat-045: samaran 'Ahmad' merusak 'Jl. Ahmad Dahlan' saat dikembalikan."""
    sesi = PetaSesi()
    teks1 = "Kantor di Jl. Ahmad Dahlan Kompleks Pemda Blok A."
    assert terapkan(teks1, [], sesi, BERGUNA, rng=random.Random(0), hari_ini=HARI_INI) == teks1
    for seed in range(200):
        s = PetaSesi()
        s.lihat_teks_biasa(teks1)
        hasil = terapkan("Yudi melapor.", [Span(0, 4, E.NAMA)], s, BERGUNA, rng=random.Random(seed), hari_ini=HARI_INI)
        assert not hasil.startswith(("Ahmad ", "Dahlan ", "Kantor ", "Kompleks ")), hasil


def test_samaran_lama_yang_muncul_di_teks_biasa_ditandai_bentrok():
    sesi = PetaSesi()
    hasil = terapkan("Yudi melapor.", [Span(0, 4, E.NAMA)], sesi, BERGUNA, rng=random.Random(1), hari_ini=HARI_INI)
    samaran = hasil.split(" ")[0]
    terapkan(f"Kantor di Jl. {samaran} Dahlan.", [], sesi, BERGUNA, rng=random.Random(1), hari_ini=HARI_INI)
    assert samaran in sesi.bentrok
    with pytest.warns(UserWarning, match="ambigu"):
        kembalikan(hasil, sesi)


def test_nama_sama_beda_kapital_dikembalikan_persis():
    teks = "Satria Prakoso melapor. Lalu satria prakoso datang lagi. SATRIA PRAKOSO tanda tangan."
    spans = [Span(0, 14, E.NAMA), Span(29, 43, E.NAMA), Span(57, 71, E.NAMA)]
    sesi = PetaSesi()
    hasil = terapkan(teks, spans, sesi, BERGUNA, rng=random.Random(4), hari_ini=HARI_INI)
    kecil = hasil.split("Lalu ")[1].split(" datang")[0]
    besar = hasil.split("lagi. ")[1].split(" tanda")[0]
    assert kecil.islower() and besar.isupper() and kecil == besar.lower()
    assert kembalikan(hasil, sesi) == teks


def test_bentuk_pertama_huruf_kecil_lalu_title_dikembalikan_persis():
    """Kasus tugas-33/pengaduan-010: 'yulia safitri' lalu 'Yulia Safitri', plus kapital acak 'yULIa SAFitri'."""
    import re

    teks = "Saya yulia safitri lapor. Ttd Yulia Safitri. Ditulis juga yULIa SAFitri."
    spans = [Span(5, 18, E.NAMA), Span(30, 43, E.NAMA), Span(58, 71, E.NAMA)]
    for seed in range(30):
        sesi = PetaSesi()
        hasil = terapkan(teks, spans, sesi, BERGUNA, rng=random.Random(seed), hari_ini=HARI_INI)
        kata = {k.casefold() for k in re.findall(r"\w+", hasil)}
        assert not kata & {"yulia", "safitri"}, hasil  # tidak ada kata nama asli
        samaran = [hasil[5:].split(" lapor")[0], hasil.split("Ttd ")[1].split(".")[0], hasil.split("juga ")[1][:-1]]
        assert len({s.casefold() for s in samaran}) == 1  # satu orang, satu samaran
        assert kembalikan(hasil, sesi) == teks, hasil


def test_kata_setelah_binti_nama_laki_laki():
    from topeng.pseudonym.berguna import _daftar

    laki = {n.upper() for n in _daftar("nama_depan_laki.txt")}
    for seed in range(50):
        baru = samaran_nama("SITI binti KARTO", random.Random(seed))
        a, b, c = baru.split(" ")
        assert b == "binti" and c in laki, baru
        assert tebak_perempuan(a.title()) is True


def test_gerbang_berguna_menjawab_pertanyaan_agregat():
    """Agen tetap bisa menghitung pelapor perempuan lansia di Kabupaten Bogor dari teks tersamar."""
    rng = random.Random(11)
    nik = [buat_nik(rng, kode_kecamatan="320101", tanggal_lahir=date(1950, 3, 1), perempuan=True),
           buat_nik(rng, kode_kecamatan="320101", tanggal_lahir=date(1990, 3, 1), perempuan=True),
           buat_nik(rng, kode_kecamatan="327302", tanggal_lahir=date(1955, 3, 1), perempuan=True)]

    class Det:
        name = "uji"

        def detect(self, t):
            return [Span(t.index(n), t.index(n) + 16, E.NIK) for n in nik]

    g = Gerbang([Det()], kebijakan=BERGUNA, rng=random.Random(2), hari_ini=HARI_INI)
    tersamar = g.samarkan(" ; ".join(nik))
    hitung = 0
    for n in tersamar.split(" ; "):
        assert n not in nik
        info = parse_nik(n, hari_ini=HARI_INI)
        hitung += info.kode_kabupaten == "3201" and info.perempuan and kelompok_umur(info.tanggal_lahir, HARI_INI)[0] >= 60
    assert hitung == 1


def test_coreference_nama_lengkap_dan_panggilan_bolak_balik():
    teks = "Galih Miftah Wibowo melapor. Galih datang lagi dan galih menandatangani."
    spans = [Span(0, 19, E.NAMA), Span(29, 34, E.NAMA), Span(51, 56, E.NAMA)]
    sesi = PetaSesi()
    hasil = terapkan(teks, spans, sesi, BERGUNA, rng=random.Random(7), hari_ini=HARI_INI)
    lengkap = hasil.split(" melapor")[0]
    panggilan1 = hasil.split("melapor. ")[1].split(" datang")[0]
    panggilan2 = hasil.split("dan ")[1].split(" menandatangani")[0]
    assert panggilan1 == lengkap.split()[0]
    assert panggilan2 == panggilan1.lower()
    assert not ({"galih", "miftah", "wibowo"} & set(hasil.casefold().split()))
    assert kembalikan(hasil, sesi) == teks


def test_coreference_panggilan_dulu_baru_nama_lengkap():
    teks = "Galih melapor. Galih Miftah Wibowo datang lagi."
    spans = [Span(0, 5, E.NAMA), Span(15, 34, E.NAMA)]
    sesi = PetaSesi()
    hasil = terapkan(teks, spans, sesi, BERGUNA, rng=random.Random(12), hari_ini=HARI_INI)
    panggilan = hasil.split(" melapor")[0]
    lengkap = hasil.split("melapor. ")[1].split(" datang")[0]
    assert panggilan == lengkap.split()[0]
    assert kembalikan(hasil, sesi) == teks


def test_coreference_ambigu_tidak_disatukan():
    teks = "Galih Pratama dan Galih Wibowo hadir. Galih bertanya."
    spans = [Span(0, 13, E.NAMA), Span(18, 30, E.NAMA), Span(38, 43, E.NAMA)]
    sesi = PetaSesi()
    hasil = terapkan(teks, spans, sesi, BERGUNA, rng=random.Random(3), hari_ini=HARI_INI)
    nama1 = hasil.split(" dan ")[0]
    nama2 = hasil.split(" dan ")[1].split(" hadir.")[0]
    panggilan = hasil.split("hadir. ")[1].split(" bertanya")[0]
    assert panggilan not in {nama1.split()[0], nama2.split()[0]}
    assert kembalikan(hasil, sesi) == teks


def test_orang_berbeda_tidak_bentrok_nama_depan():
    nama_laki = [
        "Adi Pratama", "Agung Santoso", "Ahmad Fauzi", "Aji Nugroho", "Andi Saputra",
        "Arif Hidayat", "Bagus Wijaya", "Bambang Setiawan", "Bayu Permana", "Budi Gunawan",
    ]
    sesi = PetaSesi()
    depan_samaran = set()
    rng = random.Random(2026)
    for nama in nama_laki:
        hasil = terapkan(nama, [Span(0, len(nama), E.NAMA)], sesi, BERGUNA, rng=rng, hari_ini=HARI_INI)
        depan_samaran.add(hasil.split()[0].casefold())
    assert len(depan_samaran) == len(nama_laki)


def test_coreference_bentrok_teks_biasa_fallback_aman():
    sesi = PetaSesi()
    teks1 = "Galih Miftah Wibowo melapor."
    hasil1 = terapkan(teks1, [Span(0, 19, E.NAMA)], sesi, BERGUNA, rng=random.Random(5), hari_ini=HARI_INI)
    depan_samaran = hasil1.split()[0]
    # kata depan samaran muncul sebagai teks biasa di dokumen kedua sebelum panggilan 1 kata muncul
    teks2 = f"Lokasi di Jl. {depan_samaran} Raya. Galih datang."
    spans2 = [Span(teks2.index("Galih"), teks2.index("Galih") + 5, E.NAMA)]
    hasil2 = terapkan(teks2, spans2, sesi, BERGUNA, rng=random.Random(5), hari_ini=HARI_INI)
    assert f"Jl. {depan_samaran} Raya." in hasil2
    panggilan = hasil2.split("Raya. ")[1].split(" datang")[0]
    assert panggilan.casefold() != depan_samaran.casefold()
    assert f"Jl. {depan_samaran} Raya." in kembalikan(hasil2, sesi)
    assert kembalikan(hasil2, sesi).endswith("Galih datang.")
