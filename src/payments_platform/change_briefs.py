from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ChangeBriefCatalog:
    def __init__(self, root: Path | None = None) -> None:
        project_root = Path(__file__).resolve().parents[2]
        self.root = root or project_root / "fixtures" / "change-briefs"

    def list(self) -> list[dict[str, Any]]:
        briefs: list[dict[str, Any]] = []
        for path in sorted(self.root.glob("week-*.json")):
            brief = json.loads(path.read_text())
            brief["sourceFile"] = str(path.relative_to(self.root.parent.parent))
            briefs.append(brief)
        return briefs
