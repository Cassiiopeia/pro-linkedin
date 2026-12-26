# For AI agents working on this repository

This file is for changing the code. To **use** Linkku, read [skills/pro-linkku/SKILL.md](skills/pro-linkku/SKILL.md).

## Before you start

- Work on one issue. Read it and its comments first.
- Branch from `main`; pull requests go to `main`. `deploy` is for releases only.
- [docs/architecture.md](docs/architecture.md) says which file does what. A new or changed page action follows [docs/building-an-action.md](docs/building-an-action.md).

## Check

```bash
python tools/check.py            # compiles, JSON, secrets and home paths, tests: a few seconds
python tools/check.py --quick    # the same without the tests
```

It needs only the standard library. Paste its last lines into the pull request.

## Never

- Open, post to or change a real LinkedIn account to try something out. Use a local page through `PRO_LINKKU_BASE_URL` (`127.0.0.1` only).
- Remove, skip or weaken a confirmation step, a pause or a page limit.
- Commit personal data, cookies, tokens, home paths or pictures of a real account. Examples use made-up people.
- Edit version numbers or `CHANGELOG.*`: the release does it.
- Say something was tested when it was not. Write "not checked" instead.

## Conventions

- Python 3.9+, standard library plus Playwright. No new dependency without an issue that agrees to it.
- A command answers one JSON object: `ok`, `code`, `summary`, `next`. `next` is something that can be run.
- What has one right answer (finding, counting, limits, waiting) is code. What needs judgement (choosing, writing, asking) is text in `skills/pro-linkku/references/`.
- Button names and labels live in `recipes.json`, in English and Korean, not in the code. Words the code only matches on a screen, and addresses two files use, live in `screen_words.py`.
- A new setting is one row: a number limit in `limits.py`, anything else in `settings_table.py` (voice too), with the words the site and README show for it. A new readable profile section is one row in `profile_sections.py`.
- `page_*.py` files are joined into one script: a top-level name may exist only once across them.
- Few tests, only for what cannot be undone. Prove everything else by running it.
- In English text the name is Linkku; in Korean text it is 링꾸.
- README.md and README.ko.md say the same; so do `site/texts.en.json` and `site/texts.ko.json`. Change both.
- Commit message: `area: type: description` with the issue URL.
