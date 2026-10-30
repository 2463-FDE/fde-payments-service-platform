from __future__ import annotations

import hashlib
import json
import sqlite3

from payments_platform.events.models import StoredEvent
from payments_platform.observability import TRACE_ID
from payments_platform.payments.models import PaymentCreate, PaymentRecord, PaymentState
from payments_platform.payments.repository import PaymentRepository
from payments_platform.shared.text import escape_display_text, normalize_untrusted_text


class IdempotencyConflictError(ValueError):
    pass


class PaymentService:
    def __init__(self, repository: PaymentRepository) -> None:
        self.repository = repository

    def create(self, request: PaymentCreate, idempotency_key: str) -> tuple[PaymentRecord, bool]:
        normalized = {
            "fromAccountId": request.from_account_id,
            "beneficiaryName": normalize_untrusted_text(request.beneficiary_name),
            "beneficiaryAccountMasked": request.beneficiary_account_masked,
            "amountCents": request.amount_cents,
            "memo": normalize_untrusted_text(request.memo),
            "simulation": request.simulation.value,
        }
        request_hash = hashlib.sha256(
            json.dumps(normalized, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        try:
            return self.repository.create(
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                from_account_id=request.from_account_id,
                beneficiary_name=normalized["beneficiaryName"],
                beneficiary_account_masked=request.beneficiary_account_masked,
                amount_cents=request.amount_cents,
                memo_display=escape_display_text(request.memo),
                simulation=request.simulation.value,
                trace_id=TRACE_ID.get(),
            )
        except sqlite3.IntegrityError as exc:
            if str(exc) == "idempotency-conflict":
                raise IdempotencyConflictError(
                    "The idempotency key was already used for a different request."
                ) from exc
            raise

    def apply_projection(self, event: StoredEvent) -> str:
        payment_id = str(event.payload["paymentId"])
        if event.topic == "ledger.posted.v1":
            return self.repository.update_state(payment_id, PaymentState.LEDGER_POSTED)
        if event.topic == "reconciliation.matched.v1":
            return self.repository.update_state(payment_id, PaymentState.SETTLED)
        if event.topic == "reconciliation.exception.v1":
            return self.repository.update_state(
                payment_id,
                PaymentState.EXCEPTION,
                failure_reason=str(event.payload["reason"]),
            )
        raise ValueError(f"Unsupported payment projection topic: {event.topic}")
