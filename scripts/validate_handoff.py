from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

SHA256 = re.compile(r"^[a-f0-9]{64}$")
REQUIRED_KEYS = {
    "contractVersion",
    "sourceProject",
    "exportedAt",
    "syntheticOnly",
    "decisions",
    "evaluationBaselines",
    "graphPatterns",
    "evidenceFiles",
}


def validate(payload: dict[str, Any]) -> list[str]:
    errors = [f"Missing field: {key}" for key in sorted(REQUIRED_KEYS - payload.keys())]
    if payload.get("contractVersion") != "1.0":
        errors.append("contractVersion must be 1.0")
    if payload.get("sourceProject") != "fde-pc-insurance-modernization":
        errors.append("sourceProject must name the solo brownfield")
    if payload.get("syntheticOnly") is not True:
        errors.append("syntheticOnly must be true")
    for index, decision in enumerate(payload.get("decisions", [])):
        if not {"id", "title", "status", "summary"}.issubset(decision):
            errors.append(f"decisions[{index}] is incomplete")
    for index, evidence in enumerate(payload.get("evidenceFiles", [])):
        digest = evidence.get("sha256", "")
        if not SHA256.fullmatch(digest):
            errors.append(f"evidenceFiles[{index}].sha256 is not a SHA-256 digest")
    serialized = json.dumps(payload).lower()
    forbidden = ["policyholder", "claimant address", "social security", "date of birth"]
    for phrase in forbidden:
        if phrase in serialized:
            errors.append(f"Forbidden customer-data phrase found: {phrase}")
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate the lightweight solo-to-team handoff.")
    parser.add_argument("path", type=Path)
    parser.add_argument("--print-sha256", action="store_true")
    args = parser.parse_args()
    data = args.path.read_bytes()
    payload = json.loads(data)
    errors = validate(payload)
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Valid handoff contract: {args.path}")
    if args.print_sha256:
        print(hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
