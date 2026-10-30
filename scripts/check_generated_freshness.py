from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOWED_PREFIXES = (".ua/", "docs/generated/UA_ONBOARDING.md")


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def main() -> None:
    graph_path = ROOT / ".ua" / "knowledge-graph.json"
    if not graph_path.exists():
        raise SystemExit("Understand Anything graph is not present yet.")
    payload = json.loads(graph_path.read_text())
    analyzed = payload["project"]["gitCommitHash"]
    git("rev-parse", "--verify", f"{analyzed}^{{commit}}")
    changed = [
        line
        for line in git("diff", "--name-only", analyzed, "HEAD", "--", ".").splitlines()
        if line
    ]
    unexpected = [path for path in changed if not path.startswith(ALLOWED_PREFIXES)]
    working = [line for line in git("status", "--porcelain", "--", ".").splitlines() if line]
    if unexpected or working:
        details = ["Generated graph is stale."]
        if unexpected:
            details.append("Committed source drift: " + ", ".join(unexpected))
        if working:
            details.append("Working-tree drift: " + ", ".join(working))
        raise SystemExit("\n".join(details))
    print(f"Graph source is fresh at {analyzed}; later differences are generated documents only.")


if __name__ == "__main__":
    main()
