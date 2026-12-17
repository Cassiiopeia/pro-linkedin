# Find the user's work and offer the next gap

## Commands
| Goal | Command |
|---|---|
| Which GitHub account is signed in here, and the question to ask about it | `github connect` (`--token` is typed by the user in their own terminal) |
| Look at the user's repositories, own and organizations | `projects scan --user NAME [--out DIR] [--fresh]` (the name the user confirmed) |
| Order them, with reasons | `projects rank --scan DIR/scan.json [--lang ko] [--top N]` > `DIR/projects.json` |
| Real pictures of the projects (store screens, site captures) | `projects shots --scan DIR/scan.json --out DIR [--only NAME] [--fresh]` (after `scan`) |
| Never look at some repositories | `projects exclude PATTERN` |
| What is new since the last look | `projects new --scan DIR/scan.json` |
| Look at work on this computer | `local connect FOLDER [--include NAME]` · `local list` · `local forget FOLDER` |
| The one thing to add next | `next --input profile.json --facts DIR/projects.json [--lang ko]` |
| Remember the answer | `next --answer done\|skip\|later\|none\|never\|open --id "ID" --words "their words"` |

## Rules for the agent
- GitHub: `github connect`, its `ask_user`, a yes, then scan. Never mention an account without saying where you found it.
- The scan covers own repositories, all organizations and others' repositories with the user's commits. Show the best few, then ask `ask_more` once; what they name goes in with `--repo`. Work that is not on GitHub counts too: take a link or their words.
- Look first, ask second: after that yes, scan before asking what the user can do.
- `next` gives one item: say `why`, then `found`, then `question` in your own short words. One item per message. `item: null` = nothing left.
- Answers are notes: `skip`, `none` and `later` set it aside for 7 days (listed in `noted`: bring one back with `open` when something new speaks for it); only `never` and `done` close it, `open` reopens. `score_now` > `score_after` is the progress to show.
- Profile pictures: real screens from `projects shots` first; painted or generated art only when the person asks.
- `needs_ok: true` (private): name it to the user only, propose nothing of it without a yes.
- `local connect` only for a folder the user named. Tell them what was read (`read`). For `ask_first`, ask whether it is an employer's work; add `--include` only on a yes. Nothing leaves the computer.
- `projects new`: the first look only remembers. Later, offer one new thing; on a yes start `brag plan` with its `brag_type` and `facts`.
