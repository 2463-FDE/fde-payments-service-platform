from __future__ import annotations

from collections.abc import Callable

from fastapi import FastAPI, Header, HTTPException, Request, status
from fastapi.responses import JSONResponse

from payments_platform.config import Settings
from payments_platform.observability import TRACE_ID, log_event, trace_id_from


def internal_token_guard(settings: Settings) -> Callable[..., None]:
    """Dependency that gates internal service APIs.

    Teaching debt: every internal caller shares one static token. Week 9
    hardening replaces this with real service identity.
    """

    def check(
        token: str | None = Header(default=None, alias="X-Internal-Token"),
    ) -> None:
        if token != settings.internal_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Internal callers must send the local fixture token.",
            )

    return check


def add_trace_middleware(app: FastAPI, settings: Settings, service: str) -> None:
    @app.middleware("http")
    async def trace(request: Request, call_next):
        trace_id = trace_id_from(request.headers.get("x-trace-id"))
        token = TRACE_ID.set(trace_id)
        try:
            response = await call_next(request)
        except Exception as exc:  # match the gateway's non-leaking error shape
            log_event("service_error", service=service, path=request.url.path, error=str(exc))
            TRACE_ID.reset(token)
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={"detail": "The local service hit an unexpected error."},
                headers={"X-Trace-Id": trace_id},
            )
        response.headers["X-Trace-Id"] = trace_id
        if settings.trace_log:
            log_event(
                "http_request",
                service=service,
                method=request.method,
                path=request.url.path,
                status=response.status_code,
            )
        TRACE_ID.reset(token)
        return response
