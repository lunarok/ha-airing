"""Fail when the PR title, body or a commit message links to a Claude conversation.

Reads PR_TITLE and PR_BODY from the environment and the commit messages of
BASE_SHA..HEAD_SHA from git.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys

FORBIDDEN = re.compile(r"claude\.ai|^\s*Claude-Session:", re.I | re.M)


def commit_messages() -> list[tuple[str, str]]:
    """Return (sha, message) for the commits of the PR."""
    base, head = os.environ.get("BASE_SHA"), os.environ.get("HEAD_SHA")
    if not base or not head:
        return []
    output = subprocess.run(
        ["git", "log", "--format=%H%x00%B%x01", f"{base}..{head}"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    result = []
    for chunk in output.split("\x01"):
        if "\x00" in chunk:
            sha, message = chunk.strip().split("\x00", 1)
            result.append((sha, message))
    return result


def main() -> int:
    failed = False
    for name in ("PR_TITLE", "PR_BODY"):
        if FORBIDDEN.search(os.environ.get(name, "")):
            print(f"::error::{name} contains a link to a Claude conversation.")
            failed = True
    for sha, message in commit_messages():
        if FORBIDDEN.search(message):
            print(
                f"::error::Commit {sha[:8]} contains a link to a Claude conversation."
            )
            failed = True
    if not failed:
        print("No conversation link: OK.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
