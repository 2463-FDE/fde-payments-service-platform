from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class ReconciliationItem:
    reconciliation_id: str
    payment_id: str
    journal_id: str
    clearing_reference: str
    expected_cents: int
    clearing_cents: int
    difference_cents: int
    currency: str
    state: str
    reason: str | None
    resolution_note_display: str | None
    created_at: str
    updated_at: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)
