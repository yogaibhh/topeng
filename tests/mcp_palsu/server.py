"""Server MCP palsu untuk menguji proxy. Semua data sintetis.

Tool:
- baca_pengaduan: mengembalikan satu pengaduan berisi nama, NIK, dan HP.
- cari_pelapor(nik): "ditemukan" hanya kalau menerima NIK asli (bukan samaran).
- gagal: error yang pesannya memuat NIK.
Server juga menulis satu baris non-JSON ke stdout, yang harus dibuang proxy.
"""

import json
import sys

NIK = "3273024412620007"
PENGADUAN = f"Pelapor Euis Komalasari (NIK {NIK}, HP 081288342291) melaporkan jalan rusak."


def jawab(id_, hasil=None, galat=None):
    pesan = {"jsonrpc": "2.0", "id": id_}
    if galat is not None:
        pesan["error"] = galat
    else:
        pesan["result"] = hasil
    sys.stdout.write(json.dumps(pesan) + "\n")
    sys.stdout.flush()


def teks(t):
    return {"content": [{"type": "text", "text": t}], "isError": False}


def main():
    sys.stdout.write("log liar dari server: NIK 3273024412620007\n")
    sys.stdout.flush()
    for baris in sys.stdin:
        p = json.loads(baris)
        m, id_ = p.get("method"), p.get("id")
        if id_ is None:
            continue  # notifikasi
        if m == "initialize":
            jawab(id_, {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}},
                        "serverInfo": {"name": "pengaduan-palsu", "version": "0"}})
        elif m == "tools/list":
            jawab(id_, {"tools": [{"name": "baca_pengaduan", "inputSchema": {"type": "object"}},
                                  {"name": "cari_pelapor", "inputSchema": {"type": "object"}}]})
        elif m == "tools/call":
            nama, arg = p["params"]["name"], p["params"].get("arguments", {})
            if nama == "baca_pengaduan":
                jawab(id_, {**teks(PENGADUAN), "structuredContent": {"pelapor": "Euis Komalasari", "nik": NIK}})
            elif nama == "cari_pelapor":
                jawab(id_, teks("ditemukan: 1 laporan" if arg.get("nik") == NIK else "tidak ditemukan"))
            elif nama == "gagal":
                jawab(id_, galat={"code": -32000, "message": f"NIK {NIK} tidak boleh diakses"})
        else:
            jawab(id_, galat={"code": -32601, "message": "metode tidak ada"})


if __name__ == "__main__":
    main()
