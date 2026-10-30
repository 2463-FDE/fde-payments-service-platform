from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class StoredEvent:
    event_id: str
    topic: str
    event_key: str
    payload: dict[str, Any]
    metadata: dict[str, Any]
    status: str
    attempts: int
    created_at: str
    last_error: str | None = None


@dataclass(frozen=True)
class PumpResult:
    processed: int = 0
    failed: int = 0
    dead_lettered: int = 0


@dataclass(frozen=True)
class CycleResult:
    relayed: int
    processed: int
    failed: int
    dead_lettered: int
    rounds: int
