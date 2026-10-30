from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

from pydantic import BaseModel, Field, field_validator


class PaymentState(StrEnum):
    ACCEPTED = "accepted"
    LEDGER_POSTED = "ledger-posted"
    SETTLED = "settled"
    EXCEPTION = "exception"


class Simulation(StrEnum):
    STANDARD = "standard"
    LEDGER_TIMEOUT_ONCE = "ledger-timeout-once"
    CLEARING_AMOUNT_MISMATCH = "clearing-amount-mismatch"


class PaymentCreate(BaseModel):
    from_account_id: str = Field(min_length=3, max_length=64)
    beneficiary_name: str = Field(min_length=2, max_length=80)
    beneficiary_account_masked: str = Field(pattern=r"^\*{4}\d{4}$")
    amount: Decimal = Field(gt=Decimal("0.00"), le=Decimal("10000.00"))
    memo: str = Field(default="", max_length=140)
    simulation: Simulation = Simulation.STANDARD

    @field_validator("amount")
    @classmethod
    def require_cent_precision(cls, value: Decimal) -> Decimal:
        normalized = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if normalized != value:
            raise ValueError("Amount must use no more than two decimal places.")
        return normalized

    @property
    def amount_cents(self) -> int:
        return int(self.amount * 100)


@dataclass(frozen=True)
class AccountRecord:
    account_id: str
    display_name: str
    customer_name: str
    available_cents: int
    currency: str
    status: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class PaymentRecord:
    payment_id: str
    idempotency_key: str
    request_hash: str
    from_account_id: str
    beneficiary_name: str
    beneficiary_account_masked: str
    amount_cents: int
    currency: str
    memo_display: str
    simulation: str
    state: str
    created_at: str
    updated_at: str
    failure_reason: str | None = None
    # Records imported from the retired Morrowfield Teller system keep their
    # 1996 shapes: schema_rev 1, legacy masked formats, teller memo codes.
    source_system: str = "payment-control"
    legacy_reference: str | None = None
    schema_rev: int = 2

    def to_dict(self) -> dict[str, object]:
        return asdict(self)
