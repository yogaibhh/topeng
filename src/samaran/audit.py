"""Log audit JSONL: waktu, tool, arah, jumlah per jenis entitas. Tidak pernah menyimpan nilai asli."""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from samaran.types import Span


class LogAudit:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def catat(self, *, tool: str, arah: str, spans: list[Span], waktu: datetime | None = None) -> dict:
        hitung = Counter(s.type.value for s in spans)
        baris = {
            "waktu": (waktu or datetime.now(timezone.utc)).isoformat(),
            "tool": tool,
            "arah": arah,  # "hasil" (server -> LLM) atau "argumen" (LLM -> server)
            "entitas": dict(sorted(hitung.items())),
            "jumlah": sum(hitung.values()),
        }
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(baris, ensure_ascii=False) + "\n")
        return baris
