# Suggesting a post during project work

Off until the person says yes once. One command, `topics nudge`, decides; you never decide the limits.

1. After a release, a merged feature, a closed hard bug or an award, **at the end of your normal report**, never in the middle of work:
   `topics nudge --title "<what just finished, plain words>" --category <promotion|retrospective|award|milestone|learning> [--repo NAME] [--is-private] --session <this work session id>`
   (`projects new` from `references/projects.md` gives the facts of a new release or award.)
2. `say: null` > say nothing, not even that you checked (`silent_because` is for you). `say` is one short line: add it as the last line of the report, nothing else.
3. Answers (`answers` in the result): "응" > start the post flow with `id` (`references/conversation.md`); "나중에" > `topics set --id ID --status later --reason "..." --missing "..."`;
   "이런 건 빼 줘" > `topics nudge --status mute --category <that category>`, then do not suggest that kind.
4. Switch: `topics nudge --status on` after one clear yes, `--status off` after one word ("그만"), `--status status` shows the state.
5. Code limits (all in `nudge.py`): once per work session, one a day, three a week, silent for 3 days after a post, the same occasion never twice,
   muted kinds never, company or private repositories only after `topics nudge --status allow --repo NAME` (a yes for that repository).
6. At most one line, never a list, never a reminder of an earlier one. A refusal ends it: no second try in the same session.
7. Never used: a private repository (pass `--is-private`; if you do not know, ask `projects scan` or the person first) or a company one unless the person allowed that repository by name; repository, company and people names (the line says "이 프로젝트", the title you pass is plain words without them); code, logs, customer or business data.
