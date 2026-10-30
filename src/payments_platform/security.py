from __future__ import annotations

from enum import StrEnum
from urllib.parse import urlparse

from fastapi import Header, HTTPException, status


class DemoRole(StrEnum):
    OPERATOR = "operator"
    RECONCILIATION_ANALYST = "reconciliation-analyst"
    AUDITOR = "auditor"


READ_ROLES = {
    DemoRole.OPERATOR,
    DemoRole.RECONCILIATION_ANALYST,
    DemoRole.AUDITOR,
}


def parse_role(x_demo_role: str | None = Header(default=None)) -> DemoRole:
    if x_demo_role is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Choose a local demo role before accessing payment data.",
        )
    try:
        return DemoRole(x_demo_role)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="The local demo role is not recognized.",
        ) from exc


def require_role(role: DemoRole, allowed: set[DemoRole]) -> DemoRole:
    if role not in allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{role.value}' cannot perform this action.",
        )
    return role


def is_local_origin(origin: str) -> bool:
    parsed = urlparse(origin)
    return parsed.scheme in {"http", "https"} and parsed.hostname in {"127.0.0.1", "localhost"}
