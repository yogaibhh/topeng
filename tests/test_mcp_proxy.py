"""Proxy MCP: unit (PenerjemahPesan) dan ujung ke ujung dengan server MCP palsu. Data sintetis."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from topeng.audit import LogAudit
from topeng.gerbang import Gerbang
from topeng.mcp_proxy import PenerjemahPesan
from topeng.mcp_proxy.__main__ import kebijakan_dari, main
from topeng.policy import Mode
from topeng.types import EntityType as E

sys.path.insert(0, str(Path(__file__).parent))
from mcp_palsu.detektor import DetektorUji  # noqa: E402
from mcp_palsu.server import NIK  # noqa: E402

AKAR = Path(__file__).resolve().parents[1]


def _penerjemah(tmp_path=None):
    audit = LogAudit(tmp_path / "audit.jsonl") if tmp_path else None
    return PenerjemahPesan(Gerbang([DetektorUji()], audit=audit))


def _hasil_tool(id_, teks):
    return {"jsonrpc": "2.0", "id": id_, "result": {"content": [{"type": "text", "text": teks}]}}


def test_hasil_tools_call_disamarkan_dan_argumen_dikembalikan():
    p = _penerjemah()
    p.dari_klien({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "baca", "arguments": {}}})
    keluar = p.dari_server(_hasil_tool(1, f"Euis Komalasari, NIK {NIK}"))
    teks = keluar["result"]["content"][0]["text"]
    assert teks == "WARGA_1, NIK NIK_1"
    masuk = p.dari_klien({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                          "params": {"name": "cari", "arguments": {"nik": "NIK_1", "kata": ["WARGA_1"]}}})
    assert masuk["params"]["arguments"] == {"nik": NIK, "kata": ["Euis Komalasari"]}
    assert masuk["params"]["name"] == "cari"


def test_respons_yang_tidak_diminta_lewat_tools_call_tidak_diubah():
    p = _penerjemah()
    p.dari_klien({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    daftar = {"jsonrpc": "2.0", "id": 1, "result": {"tools": [{"name": "Euis Komalasari"}]}}
    assert p.dari_server(daftar) == daftar


def test_error_dan_structured_content_ikut_disamarkan():
    p = _penerjemah()
    p.dari_klien({"jsonrpc": "2.0", "id": "a", "method": "tools/call", "params": {"name": "x"}})
    galat = p.dari_server({"jsonrpc": "2.0", "id": "a", "error": {"code": 1, "message": f"NIK {NIK} ditolak"}})
    assert NIK not in json.dumps(galat)
    p.dari_klien({"jsonrpc": "2.0", "id": "b", "method": "resources/read", "params": {"uri": "db://1"}})
    hasil = p.dari_server({"jsonrpc": "2.0", "id": "b",
                           "result": {"contents": [{"uri": "db://1", "text": f"nik={NIK}"}],
                                      "structuredContent": {"nik": NIK}}})
    assert NIK not in json.dumps(hasil)


def test_sampling_dari_server_disamarkan_dan_jawabannya_dikembalikan():
    p = _penerjemah()
    minta = p.dari_server({"jsonrpc": "2.0", "id": 9, "method": "sampling/createMessage",
                           "params": {"messages": [{"role": "user", "content": {"type": "text",
                                                                                "text": f"ringkas NIK {NIK}"}}]}})
    assert NIK not in json.dumps(minta)
    jawab = p.dari_klien({"jsonrpc": "2.0", "id": 9, "result": {"content": {"type": "text", "text": "soal NIK_1"}}})
    assert jawab["result"]["content"]["text"] == f"soal {NIK}"


def test_batch_diproses_per_pesan():
    p = _penerjemah()
    p.dari_klien([{"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "x"}}])
    keluar = p.dari_server([_hasil_tool(1, f"NIK {NIK}")])
    assert keluar[0]["result"]["content"][0]["text"] == "NIK NIK_1"


def test_audit_satu_baris_per_panggilan_tanpa_nilai_asli(tmp_path):
    p = _penerjemah(tmp_path)
    p.dari_klien({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "baca"}})
    p.dari_server(_hasil_tool(1, f"Euis Komalasari {NIK} 081288342291"))
    p.dari_klien({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                  "params": {"name": "cari", "arguments": {"a": "NIK_1", "b": "HP_1"}}})
    baris = [json.loads(b) for b in (tmp_path / "audit.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [(b["tool"], b["arah"], b["jumlah"]) for b in baris] == [("baca", "hasil", 3), ("cari", "argumen", 2)]
    assert NIK not in (tmp_path / "audit.jsonl").read_text(encoding="utf-8")


def test_berguna_dari_cli_dan_jenis_asing_ditolak():
    k = kebijakan_dari("nik, nama")
    assert k.mode_untuk(E.NIK) is Mode.BERGUNA and k.mode_untuk(E.HP) is Mode.KOTAK
    with pytest.raises(SystemExit):
        kebijakan_dari("KTP")


def test_cli_tanpa_perintah_server_keluar_dengan_pemakaian(capsys):
    assert main(["--mode", "cepat"]) == 2
    assert "pemakaian" in capsys.readouterr().err


def _jalankan_proxy(tmp_path, pesan, *opsi):
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(AKAR / "src"), str(AKAR / "tests")])}
    perintah = [sys.executable, "-m", "topeng.mcp_proxy", "--pabrik", "mcp_palsu.detektor:buat",
                "--audit", str(tmp_path / "audit.jsonl"), *opsi,
                "--", sys.executable, str(AKAR / "tests" / "mcp_palsu" / "server.py")]
    masuk = "".join(json.dumps(p) + "\n" for p in pesan)
    hasil = subprocess.run(perintah, input=masuk, capture_output=True, text=True, env=env, timeout=60)
    assert hasil.returncode == 0, hasil.stderr
    return [json.loads(b) for b in hasil.stdout.splitlines()], hasil.stderr


def test_ujung_ke_ujung_dengan_server_mcp_palsu(tmp_path):
    pesan = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "baca_pengaduan", "arguments": {}}},
    ]
    keluar, stderr = _jalankan_proxy(tmp_path, pesan, "--berguna", "")
    jawaban = {k["id"]: k for k in keluar}
    assert jawaban[1]["result"]["serverInfo"]["name"] == "pengaduan-palsu"
    assert [t["name"] for t in jawaban[2]["result"]["tools"]] == ["baca_pengaduan", "cari_pelapor"]
    hasil = json.dumps(jawaban[3])
    for rahasia in (NIK, "Euis", "Komalasari", "081288342291"):
        assert rahasia not in hasil
    assert "WARGA_1" in hasil and "NIK_1" in hasil and "HP_1" in hasil
    assert "non-JSON" in stderr  # baris liar server dibuang, bukan diteruskan
    assert NIK not in "".join(json.dumps(k) for k in keluar)
    assert NIK not in (tmp_path / "audit.jsonl").read_text(encoding="utf-8")


def test_ujung_ke_ujung_argumen_samaran_sampai_ke_server_sebagai_nilai_asli(tmp_path):
    # Satu proses proxy, dua panggilan berurutan: samaran dari panggilan pertama dipakai di kedua.
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(AKAR / "src"), str(AKAR / "tests")])}
    perintah = [sys.executable, "-m", "topeng.mcp_proxy", "--pabrik", "mcp_palsu.detektor:buat",
                "--", sys.executable, str(AKAR / "tests" / "mcp_palsu" / "server.py")]
    proses = subprocess.Popen(perintah, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True, env=env)

    def kirim(p):
        proses.stdin.write(json.dumps(p) + "\n")
        proses.stdin.flush()
        return json.loads(proses.stdout.readline())

    try:
        baca = kirim({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                      "params": {"name": "baca_pengaduan", "arguments": {}}})
        nik_samaran = baca["result"]["structuredContent"]["nik"]
        assert nik_samaran != NIK and len(nik_samaran) == 16 and nik_samaran.startswith("3273")
        cari = kirim({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                      "params": {"name": "cari_pelapor", "arguments": {"nik": nik_samaran}}})
        assert cari["result"]["content"][0]["text"] == "ditemukan: 1 laporan"
        galat = kirim({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "gagal"}})
        assert NIK not in galat["error"]["message"]
    finally:
        proses.stdin.close()
        proses.wait(timeout=30)
        proses.stdout.close()
        proses.stderr.close()


def test_proxy_selesai_kalau_server_mati_lebih_dulu():
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(AKAR / "src"), str(AKAR / "tests")])}
    perintah = [sys.executable, "-m", "topeng.mcp_proxy", "--pabrik", "mcp_palsu.detektor:buat",
                "--", sys.executable, "-c", "import sys; sys.exit(3)"]
    proses = subprocess.Popen(perintah, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env)
    try:
        assert proses.wait(timeout=30) == 3  # stdin klien masih terbuka, tapi proxy ikut selesai
    finally:
        proses.stdin.close()
        proses.stdout.close()
