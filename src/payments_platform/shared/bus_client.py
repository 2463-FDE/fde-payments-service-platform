from __future__ import annotations

from typing import Any

import httpx


class BusUnavailableError(ConnectionError):
    """The event-bus fixture process could not be reached."""


class BusRequestError(RuntimeError):
    """The bus rejected a request (bad token, lost lease, unknown event)."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(f"bus returned {status_code}: {detail}")
        self.status_code = status_code
        self.detail = detail


class BusClient:
    """HTTP client for the event-bus fixture.

    ``http`` is any httpx-compatible sync client. The launcher wires a real
    ``httpx.Client`` against the bus port; tests inject an in-process
    ``TestClient`` so behavior stays identical without sockets.
    """

    def __init__(self, http: httpx.Client, *, internal_token: str) -> None:
        self.http = http
        self.headers = {"X-Internal-Token": internal_token}

    def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        try:
            response = self.http.request(method, path, headers=self.headers, **kwargs)
        except httpx.TransportError as exc:
            raise BusUnavailableError(f"event bus unreachable: {exc}") from exc
        if response.status_code >= 400:
            detail = ""
            try:
                detail = str(response.json().get("detail", ""))
            except ValueError:
                detail = response.text[:200]
            raise BusRequestError(response.status_code, detail)
        return response

    def publish(
        self,
        *,
        event_id: str,
        topic: str,
        event_key: str,
        payload: dict[str, Any],
        metadata: dict[str, Any],
        producer: str,
    ) -> bool:
        response = self._request(
            "POST",
            "/bus/v1/events",
            json={
                "event_id": event_id,
                "topic": topic,
                "event_key": event_key,
                "payload": payload,
                "metadata": metadata,
                "producer": producer,
            },
        )
        return bool(response.json().get("accepted"))

    def poll(
        self, consumer: str, *, limit: int = 1, lease_seconds: int | None = None
    ) -> list[dict[str, Any]]:
        body: dict[str, Any] = {"limit": limit}
        if lease_seconds is not None:
            body["lease_seconds"] = lease_seconds
        response = self._request("POST", f"/bus/v1/consumers/{consumer}/poll", json=body)
        return list(response.json()["deliveries"])

    def ack(self, consumer: str, *, delivery_id: int, lease_id: str, result: str) -> None:
        self._request(
            "POST",
            f"/bus/v1/consumers/{consumer}/ack",
            json={"delivery_id": delivery_id, "lease_id": lease_id, "result": result},
        )

    def nack(self, consumer: str, *, delivery_id: int, lease_id: str, error: str) -> str:
        response = self._request(
            "POST",
            f"/bus/v1/consumers/{consumer}/nack",
            json={"delivery_id": delivery_id, "lease_id": lease_id, "error": error},
        )
        return str(response.json()["status"])

    def list_events(
        self, *, event_key: str | None = None, limit: int = 200
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"limit": limit}
        if event_key:
            params["event_key"] = event_key
        return list(self._request("GET", "/bus/v1/events", params=params).json())

    def get_event(self, event_id: str) -> dict[str, Any]:
        return dict(self._request("GET", f"/bus/v1/events/{event_id}").json())

    def replay(self, event_id: str, *, requested_by: str) -> dict[str, Any]:
        response = self._request(
            "POST",
            f"/bus/v1/events/{event_id}/replay",
            json={"requested_by": requested_by},
        )
        return dict(response.json())

    def expire_leases(self, consumer: str | None = None) -> int:
        params = {"consumer": consumer} if consumer else {}
        response = self._request("POST", "/bus/v1/leases/expire", params=params)
        return int(response.json()["expired"])

    def stats(self) -> dict[str, Any]:
        return dict(self._request("GET", "/bus/v1/stats").json())

    def legacy_stats(self) -> dict[str, int]:
        return dict(self._request("GET", "/bus/v1/stats/legacy").json())

    def health(self) -> dict[str, Any]:
        return dict(self._request("GET", "/bus/v1/health").json())
