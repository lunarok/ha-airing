"""Check that the PR body has non-empty English and French release notes.

The body is read from the PR_BODY environment variable.
"""

from __future__ import annotations

import os
import re
import sys

SECTIONS = ("English", "Français")


def section(body: str, title: str) -> str | None:
    """Return the text of a level-2 section, or None when absent."""
    match = re.search(
        rf"^##\s+{re.escape(title)}\s*$(.*?)(?=^##\s|\Z)", body, re.M | re.S
    )
    return match.group(1) if match else None


def has_content(text: str) -> bool:
    """Return True when the section has more than headings and empty bullets."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if re.fullmatch(r"[-*]\s*", line):
            continue
        return True
    return False


def extract(body: str) -> str:
    """Return the English and French sections, for the release notes."""
    parts = []
    for title in SECTIONS:
        text = section(body, title)
        if text is not None:
            cleaned = re.sub(r"<!--.*?-->", "", text, flags=re.S).strip()
            parts.append(f"## {title}\n\n{cleaned}\n")
    return "\n".join(parts)


def main() -> int:
    body = os.environ.get("PR_BODY", "").replace("\r\n", "\n")
    if len(sys.argv) > 1 and sys.argv[1] == "--extract":
        print(extract(body))
        return 0
    failed = False
    for title in SECTIONS:
        text = section(body, title)
        if text is None:
            print(f"::error::The PR description has no '## {title}' section.")
            failed = True
        elif not has_content(text):
            print(f"::error::The '## {title}' section of the PR description is empty.")
            failed = True
    if not failed:
        print("Bilingual release notes OK.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
