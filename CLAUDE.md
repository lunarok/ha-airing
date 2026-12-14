# Rules for this repository

- **Public repository: no personal context.** No real IP address, no person's name, no real entity id of the author's instance, no password or key: not in code, tests, fixtures, screenshots, documentation or release notes. Examples use neutral values (`192.0.2.10`, `example.com`, "Bedroom", "Living room").
- **No link to a Claude conversation** in commits, PRs, releases or documentation: no `Claude-Session:` line, no `claude.ai/...` URL. CI checks the PR title, the PR description and every commit message.
- Code and technical identifiers in English. User interface, documentation and release notes in **English and French**.
- Every PR bumps `version` in `custom_components/airing/manifest.json` (SemVer) beyond the latest tag, and fills both `## English` and `## Français` sections of the PR template. A merged PR becomes a release automatically.
- `strings.json`, `translations/en.json` and `translations/fr.json` keep exactly the same keys (`python scripts/check_translations.py`).
- Before pushing: `ruff check . && ruff format --check . && pytest`.
