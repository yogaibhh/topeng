"""Pengujian modul samaran.formats.wilayah."""

from samaran.formats.wilayah import kecamatan_di, nama_wilayah, semua_kecamatan


def test_nama_wilayah_tingkat_provinsi_kabupaten_kecamatan() -> None:
    assert nama_wilayah("31") == "Daerah Khusus Ibukota Jakarta"
    assert nama_wilayah("3171") == "Kota Administrasi Jakarta Pusat"
    assert nama_wilayah("317101") == "Gambir"
    assert nama_wilayah("32") == "Jawa Barat"
    assert nama_wilayah("3273") == "Kota Bandung"
    assert nama_wilayah("327301") == "Sukasari"
    assert nama_wilayah("96") == "Papua Barat Daya"
    assert nama_wilayah("9671") == "Kota Sorong"


def test_nama_wilayah_tidak_dikenal() -> None:
    assert nama_wilayah("") is None
    assert nama_wilayah("00") is None
    assert nama_wilayah("999999") is None
    assert nama_wilayah("32.73") is None


def test_kecamatan_di() -> None:
    kecs = kecamatan_di("3273")
    assert len(kecs) == 30
    assert all(len(k) == 6 and k.startswith("3273") for k in kecs)
    assert "327301" in kecs
    assert kecamatan_di("9999") == []

    # Mutasi hasil tidak boleh merusak cache internal
    kecs.clear()
    assert len(kecamatan_di("3273")) == 30


def test_semua_kecamatan_konsisten() -> None:
    semua = semua_kecamatan()
    assert len(semua) == 7285
    assert len(set(semua)) == len(semua)
    for kode in semua:
        assert len(kode) == 6 and kode.isascii() and kode.isdigit()
        assert nama_wilayah(kode[:2]) is not None
        assert nama_wilayah(kode[:4]) is not None
        assert nama_wilayah(kode) is not None

    # Mutasi hasil tidak boleh merusak cache internal
    semua.pop()
    assert len(semua_kecamatan()) == 7285
