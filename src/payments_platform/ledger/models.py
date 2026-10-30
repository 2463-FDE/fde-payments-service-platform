from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class JournalLine:
    account_code: str
    direction: str
    amount_cents: int

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class JournalEntry:
    journal_id: str
    payment_id: str
    source_event_id: str
    currency: str
    created_at: str
    lines: tuple[JournalLine, ...]

    @property
    def debit_cents(self) -> int:
        return sum(line.amount_cents for line in self.lines if line.direction == "debit")

    @property
    def credit_cents(self) -> int:
        return sum(line.amount_cents for line in self.lines if line.direction == "credit")

    def to_dict(self) -> dict[str, object]:
        result = asdict(self)
        result["debit_cents"] = self.debit_cents
        result["credit_cents"] = self.credit_cents
        return result
