from __future__ import annotations

from typing import Any

import httpx


class ServiceUnavailableError(ConnectionError):
    """A dependent local service process could not be reached."""

    def __init__(self, service: str, detail: str) -> None:
        super().__init__(f"{service} unreachable: {detail}")
        self.service = service


class ServiceRequestError(RuntimeError):
    """A dependent service answered with an error status."""

    def __init__(self, service: str, status_code: int, detail: str) -> None:
        super().__init__(f"{service} returned {status_code}: {detail}")
        self.service = service
        self.status_code = status_code
        self.detail = detail


class InternalServiceClient:
    """Sync HTTP client for a sibling service's internal v1 API."""

    def __init__(self, service: str, http: httpx.Client, *, internal_token: str) -> None:
        self.service = service
        self.http = http
        self.headers = {"X-Internal-Token": internal_token}

    def request(self, method: str, path: str, **kwargs: Any) -> Any:
        try:
            response = self.http.request(method, path, headers=self.headers, **kwargs)
        except httpx.TransportError as exc:
            raise ServiceUnavailableError(self.service, str(exc)) from exc
        if response.status_code >= 400:
            try:
                detail = str(response.json().get("detail", ""))
            except ValueError:
                detail = response.text[:200]
            raise ServiceRequestError(self.service, response.status_code, detail)
        return response.json()

    def get(self, path: str, **kwargs: Any) -> Any:
        return self.request("GET", path, **kwargs)

    def post(self, path: str, **kwargs: Any) -> Any:
        return self.request("POST", path, **kwargs)

    def health(self) -> dict[str, Any]:
        return dict(self.get("/internal/v1/health"))
