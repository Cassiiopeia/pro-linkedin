# Building an action

Press it once by hand, watch, then let code do it. The model is called only where someone has to judge.

## Order

1. **Do it once on the real page.** Open the window and go through the task step by step. Write down each button's name in every
   language seen, what appears after it, and what the page says when it refuses.
2. **Record what the page receives.** `python tools/record_answers.py` prints the kind, size and field names of every answer, never
   the content. The raw files stay in `~/.pro-linkku/work/answers` and are deleted when the action is done.
3. **Fix it in Python.** Everything with one right answer: opening, finding, typing, waiting, counting, limits, file types,
   comparing. Buttons and names go into `recipes.json`.
4. **Leave judgement to the skill text.** Choosing, writing, asking. If a line in `references/` tells the model to count, compare or
   remember, it belongs in step 3.
5. **Prove it on a stand-in page** (`PRO_LINKKU_BASE_URL`, 127.0.0.1), once from start to end. The owner's real profile and
   posts are never changed to try something out. In `proof.json` and the feature list, what ran only on a stand-in page stays
   `null` / unmarked. Note the numbers of `history --times` before and after.
   Run every check through `linkedin_cli.py` or `~/.pro-linkku/venv/bin/python`, also once in an environment set up by an older version:
   the system Python can have packages the skill's own environment lacks.
6. **Clean up.** Delete the recordings, put seconds and bytes into the issue.

## Recorded answers: where they help

| Use | Do it? | Why (measured 2026-12-24) |
|---|---|---|
| Listen for a fact the page already receives, such as the number of a new post | Yes | publish and find its address: 95 s > about 20 s |
| Read a page from its answers instead of its text | Measure first | the feed answers with screen fragments: 5.1 MB against 12 KB of text |
| Send a request built by hand | Never | it skips what the user sees and approves, and it is what account checks look for |

Do not change something that saves neither time nor tokens.

## Consent

| Kind | Needs |
|---|---|
| Reading own pages, the feed, a public page | nothing |
| Reading that another person notices | a yes for that visit (`--confirm-seen`) |
| Publishing, changing, deleting | the exact preview, a yes, then the `confirm_code` of that preview |
| Loosening protection: any limit (`limits.py`), `expected_account`, `limit allow` | the user's own words (`--said`) |

A new command that changes something without one of these is not merged.

## Limits known before the page says no

Check limits in `prepare`, so the user hears it before saying yes and not after a failed upload. Pictures: `picture_file.py`
(LinkedIn help a527229 and a564109). When the page refuses anyway, return its own message, not a guess.

## Testing on an account

Defaults: 10 changes a day, 120 seconds apart, 150 page loads a day (all in `linkedin_ops/limits.py`; `limit show` prints what holds now). Needs more: name the number and ask the owner first (`limit allow`, or `config set ... --until today`). Only posts that `realtest` made are deleted.

## Speed and tokens

- A command answers with what the next step needs, not with what it was given.
- Wait for a sign on the page, never for a fixed time.
- A page the skill reads for one task is one file (`references/one-post.md`: 59 KB > 20 KB for one post).
