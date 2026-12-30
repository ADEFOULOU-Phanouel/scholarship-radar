"""Where scholarship sheets come from.

Until Supabase is connected, sheets are read from data/scholarships.json: real
scholarships, each checked on its official page (official_url, verified_at). The
Supabase repository will implement the same interface on the `scholarships` table.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Protocol
from uuid import UUID

from app.scholarships.models import OfferStatus, Scholarship

DATA_FILE = Path(__file__).with_name("data") / "scholarships.json"


class ScholarshipRepository(Protocol):
    def list_published(self) -> list[Scholarship]: ...

    def get_published(self, scholarship_id: UUID) -> Scholarship | None: ...


class InMemoryRepository:
    def __init__(self, scholarships: list[Scholarship]):
        self._items = {s.id: s for s in scholarships}

    @classmethod
    def from_file(cls, path: Path = DATA_FILE) -> InMemoryRepository:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return cls([Scholarship.model_validate(item) for item in raw])

    def list_published(self) -> list[Scholarship]:
        return [s for s in self._items.values() if s.status == OfferStatus.PUBLISHED]

    def get_published(self, scholarship_id: UUID) -> Scholarship | None:
        item = self._items.get(scholarship_id)
        return item if item is not None and item.status == OfferStatus.PUBLISHED else None
