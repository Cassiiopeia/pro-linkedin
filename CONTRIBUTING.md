# Contributing

## First steps

You need Python 3.9+ and git. No LinkedIn account is needed for the checks.

```bash
git clone https://github.com/Cassiiopeia/pro-linkku
cd pro-linkku
python tools/check.py        # a few seconds, ends with OK
```

1. Pick an issue labelled [good first issue](https://github.com/Cassiiopeia/pro-linkku/labels/good%20first%20issue) and say in a comment that you take it.
2. Read [docs/architecture.md](docs/architecture.md): which file does what.
3. Branch from `main`, change it, run `python tools/check.py` again.
4. Open a pull request against `main` with `Closes #<number>` and what you ran.

Questions go to [Discussions](https://github.com/Cassiiopeia/pro-linkku/discussions).

## Pull requests written with AI

Welcome, on the same terms as any other. Your agent should read [AGENTS.md](AGENTS.md) first.

- You have read every changed line and can explain it.
- One issue per pull request, nothing outside it: no reformatting, no renaming on the side.
- Say what was run and paste the output. "Should work" is not a result, and an invented result closes the pull request.
- Say that AI was used, and for which part.

## Rules

- Open an issue first; work is tracked in issues and milestones.
- Never commit personal data, cookies, tokens or screenshots of a real account. Use the fixture pages for examples.
- Anything that publishes, sends or changes data must keep the confirmation step.
- Python 3.9+, standard library plus Playwright. Tests stay few and fast (about a second in all): only what cannot be undone. Prove a change by running it. CLI output is JSON (`ok`, `code`, `summary`, `next`).
- A new or changed page action follows [docs/building-an-action.md](docs/building-an-action.md).
- Run `python tools/check.py` before a pull request.
- Open pull requests against `main`. A release is a pull request from `main` to `deploy`; there is no `develop` branch.
- `version.yml` holds the version. The release PR bumps it (and `package.json`); after it lands on `deploy`, a workflow writes the same version into every plugin manifest on `main` (`.claude-plugin/`, `.codex-plugin/`, `gemini-extension.json`), where agents install from, and `release.yml` makes the GitHub release and publishes npm. Do not edit these versions by hand.
- Commit messages: `area: type: description` with the issue URL; `feat` and `fix` appear in the changelog.
