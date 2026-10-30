from __future__ import annotations

import json
import logging
import re
import secrets
import time
from contextvars import ContextVar

TRACE_ID: ContextVar[str] = ContextVar("trace_id", default="")
_TRACE_PATTERN = re.compile(r"^[a-f0-9]{32}$")
LOGGER = logging.getLogger("morrowfield")


def configure_logging() -> None:
    if LOGGER.handlers:
        return
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    LOGGER.addHandler(handler)
    LOGGER.setLevel(logging.INFO)


def trace_id_from(value: str | None) -> str:
    if value and _TRACE_PATTERN.fullmatch(value.lower()):
        return value.lower()
    return secrets.token_hex(16)


def log_event(event: str, **fields: object) -> None:
    payload = {"event": event, "traceId": TRACE_ID.get(), **fields}
    LOGGER.info(json.dumps(payload, sort_keys=True, separators=(",", ":")))


def monotonic_ms() -> float:
    return time.perf_counter() * 1000
