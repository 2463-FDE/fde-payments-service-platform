from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from payments_platform.api import create_app
from payments_platform.config import Settings


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    settings = Settings(data_dir=tmp_path / "fixture", auto_process=True, trace_log=False)
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def operator_headers() -> dict[str, str]:
    return {"X-Demo-Role": "operator"}


@pytest.fixture
def payment_payload() -> dict[str, object]:
    return {
        "from_account_id": "acct-morrowfield-ops-2048",
        "beneficiary_name": "Harbor Tool Supply",
        "beneficiary_account_masked": "****6104",
        "amount": "184.25",
        "memo": "Fixture order 4816",
        "simulation": "standard",
    }
