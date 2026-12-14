"""Check that manifest.json's version is greater than the latest v* tag."""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys

MANIFEST = (
    Path(__file__).resolve().parent.parent
    / "custom_components"
    / "airing"
    / "manifest.json"
)
SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


def parse(version: str) -> tuple[int, int, int] | None:
    """Parse a plain SemVer version."""
    match = SEMVER.match(version.removeprefix("v"))
    if match is None:
        return None
    major, minor, patch = (int(part) for part in match.groups())
    return major, minor, patch


def latest_tag() -> str | None:
    """Return the greatest vX.Y.Z tag."""
    output = subprocess.run(
        ["git", "tag", "--list", "v*"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    tags = [tag for tag in output.split() if parse(tag) is not None]
    return max(tags, key=parse) if tags else None


def main() -> int:
    version = json.loads(MANIFEST.read_text(encoding="utf-8"))["version"]
    current = parse(version)
    if current is None:
        print(f"::error file={MANIFEST}::version {version} is not SemVer (X.Y.Z).")
        return 1
    tag = latest_tag()
    if tag is None:
        print(f"No tag yet: version {version} accepted.")
        return 0
    if current <= parse(tag):
        print(
            f"::error file={MANIFEST}::version {version} must be greater than the "
            f"latest tag {tag}. Bump the version in manifest.json."
        )
        return 1
    print(f"Version {version} > {tag}: OK.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
