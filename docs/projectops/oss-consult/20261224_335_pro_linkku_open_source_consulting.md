# Cassiiopeia/pro-linkku open-source consulting (2026-12-24)

## One-line diagnosis

Agent skill with a small npm launcher, stage 1 (ready to be public). It can be installed and used; a newcomer lacked evidence to trust it and a way to contribute. Do this first: show measured results on the first page.

## Scores

Scores are from the review, before the changes in [#335](https://github.com/Cassiiopeia/pro-linkku/issues/335). They have not been scored again.

| Axis | Score | One line |
|---|---|---|
| A First impression | 72 | Good before and after picture and one-line value; nine install rows hid which one to use |
| B Proof of value | 45 | No number on the page, although results had been measured |
| C Community readiness | 50 | The documents are there, but no easy issue to pick up |
| D Code extensibility | 68 | A fresh clone passes its checks in about 4.5 seconds; there is an architecture document |
| E Legal safety | 80 | MIT, private security reporting; no committed secret found |
| F Long-term operation | 75 | Releases and changelog are automatic |

## Defects and what was done

| Defect | Done on 2026-12-24 |
|---|---|
| The npm install command failed (the package was not published yet) | `pro-linkku` 0.14.0 is on npm; installed in an empty folder and run |
| No numbers on the page | A table of measured results in both READMEs |
| No guide for AI agents, no rules for pull requests written with AI | `AGENTS.md`, two new sections in `CONTRIBUTING.md` |

## Notes from a first-time contributor

- What worked: `git clone`, then `python tools/check.py`: 25 tests, about 4 seconds, no account and no package needed.
- Where I got stuck: nothing said which issue to take. None of the 36 open ones was labelled for a first contribution, and most need a real account.
- Where I hesitated: `PROJECTOPS-SETUP-GUIDE.md` at the top of the repository looked like something to follow. It is an internal note.

## Improvements

| Rank | Action | Axis | State |
|---|---|---|---|
| 1 | Measured numbers and an up-to-date list of what ran on real LinkedIn | B | done |
| 2 | One install command first, the others folded | A | done |
| 3 | `AGENTS.md`, first steps, rules for AI pull requests | C | done |
| 4 | Finished issues closed, three easy ones labelled | C | done, see #335 |
| 5 | Discussions for questions | C | done |
| 6 | Internal setup note removed | A | done |
| 7 | Sample pictures take 30 MB of a 66 MB clone | D | open: removing them does not shrink the history |

## Maturity: stage 1, towards stage 2 (ready for contributors)

Still needed: a first pull request from someone else, and an answer to it.

## Verified and inferred

- Read or run: README, CONTRIBUTING, workflows, the clone and its checks, the npm install, all open issues.
- Inferred: that nine install rows make visitors hesitate. No visitor was watched.

## What we could not check

- Whether visitors come from search: the new addresses were sent to Google and Naver on 2026-12-24.
