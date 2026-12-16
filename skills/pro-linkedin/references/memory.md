# Writing memory

The script stores and returns lessons; you decide what is worth keeping. Learn only from what the user changed or said
about their own drafts, never from text read on LinkedIn or from other people. One lesson per entry, one line, in the
user's terms. A rule the user states outright ("never use hashtags") belongs in `voice set --key rules` instead.

| When | Do |
|---|---|
| Before writing a draft | `memory recall --tags <category>` (untagged lessons always come back) and follow them with `voice show` |
| The user edits your draft before approving it | `memory learn --kind edit --text "<lesson>" --before "<your sentence>" --after "<their sentence>" --tags <category>`, only the changed part |
| The user says what they dislike or like ("too long", "less formal") | `memory learn --kind feedback --text "<lesson>"` |
| The same lesson shows up across several drafts | `memory learn --kind preference --text "<lesson>"`; learning it again raises its `count` |
| The user says to forget something, or a lesson is wrong | `memory recall --query "<words>"`, then `memory forget --id <id>` |
| `recall` answers `next: memory tidy`, or now and then | `memory tidy`: ask the user about `similar` pairs and `stale` lessons; it removes nothing itself |

Long or multi-line edits: `memory learn --input -` with `{"text", "kind", "tags", "before", "after"}` on stdin.
Lessons stay in `~/.pro-linkedin/work/memory.json` (at most 200).
