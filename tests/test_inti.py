import json

import pytest

from topeng.audit import LogAudit
from topeng.gerbang import Gerbang
from topeng.merge import gabung
from topeng.policy import Kebijakan, Mode
from topeng.pseudonym import PetaSesi, kembalikan, samarkan_kotak
from topeng.types import EntityType as E
from topeng.types import Span


class DetektorTetap:
    """Detektor palsu: cari string tertentu, untuk menguji rangkaian tanpa model."""

    def __init__(self, name, temuan):
        self.name, self.temuan = name, temuan

    def detect(self, text):
        out = []
        for nilai, jenis in self.temuan:
            i = text.find(nilai)
            while i >= 0:
                out.append(Span(i, i + len(nilai), jenis, 0.9, self.name))
                i = text.find(nilai, i + 1)
        return out


def test_span_menolak_batas_terbalik():
    with pytest.raises(ValueError):
        Span(5, 5, E.NIK)


def test_gabung_menangkan_prioritas_lalu_panjang():
    nik = Span(10, 26, E.NIK, 1.0)
    hp_tumpang = Span(14, 26, E.HP, 1.0)
    nama_a = Span(0, 5, E.NAMA, 0.7)
    nama_b = Span(0, 8, E.NAMA, 0.7)
    hasil = gabung([hp_tumpang, nama_a], [nik, nama_b])
    assert hasil == [nama_b, nik]


def test_gabung_tidak_menyisakan_potongan_nomor():
    # kasus nyata v0.1: model lain membaca NPWP sebagai NIK yang terpotong
    npwp_utuh = Span(10, 26, E.NPWP, 0.8, "indopii")
    nik_potong = Span(12, 26, E.NIK, 0.8, "redakta")
    assert gabung([nik_potong], [npwp_utuh]) == [npwp_utuh]


def test_gabung_memperlebar_kalau_tidak_ada_yang_menutup_penuh():
    a = Span(0, 10, E.NIK, 0.9)
    b = Span(8, 14, E.HP, 0.9)
    assert gabung([a, b]) == [Span(0, 14, E.NIK, 0.9)]


def test_gabung_span_terpisah_tetap_terpisah():
    a, b = Span(0, 4, E.NAMA), Span(5, 9, E.NAMA)
    assert gabung([b, a]) == [a, b]


def test_samarkan_dan_kembalikan_bolak_balik():
    teks = "Budi (NIK 3201040509900001) lapor. HP Budi 0812-3456-7890."
    spans = gabung(
        DetektorTetap("x", [("Budi", E.NAMA), ("3201040509900001", E.NIK), ("0812-3456-7890", E.HP)]).detect(teks)
    )
    sesi = PetaSesi()
    tersamar = samarkan_kotak(teks, spans, sesi)
    assert tersamar == "WARGA_1 (NIK NIK_1) lapor. HP WARGA_1 HP_1."
    assert kembalikan(tersamar, sesi) == teks


def test_nomor_sama_dengan_pemisah_berbeda_dapat_samaran_sama():
    sesi = PetaSesi()
    a = samarkan_kotak("3201 0405 0990 0001", [Span(0, 19, E.NIK)], sesi)
    b = samarkan_kotak("3201040509900001", [Span(0, 16, E.NIK)], sesi)
    c = samarkan_kotak("+62 812 3456 7890 / 081234567890", [Span(0, 17, E.HP), Span(20, 32, E.HP)], sesi)
    assert a == b == "NIK_1"
    assert c == "HP_1 / HP_1"


def test_penomoran_berlanjut_antar_panggilan():
    sesi = PetaSesi()
    assert samarkan_kotak("Ani", [Span(0, 3, E.NAMA)], sesi) == "WARGA_1"
    assert samarkan_kotak("Siti", [Span(0, 4, E.NAMA)], sesi) == "WARGA_2"


def test_kembalikan_membiarkan_label_asing():
    assert kembalikan("lihat NIK_9 dan WARGA_1", PetaSesi()) == "lihat NIK_9 dan WARGA_1"


def test_audit_tidak_menyimpan_nilai_asli(tmp_path):
    teks = "Ani, NIK 3201040509900001"
    det = DetektorTetap("x", [("Ani", E.NAMA), ("3201040509900001", E.NIK)])
    g = Gerbang([det], audit=LogAudit(tmp_path / "audit.jsonl"))
    g.samarkan(teks, tool="baca_pengaduan")
    isi = (tmp_path / "audit.jsonl").read_text(encoding="utf-8")
    assert "Ani" not in isi and "3201040509900001" not in isi
    baris = json.loads(isi)
    assert baris["tool"] == "baca_pengaduan"
    assert baris["entitas"] == {"NAMA": 1, "NIK": 1} and baris["jumlah"] == 2


def test_kebijakan_biarkan_melewatkan_jenis():
    det = DetektorTetap("x", [("B 1234 XYZ", E.PLAT), ("Ani", E.NAMA)])
    k = Kebijakan(mode={E.PLAT: Mode.BIARKAN})
    assert Gerbang([det], kebijakan=k).samarkan("Ani, B 1234 XYZ") == "WARGA_1, B 1234 XYZ"


def test_kebijakan_menolak_atribut_asing():
    with pytest.raises(ValueError):
        Kebijakan(atribut_nik=frozenset({"tanggal_lahir"}))


def test_kawallm_dirangkai_di_gerbang():
    pytest.importorskip("kawallm")
    from topeng.detectors.kawallm import KawalLMDetector

    teks = "Pak Joko, nik sy 3201040509900001 hp 0812-3456-7890 plat B 1234 XYZ"
    g = Gerbang([KawalLMDetector(), DetektorTetap("nama", [("Joko", E.NAMA)])])
    tersamar = g.samarkan(teks)
    assert tersamar == "Pak WARGA_1, nik sy NIK_1 hp HP_1 plat PLAT_1"
    assert g.kembalikan(tersamar) == teks


def test_jenis_biarkan_tidak_meloloskan_entitas_lain_yang_tumpang_tindih():
    # Satu detektor membaca nama + nomor sebagai satu HP. Kalau HP dibiarkan dan span itu
    # menang di penengah, nama ikut lolos. Span "biarkan" harus dibuang sebelum penengah.
    teks = "hubungi Siti Rahma 081234567890"
    det = DetektorTetap("x", [("Siti Rahma", E.NAMA), ("Siti Rahma 081234567890", E.HP)])
    k = Kebijakan(mode={E.HP: Mode.BIARKAN, E.NAMA: Mode.KOTAK})
    tersamar = Gerbang([det], kebijakan=k).samarkan(teks)
    assert "Siti" not in tersamar and "Rahma" not in tersamar
    assert tersamar == "hubungi WARGA_1 081234567890"


def test_audit_mencatat_arah_argumen_tanpa_nilai_asli(tmp_path):
    det = DetektorTetap("x", [("Ani", E.NAMA), ("3201040509900001", E.NIK)])
    g = Gerbang([det], audit=LogAudit(tmp_path / "audit.jsonl"))
    tersamar = g.samarkan("Ani, NIK 3201040509900001", tool="baca_pengaduan")
    argumen = f"cari laporan {tersamar.split(', ')[0]} dan {tersamar.split(' ')[-1]}"
    assert g.kembalikan(argumen, tool="cari_laporan") == "cari laporan Ani dan 3201040509900001"
    isi = (tmp_path / "audit.jsonl").read_text(encoding="utf-8")
    assert "Ani" not in isi and "3201040509900001" not in isi
    hasil, arg = (json.loads(b) for b in isi.splitlines())
    assert hasil["arah"] == "hasil" and arg["arah"] == "argumen"
    assert arg["tool"] == "cari_laporan" and arg["entitas"] == {"NAMA": 1, "NIK": 1}


def test_cari_samaran_kosong_untuk_sesi_baru():
    from topeng.pseudonym import cari_samaran

    assert cari_samaran("WARGA_1 NIK_1", PetaSesi()) == []


def test_blokir_kalau_ragu_belum_ada_dan_ditolak_terang():
    with pytest.raises(NotImplementedError):
        Kebijakan(blokir_kalau_ragu=True)
