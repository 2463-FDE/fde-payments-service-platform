from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def check_links() -> list[str]:
    errors: list[str] = []
    for path in [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]:
        if not path.exists():
            continue
        for target in LINK.findall(path.read_text()):
            if target.startswith(("http://", "https://", "#", "mailto:")):
                continue
            clean = target.split("#", 1)[0]
            if clean and not (path.parent / clean).resolve().exists():
                errors.append(f"{path.relative_to(ROOT)}: missing link target {target}")
    return errors


def check_json_documents() -> list[str]:
    errors: list[str] = []
    roots = [ROOT / "contracts", ROOT / "handoff", ROOT / "infra"]
    paths = [path for directory in roots for path in directory.rglob("*.json")]
    paths.append(ROOT / ".impeccable" / "design.json")
    for path in sorted(paths):
        try:
            json.loads(path.read_text())
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{path.relative_to(ROOT)}: invalid JSON: {exc}")
    return errors


def check_fixtures() -> list[str]:
    errors: list[str] = []
    for path in sorted((ROOT / "fixtures" / "change-briefs").glob("*.json")):
        payload = json.loads(path.read_text())
        if payload.get("fictional") is not True:
            errors.append(f"{path.relative_to(ROOT)} must declare fictional=true")
        if not payload.get("acceptanceEvidence"):
            errors.append(f"{path.relative_to(ROOT)} has no acceptance evidence")
        if "grade" in json.dumps(payload).lower():
            errors.append(f"{path.relative_to(ROOT)} must not define grading")
    return errors


def main() -> None:
    required = [
        ROOT / "DESIGN.md",
        ROOT / "docs" / "FIRST_DAYS.md",
        ROOT / "docs" / "browser-qa.md",
        ROOT / "docs" / "curriculum-map.md",
        ROOT / "docs" / "ownership-and-handoff.md",
        ROOT / "docs" / "source-alignment.md",
        ROOT / "docs" / "architecture" / "README.md",
        ROOT / "handoff" / "insurance-evidence.schema.json",
    ]
    errors = [
        f"Missing required file: {path.relative_to(ROOT)}"
        for path in required
        if not path.exists()
    ]
    errors.extend(check_links())
    errors.extend(check_json_documents())
    errors.extend(check_fixtures())
    if errors:
        raise SystemExit("\n".join(errors))
    print("Documentation links, fixtures, and required first-days entry points are valid.")


if __name__ == "__main__":
    main()
