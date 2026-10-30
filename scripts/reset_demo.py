from __future__ import annotations

import argparse
import os
import shutil
from pathlib import Path

from payments_platform.config import Settings
from payments_platform.runtime import PlatformRuntime


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Reset only this repository's local synthetic data."
    )
    parser.add_argument("--remove-only", action="store_true")
    args = parser.parse_args()

    settings = Settings.from_env()
    project_root = Path(__file__).resolve().parents[1]
    allowed_root = (project_root / ".local").resolve()
    target = settings.data_dir.resolve()
    if target != allowed_root and os.getenv("ALLOW_TEMP_DATA_RESET") != "1":
        raise SystemExit(f"Refusing to remove non-default data directory: {target}")
    if target.exists():
        shutil.rmtree(target)
    if not args.remove_only:
        PlatformRuntime.create(settings)
        print(f"Reset synthetic fixture at {target}")


if __name__ == "__main__":
    main()
