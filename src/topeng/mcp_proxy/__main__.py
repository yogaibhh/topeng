"""Jalankan proxy MCP stdio.

    python -m topeng.mcp_proxy --model-dir models --audit audit.jsonl -- python server_saya.py

Di konfigurasi klien MCP (misalnya Claude Desktop), ganti perintah server dengan:

    {"command": "python", "args": ["-m", "topeng.mcp_proxy", "--model-dir", "/path/models",
                                   "--", "python", "/path/server_saya.py"]}
"""

from __future__ import annotations

import argparse
import importlib
import sys

from topeng.audit import LogAudit
from topeng.gerbang import Gerbang
from topeng.mcp_proxy.proxy import ProxyMCP
from topeng.policy import Kebijakan, Mode
from topeng.types import EntityType


def _detektor(args: argparse.Namespace):
    if args.pabrik:
        modul, _, fungsi = args.pabrik.partition(":")
        if not fungsi:
            raise SystemExit("--pabrik harus berbentuk modul:fungsi")
        return getattr(importlib.import_module(modul), fungsi)()
    from topeng.detectors import rangkaian

    return rangkaian(args.mode, args.model_dir)


def kebijakan_dari(berguna: str) -> Kebijakan:
    mode = {j: Mode.KOTAK for j in EntityType}
    for nama in filter(None, (b.strip().upper() for b in berguna.split(","))):
        try:
            mode[EntityType(nama)] = Mode.BERGUNA
        except ValueError:
            raise SystemExit(f"jenis entitas tidak dikenal di --berguna: {nama}") from None
    return Kebijakan(mode=mode)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--" not in argv or argv.index("--") == len(argv) - 1:
        print("pemakaian: python -m topeng.mcp_proxy [opsi] -- PERINTAH_SERVER [ARG ...]", file=sys.stderr)
        return 2
    i = argv.index("--")
    p = argparse.ArgumentParser(prog="python -m topeng.mcp_proxy")
    p.add_argument("--mode", choices=("cepat", "teliti"), default="cepat", help="rangkaian detektor")
    p.add_argument("--model-dir", help="folder induk model NER (atau set TOPENG_MODEL_DIR)")
    p.add_argument("--audit", help="tulis log audit JSONL ke file ini")
    p.add_argument("--berguna", default="NIK,NAMA", help="jenis yang memakai samaran berguna (default NIK,NAMA)")
    p.add_argument("--pabrik", help="modul:fungsi yang mengembalikan daftar detektor (menggantikan --mode)")
    args = p.parse_args(argv[:i])
    gerbang = Gerbang(
        _detektor(args),
        kebijakan=kebijakan_dari(args.berguna),
        audit=LogAudit(args.audit) if args.audit else None,
    )
    return ProxyMCP(gerbang, argv[i + 1:]).jalankan()


if __name__ == "__main__":
    sys.exit(main())
