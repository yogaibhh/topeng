"""Adaptor detektor. Setiap detektor mengembalikan list[Span]; samaran tidak menulis ulang pengenal."""

from __future__ import annotations

from typing import Protocol

from samaran.types import Span


class Detector(Protocol):
    name: str

    def detect(self, text: str) -> list[Span]: ...


__all__ = ["Detector"]
