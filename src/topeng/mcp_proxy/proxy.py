"""Inti proxy MCP stdio (JSON-RPC baris per baris), hanya pustaka standar."""

from __future__ import annotations

import json
import subprocess
import sys
import threading
from collections.abc import Sequence
from typing import IO, Any

from topeng.gerbang import Gerbang

# permintaan klien -> server yang hasilnya berisi data dan harus disamarkan
_HASIL_DISAMARKAN = {"tools/call", "resources/read", "prompts/get"}
# permintaan klien -> server yang argumennya berisi samaran dan harus dikembalikan
_ARGUMEN_DIKEMBALIKAN = {"tools/call", "prompts/get"}
# permintaan server -> klien yang parameternya berisi data
_PERMINTAAN_SERVER_DISAMARKAN = {"sampling/createMessage"}


def _nama_tool(metode: str, params: Any) -> str:
    if isinstance(params, dict):
        for kunci in ("name", "uri"):
            if isinstance(params.get(kunci), str):
                return params[kunci]
    return metode


class PenerjemahPesan:
    """Logika proxy tanpa proses dan tanpa I/O, supaya mudah diuji.

    `dari_klien()` dan `dari_server()` menerima satu pesan JSON-RPC (dict, atau list untuk batch)
    dan mengembalikan pesan yang harus diteruskan. Aman dipanggil dari dua thread.
    """

    def __init__(self, gerbang: Gerbang) -> None:
        self.gerbang = gerbang
        self._kunci = threading.Lock()
        self._klien_menunggu: dict[Any, str] = {}  # id permintaan klien -> nama tool/uri
        self._server_menunggu: dict[Any, str] = {}  # id permintaan server -> metode

    # ---------- arah klien -> server ----------

    def dari_klien(self, pesan: Any) -> Any:
        if isinstance(pesan, list):
            return [self.dari_klien(p) for p in pesan]
        if not isinstance(pesan, dict):
            return pesan
        with self._kunci:
            metode = pesan.get("method")
            if isinstance(metode, str):  # permintaan atau notifikasi dari klien
                params = pesan.get("params")
                tool = _nama_tool(metode, params)
                if "id" in pesan and metode in _HASIL_DISAMARKAN:
                    self._klien_menunggu[pesan["id"]] = tool
                if metode in _ARGUMEN_DIKEMBALIKAN and isinstance(params, dict) and "arguments" in params:
                    params = {**params, "arguments": self.gerbang.kembalikan_json(params["arguments"], tool=tool)}
                    pesan = {**pesan, "params": params}
                return pesan
            # jawaban klien untuk permintaan server (misalnya sampling)
            asal = self._server_menunggu.pop(pesan.get("id"), None)
            if asal is not None and "result" in pesan:
                pesan = {**pesan, "result": self.gerbang.kembalikan_json(pesan["result"], tool=asal)}
            return pesan

    # ---------- arah server -> klien ----------

    def dari_server(self, pesan: Any) -> Any:
        if isinstance(pesan, list):
            return [self.dari_server(p) for p in pesan]
        if not isinstance(pesan, dict):
            return pesan
        with self._kunci:
            metode = pesan.get("method")
            if isinstance(metode, str):  # permintaan atau notifikasi dari server
                if metode in _PERMINTAAN_SERVER_DISAMARKAN and "params" in pesan:
                    if "id" in pesan:
                        self._server_menunggu[pesan["id"]] = metode
                    pesan = {**pesan, "params": self.gerbang.samarkan_json(pesan["params"], tool=metode)}
                return pesan
            tool = self._klien_menunggu.pop(pesan.get("id"), None)
            if tool is None:
                return pesan
            if "result" in pesan:
                pesan = {**pesan, "result": self.gerbang.samarkan_json(pesan["result"], tool=tool)}
            if isinstance(pesan.get("error"), dict):
                pesan = {**pesan, "error": self.gerbang.samarkan_json(pesan["error"], tool=tool)}
            return pesan


def _galat_saring(id_: Any) -> dict:
    return {"jsonrpc": "2.0", "id": id_, "error": {"code": -32603, "message": "topeng: pesan gagal disaring"}}


class ProxyMCP:
    """Jalankan server MCP sebagai proses anak dan saring semua pesan stdio-nya lewat Gerbang."""

    def __init__(self, gerbang: Gerbang, perintah_server: Sequence[str]) -> None:
        if not perintah_server:
            raise ValueError("perintah server MCP kosong")
        self.penerjemah = PenerjemahPesan(gerbang)
        self.perintah_server = list(perintah_server)

    def jalankan(self, masuk: IO[str] | None = None, keluar: IO[str] | None = None,
                 log: IO[str] | None = None) -> int:
        masuk = masuk or sys.stdin
        keluar = keluar or sys.stdout
        log = log or sys.stderr
        anak = subprocess.Popen(
            self.perintah_server, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            text=True, encoding="utf-8", bufsize=1,
        )
        kunci_tulis = threading.Lock()

        def ke_klien(data: Any) -> None:
            with kunci_tulis:
                keluar.write(json.dumps(data, ensure_ascii=False) + "\n")
                keluar.flush()

        def pompa_server() -> None:
            assert anak.stdout is not None
            for baris in anak.stdout:
                if not baris.strip():
                    continue
                try:
                    pesan = json.loads(baris)
                except json.JSONDecodeError:
                    print("topeng: baris non-JSON dari server dibuang", file=log, flush=True)
                    continue
                try:
                    ke_klien(self.penerjemah.dari_server(pesan))
                except Exception as e:  # pesan yang gagal disaring tidak pernah diteruskan
                    print(f"topeng: pesan server gagal disaring, dibuang ({type(e).__name__})", file=log, flush=True)
                    if isinstance(pesan, dict) and "id" in pesan and "method" not in pesan:
                        ke_klien(_galat_saring(pesan["id"]))

        def pompa_klien() -> None:
            assert anak.stdin is not None
            try:
                for baris in masuk:
                    if not baris.strip():
                        continue
                    try:
                        pesan = json.loads(baris)
                    except json.JSONDecodeError:
                        anak.stdin.write(baris.rstrip("\r\n") + "\n")
                        anak.stdin.flush()
                        continue
                    try:
                        teks = json.dumps(self.penerjemah.dari_klien(pesan), ensure_ascii=False)
                    except Exception as e:  # jangan biarkan satu pesan menghentikan proxy
                        print(f"topeng: pesan klien gagal diproses ({type(e).__name__})", file=log, flush=True)
                        if isinstance(pesan, dict) and "id" in pesan and "method" in pesan:
                            ke_klien(_galat_saring(pesan["id"]))
                        continue
                    anak.stdin.write(teks + "\n")
                    anak.stdin.flush()
            except (BrokenPipeError, ValueError):  # server sudah keluar
                pass
            finally:
                try:
                    anak.stdin.close()
                except (BrokenPipeError, ValueError):
                    pass

        # Klien dipompa di thread latar; proxy selesai saat server selesai. Dengan begitu proxy tidak
        # menggantung kalau server mati lebih dulu, dan tetap selesai normal saat klien menutup stdin.
        threading.Thread(target=pompa_klien, daemon=True).start()
        pompa_server()
        return anak.wait()
