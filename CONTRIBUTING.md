# Contributing

- Open an issue first; work is tracked in issues and milestones.
- Never commit personal data, cookies, tokens or screenshots of a real account. Use the fixture pages for examples.
- Anything that publishes, sends or changes data must keep the confirmation step.
- Python 3.9+, standard library plus Playwright. Tests stay few and fast (about a second in all): only what cannot be undone. Prove a change by running it. CLI output is JSON (`ok`, `code`, `summary`, `next`).
- Run `python tools/check.py` before a pull request.
- Open pull requests against `develop`. `main` is released only through a release PR from `develop`.
- `version.yml` holds the version. The release PR bumps it (and `package.json`); after it lands on `main`, a workflow writes the same version into every plugin manifest (`.claude-plugin/`, `.codex-plugin/`, `gemini-extension.json`) and `release.yml` makes the GitHub release and publishes npm. Do not edit these versions by hand.
- Commit messages: `area: type: description` with the issue URL; `feat` and `fix` appear in the changelog.
