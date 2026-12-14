"""Check that en.json and fr.json have exactly the keys of strings.json."""

from __future__ import annotations

import json
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent.parent / "custom_components" / "airing"


def keys(data: object, prefix: str = "") -> set[str]:
    """Return the dotted paths of all leaves."""
    if isinstance(data, dict):
        result: set[str] = set()
        for key, value in data.items():
            result |= keys(value, f"{prefix}{key}.")
        return result
    return {prefix.rstrip(".")}


def main() -> int:
    reference = keys(json.loads((BASE / "strings.json").read_text(encoding="utf-8")))
    failed = False
    for name in ("en", "fr"):
        path = BASE / "translations" / f"{name}.json"
        found = keys(json.loads(path.read_text(encoding="utf-8")))
        for key in sorted(reference - found):
            print(f"::error file={path}::missing key {key}")
            failed = True
        for key in sorted(found - reference):
            print(f"::error file={path}::extra key {key}")
            failed = True
    if not failed:
        print(f"Translations OK ({len(reference)} keys).")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
