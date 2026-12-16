# Post kinds, the writer, the recommendation

`topics list` returns `kinds` (six, from `playbook.json`), `recommendation` and each topic's `kind`. Say kinds in plain words, never as a list or form.

| kind | ko | occasion | must have | `brag` type |
|---|---|---|---|---|
| news | 굵직한 소식 | release, award, certificate, new job | what, result, own part | award, launch, certificate, job, talk |
| story | 프로젝트하다 생긴 일 | a bug, a wrong decision, a surprise | scene, turn, what changed | story |
| learned | 배운 것 정리 | a solved problem others meet too | problem, cause, way out | learned |
| brag | 가벼운 자랑 | a number, a finished thing, a streak | one fact, a picture | small |
| thought | 요즘 드는 생각 | a theme that repeats | own experience, own words | thought |
| belief | 개발자로서의 생각 | a virtue or way of working | one own episode, own words | belief |

- **Writer**: `recommendation.writer` counts posts by kind (status `posted`) and lists kinds the user liked or refused. Tell it as an
  observation, never a verdict: "주로 큰 소식만 올리셨네요. 이번에도 그렇게 짧게 갈까요, 아니면 만들다 생긴 일로 풀어 볼까요?"
  (`is_same_kind_as_usual`). Under 3 posts: say nothing about their style.
- **No posts, or always one kind** (`sample_kinds`): write two short samples of the same fact, one per listed kind. The user picks.
  Remember it: `memory learn --kind preference --text "<which they picked>" --tags liked-kind:<kind>`; a refusal: `--tags refused-kind:<kind>`.
  A refused kind is not recommended again; a liked kind ranks higher.
- **Recommend** `first` with its `reason` and at most two `others`. `skip` lists what is better not posted (company work, too small): say why, kindly.
- **Thin post** (`thin`): one `question` from facts already found. No `question` (`offer_later`): say it is thin and offer "나중에":
  (see **Later** below).
- **thought and belief**: never invent an opinion. Ask one question, or use the words the user really said and show which ("이 말을 쓸게요: ..."). They go into `facts.own_words` exactly as said.
- **Say kinds as a person would**, with the `say.ko` phrase from `kinds`, never the table label inside a sentence that already has a verb:
  "큰 소식으로 짧게 갈까요, 겪은 일로 풀어 볼까요?" (news `큰 소식으로`, story `겪은 일로`, learned `배운 걸 정리하는 글로`,
  brag `가볍게 자랑하는 글로`, thought `요즘 생각으로`, belief `일하는 방식에 대한 생각으로`).
- **One question per message**, never two ("에피소드가 있었나요? 그리고 한 문장으로?" is two). Belief: ask the episode first; the person's own words in the next message.
- **Hesitation** ("부끄러운데", "좀 그런데", "굳이"): answer that in the very next message, before anything else. Offer exactly two ways:
  the same post without the part they feel awkward about, or "나중에" (see **Later** below).
  The talk ends in a draft they accept or in the saved later item, never in the air. Say which one happened.
- Solved problem others meet too > `learned`; something surprising during work > `story`; never `launch`.

## Later is a to-do, not a bin
`topics set --id <id> --status later --reason "<why it waits>" --missing "<what is missing>"` keeps the item, never deletes it.
- Not the first recommendation right away. It returns as `recommendation.later_item`, one per call and one per talk, when new facts
  for it turn up (a release, a number: `new_facts`, found by `topics refresh`, `projects new` or project work) or after 14 days
  (`why_back`: `new_facts` or `waited_long_enough`). Say its `reason` and `missing`: "지난번에 출시 전이라 미뤘어요. 이제 v1.3이 나왔는데 이걸로 써 볼까요?"
- `topics list` always carries `later` (all kept items, with `reason`, `missing`, `since`). When they ask "내 목록", "뭐 올리지?", show it.
- "나중에" again restarts the 14 days. "다시는 제안하지 마" is a separate, explicit choice: `topics set --id <id> --status skipped`; it never returns. Do not turn one into the other.
