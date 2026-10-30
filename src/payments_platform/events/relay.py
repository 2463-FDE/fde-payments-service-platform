from __future__ import annotations

import json
from pathlib import Path

from payments_platform.events.store import EventStore
from payments_platform.shared.clock import utc_now
from payments_platform.shared.db import connect


class OutboxRelay:
    def __init__(self, event_store: EventStore, sources: dict[str, Path]) -> None:
        self.event_store = event_store
        self.sources = sources

    def relay(self) -> int:
        relayed = 0
        for service_name, path in self.sources.items():
            if not path.exists():
                continue
            with connect(path) as connection:
                rows = connection.execute(
                    """
                    SELECT * FROM outbox
                    WHERE dispatched_at IS NULL
                    ORDER BY created_at, event_id
                    """
                ).fetchall()
                for row in rows:
                    metadata = json.loads(row["metadata_json"])
                    metadata.setdefault("producer", service_name)
                    inserted = self.event_store.publish(
                        event_id=row["event_id"],
                        topic=row["topic"],
                        event_key=row["event_key"],
                        payload=json.loads(row["payload_json"]),
                        metadata=metadata,
                    )
                    connection.execute(
                        "UPDATE outbox SET dispatched_at = ? WHERE event_id = ?",
                        (utc_now(), row["event_id"]),
                    )
                    relayed += int(inserted)
        return relayed
