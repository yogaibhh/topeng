"""Detektor sederhana untuk test proxy (tanpa model): NIK dan HP lewat regex, nama dari daftar."""

import re

from topeng.types import EntityType, Span

_NIK = re.compile(r"(?<!\d)\d{16}(?!\d)")
_HP = re.compile(r"(?<!\d)08\d{8,11}(?!\d)")
_NAMA = ("Euis Komalasari",)


class DetektorUji:
    name = "uji"

    def detect(self, text):
        spans = [Span(m.start(), m.end(), EntityType.NIK, 1.0, self.name) for m in _NIK.finditer(text)]
        spans += [Span(m.start(), m.end(), EntityType.HP, 1.0, self.name) for m in _HP.finditer(text)]
        for n in _NAMA:
            spans += [Span(m.start(), m.end(), EntityType.NAMA, 1.0, self.name) for m in re.finditer(n, text)]
        return spans


def buat():
    return [DetektorUji()]
